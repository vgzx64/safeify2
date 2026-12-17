# Hazard classifier — the NIRM 4 target

> **Status: active (NIRM 4 core) · 2026-12-17.** 12-class hazard taxonomy ·
> rule labels vs blind annotations agree at 0.793 (κ 0.765) ·
> annotation-supervised classifier 0.696 accuracy / 0.550 macro-F1 on the
> 10-class valid set (rule-trained baseline 0.684 / 0.519) · versus 0.24
> macro-F1 for the mechanism target · static-analysis evidence added in v0.2
> does not improve the classifier; the rule labeller is still the strongest
> baseline (0.772 / 0.650).

> **Label provenance (2026-12-17).** The 60 + 300 + 87 hazard annotation files
> under `adjudication/hazard*` were written by the AI assistant in this working
> session (hundreds of rows in minutes), not by a human annotator. Sections
> below that say "human labels" / "human-supervised" mean **annotation
> labels**; a person-labelled blind test set is the remaining prerequisite for
> a human-accuracy claim.

The mechanism target asks what a *fix* did; it depends on the maintainer and is
barely predictable from the warning (classification v0.1). The hazard target
asks what the *site* is: why the unsafe operation is needed. It is a property
of the snippet, and this report shows it is classifiable, with a clear error
profile.

## Taxonomy (12 classes, ordered by specificity)

| class | definition |
|---|---|
| `raw_ownership` | raw parts converted into an owned value: `from_raw_parts`, `Box/Vec/...::from_raw`, `into_raw`, `ManuallyDrop` |
| `manual_capacity` | manual length/capacity over unsafe memory: `set_len`, `with_capacity` + unsafe writes |
| `raw_memory` | raw pointer read/write/copy/swap: `ptr::read/write/copy/swap`, `copy_nonoverlapping` |
| `uninit_memory` | `uninitialized`, `zeroed`, `MaybeUninit`, `assume_init` |
| `reinterpret` | `transmute`, cast to reference, `from_utf8_unchecked`, `from_bytes_with_nul_unchecked` |
| `raw_deref` | dereference/mutation through a raw pointer (`&*p`, `*p = ...`) |
| `unchecked_index` | `get_unchecked`, pointer `add`/`offset`/`sub` |
| `ffi_boundary` | `extern "C"`, `#[no_mangle]`, libc/winapi boundaries |
| `unsafe_trait` | `unsafe impl` / `unsafe trait` |
| `unsafe_contract` | `unsafe fn` whose contract the caller upholds |
| `unsafe_call` | unsafe operation delegated to a call whose contract is not visible |
| `unknown` | neither a hazard nor a call visible |

Implemented in `hazard_taxonomy.py` (rules, specificity order). On the v0.5
corpus (962 rows): only **1.7 %** are `unknown`, but `unsafe_call` is the
largest class (311/745 train rows, 42 %). The ten locally determinable hazards
cover 56 % of train and 78 % of valid rows.

## Are the labels right?

Blind re-annotation of 60 train rows (two annotators, stored labels hidden):

| comparison | κ | raw agreement |
|---|---:|---:|
| annotator A vs B | 0.854 | 0.867 |
| annotator B vs rules | 0.873 | 0.883 |
| annotator A vs rules | 0.782 | 0.800 |

And against 87 freshly annotated valid rows: rules vs annotation agreement **0.793,
κ 0.765**. The taxonomy is reproducible and the rule labels are a fair
approximation of the annotation judgment, with one systematic gap: the annotations recognise
FFI call sites (`PQresultStatus`, libpq, OpenSSL) as `ffi_boundary` where the
rules see only a generic call.

## Classifier

Trained on rule-labelled train rows, char TF-IDF + API (and a features variant
in `baseline_features.py`), scored on the frozen valid split:

| evaluation | train rows | valid rows | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule labels, 10 determinable hazards | 418 | 68 | 0.779 | 0.592 |
| rule labels, 12 classes | 745 | 87 | 0.759 | 0.574 |
| **annotation labels, 10 hazards** | 418 | 79 | **0.684** | **0.519** |
| model vs rule labels, same 79 rows | 418 | 79 | 0.671 | 0.565 |

Grouped CV on the rule-labelled train subset: accuracy 0.658, macro F1 0.612.

