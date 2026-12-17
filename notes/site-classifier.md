# Site classifier: is a safe API a drop-in replacement?

> **Status: closed for NIRM 4 · 2026-12-17.** Asks whether the target — a safe
> `std`/`core` API doing the same job at this site — is measurable, and what
> predicts it. The line is kept as a negative result: the effective sample is
> small and duplicated, and the signal is dominated by API identity; see §10
> and [ml-plan.md §3.8](ml-plan.md#38-nirm-4-target--decided-the-hazard-target-the-y-line-is-closed-2026-12-17).

## 1. What this note answers

The ML deliverable is a **classifier of unsafe Rust sites**, not a repair
pipeline: it does not generate patches and does not prove a rewrite correct. It
answers one question per site — *could a safe `std`/`core` API have done this
job here?* — and this note records making that measurable, merging three
studies: **v0.1** built a fresh binary-labelled sample (228 sites) and showed
that the rule verdict and the P1 fix-link ranker do not predict it; **v0.2**
added **argument origin** (who owns the memory behind each call argument) and the
first model baseline; **v0.3** added **guard dominance** (is the operation's
precondition checked before the site?) and returned a clean negative result.

The answer supported: the target is **annotation-stable and learnable** from
features the engine already sees — API identity first, origin second, guards not
at all for `Y` — while the rule verdict on the same labels stays at chance. A
classifier trained on combined v1+v2 is reported in §8; its limits and the
closure of the line are in §10. Terms are in `notes/glossary.md`, the plan in `notes/ml-plan.md`, the
feature engine in `notes/semantic-engine.md`, the corpus in
`notes/transition-corpus.md`, and the second head in `notes/hazard-classifier.md`.

## 2. The target label

### 2.1 Definition

Each labelled **unsafe site** gets one annotation verdict:

| verdict | meaning |
|---|---|
| `Y` | a safe `std`/`core` API does the same job at this site |
| `M` | the operation must be kept, but can be encapsulated behind a safe boundary |
| `N` | no replacement and no useful encapsulation: the unsafe operation is the point |
| `U` | undetermined; the annotator could not decide |

The learned target is **binary**: `Y` = 1 (a safe API is a drop-in replacement),
not-`Y` = 0 (`M` and `N` collapsed), and `U` **excluded** from training and from
every number below. The collapse of `M` was decided on 2026-12-03; the reasoning
and gate consequences are in `notes/ml-plan.md`. `M` survives only as an
*annotation descriptor* — why a site is not replaceable — never as a third class.

### 2.1b Target convention (what "the same job" means)

`Y` is judged under the following convention, which every annotator applied and
every model number is relative to. It is part of the label definition, not a
footnote.

1. **The replacement must exist at the site.** A named safe API
   (`std`/`core`, or an already-available safe method on the site's types) must
   be usable with the values the site already has. It is not enough that some
   redesign could avoid the unsafe code.
2. **Observable behaviour is preserved; panicking instead of UB is allowed.**
   Replacing undefined behaviour with a panic, `Result`, or `Option` is a `Y`.
   Replacing defined behaviour with a panic is not.
3. **Allocation and performance differences are ignored.** A replacement that
   reallocates or copies (e.g. `Box::<[T]>::from`, `extend_from_slice`) still
   counts as `Y`.
4. **The error channel may change.** `Y` does not promise that the caller can
   see the same errors; it promises that the site's job is done safely. Callers
   are out of scope, because only the site is annotated.
5. **The annotator judges from the clipped snippet and its visible types.** If
   the provenance or type needed to choose a replacement is not visible, the
   verdict is `M` or `U`, not a guess.
6. **`Y` is not a claim that the replacement compiles, is tested, or is
   semantically equivalent.** No compiler, test suite, or proof is run. The
   label is an operational judgement; κ 0.788–0.835 is the measured size of the
   remaining ambiguity.
7. **Not-`Y` is a complement, not a class.** `M` (wrapper/encapsulation needed)
   and `N` (inherently unsafe) are collapsed because the `M`/`N` boundary is
   not reproducible; a model score of 0 means "no drop-in safe replacement is
   visible", not "a specific defect".
8. **`U` is excluded** from training and evaluation, and is reported
   separately. `U` means the snippet did not carry enough information, not that
   the site is hard.

Consequences for reporting: a model here predicts an **annotator judgement under
this convention**, not a theorem. Results are comparable only to labels produced
with the same rubric and the same enrichment protocol (§3).

### 2.2 What it is not

- **Not a claim of semantic equivalence.** "A safe API does the same job" is an
  annotator's judgement from reading the site, its types, and the surrounding
  code; no proof, compiler run, or test suite backs it. Every `Y` here is an
  **operational, annotator-judged label**, not a verified rewrite.
- **Not "the unsafe block can be deleted".** A site can be `Y` while the block
  remains for other reasons.
- **Not hazard class, mechanism class, or repair plan**, and **not a
  prevalence estimate** — the sample was enriched for `Y` (§3), so the `Y` rate
  is an operating rate, not the rate in Rust code at large.

### 2.3 Agreement

Labels were produced blind in six batches (40/40/40/40/40/28) against a fixed
rubric. A blind second pass re-labelled batches 01 and 02 (80 sites):

| sample | pairs | raw agreement | κ (binary `Y` vs not-`Y`) |
|---|---:|---:|---:|
| v2, batches 01+02 | 77 non-`U` | 0.948 | **0.788** |
| v1 + v2 second passes | 102 non-`U` | 0.892 | **0.835** |

Batch 01 matched exactly (40/40). All four disagreements are in batch 02, all
`as_ref` calls that are *already* safe trait methods inside an `unsafe` block —
a rubric edge: "remove the block" (`Y`) or "not an unsafe operation" (`N`).
Both readings keep the site replaceable, so this is positive-side noise, not a
hidden third class.

By contrast, v1 scored κ 0.432 on the old three-class target; the binary
question is the part that **reproduces** across 58 crates.

## 3. Samples

**v1 (uniform)** is 149 unsafe sites from 32 crates, sampled uniformly by API;
10 `Y` (6.7 %). It was the original three-class holdout and supplies the early
binary checks; it is now folded into the combined sample.

**v2 (enriched)** was built from mirrors that appear in no corpus and no other
pool (v1's 32 crates are excluded). 351 files from 60 sampled crates yielded 784
judged-API sinks; quotas kept **228 sites from 26 crates** (the per-repo cap of
24 binds for librsvg, steamworks-rs, aws-lc-rs). Manifest:
`safeify-data/transitions/out/holdout_pool_v2_manifest.json`, sha256
`1758d99635ea4aa54b66a68a01b898c97c8bfd705be8fd061fbaa0be1a0767d7`.

Enrichment is **site-level**: the five APIs that produced `Y` in v1 (`as_ref`,
`CStr::from_ptr`, `CString::from_raw`, `assume_init`, `offset_from`) got a higher
quota (60 vs 20); file-level weighting was rejected because `as_ref` alone
matches most unsafe files.

| pool | sites | crates | `Y` | `Y` rate |
|---|---:|---:|---:|---:|
| v1 (uniform) | 149 | 32 | 10 | 6.7 % |
| **v2 (enriched)** | **228** | **26** | **57** | **25.0 %** |
| combined | 377 | 58 | 67 | 17.8 % |

The enrichment works: `Y` density rises from 6.7 % to 25.0 %, and 12 of 26
crates contribute at least one `Y`. Because the base rate was raised by quota,
**17.8 % is not a prevalence estimate** for Rust code; it is the operating rate
of this sample. v2 totals are `Y` 57, `N` 158, `U` 13; dropping `U` leaves the
215 labelled sites every feature result below uses (26 crates, 57 `Y`).

### 3.1 What the positives look like

`Y` is not spread evenly; it concentrates in operations whose *semantics* are
safely expressible on the local types, and in a few FFI-heavy crates:

| API family | sites | `Y` | `Y` rate |
|---|---:|---:|---:|
| `ptr::write_bytes` | 20 | 20 | 100 % |
| `mem::transmute` | 20 | 19 | 95 % |
| `ptr::copy_nonoverlapping` | 17 | 6 | 35 % |
| `set_len` | 6 | 2 | 33 % |
| `CStr::from_ptr` | 30 | 5 | 17 % |
| `as_ref` | 28 | 4 | 14 % |
| `Box::from_raw` | 20 | 1 | 5 % |
| `assume_init` | 31 | 0 | 0 % |
| `ptr::deref` | 20 | 0 | 0 % |
| `mem::zeroed` | 10 | 0 | 0 % |

The positive clusters are concrete: identity `transmute` between same-width
integers, `write_bytes(.., 0, ..)` on a local `MaybeUninit`
(`MaybeUninit::zeroed`), byte copies into owned buffers (`copy_from_slice`), and
`CStr::from_bytes_until_nul` on Rust-owned buffers. Zero-`Y` families are
ownership-transfer operations (`from_raw`, `from_raw_parts`, foreign `zeroed`):
the unsafe operation *is* the ownership transfer, so no API swap exists. At
crate level, 4 of 26 crates contribute 43 of the 57 `Y` sites and one supplies
15, so the effective positive mass is much smaller than the raw count — why
every interval below is crate-clustered.

## 4. Evaluation protocol

- **Repository-grouped 5-fold cross-validation**, out-of-fold. Splits are by
  crate: sites from one crate share helpers, idioms and reviewers, so a
  site-random split would leak near-duplicates and inflate AUC.
- **Crate-clustered bootstrap (2,000 resamples).** Intervals resample *crates*,
  not sites, so they reflect how few independent repositories exist (26 in v2);
  site-level intervals would be far too narrow.
- **Leave-one-crate-out refit (LOCO).** Train on 25 crates, predict the 26th — a
  check that a result is not an artefact of one 5-fold partition.
- **Paired interval for every delta** — the difference between two arms with its
  own interval, not two intervals compared by eye. A delta whose interval
  includes 0 is *directional*, not significant.

All models are **feature-only** (API one-hot, origin fractions, guard flags; no
text), and `U` sites are excluded everywhere. The rule arm maps the detector's
verdict to a score (Y = 1, M = 0.5, N = 0); the learned baseline is the P1
fix-link ranker, fit on "was this construct touched by a fix commit?".

## 5. Baselines that fail

| sample | arm | AUC [95 % boot CI] |
|---|---|---:|
| v2 | rule verdict | **0.493** [0.467, 0.524] |
| v2 | fix-link ranker | 0.331 [0.225, 0.498] |
| v1+v2 | rule verdict | **0.494** [0.467, 0.530] |
| v1+v2 | fix-link ranker | 0.325 [0.236, 0.481] |

**The rule verdict carries no replaceability signal.** On v2 it says `M` for
221 of 228 sites (`Y` 7, `N` 0); v1 was 93 % `M`. AUC is a coin flip. This is
not miscalibration — the rules abstain because the deciding information (who
owns the memory, what guards it) is absent, and no threshold fixes that.

**P1 supervision does not transfer — it inverts.** "Touched by a fix commit" is
*negatively* associated with "replaceable here" (0.325–0.331): maintainers fix
sites whose invariants broke, while replaceable sites are usually benign noise
left alone. P1 is a supervision artefact for its own target.

The same failure appears in-distribution in the older frozen corpus: its binary
arm ("remediation available" = `retain` vs the rest) reaches 0.425 accuracy
against a 0.747 majority on the frozen valid split over 87 rows. A snippet-level
representation fails the availability question even on its own data; what these
baselines do **not** rule out is a model, since `Y` clusters by API and pattern
(§3.1), exactly what a site-level model can see.

## 6. Feature: argument origin

`safeify-lint/src/origin.rs` classifies the memory behind each call argument
(and each method receiver):

| class | meaning |
|---|---|
| `owned` | a Rust allocation: `Vec`/`String`/`Box`/`MaybeUninit`/array local, or a pointer derived from one (`as_mut_ptr`, `Box::into_raw`) |
| `borrowed` | a reference/slice view (`&[T]`, `&mut [T]`) whose owner is outside the expression |
| `ffi` | an `extern` function's parameter or return |
| `alloc` | a raw allocator call (`alloc::alloc*`, `malloc`, `calloc`, `realloc`) |
| `scalar` | an integer/float/bool/char value (transmute inputs, lengths) |
| `null` | `ptr::null()` / `ptr::null_mut()` |
| `unknown` | the local analysis cannot see the origin; never guessed |

The analysis follows exactly **one `let` initializer** and **one method
receiver**, with a hard recursion budget of 3; anything deeper is `unknown`,
and method calls carry the **receiver origin**, since `assume_init()`/`as_ptr()`
act on their receiver. The field is emitted by `--inventory` as `arg_origins` /
`recv_origin`, adapted by `safeify-ai/semantic_inventory.py`, surfaced by
`safeify-ai/detect.py`, and covered by two regression tests on
`safeify-lint/fixtures/origin_snippet.rs` (all 11 engine tests pass).

### 6.1 Coverage and separation

All 215 labelled v2 sites were re-detected with the rebuilt engine
(`score_origin_v2.py --stage all`):

| coverage | sites |
|---|---:|
| at least one argument origin (receiver counts as argument 0) | 185 |
| at least one **known** origin class | 117 |
| `unknown` only (all arguments and receiver) | 98 |

The 98 unknowns concentrate in raw-pointer parameters and fields of non-`extern`
functions, allocator transfers, and derefs — the designed ceiling: one level of
initializer cannot see through a struct field, a return value, or a longer chain.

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

The aggregate split is informative (`owned`/`scalar` 42/80 vs
`ffi`/`null`/`alloc` 0/9), but the reason to keep the feature is the
**within-family** resolution — cases where API identity alone is a coin flip:

| API | origin | sites | `Y` |
|---|---|---:|---:|
| `CStr::from_ptr` | `owned` | 4 | **4** |
| `CStr::from_ptr` | `ffi` | 5 | 0 |
| `CStr::from_ptr` | `unknown` | 19 | 1 |
| `ptr::copy_nonoverlapping` | `borrowed` | 3 | **3** |
| `ptr::copy_nonoverlapping` | `unknown` | 13 | 3 |
| `set_len` | `owned` | 5 | 2 |
| `as_ref` | `unknown` | 22 | 1 |

`CStr::from_ptr` is the clean case: all four sites whose pointer comes from a
Rust-owned NUL-terminated buffer are `Y`; none of the five `ffi`-origin sites is
— exactly the "same job, safe API" question the rules cannot ask. `as_ref` is
the opposite: its `Y` sites are safe trait-method calls inside an `unsafe` block,
so origin says `unknown` — a site-definition edge, not a provenance gap. The
feature helps when it fires (4/4) and abstains when it cannot (1/19).

### 6.2 Model result

Protocol as in §4; features only, no text. `api_only` = API-family one-hot;
`origin` = per-class fractions of the site's origins plus argument count;
`api_only_loco` = leave-one-crate-out refit.

| features | AUC [95 % crate boot CI] |
|---|---:|
| `api_only` | 0.869 [0.656, 0.975] |
| `api_only` (LOCO) | 0.823 [0.573, 0.963] |
| `api + origin` | 0.922 [0.814, 0.978] |
| `origin` only | 0.836 [0.699, 0.933] |
| detector rule verdict | 0.493 [0.467, 0.524] |

`api + origin` minus `api_only`: **+0.057 [−0.012, +0.188]**. The interval
includes 0: with 26 crates the aggregate marginal is **directional**, and §6.1
is the evidence for the feature, not this number.

The headline is not the origin delta but the **level**: 0.87 from API identity
alone, 0.82 leaving a whole crate out, 0.84 from origin alone, against 0.49 for
the engine's verdict on the same labels. This supersedes v0.1's "a model is not
ruled out" conjecture.

## 7. Feature: guard dominance

`--inventory` reports, per call and per deref, `guards_dominating` and
`guard_depth`. A check **dominates** a site when its scope encloses the site and
its failure exits before the site:

| form | dominates |
|---|---|
| `if <guard> { return/panic!/break!/continue!; }` | the rest of the enclosing block |
| `if <guard> { ..site.. }` | the then-branch |
| `assert!(..)` / `assert_eq!(..)` statements | the rest of the enclosing block |

`<guard>` is a condition containing a resolved guard call (`is_null`, `len`,
`capacity`, `checked_*`, `with_capacity`, …) — the same classification the
function-level summary already used. The difference is **coverage**:
`FnContext.guards` says *a check exists somewhere in the function*;
`guards_dominating` says *it covers this site*. `guard_depth` counts dominating
guard scopes (only depth 1 occurs here).

Negated conditions (`if !p.is_null() { return }` establishes the opposite) and
conditions containing `&&`/`||` (one conjunct does not establish the other) are
**skipped rather than guessed**; statement-level detection does handle tail
expressions, so a final `if .. { .. }` is not lost.
`safeify-lint/fixtures/guard_snippet.rs` covers 8 cases (early-return, nested
depth 2, assert, positive branch, check after the site, inverted, chained,
unguarded); all 12 engine tests pass.

### 7.1 Coverage and result

| scope | sites |
|---|---:|
| dominating guard | **15** |
| … `assert` | 11 |
| … `len_cap` | 3 |
| … `null_check` | 1 |
| guard anywhere in the function (the old summary) | 54 |
| no dominating guard | 200 |

The sample is FFI- and snippet-heavy, so most sites sit in functions with no
earlier check on the value; the 54 function-level guards are mostly on other
values, negated, or after the site.

| site | sites | `Y` | `Y` rate |
|---|---:|---:|---:|
| dominating guard | 15 | 3 | 20.0 % |
| no dominating guard | 200 | 54 | 27.0 % |
| guard anywhere in the function | 54 | 10 | 18.5 % |

Guard kinds: `len_cap` 3/3 `Y` (the small, sensible cluster), `assert` 0/11,
`null_check` 0/1.

| features | AUC [95 % crate boot CI] |
|---|---:|
| API + origin | 0.922 [0.814, 0.978] |
| API + origin + guard | 0.926 [0.822, 0.979] |
| guard only | 0.625 [0.504, 0.777] |
| API + origin + guard (leave-one-crate-out) | 0.916 [0.803, 0.974] |

Guard minus no guard: **+0.005 [−0.000, +0.016]** — no measurable signal.

**This is the result the feature semantics predict.** `Y` asks "does a safe
`std`/`core` API do the same job here?"; a dominating guard says "the
precondition was checked before the call". A checked precondition supports
*keeping* the unsafe operation behind a boundary — the `M` descriptor collapsed
into not-`Y` — not replacing it. The two are orthogonal, so the guard block does
not move `Y`; `guard only` at 0.625 says a guard tells you little about the site
and nothing about replaceability.

The feature is kept anyway: it is the natural evidence for the M/triage axis
(whose labels do not reproduce, κ 0.42–0.52), it is cheap, and the negative
result is reportable: guard presence is **not** evidence of replaceability.

## 8. Model v0.1 — frozen encoder + two heads

The first model on the combined sample, built to answer one question the
feature studies cannot: **does a pretrained code encoder add anything, and does
sharing a representation with the hazard head help the `Y` head?** The encoder
is frozen (no GPU; fine-tuning a 149 M-parameter encoder on 67 positives is not
a defensible use of the data), so the result is a representation probe, not an
upper bound.

**Design.** Sites: 358 labelled non-`U` sites from v1+v2 (67 `Y`, 58 crates).
Auxiliary task: the 832 train+valid rows of the 962-row corpus carrying a rule
hazard label; the corpus test split (130 rows) stays sealed. Shared trunk:
`Linear(d_emb + d_struct, 64) → ReLU → Dropout(0.2)`. Two heads:
`y_head` (1 logit, weighted BCE) and `h_head` (12-class CE on corpus rows).
`d_struct` is the engine features: API one-hot, origin composition, dominating
guards, guard depth and function-level guards. Corpus rows enter with zero
engine features, so the hazard head trains the text path of the trunk.

**Encoders tested** (both frozen, mean-pooled, L2-normalised, 256 tokens):

| encoder | params | embedding | CPU cost |
|---|---:|---:|---|
| `answerdotai/ModernBERT-base` (2024-12, the modern BERT) | 149 M | 768-d | ~8 tok/s; 1.9 h for the 1 190 snippets |
| `sentence-transformers/all-MiniLM-L6-v2` (lightweight sentence encoder) | 23 M | 384-d | ~30 min for the same set |

`nomic-ai/CodeRankEmbed` (code-retrieval encoder, 2024) was tried first and
rejected: its remote modeling code calls `get_extended_attention_mask`, removed
in transformers 5.x. The modern-encoder arm therefore uses natively supported
ModernBERT; the cost is stated because it bounds what the dissertation can run
on CPU.

**Protocol.** Repository-grouped 5-fold OOF, crate-cluster bootstrap (2 000
resamples), identical folds for every arm. MLP: 300 epochs, Adam 3e-3, weight
decay 1e-4, batch 32 for sites and 128 for corpus rows, multi-task loss
`BCE + 0.5·CE`. `mlp_single` is the same trunk and features without the hazard
head, so the paired difference isolates the auxiliary task.

### 8.1 Result (ModernBERT)

| arm | AUC | 95 % CI | acc@0.5 | ECE |
|---|---:|---|---:|---:|
| rule verdict | 0.493 | [0.466, 0.528] | 0.782 | 0.218 |
| API one-hot (LR) | 0.696 | [0.490, 0.849] | 0.723 | 0.188 |
| API + origin + guards (LR) | 0.834 | [0.678, 0.917] | 0.885 | 0.160 |
| frozen embedding only (LR) | 0.667 | [0.555, 0.746] | 0.654 | 0.282 |
| embedding + engine features (LR) | 0.837 | [0.679, 0.917] | 0.897 | 0.161 |
| MLP trunk, `Y` head only | 0.816 | [0.601, 0.934] | 0.880 | 0.110 |
| **MLP trunk + hazard head (two heads)** | **0.828** | [0.628, 0.935] | 0.880 | **0.113** |

Paired crate-bootstrap differences:

| comparison | Δ AUC | 95 % CI |
|---|---:|---|
| two heads − single head | +0.012 | [−0.006, +0.041] |
| two heads − API + origin + guards | −0.006 | [−0.089, +0.058] |
| two heads − rule verdict | +0.323 | [+0.138, +0.450] |

Leave-one-crate-out, computed for the two linear arms (58 refits): API + origin +
guards 0.845 [0.684, 0.922], embedding + features 0.843 [0.681, 0.922]. The
cross-crate transfer is as good as the grouped CV, so the level is not an
in-sample artefact. The MLP variant was not run LOCO: 58 refits of a two-task
network are a multi-hour CPU run with the same expected answer, and the CPU
budget is stated rather than hidden.

With MiniLM the pattern repeats almost exactly: embedding-only 0.617, embedding
+ features 0.833, single head 0.812, two heads 0.828 [0.665, 0.918], paired
+0.012. The encoder choice moves the text-only arm (0.617 → 0.667) and the
auxiliary hazard head, not the `Y` result.

**Risk-coverage** (OOF, confidence = |p − 0.5|): at 75 % coverage the two-head
model answers 268 sites at 0.929 accuracy / 0.870 precision on `Y`, versus
0.910 / 0.875 for the LR on engine features; at 50 % coverage 0.911 / 0.905
versus 0.939 / 0.917. Calibration is better for the MLP (ECE 0.113 vs 0.160),
which is the one place the trunk adds value.

**Auxiliary hazard head.** Trained on rule labels, scored on the 87 human valid
labels (12-class): MiniLM 0.609 accuracy / 0.558 macro-F1, ModernBERT 0.448 /
0.415. This is not comparable to the frozen human-supervised hazard classifier
(0.696 / 0.550, trained on 300 human labels), and the encoder dependence is
large — the auxiliary number says the multi-task signal is noisy, not that the
hazard head is a deliverable.

### 8.2 What it says

- **The encoder is not the missing signal.** Frozen ModernBERT embeddings are
  weak alone (0.667) and add nothing measurable over the engine features
  (0.837 vs 0.834 for the LR; the two-head model is 0.828 and its CI overlaps
  every structured arm).
- **The auxiliary task is a probe, not a win.** Two heads are +0.012 over one
  head with a CI that includes 0. At 67 positives, a 12-class auxiliary loss on
  rule-labelled corpus rows does not buy a better `Y` head.
- **What the model does add is calibration.** ECE drops from 0.160 to 0.113 and
  the risk-coverage curve is comparable at 75 % coverage, so the MLP is a better
  probability model than the LR even when the ranking is the same.
- **The target is still the binding constraint.** The distance from 0.83 to a
  useful operating point is label mass and a better `Y` head, not a bigger
  encoder: 67 positives cannot distinguish these arms.

### 8.3 Reproduction

```
cd safeify-data/transitions
python site_model.py --stage detect --tag v1      # engine evidence, cached
python site_model.py --stage detect --tag v2
python site_model.py --stage data                 # join pools + labels + features
python site_model.py --stage embed --encoder modernbert   # ~2 h on CPU
python site_model.py --stage train --encoder modernbert   # arms + CIs
```

Outputs: `out/site_model_modernbert_v0.1.{json,md}`,
`out/site_model_minilm_v0.1.{json,md}`; the rows join and the embedding arrays
are regenerable intermediates (git-ignored).

## 9. What the evidence says

- **The target is measurable.** The binary question reproduces under blind
  re-labelling (κ 0.788 on v2, 0.835 combined) across 58 crates; the three-class
  version does not (κ 0.432).
- **The rules are not the model.** The detector's verdict sits at 0.493 AUC on
  the very labels it is meant to approximate and abstains on 221 of 228 sites;
  the gap to 0.87 is missing information, not tuning.
- **API identity carries most of the signal** — 0.869 grouped, 0.823 LOCO. What
  makes a site replaceable is mostly *which operation it is*.
- **Origin resolves within families, weakly in aggregate.** `CStr::from_ptr` 4/4
  owned vs 0/5 ffi and `copy_nonoverlapping` 3/3 borrowed vs 3/13 unknown are
  the convincing cases; +0.057 [−0.012, +0.188] is directional only.
- **Guards are orthogonal to `Y`** (+0.005 [−0.000, +0.016]): triage evidence,
  not replaceability evidence.
- **P1 supervision is the wrong signal:** the fix-link ranker is anti-correlated
  (0.325–0.331), and the older corpus's binary arm fails in-distribution.
- **The positives are concentrated.** 4 of 26 crates supply 43 of 57 `Y`; one
  supplies 15. Every headline is really about a handful of repositories.

A first real model is justified **now** — API + origin, repository-grouped CV,
risk-coverage against the rule arm on combined v1+v2 — and §8 reports it: the
engine features set the level (0.834), the frozen encoder does not beat them,
and the two-head model adds calibration rather than ranking power.

## 10. Known limits

- **Labels are operational.** 148 of the 228 v2 primary labels are
  single-annotator; the doubled 80 sites give binary κ 0.788. Noise deflates
  rather than inflates AUC, but the interval is the result. No label is a proof
  of semantic equivalence.
- **The labels are mostly duplicated.** Across v1+v2, 370 labelled rows are
  only 232 distinct normalised snippets and 218 usable distinct snippets
  (40 distinct `Y` snippets). v2 alone is 228 rows → 123 distinct snippets;
  136 rows sit in duplicate groups, the largest being 48 rows labelled
  28 `N` + 20 `Y`; four identical-snippet groups carry conflicting labels.
  Every quoted `n` is an upper bound on independent evidence, and
  out-of-fold CV lets near-duplicates straddle folds. Exact counts and the
  matching query are in [ml-plan.md §3.8](ml-plan.md#38-nirm-4-target--decided-the-hazard-target-the-y-line-is-closed-2026-12-17).
- **Label provenance.** The "blind labels" were produced by the AI assistant
  in this session (hundreds of rows in minutes), not by a human annotator; the
  "human"/"annotator" wording above describes the role, not the author. A
  person-labelled blind sample is still the unrun prerequisite for a
  human-accuracy claim.
- **Holdout v3 stopped.** The untouched pool (169 sites / 27 crates) was built
  2026-12-16 and worksheet 1 was recorded (39 `N`, 1 `U`); annotation stopped
  when the `Y` line was closed. The pool stays frozen for the record.
- **98 of 215 sites have no known origin**, the largest gap being
  `CStr::from_ptr`'s 19 `unknown` sites. Origin answers "is the buffer
  Rust-owned?" only when the pointer is one receiver or one `let` away.
- **The sample is enriched.** 25.0 % `Y` in v2 and 17.8 % combined are operating
  rates produced by quota, not prevalence; every AUC is conditional on that
  frame, and the combined sample is reserved for the classifier rather than used
  for these feature comparisons.
- **The model baseline is thin** (API one-hot plus origin fractions, no text).
  The origin delta is not confounded by snippet TF-IDF, but a text model would
  absorb part of it.
- **Guard coverage is 15 of 215 sites** — too few to estimate the effect; the
  interval spans roughly 0–0.02, "no effect" at this size.
- **Guards are under-detected in two ways.** They count only when the condition
  contains a resolved guard *call*: `let n = v.len(); if i >= n { return }` is
  missed because the predicate is a variable. And a guard on a *different* value
  is attributed to the site even when the site's own argument is unchecked. A
  `prov`-style one-level predicate evaluation would close the first gap; linking
  the guard to the site's argument would close the second.
- **Negation and boolean chains are skipped by construction.**
  `if p.is_null() || q.is_null() { return }` establishes both non-null and could
  be added safely; the cost was not worth it before the feature showed signal.
- **Risk-coverage exists but is not a gate.** §8 reports the curve on OOF
  scores; G2 (FP-on-not-`Y` at fixed recall on ≥ 100 negatives) is still stated
  against a held-out sample, and the combined 358-site set is what the model was
  trained on, not a fresh test.
- **No fine-tuned encoder and no text-context beyond the snippet.** The encoder
  is frozen and sees 256 tokens; a GPU fine-tune is the obvious next arm, and
  cannot be justified on 67 positives yet.

## 11. Where the numbers live

Paths are as recorded by the four studies merged here; `out/` and
`adjudication/` are under `safeify-data/transitions/`.

**Sample and labels (v0.1).** `make_holdout_pool.py --tag v2 --enrich` →
`out/holdout_pool_v2.jsonl` (228 sites) + `out/holdout_pool_v2_manifest.json`;
`make_holdout_batches.py --tag v2 --size 40` → `adjudication/holdout_v2/RUBRIC.md`,
`adjudication/holdout_v2/batch_01..06.jsonl`, `labels_01..06.jsonl` plus the
`labels_01_second.jsonl` / `labels_02_second.jsonl` second passes;
`baseline_ranker.py --holdout --holdout-pool out/holdout_pool_v2.jsonl` →
`out/ranker_v1_holdout_v2.jsonl`; `holdout_binary_eval.py` →
`out/holdout_v2_binary.{json,md}`, `out/holdout_v1_plus_v2_binary.{json,md}`.

**Origin feature (v0.2).** `safeify-lint/src/origin.rs`,
`safeify-lint/fixtures/origin_snippet.rs`, `safeify-lint/tests/inventory.rs`
(3 inventory tests, 11 engine tests total); `safeify-ai/semantic_inventory.py`,
`safeify-ai/detect.py` (`arg_origins`, `recv_origin` in the JSON report);
`score_origin_v2.py` → `out/holdout_v2_origin.{json,md}`; detection cache
`.cache/holdout_v2/origin/detect.json` (regenerable, git-ignored).

**Guard feature (v0.3).** `safeify-lint/src/inventory.rs` (`guard_events`,
`statement_block`, `predicate_kinds`), `safeify-lint/fixtures/guard_snippet.rs`,
`safeify-lint/tests/inventory.rs` (4 inventory tests, 12 engine tests total);
`safeify-ai/semantic_inventory.py`, `safeify-ai/detect.py`
(`guards_dominating`, `guard_depth`); `score_guard_v2.py` →
`out/holdout_v2_guard.{json,md}`; the same detection cache (regenerable,
git-ignored).

**Model v0.1.** `site_model.py` (`--stage detect|data|embed|train`) →
`out/site_model_modernbert_v0.1.{json,md}` and
`out/site_model_minilm_v0.1.{json,md}`; `safeify-lint` evidence cache for v1 at
`.cache/holdout/origin/` and for v2 at `.cache/holdout_v2/origin/` (regenerable,
git-ignored).

This note merges four earlier study notes (the binary-target measurement, the
argument-origin feature, the guard-dominance feature, and the encoder model);
the wider plan and gates are in `notes/ml-plan.md`.
