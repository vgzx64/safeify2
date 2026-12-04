# Plan review v0.1 — "Next ML Models for the Dissertation" (2026-12-03)

> **Status: Active.** Review of the November 2026 planning note
> *Next ML Models for the Dissertation* (six candidate projects P1–P6), the
> decisions taken on it, and the amended Phase 0/1 actually being executed.
> This note governs the ML line; where it and the planning PDF disagree, this
> note is correct for this repository.

Scope is unchanged from [README scope](../../README.md#scope-of-the-ml-deliverable):
the deliverable is a **classifier of unsafe usage**. The planning note does not
violate it (P6, replacement retrieval, is explicitly parked), so no scope
amendment was needed — only the choice of the classification unit, below.

## 1. Verdict

The direction is right and should be adopted. Three of its five diagnoses are
verified in this repository; two are wrong in ways that would send the work at
the wrong pipeline. It is also **model-first**: every gate is about a model,
while the binding constraint at this size is evaluation-label mass.

Adopt P1 → P2 → P3 with P4 as harness, P5 as label engine, P6 parked — with the
five corrections in §3.

## 2. Verified claims

| Plan claim | Evidence in this repo |
|---|---|
| W2 abstention-dominated; `0/27` FP bought by abstaining | [nirm3/results.md](../nirm3/results.md): abstention 0.838, accuracy 0.200 vs constant-`Y` 0.657, `recall_N` 0.370 |
| W3 split reused, numbers exploratory | disclosed in the NIRM-3 protocol ([nirm3/report.md](../nirm3/report.md)) |
| W4 long tail, underdetermined at 962 rows / 12 classes | `out/mechanism_dataset_v05_stats.json`: 318 train `Y` over 12 mechanism classes |
| W6 hover `{unknown}`, ±6 sink run variance | [engine.md](engine.md) §7; [counterexamples.md](counterexamples.md) §7.2 |
| W5 no model trains on fix-commit supervision | partly true — see §3.1 |
| P1 requires no new collection | true: `compiler_result_v3` has 1,152 snapshots / 576 fix snapshots with function and unsafe-block spans; 432 worktrees; 811 bare mirrors; crates.io category CSVs |
| "Do not fine-tune, do not generate patches, do not grow the taxonomy" | consistent with this repository's ground rules |

## 3. Corrections

### 3.1 W5 is half true

The 962-row corpus **is** mined from fix commits (CVEfixes hunks, RustSec PR
hunks, crate-version pairs, git mirrors), so the mining pipeline exists. What
does not exist is the construct-level positive/negative pairing: the corpus
only keeps rows where a transition happened, and never contrasts an unsafe
construct that a fix touched against untouched constructs in the same crate.
That pairing is P1's real contribution, not the mining itself.

### 3.2 W1 mis-diagnoses the hazard classifier

The plan states that the hazard classifier "consumes rule labels and evidence
strings produced by safeify-lint". It does not:
[`features_unsafe.py`](../../safeify-data/transitions/features_unsafe.py) is 18
API regexes plus 15 structural regexes over `old_snippet`. No `safeify-lint`
output, no evidence strings, no dataflow.

The real circularity is one level lower — the **labels** come from
`hazard_taxonomy.classify`, our own regex labeller (blind agreement with
humans: κ 0.765 vs 0.854 between annotators, see
[hazard-classifier-v0.1.md](hazard-classifier-v0.1.md)).

Worse for the plan's causal story: the 0.237 mechanism macro-F1 is attributed
to feature circularity, but our own ablation holds features and rows fixed and
varies only the target:

| target | property of | valid accuracy | valid macro-F1 |
|---|---|---:|---:|
| hazard (10 classes) | the **input** site | 0.696 | 0.550 |
| mechanism (joint) | the **fix** the maintainer chose | — | 0.237 |

If feature circularity set the ceiling, both targets would fail together. They
do not. **Hazard's ceiling is representation; mechanism's ceiling is the
target.** P2 will add real information, but it will not revive mechanism unless
mechanism is redefined as conditional on `Y` (where it is already 0.591 top-1).

### 3.3 The unit of analysis was undecided — now decided

The plan blends two analyzers with different corpora, different gold sets and
different false positives:

- `safeify-ai` unsafe-site verdicts (Y/M/N): 105 evaluated sinks, `0/27`
  FP-on-N, 84 % abstention;
- `safeify-lint` safe-code findings: 270 findings (23 warn / 247 info) over 329
  packages, audit precision 0.94 on n=18.

W1 blames one for the other's weakness, and P2's features ("provenance-lattice,
guard-dominance depth, interprocedural call depth, field-summary chains,
collection joins") belong to the **safe-code taint lints**. Per
[engine.md](engine.md) §6b the unsafe inventory emits regions, calls, derefs
and guard calls only, with no branch-sensitive dataflow, no interprocedural
depth and `unknown` element provenance for collections.

**Decision: the learned unit is the unsafe site** (`safeify-ai` line), scored
for hazard class and remediation class (`retain` / encapsulate / replace).
Reasons: H2's wording is about unsafe patterns; the 962-row corpus and the
hazard classifier already live there; the gold set already exists (105 sinks);
and the safe-code line has almost no false-positive mass to reduce.

Consequence: for the unsafe line, P2 is an **engine extension** (provenance
path, guard-dominance depth, interprocedural depth over the unsafe inventory),
not "extend the inventory exporter". It is re-scoped in §5.

### 3.4 H2's 30 % FP gate has no FP mass at the current size

The plan's own Table 1 gives it away: 23 warn / 0 deny findings, audit
precision 0.94 on n=18; and `0/27` FP-on-N with 84 % abstention. 30 % of 27
negatives is 8 sites when the baseline error is 0 — the gate as written is
either trivially passed or unmeasurable, and its bootstrap CI will span
everything.

The gate must be restated as a **risk-coverage point**: at a fixed recall on
gold `Y`, report FP count/rate on gold `N` with a clustered bootstrap interval,
on a holdout whose `N` half is at least ~100 sites. G1 gets the same treatment:
a paired ranking comparison on that holdout, not a difference of accuracies on
87 rows / 22 positives.

### 3.5 The long pole was not on the critical path

Phase 1 lists "fresh holdout freeze" as if it were a hashing exercise. It is a
blind labeling round of ~200 finding-level labels — the same work as the 300
hazard labels, which took days. It is moved to week 1 and runs in parallel with
P1, which needs no labels.

### 3.6 Corpus counts do not reconcile

Locally: 2,522 advisories (64 withdrawn), 576 advisories with a linked fix
commit, 742 fix-commit rows, 576 overlay fix snapshots, 432 worktrees. The
plan says "1,050 advisories" and "766 unique fix commits". Reconcile the
provenance before any of those numbers enters the manuscript; until then quote
the local counts and their source files.

### 3.7 Target definition — decided: binary `Y` vs not-`Y` (2026-12-03)

The plan left the target ambiguous (hazard class, remediation class, or a mix)
and our holdout left it open between `Y`-vs-`N` and an adjudicated `M`/`N`.
**Decision: the learned target is binary** — `Y` = a safe `std`/`core` API does
the same job at this site, vs **not-`Y`** = no replacement (`M` and `N`
collapsed). `M` remains an annotation descriptor and is folded into not-`Y`.

Reasons, in order of weight:

1. **It is the axis the labels reproduce.** In the v1 holdout, Y-vs-rest raw
   agreement was 0.90 (κ 0.609) against 3-class κ 0.432; the frozen v0.2 corpus
   reached the same conclusion independently (95 % Y-vs-not-Y agreement,
   κ 0.82, but κ 0.42–0.52 on `M` vs `N`).
2. **It matches the frozen split's own convention** (`target`: `Y` = 1,
   `M`/`N` = 0), so the new sample is comparable to the 962-row corpus.
3. **It is the claim the deliverable can support** — "this site is replaceable"
   — rather than a repair plan, which stays out of scope.

`U` (undetermined) is excluded from training and evaluation and reported
separately. Because a uniform fresh-code sample is only ~7 % `Y`, the sample is
**enriched at the site level**: a higher quota for the APIs that produced `Y`
in v1 (`as_ref`, `CStr::from_ptr`, `CString::from_raw`, `assume_init`,
`offset_from`; base rate 6.7 %). File-level weighting was rejected as a no-op —
`as_ref` alone matches most unsafe files. The achieved enrichment is measured
and reported, not assumed.

Consequence for the gates: G1 becomes a paired ranking comparison of `Y`
vs not-`Y` on this sample; G2 becomes FP-on-not-`Y` at fixed recall, with the
not-`Y` half ≥ 100 sites (v1's 139 not-`Y` plus v2).

## 4. What survives unchanged from our own work

- The frozen v0.5 corpus (962 rows, train `Y` 318) and its 300 human hazard
  labels are **kept**: they are the rule-label baseline that P1 has to beat
  (G1's literal comparison), not waste.
- The sealed test split (130 rows) stays sealed. It is a *transitions* test
  set; the new holdout measures a different object (unsafe-site verdicts on
  fresh crates), so opening one does not substitute for the other.
- Hazard taxonomy (12 classes) is frozen for evaluation; no growth before the
  features are fixed.

## 5. Amended Phase 0/1

| Step | Work | Artifact | Status |
|---|---|---|---|
| A | This review; unit decision; gates restated | this note | done 2026-12-03 |
| B | P1 linker: fix commit → unsafe construct (positives) vs untouched constructs in the same crate (negatives), from `compiler_result_v3` spans + `git diff` | `safeify-data/transitions/out/fix_link_v1.jsonl` + stats | **done** — 448 links, 66 with a positive, 390 positives (262 unsafe-relevant); see [p1-fix-link-v0.1.md](p1-fix-link-v0.1.md) |
| C | Fresh holdout: unsafe sites from crates outside the 962-row corpus and outside SafeNet testdata, sampled by API, blind Y/M/N labels, manifest + hashes | `out/holdout_pool_v1.jsonl` + manifest; `out/holdout_v1.{json,md}` | **done** — 149 sites / 32 crates, 3-class κ 0.432, Y-vs-rest κ 0.609 |
| D | Ranker v1 on construct features; paired comparison vs the rule baseline (G1) | `out/ranker_v1.{json,md}` | **done** — AUC 0.633 vs 0.581 prior, CI [−0.023, +0.131]: G1 not met; no transfer to the holdout |
| E | P2 re-scoped: three named features (provenance path, guard-dominance depth, interprocedural depth) over the unsafe inventory, each with a measured engine change | engine change + note | **in progress** — origin landed 2026-12-04 (117/215 v2 sites known; API+origin 0.92 vs 0.87 API-only, [note](site-verdict-v0.2.md)); guard dominance landed too (15/215 dominant, no binary signal, kept for triage, [note](site-verdict-v0.3.md)); interprocedural depth not started |
| F | Binary target: Y-enriched fresh site sample, blind Y-vs-not-Y labels, re-score the rule verdict and the learned arms on it | `out/holdout_pool_v2.jsonl`, `adjudication/holdout_v2/`, `out/holdout_v2_binary.{json,md}` | **done** — 228 fresh sites / 26 crates, 57 `Y`, κ 0.788; rule AUC 0.493, fix-link ranker 0.331; see [site-verdict-v0.1.md](site-verdict-v0.1.md) |

Gates in operational form, now stated for the binary target (§3.7):

- **G1** — the learned arm beats the rule-label baseline on `Y` vs not-`Y` by a
  paired, crate-clustered bootstrap interval that excludes 0 (AUC; secondary
  recall@10 %). **Not met** so far: on the 149-site v1 holdout the fix-link
  ranker is below the rule verdict (Y-vs-rest 0.481 vs 0.523; Y+M-vs-N 0.386 vs
  0.477). Re-run on the v2 binary sample before any P1 claim.
- **G2** — at fixed recall on gold `Y`, FP-on-not-`Y` reduced ≥ 30 % with an
  interval that excludes 0, on ≥ 100 gold not-`Y` sites. v1 (139 not-`Y`) plus
  v2 supplies the mass; the gate was unmeasurable on 27 negatives.
- **G3** — hybrid risk-coverage curve dominates both components (unchanged).

## 6. Open risks

- Fix-commit positives are noisy: a fix touches many constructs, only one or
  two are the vulnerability. Mitigate by intersecting with the diff hunk and
  by ranking within crate; measure precision of the linkage on a 30-site audit.
- If G1's paired interval includes 0, the honest conclusion is that
  construct-level fix supervision does not add over rule-label features on this
  corpus — a reportable negative result, and P2's engine work is still the
  fallback.
- The holdout labels are single-annotator with a blind second pass on a
  subsample; report κ, as for the hazard labels.