Per class against annotation labels: `manual_capacity` F1 0.91, `raw_ownership` 0.82,
`unsafe_trait` 0.81, `uninit_memory` 0.80, `raw_memory` 0.67, `raw_deref` 0.60,
`reinterpret` 0.33, `ffi_boundary` 0.25. The FFI gap is inherited from the
labels; `unchecked_index` and `unsafe_contract` have no support in the valid
split.

For comparison, the mechanism classifier reaches macro F1 0.237 on the same
valid set. The hazard target is roughly twice as learnable, which is the
expected direction: it describes the input rather than the fix.

## What this means

- The classifier of unsafe usage works at the coarse level: 0.68 accuracy /
  0.52 macro F1 against annotation labels, with interpretable per-class errors.
- Its weak spots are known and fixable in the data, not the model:
  1. **`ffi_boundary` labels** — the rules cannot see a C call behind a Rust
     wrapper; annotating the train set (or adding FFI-aware features: `libc::`,
     `*sys` crates, C-style identifiers) should recover most of the lost
     recall.
  2. **`unsafe_call` coverage** — 42 % of the corpus delegates its contract to
     a callee. This is a legitimate class (not a failure), but it means the
     snippet cannot classify the operation itself; the enclosing function
     signature would help.
  3. **Small classes** — `unchecked_index`, `unsafe_contract` need more valid
     support before their F1 means anything.
- The target is now consistent with the project scope: a classifier of unsafe
  usage, no generation, no patch ranking.

## Annotation-supervised run

300 train rows were annotated blind with the same taxonomy (12-class quotas,
`adjudication/hazard_train/`), then the same model was trained on those labels
and scored on the 87 annotation-labelled valid rows:

| training labels | task | train rows | valid rows | accuracy | macro F1 | grouped CV macro F1 |
|---|---|---:|---:|---:|---:|---:|
| rules | 10 hazards | 418 | 79 | 0.684 | 0.519 | 0.612 |
| **annotation (300)** | 10 hazards | 262 | 79 | **0.696** | **0.550** | 0.637 |
| annotation (300) | 12 classes | 300 | 87 | 0.690 | 0.502 | 0.520 |

Bootstrap 95 % CI for the annotation-supervised 10-class result: accuracy
0.595-0.797, macro F1 0.452-0.626. Annotation labels help, but within noise at this
training size; the error profile is unchanged. Per class: `manual_capacity`
F1 0.91, `unsafe_trait` 0.97, `raw_ownership` 0.82, `uninit_memory` 0.80,
`raw_memory` 0.71, `raw_deref` 0.62, `reinterpret` 0.33, `ffi_boundary` 0.33
(precision 0.75 but recall 0.21 — the model rarely recognises a C call behind a
Rust wrapper). `unchecked_index` and `unsafe_contract` have no valid support.

## Hazard study v0.2 — static-analysis evidence + stronger models (2026-12-17)

