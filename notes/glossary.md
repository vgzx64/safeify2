# Glossary

> **Status: active · 2026-12-04.** Terms used across these notes. Read this
> first if a note assumes vocabulary you do not have; every other note should
> use these words with these meanings.

## Project stages (НИРМ = research work, Russian thesis stage numbering)

| Stage | What it was | Where the output lives |
|---|---|---|
| NIRM 1–2 | Dataset of Rust vulnerabilities and fix commits: advisories, unsafe-code spans per function/block, vulnerable and fixed snapshots | External checkout `rust_ecosystem/` (`CVEfixes.db`, `compiler_result_v3`, `repos_mirror`) |
| NIRM 3 | Rule-based detector that judges unsafe sites with `rust-analyzer` evidence | [`safeify-ai/`](../safeify-ai/README.md), [`safeify-lint/`](../safeify-lint/README.md) |
| NIRM 4 | **Current stage:** the learned classifier of unsafe sites | this note set |

The dissertation's NIRM 3 report is archived in git history; supervisor
materials will be assembled separately.

## The site and the verdicts

- **Unsafe site** — one unsafe operation (`unsafe` block, call, deref) with the
  snippet around it. The unit the model scores.
- **Y** — a safe `std`/`core` API does the same job at that site; dropping it in
  preserves observable behaviour (turning UB into a panic is allowed).
  Annotator judgment under the rubric, not a proof; the exact convention (what
  "same job" allows) is in [site-classifier.md §2.1b](site-classifier.md#21b-target-convention-what-the-same-job-means).
- **M** — replaceable only through a wrapper or a redesign; **N** — no safe
  replacement (inherently unsafe). Kept as annotation descriptors.
- **U** — cannot decide from the snippet.
- **Learned target:** binary `Y` vs not-`Y` (`M` and `N` collapsed, `U`
  excluded). The `M`/`N` boundary is not reproducible (κ 0.42–0.52); `Y` vs
  not-`Y` is (κ 0.79).
- **Hazard class** — why the site needs unsafe code, one of 12 frozen classes
  (FFI, raw pointer, layout/`transmute`, concurrency, …). A property of the
  input, unlike the mechanism of a fix.
- **Rule verdict** — what `safeify-ai`'s rule-based detector says (`Y`/`M`/`N`);
  the baseline any learned model must beat.

## Datasets and samples

- **Corpus v0.2** — 433 frozen transition rows (old unsafe → new code).
- **Corpus v0.5** — 962-row expansion of the same; train `Y` 318. Used for the
  hazard classifier and as pretraining material.
- **Transition corpus** — the mined unsafe→safe fix pairs described in
  [transition-corpus.md](transition-corpus.md).
- **Holdout v1** — 149 fresh unsafe sites / 32 crates, blind 3-class labels.
- **Holdout v2** — 228 fresh sites / 26 crates, 57 `Y`, blind binary labels.
  Combined with v1: 377 sites / 58 crates / 67 `Y` / 19 `U`.
- **Sealed test split** — 130 transition rows set aside for the corpus line;
  not opened. It does not substitute for the site holdouts.
- **Fresh sample** — sites from crates that appear in no corpus, so a model
  score on them is a real transfer test.

## Phases, features, gates

- **P1** — fix-commit supervision: link a fix commit to the unsafe constructs it
  touched (positives) vs untouched constructs in the same crate (negatives).
  Result: weak and anti-correlated with `Y`; see
  [fix-link-supervision.md](fix-link-supervision.md).
- **P2** — engine features added to the inventory for the site classifier:
  argument **origin** (`owned`/`borrowed`/`ffi`/`alloc`/`scalar`/`null`/
  `unknown`) and **guard dominance** (a precondition check that encloses the
  site and exits on failure).
- **G1 / G2 / G3** — gates: beat the rule verdict on `Y` vs not-`Y` (paired
  crate-clustered AUC); cut FP-on-not-`Y` at fixed recall on ≥ 100 negatives;
  risk-coverage curve that dominates both components.

## Measurement vocabulary

- **κ (Cohen's kappa)** — chance-corrected agreement between two annotation
  passes; the reliability number quoted for every label set.
- **OOF** — out-of-fold predictions (5-fold cross-validation by repository).
- **LOCO** — leave-one-crate-out; the stricter transfer check for a feature.
- **Marginal** — AUC gain of the full model over the same model without the
  feature, with a paired bootstrap interval.
- **Repository-grouped split** — no crate appears in both train and evaluation,
  which is what prevents a model from memorising a project's style.
- **Risk-coverage** — accuracy/FP rate as a function of how many sites the model
  is allowed to answer; how an abstention operating point is chosen.
