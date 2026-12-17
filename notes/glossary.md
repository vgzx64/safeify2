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
- **Rule labels** — hazard classes assigned deterministically by
  `hazard_taxonomy.classify`; the source of most hazard training rows.
- **Annotation labels** — labels written by the AI assistant in this working
  session under the rubric, not by a human annotator. Older notes call these
  "human labels"; read them as annotation labels until a person hand-labels a
  blind sample, which is still pending.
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
- **Holdout v3** — 169 fresh sites / 27 crates from the mirrors, closed against
  corpus, overlay and pools v1/v2; blind labels pending. It is the untouched
  test set and must never enter training.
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

## Model architecture terms

The model in [site-classifier.md §8](site-classifier.md#8-model-v01--frozen-encoder--two-heads)
is small; these are all the moving parts it has.

- **Encoder** — a pretrained language model that turns text into a fixed-length
  vector. Ours: `ModernBERT-base` (768 numbers per snippet), with
  `MiniLM-L6` as the cheap comparison.
- **Frozen** — the encoder's weights are not updated during training. Every
  snippet is embedded once and cached to disk; only the small network on top
  is trained. The opposite is **fine-tuning**, where the encoder's weights
  change too (needs a GPU and far more labels).
- **MLP** (multi-layer perceptron) — a stack of linear layers with a nonlinear
  activation between them. Our trunk is a two-layer MLP:
  `Linear(in → 64) → ReLU → Dropout(0.2)`.
- **Trunk** — the part of the network that both outputs read from (the 64-d
  layer above), as opposed to the output layers.
- **Head** — an output layer for one task. Ours: a **`Y` head** (one score) and
  a **hazard head** (12 scores, one per hazard class). Two heads on one trunk
  are trained together so the hazard task can shape the trunk.
- **Arm** — one configuration in a controlled comparison, after clinical trials.
  The arms here are: rule verdict, LR on engine features, LR on embeddings, MLP
  single head, MLP two heads. All arms use identical folds, so a difference is
  attributable to the arm and not to the split.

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
- **AUC** — area under the ROC curve: the probability that a randomly chosen
  `Y` site is scored above a randomly chosen not-`Y` site. 0.5 = coin flip,
  1.0 = perfect ranking. A ranking measure, independent of any threshold.
- **CI / bootstrap** — the 95 % interval around a number, obtained by resampling
  sites (here: whole crates) with replacement thousands of times and taking the
  middle 95 % of the results. It says how much the number could move on a
  different sample; with 67 positives these intervals are wide on purpose.
- **Paired interval** — a CI on the *difference* between two arms scored on the
  same sites, which is tighter than comparing two separate intervals.
- **ECE** (expected calibration error) — whether a predicted probability means
  what it says: group predictions by confidence and average
  `|accuracy − mean confidence|` per group. ECE 0.11 ≈ stated probabilities are
  off by about 11 percentage points on average. Lower is better.
- **macro-F1** — per-class F1 (harmonic mean of precision and recall) averaged
  with equal weight per class, so a rare hazard class counts as much as a common
  one. Used for the 12-class hazard head.
