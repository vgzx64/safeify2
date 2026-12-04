# P2 origin feature and the binary target — v0.2 (2026-12-04)

> **Status: Active.** First P2 engine feature implemented and measured on the
> frozen holdout v2: every call argument (and every method receiver) now carries
> an **ownership origin**. The feature is real and resolves the API families the
> API identity cannot separate, but its marginal AUC on the whole sample is
> directional only. The bigger result is the model baseline it enables:
> supervised API identity reaches **0.87** (leave-one-crate-out 0.82) where the
> rule verdict sits at **0.49**.

Governing notes: [site-verdict-v0.1.md](site-verdict-v0.1.md) (sample, labels,
baselines), [plan-review-v0.1.md](plan-review-v0.1.md) §3.7 (binary target) and
§5 (P2). Scope unchanged: classifier, not a repair pipeline.

## 1. What was added (engine)

[`safeify-lint/src/origin.rs`](../../safeify-lint/src/origin.rs) classifies the
memory behind a call argument:

| class | meaning |
|---|---|
| `owned` | a Rust allocation: `Vec`/`String`/`Box`/`MaybeUninit`/array local, or a pointer derived from one (`as_mut_ptr`, `Box::into_raw`) |
| `borrowed` | a reference/slice view (`&[T]`, `&mut [T]`) whose owner is outside the expression |
| `ffi` | an `extern` function's parameter or return |
| `alloc` | a raw allocator call (`alloc::alloc*`, `malloc`, `calloc`, `realloc`) |
| `scalar` | an integer/float/bool/char value (transmute inputs, lengths) |
| `null` | `ptr::null()` / `ptr::null_mut()` |
| `unknown` | the local analysis cannot see the origin; never guessed |

It follows one `let` initializer and one method receiver, with a hard recursion
budget of 3; anything deeper is `unknown`. Method calls also carry the
**receiver origin**: `assume_init()`/`as_ptr()` act on their receiver, so for
them it is the only origin. The field is emitted by `--inventory`
(`arg_origins`, `recv_origin`), adapted by `semantic_inventory.py`, surfaced by
`detect.py` in each sink, and covered by two new regression tests on
`safeify-lint/fixtures/origin_snippet.rs` (all 11 engine tests pass).

This is *not* the taint lattice of [`prov.rs`](../../safeify-lint/src/prov.rs)
(that one is for the safe-code lints) and not points-to dataflow.

## 2. Coverage on the frozen sample

215 labeled v2 sites (`U` excluded), 26 crates, 57 `Y`. Every site was
re-detected with the rebuilt engine (`score_origin_v2.py --stage all`).

| coverage | sites |
|---|---:|
| at least one argument origin (receiver counts as argument 0) | 185 |
| at least one **known** origin class | 117 |
| `unknown` only (all arguments and receiver) | 98 |

The 98 unknowns are concentrated in raw-pointer parameters and fields of
non-`extern` functions, allocator transfers, and derefs. The feature is limited
by what one level of initializer can see, by design.

## 3. What the origin separates

`Y` rate by first-argument origin (receiver for methods):

| origin | sites | `Y` | `Y` rate |
|---|---:|---:|---:|
| `scalar` | 14 | 14 | 100 % |
| `owned` | 66 | 28 | 42 % |
| `borrowed` | 13 | 4 | 31 % |
| `unknown` | 83 | 9 | 11 % |
| no origin | 30 | 2 | 7 % |
| `ffi` | 7 | 0 | 0 % |
| `null`, `alloc` | 2 | 0 | 0 % |

The aggregate split is already informative (`owned`/`scalar` 42/80 vs `ffi`/`null`/`alloc`
0/9), but the reason the feature is worth keeping is the **within-family**
resolution — the cases where the API identity is a coin flip:

| API | origin | sites | `Y` |
|---|---|---:|---:|
| `CStr::from_ptr` | `owned` | 4 | **4** |
| `CStr::from_ptr` | `ffi` | 5 | 0 |
| `CStr::from_ptr` | `unknown` | 19 | 1 |
| `ptr::copy_nonoverlapping` | `borrowed` | 3 | **3** |
| `ptr::copy_nonoverlapping` | `unknown` | 13 | 3 |
| `set_len` | `owned` | 5 | 2 |
| `as_ref` | `unknown` | 22 | 1 |

