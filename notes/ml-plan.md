# ML plan and decisions

> **Status: active · 2026-12-17.** This note governs the ML line. It records the
> target decision, the corrections to the November 2026 planning note, the
> amended phase plan, and the gates. Where this note and the planning PDF
> disagree, this note is correct for this repository.
>
> What it answers: *what is the learned deliverable, what is the target label,
> which phases are done, and what would count as success?*

The deliverable is a **classifier of unsafe usage** — see the scope section of
the [repository README](../README.md#scope-of-the-ml-deliverable). The planning
note does not violate that scope (its retrieval project is parked), so no scope
amendment was needed — only the choice of the classification unit.

## 1. Verdict on the planning note

The direction is right and was adopted. Three of its five diagnoses are verified
in this repository; two are wrong in ways that would send the work at the wrong
pipeline. It is also **model-first**: every gate is about a model, while the
binding constraint at this size is evaluation-label mass, not capacity.

Adopt the phase order below, with the five corrections in §3.

## 2. Verified claims

| Plan claim | Evidence in this repo |
|---|---|
| Abstention-dominated: `0/27` FP bought by abstaining | NIRM 3 evaluation: abstention 0.838, accuracy 0.200 vs constant-`Y` 0.657, `recall_N` 0.370 |
| Split reused, numbers exploratory | disclosed in the NIRM 3 protocol (archived in git history) |
| Long tail, underdetermined at 962 rows / 12 classes | `out/mechanism_dataset_v05_stats.json`: 318 train `Y` over 12 mechanism classes |
| Hover `{unknown}`, ±6 sink run variance | [semantic-engine.md](semantic-engine.md) §7; [counterexample-lints.md](counterexample-lints.md) §7.2 |
| No model trains on fix-commit supervision | partly true — see §3.1 |
| The fix-link phase needs no new collection | true: `compiler_result_v3` has 1,152 snapshots / 576 fix snapshots with function and unsafe-block spans; 432 worktrees; 811 bare mirrors; crates.io category CSVs |
| "Do not fine-tune, do not generate patches, do not grow the taxonomy" | consistent with this repository's ground rules |

## 3. Corrections

### 3.1 The plan's "no fix-commit supervision" claim is half true

The 962-row corpus **is** mined from fix commits (CVEfixes hunks, RustSec PR
hunks, crate-version pairs, git mirrors), so the mining pipeline exists. What
does not exist is the construct-level positive/negative pairing: the corpus only
keeps rows where a transition happened, and never contrasts an unsafe construct
that a fix touched against untouched constructs in the same crate. That pairing
is the fix-link phase's real contribution, not the mining itself. It was built
and measured — [fix-link-supervision.md](fix-link-supervision.md).

### 3.2 The plan mis-diagnoses the hazard classifier

The plan states that the hazard classifier "consumes rule labels and evidence
strings produced by `safeify-lint`". It does not:
[`features_unsafe.py`](../safeify-data/transitions/features_unsafe.py) is 18
API regexes plus 15 structural regexes over `old_snippet`. No `safeify-lint`
output, no evidence strings, no dataflow.

The real circularity is one level lower — the **labels** come from
`hazard_taxonomy.classify`, our own regex labeller (blind agreement with humans:
κ 0.765 vs 0.854 between annotators, see
[hazard-classifier.md](hazard-classifier.md)).

Worse for the plan's causal story: the 0.237 mechanism macro-F1 is attributed to
feature circularity, but our own ablation holds features and rows fixed and
varies only the target:

| target | property of | valid accuracy | valid macro-F1 |
|---|---|---|---|
| hazard (10 classes) | the **input** site | 0.696 | 0.550 |
| mechanism (joint) | the **fix** the maintainer chose | — | 0.237 |

If feature circularity set the ceiling, both targets would fail together. They
do not. **Hazard's ceiling is representation; mechanism's ceiling is the
target.** P2 adds real information, but it does not revive mechanism unless
mechanism is redefined as conditional on `Y` (where it is already 0.591 top-1).

### 3.3 The unit of analysis — decided: the unsafe site

The plan blends two analyzers with different corpora, different gold sets and
different false positives:

- `safeify-ai` unsafe-site verdicts: 105 evaluated sinks, `0/27` FP-on-N, 84 % abstention;
- `safeify-lint` safe-code findings: 270 findings (23 warn / 247 info) over 329 packages, audit precision 0.94 on n=18.

The plan blames one for the other's weakness, and its proposed features
("provenance-lattice, guard-dominance depth, interprocedural call depth,
field-summary chains, collection joins") belong to the **safe-code taint
lints**. Per [semantic-engine.md](semantic-engine.md) §6b the unsafe inventory
emits regions, calls, derefs and guard calls only, with no branch-sensitive
dataflow, no interprocedural depth and `unknown` element provenance for
collections.

**Decision: the learned unit is the unsafe site** (the `safeify-ai` line),
scored for hazard class and remediation class (`retain` / encapsulate /
replace). Reasons: the dissertation hypothesis is about unsafe patterns; the
962-row corpus and the hazard classifier already live there; the gold set
already exists; and the safe-code line has almost no false-positive mass to
reduce.

Consequence: for the unsafe line, the feature phase is an **engine extension**
(provenance path, guard-dominance depth, interprocedural depth over the unsafe
inventory), not "extend the inventory exporter".

### 3.4 The 30 % FP gate has no FP mass at the current size

The plan's own Table 1 gives it away: 23 warn / 0 deny findings, audit
precision 0.94 on n=18; and `0/27` FP-on-N with 84 % abstention. 30 % of 27
negatives is 8 sites when the baseline error is 0 — the gate as written is
either trivially passed or unmeasurable, and its bootstrap CI will span
everything.

The gate must be restated as a **risk-coverage point**: at a fixed recall on
gold `Y`, report FP count/rate on gold `N` with a clustered bootstrap interval,
on a holdout whose `N` half is at least ~100 sites. The ranking gate gets the
same treatment: a paired comparison on that holdout, not a difference of
accuracies on 87 rows / 22 positives.

### 3.5 The long pole was not on the critical path

The plan lists "fresh holdout freeze" as if it were a hashing exercise. It is a
blind labelling round of ~200 finding-level labels — the same work as the 300
hazard labels, which took days. It was moved to week 1 and ran in parallel with
the fix-link phase, which needs no labels. It is now done (holdouts v1 and v2).

### 3.6 Corpus counts do not reconcile

Locally: 2,522 advisories (64 withdrawn), 576 advisories with a linked fix
commit, 742 fix-commit rows, 576 overlay fix snapshots, 432 worktrees. The plan
says "1,050 advisories" and "766 unique fix commits". Reconcile the provenance
before any of those numbers enters the manuscript; until then quote the local
counts and their source files.

### 3.7 Target definition — decided: binary `Y` vs not-`Y` (2026-12-03)

The plan left the target ambiguous (hazard class, remediation class, or a mix)
and the first holdout left it open between `Y`-vs-`N` and an adjudicated `M`/`N`.
**Decision: the learned target is binary** — `Y` = a safe `std`/`core` API does
the same job at this site, vs **not-`Y`** = no replacement (`M` and `N`
collapsed). `M` remains an annotation descriptor and is folded into not-`Y`.
`U` is excluded from training and evaluation and reported separately.

Reasons, in order of weight:

1. **It is the axis the labels reproduce.** In the v1 holdout, Y-vs-rest raw
   agreement was 0.90 (κ 0.609) against 3-class κ 0.432; the frozen v0.2 corpus
   reached the same conclusion independently (95 % Y-vs-not-Y agreement,
   κ 0.82, but κ 0.42–0.52 on `M` vs `N`).
2. **It matches the frozen split's own convention** (`target`: `Y` = 1,
   `M`/`N` = 0), so the new sample is comparable to the 962-row corpus.
3. **It is the claim the deliverable can support** — "this site is replaceable"
   — rather than a repair plan, which stays out of scope.

Because a uniform fresh-code sample is only ~7 % `Y`, the sample is **enriched
at the site level**: a higher quota for the APIs that produced `Y` in v1
(`as_ref`, `CStr::from_ptr`, `CString::from_raw`, `assume_init`, `offset_from`;
base rate 6.7 %). File-level weighting was rejected as a no-op — `as_ref` alone
matches most unsafe files. The achieved enrichment is measured and reported, not
assumed.

Consequence for the gates: G1 becomes a paired ranking comparison of `Y` vs
not-`Y` on this sample; G2 becomes FP-on-not-`Y` at fixed recall, with the
not-`Y` half ≥ 100 sites (v1's 139 not-`Y` plus v2).

### 3.8 NIRM 4 target — decided: the hazard target; the `Y` line is closed (2026-12-17)

The NIRM 4 ML deliverable is the **hazard / safety-property classifier**:
input an unsafe site, output its hazard class among the frozen 12-class
taxonomy (primary metric: the 10 locally determinable classes). The binary `Y`
replaceability target of §3.7 is closed as a negative-result study.

Reasons, in order of weight:

1. **The `Y` signal is API identity.** API one-hot alone reaches AUC 0.869
   grouped / 0.823 leave-one-crate-out; the full arms are 0.83–0.84; a frozen
   encoder adds nothing (0.828 vs 0.834, paired −0.006 [−0.089, +0.058]), and
   the two-head auxiliary task, guard dominance and fix-link supervision are
   all inside noise (see [site-classifier.md](site-classifier.md)).
2. **The independent `Y` mass is too small.** 370 labelled rows are 232
   distinct normalised snippets, 218 usable distinct snippets and 40 distinct
   `Y` snippets; four identical-snippet groups carry conflicting labels. A
   test claim cannot rest on 40 distinct positives.
3. **The hazard target has the labels and the agreement.** 962 rows; rule
   labels on 832; 300 train + 87 valid annotation rows; rules vs blind
   annotations agree at 0.793 (κ 0.765). The best arm is 0.772 accuracy /
   0.593 macro-F1 on the 10-class valid set (n=79); the rule labeller is
   0.772 / 0.650 there, so the learned model does not beat the rules yet.

Consequences:

- The `Y` results stay in [site-classifier.md](site-classifier.md) as a
  negative result; holdout v3 annotation is stopped (batch 1 recorded as
  39 `N` + 1 `U`; the pool stays frozen for the record).
- NIRM 4 is evaluated on the hazard target: per-class precision/recall/F1,
  macro-F1 and accuracy on a blind test set, compared with the rule labeller.
  Because every existing annotation file was produced by the AI assistant
  in-session (see §7), a **student-labelled blind test set** is the remaining
  prerequisite before any human-accuracy claim.
- The plan's NIRM 4 wording ("classification of warnings", "Safety Properties
  and Contract Types") is met by classifying unsafe-site warnings into the
  hazard/safety-property taxonomy. "False positives" is not the measured
  bottleneck: the rule detector has 0/27 FP on `N` with 84–93 % abstention and
  the linter is 17/18 correct but only 12/18 actionable. That mismatch is one
  reason the `Y` line was aimed wrong.

## 4. What survives unchanged from our own work

- The frozen v0.5 corpus (962 rows, train `Y` 318) and its 300 annotation hazard
  labels are **kept**: they are the rule-label baseline the learned arm has to
  beat, not waste.
- The sealed test split (130 rows) stays sealed. It is a *transitions* test set;
  the site holdouts measure a different object (unsafe-site verdicts on fresh
  crates), so opening one does not substitute for the other.
- Hazard taxonomy (12 classes) is frozen for evaluation; no growth before the
  features are fixed.

## 5. Phases

| Step | Work | Artifact | Status |
|---|---|---|---|
| A | Plan review; unit decision; gates restated | this note | done 2026-12-03 |
| B | Fix-link linker: fix commit → unsafe construct (positives) vs untouched constructs in the same crate (negatives), from `compiler_result_v3` spans + `git diff` | `safeify-data/transitions/out/fix_link_v1.jsonl` + stats | **done** — 448 links, 66 with a positive, 390 positives (262 unsafe-relevant); see [fix-link-supervision.md](fix-link-supervision.md) |
| C | Fresh holdout: unsafe sites from crates outside the 962-row corpus and outside SafeNet testdata, sampled by API, blind Y/M/N labels, manifest + hashes | `out/holdout_pool_v1.jsonl` + manifest; `out/holdout_v1.{json,md}` | **done** — 149 sites / 32 crates, 3-class κ 0.432, Y-vs-rest κ 0.609 |
| D | Ranker on construct features; paired comparison vs the rule baseline (G1) | `out/ranker_v1.{json,md}` | **done** — AUC 0.633 vs 0.581 prior, CI [−0.023, +0.131]: G1 not met; no transfer to the holdout |
| E | Engine features over the unsafe inventory: origin, guard dominance, interprocedural depth, each with a measured engine change | engine change + note | **in progress** — origin landed 2026-12-04 (117/215 v2 sites known; API+origin 0.92 vs 0.87 API-only); guard dominance landed (15/215 dominant, no binary signal, kept for triage); interprocedural depth not started — see [site-classifier.md](site-classifier.md) |
| F | Binary target: Y-enriched fresh site sample, blind Y-vs-not-Y labels, re-score the rule verdict and the learned arms on it | `out/holdout_pool_v2.jsonl`, `adjudication/holdout_v2/`, `out/holdout_v2_binary.{json,md}` | **done** — 228 fresh sites / 26 crates, 57 `Y`, κ 0.788; rule AUC 0.493, fix-link ranker 0.331; see [site-classifier.md](site-classifier.md) |
| G | First model: frozen encoder + two heads (Y + hazard) on the combined v1+v2 sites, compare with the engine-feature LR | `safeify-data/transitions/site_model.py`, `out/site_model_modernbert_v0.1.{json,md}` | **done 2026-12-05** — two heads 0.828 [0.628, 0.935] vs 0.834 feature LR; no encoder gain, calibration improves; see [site-classifier.md](site-classifier.md) §8 |
| H | Untouched test sample: fresh crates outside corpus/overlay/v1/v2, blind `Y` labels, score all arms | `out/holdout_pool_v3.jsonl`, `adjudication/holdout_v3/worksheet_NN.md` | **pool built 2026-12-16** — 169 sites / 27 crates; annotation pending |
| I | Hazard study v0.2: safeify-lint inventory evidence + snippet text; LR / RF / HGB, ablations, crate-grouped CV, paired CIs | `safeify-data/transitions/hazard_engine_features.py`, `hazard_study.py`, `out/hazard_study_v0.2.{json,md}` | **done 2026-12-17** — engine evidence adds nothing over text; text LR 0.772 / 0.593 (n=79); rule labeller 0.772 / 0.650; see [hazard-classifier.md](hazard-classifier.md) |
| J | Human-labelled blind hazard test set (stratified over the 10 determinable hazards) | to be written | **pending** — the only annotation step left before a human-accuracy claim |

Gates in operational form, stated for the binary target (§3.7) — **retired with
the `Y` line on 2026-12-17 (see §3.8)** and kept for the record:

- **G1** — the learned arm beats the rule-label baseline on `Y` vs not-`Y` by a
  paired, crate-clustered bootstrap interval that excludes 0 (AUC; secondary
  recall@10 %). **Not met** so far: on the 149-site v1 holdout the fix-link
  ranker is below the rule verdict (Y-vs-rest 0.481 vs 0.523; Y+M-vs-N 0.386 vs
  0.477). It must be re-run on the v2 binary sample before any fix-link claim.
- **G2** — at fixed recall on gold `Y`, FP-on-not-`Y` reduced ≥ 30 % with an
  interval that excludes 0, on ≥ 100 gold not-`Y` sites. v1 (139 not-`Y`) plus
  v2 supplies the mass; the gate was unmeasurable on 27 negatives.
- **G3** — hybrid risk-coverage curve dominates both components (unchanged).

## 6. Future work and parked directions

Live, in priority order:

1. **Human-labelled hazard test set** — the binding prerequisite. One blind
   round of ~100–150 rows, stratified over the 10 determinable hazards, made
   by the student; train on rule/annotation labels, evaluate on the
   person-labelled set.
2. **Hazard error analysis and context features** — the FFI-boundary recall
   gap and `unsafe_call` (42 % of rule-labelled train rows) need the enclosing
   function signature / callee; the v0.2 study measured that origin and guard
   evidence do not add. Test function-signature context, FFI-aware text
   features and class grouping, and label anything new as measured.
3. **Integration of the hazard classifier into `safeify-ai`** — the learned
   hazard/safety-property field and confidence in the product output;
   remediation stays rule-based.
4. **Closed: the `Y` replaceability line** — retained as a negative result
   ([site-classifier.md](site-classifier.md)); do not re-open without new
   independent labels. Interprocedural depth was the last unbuilt P2 feature
   for that line and is parked with it.

Parked (do not start without a decision):

- **GNN / AST structure** — SafeNet-style flattening could be replaced by a
  graph encoder (GNN-Coder was evaluated in 2026-09; see git history). Parked
  because the dataset is too small for a capacity claim.
- **Post-BERT encoder** — a modern code encoder is planned for the site model
  ([transition-corpus.md](transition-corpus.md) is the pretraining material);
  never as a first step, and only with frozen-encoder ablations.
- **Retrieval / patch suggestion** — out of scope; parked as part of the
  classification-only rule.

## 7. Open risks

- Fix-commit positives are noisy: a fix touches many constructs, only one or
  two are the vulnerability. Mitigate by intersecting with the diff hunk and by
  ranking within crate; measure precision of the linkage on a 30-site audit.
- If G1's paired interval includes 0, the honest conclusion is that
  construct-level fix supervision does not add over rule-label features on this
  corpus — a reportable negative result, and the engine-feature work is the
  fallback.
- The holdout labels are single-annotator with a blind second pass on a
  subsample; report κ, as for the hazard labels.
- **Label provenance.** Every annotation file in this repository was written
  by the AI assistant in-session (file timestamps: minutes for hundreds of
  rows), including the ones older notes call "human". No human-labelled
  holdout exists yet; the thesis cannot claim human accuracy until the student
  labels a blind test set. Training may use rule/LLM labels if disclosed; the
  reported test claim must rest on people.
- **Hazard coverage is coarse.** `unsafe_call` is 42 % of the rule-labelled
  train rows and `unknown` 1.7 %; the 10-class primary metric excludes them,
  which flatters coverage. `unchecked_index` and `unsafe_contract` have no
  support in the current valid annotations, so their per-class F1 is not
  reportable yet.
