# Site verdicts on the binary target — v0.1 (2026-12-03)

> **Status: Active.** First evaluation sample for the deliverable's target after
> the target decision: fresh unsafe sites labeled `Y` vs not-`Y` (a safe
> `std`/`core` API does the same job at the site). It replaces the three-way
> Y/M/N holdout of [p1-fix-link-v0.1.md](p1-fix-link-v0.1.md) §3 for modeling
> purposes. Headline: the labels reproduce (κ 0.788–0.835) but neither current
> arm predicts them — the rule verdict is a constant `M`, and the P1 fix-link
> ranker is *anti*-correlated. Nothing is trained on this sample yet.

Governing decisions: [plan-review-v0.1.md](plan-review-v0.1.md) §3.7 (binary
target; `M`/`N` collapse; `U` excluded) and §3.3 (unit = unsafe site). Scope
unchanged: the deliverable is a classifier, not a repair pipeline.

## 1. Sample v2

Built with `make_holdout_pool.py --tag v2 --enrich` from mirrors that appear in
no corpus and no other pool (v1's 32 crates are excluded). 351 files from 60
sampled crates yielded 784 judged-API sinks; quotas kept **228 sites from 26
crates** (per-repo cap 24 binds for librsvg, steamworks-rs, aws-lc-rs).
Manifest: `out/holdout_pool_v2_manifest.json`, sha256
`1758d99635ea4aa54b66a68a01b898c97c8bfd705be8fd061fbaa0be1a0767d7`.

Enrichment is **site-level**: the five APIs that produced `Y` in v1
(`as_ref`, `CStr::from_ptr`, `CString::from_raw`, `assume_init`, `offset_from`)
got a higher quota (60 vs 20). File-level weighting was rejected because
`as_ref` alone matches most unsafe files.

| pool | sites | crates | `Y` | `Y` rate |
|---|---:|---:|---:|---:|
| v1 (uniform) | 149 | 32 | 10 | 6.7 % |
| **v2 (enriched)** | **228** | **26** | **57** | **25.0 %** |
| combined | 377 | 58 | 67 | 17.8 % |

The enrichment works: `Y` density rises from 6.7 % to 25.0 %, with 12 of 26
crates contributing at least one `Y`. Because the base rate was raised by
quota, **17.8 % is not a prevalence estimate** for Rust code; it is the
operating rate of this evaluation sample.

## 2. Labels

Six blind batches (40/40/40/40/40/28), then a blind second pass over batches 01
and 02 (80 sites). Rubric: `adjudication/holdout_v2/RUBRIC.md`.

| label | sites |
|---|---:|
| `Y` | 57 |
| `N` | 158 |
| `U` | 13 |

Second pass: 77 non-`U` pairs, raw agreement 0.948, **κ 0.788** (binary `Y` vs
not-`Y`). Batch 01 matched exactly (40/40); the four disagreements are in batch
02 and all concern `as_ref` calls that are *already* safe trait methods inside
an `unsafe` block — a genuine edge of the rubric: remove the block (`Y`) or
"not an unsafe operation" (`N`). Both readings keep the site replaceable, so
they are annotation noise on the positive side, not a hidden third class.

Combined with v1's second pass (25 non-`U` pairs): 102 pairs, agreement 0.892,
**κ 0.835**. This is a different quality from the three-class holdout
(κ 0.432): the binary target is annotator-stable across 58 crates.

## 3. What the labels look like

`Y` is not spread evenly; it concentrates in operations whose *semantics* are
safely expressible on the local types, and in a few FFI-heavy crates.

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
integers (`as u32`, `u64::from_ne_bytes`), `write_bytes(.., 0, ..)` on a local
`MaybeUninit` (`MaybeUninit::zeroed`), byte copies into owned buffers
(`copy_from_slice`), and `CStr::from_bytes_until_nul` on Rust-owned buffers.
Zero-`Y` families are ownership-transfer operations (`from_raw`,
`from_raw_parts`, `zeroed` of foreign structs) — the unsafe operation *is* the
ownership transfer, so no API swap exists.

At crate level, 4 of 26 crates contribute 43 of the 57 `Y` sites. That is a
warning for any claim: with one crate supplying 15 positives, the effective
positive mass is smaller than the raw count.

## 4. Baselines on the binary target

`holdout_binary_eval.py`, crate-clustered bootstrap (2,000 resamples), `U`
excluded. Rule arm = the detector's own verdict (Y=1, M=0.5, N=0); learned arm
= the P1 fix-link ranker (`out/ranker_v1_holdout_v2.jsonl`), which was fit on
"this construct was touched by a fix commit".

| sample | arm | AUC [95 % boot CI] |
|---|---|---:|
| v2 | rule verdict | **0.493** [0.467, 0.524] |
| v2 | fix-link ranker | 0.331 [0.225, 0.498] |
| v1+v2 | rule verdict | **0.494** [0.467, 0.530] |
| v1+v2 | fix-link ranker | 0.325 [0.236, 0.481] |

Three conclusions:

1. **The rule verdict carries no replaceability signal.** On v2 it says `M` for
   221 of 228 sites (`Y` 7, `N` 0) — the same abstention-dominated behaviour as v1 (93 % `M` there) — and its
   AUC is a coin flip either way. This is not a calibration problem; it is the
   absence of the deciding information in the rules.
2. **P1 supervision does not transfer, it inverts.** "Touched by a fix commit"
   is *negatively* associated with "replaceable here" (0.325–0.331). In
   hindsight the two questions point in opposite directions: maintainers fix
   sites whose invariants broke, while replaceable sites are usually benign
   noise the maintainer leaves alone. P1 stays a supervision artifact; it is
   not the deliverable's training signal.
3. **A model is not ruled out.** `Y` clusters by API and pattern (§3), which is
   exactly what a site-level model can see. What is missing is a *feature* that
   separates "the pointer is Rust-owned and bounded" from "the pointer is
   externally owned" — the rule inventory has no provenance, so it cannot.

Supporting fact from the frozen corpus: its own binary arm ("remediation
available" = `retain` vs the rest) reaches 0.425 accuracy against a 0.747
majority on the frozen valid split (`out/baseline_classification_v0.5.json`).
The snippet-level representation fails the availability question even
in-distribution, on 87 rows. That is consistent with §4.3 and is the case for
P2 features rather than more rows of the same kind.

## 5. Next steps

1. **P2 first feature — provenance path.** Extend the unsafe inventory so a
   pointer argument carries where it came from (Rust-owned buffer / FFI-owned /
   `as_ptr` of a safe slice / raw alloc / unknown). Measured target: the rule
   arm's 0.49 AUC on v2 must move before any model comparison is worth running.
2. **Site-level baseline, repo-grouped CV** on the frozen v2 sample: API-prior
   + char TF-IDF + guards; report AUC and risk-coverage against the restated
   G1/G2 (plan-review §5). Freeze the sample hash first; disclose every reuse.
3. `M`/`N` adjudication stays dropped (plan-review §3.7). The deliverable needs
   the binary answer only; `M` remains a descriptor in the labels.
4. Do not scale P1 again and do not grow the taxonomy.

## Artifacts

- `safeify-data/transitions/make_holdout_pool.py --tag v2 --enrich` →
  `out/holdout_pool_v2.jsonl` (228 sites) + manifest (sha256)
- `make_holdout_batches.py --tag v2 --size 40` →
  `adjudication/holdout_v2/{RUBRIC.md,batch_01..06.jsonl}`
- `adjudication/holdout_v2/labels_01..06.jsonl`,
  `labels_01_second.jsonl`, `labels_02_second.jsonl`
- `baseline_ranker.py --holdout --holdout-pool out/holdout_pool_v2.jsonl` →
  `out/ranker_v1_holdout_v2.jsonl`
- `holdout_binary_eval.py` → `out/holdout_v2_binary.{json,md}`,
  `out/holdout_v1_plus_v2_binary.{json,md}`