`CStr::from_ptr` is the clean case: all five sites whose pointer comes from a
Rust-owned NUL-terminated buffer are `Y`; none of the five `ffi`-origin sites is.
That is exactly the "same job, safe API" question the rules cannot ask.
`as_ref` is the opposite: its `Y` sites are safe trait-method calls inside an
`unsafe` block, so origin says `unknown` and the feature cannot help — that is a
site-definition edge, not a provenance gap.

## 4. Feasibility model

Protocol: repository-grouped 5-fold out-of-fold predictions, crate-clustered
bootstrap (2,000 resamples), features only — no text. `api_only` = API-family
one-hot; `origin` = per-class fractions of the site's origins + argument count;
`api_only_loco` = leave-one-crate-out refit (the strict variant).

| features | AUC [95 % crate boot CI] |
|---|---:|
| `api_only` | 0.869 [0.656, 0.975] |
| `api_only` (LOCO) | 0.823 [0.573, 0.963] |
| `api + origin` | 0.922 [0.814, 0.978] |
| `origin` only | 0.836 [0.699, 0.933] |
| detector rule verdict | 0.493 [0.467, 0.524] |

`api + origin` minus `api_only`: **+0.057 [−0.012, +0.188]**. The interval
includes 0 — with 26 crates the aggregate marginal is directional, and §3 is the
evidence for the feature, not this number.

**The headline is not the origin delta but the level.** The binary target is
learnable at 0.87 from API identity alone, and it survives leaving a whole crate
out (0.82), while the engine's own verdict on the same labels is 0.49. The
frozen corpus's binary arm failed for the same reason (`baseline_classification`
0.425 accuracy vs a 0.747 majority): the rules never use the label signal that
is present in the API. This supersedes the "a model is not ruled out" conjecture
of [site-verdict-v0.1.md](site-verdict-v0.1.md) §4 with a measurement.

## 5. Limits

- **Sample.** 215 sites / 26 crates / 57 `Y`; the enriched sampling frame means
  the AUC is conditional on it and 17.8 % is not a prevalence estimate.
- **Labels.** 148 of the 228 primary labels are single-annotator; the doubled
  80 sites have binary κ 0.788. Noise deflates rather than inflates AUC, but the
  interval is the result.
- **Model choice.** API one-hot is a deliberately thin baseline; the origin
  delta is not confounded by text, but a text model would absorb part of it.
- **Coverage.** 98 of 215 sites get no known origin; `CStr::from_ptr`'s 19
  `unknown` sites are the largest private gap. The rule-of-thumb: this feature
  answers "is the buffer Rust-owned?" only when the pointer is one receiver or
  one `let` away from that buffer.

## 6. Next steps

1. **Guard-dominance depth** (the plan's second named P2 feature): for a site,
   which length/null guards dominate the unsafe call, resolved (not textual).
   It is the missing half for the `unknown` pointer sites — a checked length
   does not tell us who owns the buffer, but it does tell us whether the
   operation's precondition is enforced before the site.
2. **Site classifier on v1 + v2** with API + origin + guard features,
   repo-grouped CV and a risk-coverage curve against the rule arm (G1/G2 in
   [plan-review-v0.1.md](plan-review-v0.1.md) §5). The API-only level (0.87)
   makes this worth doing now.
3. Keep `M`/`N` dropped; do not grow the taxonomy; do not scale P1.

## Artifacts

- `safeify-lint/src/origin.rs`, `safeify-lint/fixtures/origin_snippet.rs`,
  `safeify-lint/tests/inventory.rs` (3 inventory tests, 11 engine tests total)
- `safeify-ai/semantic_inventory.py`, `safeify-ai/detect.py` — `arg_origins`,
  `recv_origin` in the JSON report
- `safeify-data/transitions/score_origin_v2.py` → `out/holdout_v2_origin.{json,md}`
- detection cache: `.cache/holdout_v2/origin/detect.json` (regenerable, git-ignored)
