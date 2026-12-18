# Safety-contract type classifier: Day-1 pilot report

**Status: pilot, pre-registered model gate not met (2026-12-17).** This note
records the approved plan's first data/model pass. It does not replace the
hazard target in [ml-plan.md](ml-plan.md); that decision is still open after
the results below.

## What was built

- `safeify-data/contracts/` contains the extraction glue, the frozen label
  mapping, the dataset, the split, the model script, and the human-label sheet.
- `safeify-data/transitions/out/` is untouched; the older hazard work remains
  the closed negative-result line.
- The labels are the published `data/std.json` annotations of Rao et al.
  ([paper](https://arxiv.org/abs/2504.21312),
  [repository](https://github.com/safer-rust/safety-tags)) at commit
  `52077ed`. The local pinned copy and provenance are in
  `safeify-data/contracts/external/`.

## Data

The standard-library source was parsed with the syn 3 Rust parser (the existing
extract_ast crate was extended). The parser saw 14,994 functions, of which
1,124 were unsafe; three files failed to parse (`core/src/io/size_hint.rs`,
`core/src/clone.rs`, and a test macro file). Of the 310 published annotation
keys, 246 have an extracted source function; the others are bodyless trait
declarations, macro-generated functions, or version-drifted APIs. Matching 246
keys produced 268 function instances; 247 remain after exact
token-normalised deduplication; **220 functions have at least one of the seven
target types** and are the modelling set. The 27 functions with only
out-of-scope tags were excluded, as planned.

| Type | All 220 typed functions | Frozen test (45) |
|---|---:|---:|
| ValidPointer | 117 | 22 |
| Aligned | 88 | 21 |
| InBounds | 43 | 9 |
| NumericRange | 67 | 16 |
| Initialized | 44 | 10 |
| AliasOwnership | 39 | 10 |
| ValidValue | 59 | 13 |

The data gate's 240-function target is 20 above the 220 final rows; the
200-row floor is passed. The freeze left 175 training rows. The test set was
selected by a deterministic 6-group search from 31 top-level module groups,
subject to 45-51 rows and at least 6 positives per type; its 45 rows are
20.5% of the typed data. The six test groups are `alloc::alloc`,
`alloc::sync`, `core::intrinsics`, `core::io`, `core::slice`, `std::alloc`.
One important consequence of the group split: `core::ptr` (76 functions) sits
entirely in the training/CV data and is not in the test set.

## Models and results

Models were trained inside each grouped fold; no test labels were used for
selection. The three repeats use fixed group folds. The reported CV numbers
are mean macro-F1 over the three repeated five-fold runs; the intervals are
1000 group-bootstrap resamples on the first repeat. The frozen test was
evaluated once for each model family/arm.

**CV, 175 rows / 25 groups:**

| Model | mean macro-F1 | sd | bootstrap CI |
|---|---:|---:|---|
| rules (frozen signature/name subset) | **0.616** | — | — |
| rules + delegation | **0.673** | — | — |
| delegation | 0.381 | — | — |
| LR, signature only | 0.508 | 0.001 | 0.433-0.631 |
| LR, signature + body | 0.467 | 0.003 | 0.407-0.625 |
| LR, body only | 0.316 | 0.004 | 0.235-0.470 |
| LR, signature + body + callee contracts | 0.468 | 0.001 | 0.404-0.580 |
| HGB, signature + body | 0.363 | 0.014 | 0.286-0.491 |
| RF, signature + body | 0.181 | 0.013 | 0.109-0.282 |

**Frozen test, 45 rows / 6 groups:**

| Model | macro-F1 | macro-precision | macro-recall |
|---|---:|---:|---:|
| LR, signature only | **0.756** | 0.751 | 0.773 |
| LR, signature + body + callee | 0.725 | 0.680 | 0.784 |
| LR, signature + body | 0.693 | 0.665 | 0.744 |
| HGB, signature + body | 0.649 | 0.789 | 0.609 |
| RF, signature + body | 0.614 | 0.882 | 0.531 |
| rules | 0.596 | — | — |
| rules + delegation | 0.612 | — | — |

**Pre-registered gate: failed.** The best code-only model is the
signature-only LR (CV 0.508), not the pre-registered full model (0.467). The
best code-only baseline is rules (CV 0.616). The paired CV difference
signature-only LR minus rules is **-0.101 (95% CI -0.163 to +0.028)**: it does
not beat the rule baseline, and the interval includes zero. The test point
estimate favours signature-only LR over rules (+0.140) but its paired CI is
**-0.106 to +0.345**. The test is a confirmation, not a substitute for the CV
gate; it does not rescue the claim. The model is not shown to add beyond
simple signature/name rules.

Feature ablations did not change the conclusion: the body text hurt LR rather
than adding (full 0.467 vs signature 0.508); masking the function name or
removing the `assert_unsafe_precondition!` macros did not produce a gain
(0.477 each); callee contracts did not add (0.468). RF and HGB were clearly
weaker than LR on these features. A post-hoc exploratory CV check with
word-level TF-IDF and with rule outputs as additional features reached at
most 0.612 (one repeat), still below the 0.616 rule baseline; it is not a
replacement for the pre-registered result.

## Human check

The 45 test functions are in
`safeify-data/contracts/out/human_test/worksheet.md`; the sheet hides the
labels and removes string-literal messages. The answer template is
`labels_template.csv`; do not open `gold.json` while labelling. The scoring
script is `safeify-data/contracts/score_human.py`. The 50-function target was
not available because the frozen test has 45 rows; the approved plan allowed a
smaller check (minimum 30). These labels are still useful as a cautionary
measure of how much an expert can recover from code alone, but they are not
needed to establish the failed ML claim.

## Deviations from the approved plan

- 220 typed functions, not 240; 268 matched before dedupe, 247 after dedupe.
- Test set is 45 rows, not 50; 6 groups / 31 (19.4%) and the label-stratified
  search excludes `core::ptr` from the test groups.
- 64 of 310 label keys have no body-bearing source function; 27 deduplicated
  functions have only out-of-scope tags and are excluded.
- The rule baseline is a frozen subset of Rao-style signature/name rules, not
  the complete system; this must be stated in the paper.
- Crates, `safeify-lint` engine features, LLM features and external transfer
  were intentionally not part of this first pass.
- The label repository had no license returned by GitHub on 2026-12-17; cite
  it and check licensing before releasing the label file or a derived dataset.

## Decision needed

The pre-registered model gate failed. The supported paper is an
information-source / negative result: on this human-annotated benchmark,
signature/name rules were stronger than the learned code-only models; body
text and callee contracts added no CV gain, and the test point estimate for
signature-only LR was positive but not distinguishable from zero. Two honest
next options are:

1. Write that paper and keep the 45-function human check as supporting
   evidence; do not run further model tuning against this test set.
2. Treat this as a pilot and expand the data (more annotated crates, the
   missing 64 APIs, and an external split) before another ML attempt. That is
   not a three-day extension.

I would not weaken the rule baseline or switch the primary metric to the test
set to manufacture a positive result; it would not survive review.

## Files

- Data and splits: `safeify-data/contracts/out/dataset.jsonl`,
  `out/splits.json`, `out/build_stats.md`, `out/label_mapping.json`.
- Results: `out/results.json`, `out/results.md`, `out/best_model_eval.json`.
- Human sheet: `safeify-data/contracts/out/human_test/worksheet.md`,
  `labels_template.csv`, `gold.json`.
- Code: `safeify-data/contracts/build_dataset.py`, `run_models.py`,
  `make_human_worksheet.py`, `score_human.py`;
  `safeify-data/synth/tools/extract_ast/src/bin/extract_functions.rs`.