This is the first study after the hazard target became the NIRM 4 core
([ml-plan.md §3.8](ml-plan.md#38-nirm-4-target--decided-the-hazard-target-the-y-line-is-closed-2026-12-17)).
Question: does engine evidence improve hazard classification over the snippet
text, and do Random Forest / gradient boosting beat the linear baseline?

**Evidence.** `hazard_engine_features.py` resolves 890/962 rows to the pre-fix
source file (665 unique files: crates.io cache and git mirrors), runs
`safeify-lint --inventory` once per file, and matches the row's recorded line
span to a region / call: 584/745 train and 77/87 valid. Feature blocks: `text`
= char (2–5)-gram TF-IDF of `old_snippet`; `api` = `api_guess` one-hot;
`engine` = argument/receiver origins, dominating guards, guard depth, region
structure and enclosing-function flags. Models: LR, RF (400 trees), HGB
(200 iterations); dense models use a 120-component SVD of the text TF-IDF.
Protocol: fit on the annotation train labels (262 usable), score the 79
usable annotation valid rows (31 crate clusters), crate-clustered bootstrap
CIs, paired bootstrap differences, repository-grouped 5-fold CV.

**Result (10 determinable hazards, annotation valid n=79).**

| arm | accuracy | 95 % CI | macro F1 | 95 % CI |
|---|---:|---|---:|---|
| rule labeller (no training) | 0.772 | [0.659, 0.886] | 0.650 | [0.503, 0.726] |
| text \| LR | 0.772 | [0.679, 0.868] | 0.593 | [0.448, 0.655] |
| text+api+engine \| HGB (best engine arm) | 0.734 | [0.609, 0.828] | 0.588 | [0.424, 0.644] |
| text+api \| LR (previous baseline) | 0.696 | [0.568, 0.813] | 0.550 | [0.373, 0.634] |
| text+api+engine \| LR | 0.684 | [0.577, 0.787] | 0.545 | [0.418, 0.609] |
| text+engine \| LR | 0.608 | [0.479, 0.710] | 0.498 | [0.369, 0.571] |
| engine only \| LR | 0.430 | [0.306, 0.534] | 0.344 | [0.221, 0.397] |

- **The rule labeller is the strongest baseline.** The best learned arm is
  text-only LR at the same accuracy (0.772) but lower macro F1 (0.593 vs
  0.650); paired difference vs the rules: accuracy 0.000 [−0.146, +0.136],
  macro F1 −0.058 [−0.200, +0.037]. The learned classifier does not yet beat
  the hand-written taxonomy rules.
- **Engine evidence does not add.** text vs text+api+engine HGB: +0.038
  [−0.039, +0.154] accuracy, +0.005 [−0.064, +0.122] macro F1. In grouped CV
  the engine arms fall to 0.50–0.51 macro F1 against 0.63–0.64 for the
  text / text+api LR. Engine-only is 0.430 accuracy / 0.344 macro F1.
- **RF / GB do not beat a regularized linear model** at this sample size;
  text+api RF is 0.671 / 0.512, the best engine arm is the HGB above, and
  text LR is the best point estimate among learned arms.
- **12 classes (n=87):** rule labeller 0.793 / 0.591, text+api LR 0.690 /
  0.502, text LR 0.678 / 0.484, hybrid HGB 0.678 / 0.495. `unsafe_call`
  (42 % of rule-labelled train) and the small classes remain the failure
  modes.
- **Why the engine fails here.** The hazard taxonomy is mostly a token-level
  property — the unsafe API names and patterns are in the snippet text — so
  the text block already carries the signal. Origins and guards describe
  whether a precondition is locally discharged, not which hazard class the
  site belongs to.
- **Limits.** The annotation labels are AI-produced (provenance above);
  engine coverage is 77/87 valid; evaluation is 79 rows / 31 crate clusters;
  the annotation-training variant has only 262 rows; `unchecked_index` and
  `unsafe_contract` have no valid support.

## Next

1. **Student-labelled blind hazard test set** — label the frozen 87-row valid
   split; this replaces the AI annotation labels on the existing test set and
   is the only annotation step left before a human-accuracy claim (training
   may stay on rule/annotation labels if disclosed). Worksheets are ready at
   `adjudication/hazard_human_valid/worksheet_01..03.md` (30 / 30 / 27 sites,
   existing labels hidden); the rubric is in the same directory. A larger
   fresh sample stratified over all 10 hazards can follow if needed.
2. **Enclosing-function context** (signature / body text) and the
   FFI-boundary gap are the next feature experiments, not more model capacity;
   any new arm is reported against the rule labeller, not only against the
   previous learned baseline.
3. **Integrate the hazard classifier into `safeify-ai`** as the learned
   hazard/safety-property field and confidence; remediation stays rule-based.

## Files

```bash
cd safeify-data/transitions
python hazard_taxonomy.py                # taxonomy + self-check
python make_hazard_audit.py              # rule labels + blind sample
python baseline_hazard.py                # out/baseline_hazard_v0.1.{json,md}
python score_hazard_agreement.py         # adjudication/hazard/agreement.json
python make_hazard_valid_batches.py      # blind valid batches
python hazard_human_eval.py              # out/hazard_human_v0.1.{json,md}
python hazard_engine_features.py --stage features --jobs 3   # out/hazard_engine_features_v0.1.jsonl
python hazard_study.py                   # out/hazard_study_v0.2.{json,md}
```

Artifacts: `hazard_taxonomy.py`, `out/hazard_labels.jsonl` (962 rows),
`adjudication/hazard/` (60-row blind sample + annotator labels + agreement),
`adjudication/hazard_valid/` (87-row annotation labels for the frozen valid split),
`out/baseline_hazard_v0.1.{json,md}`, `out/hazard_human_v0.1.{json,md}`,
`out/hazard_engine_features_v0.1.jsonl` (engine evidence for 962 rows; the
source files and inventory JSONs live in `.cache/hazard_engine/`, regenerable),
`out/hazard_study_v0.2.{json,md}`.
