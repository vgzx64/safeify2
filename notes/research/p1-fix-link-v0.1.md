# P1 fix-link supervision and the fresh holdout — v0.1 (2026-12-03)

> **Status: Active.** First measurement of the amended Phase 0/1: fix-commit →
> unsafe-construct linkage, a ranker on it (G1), and a fresh real-code holdout
> with blind labels. The headline is a negative result on both gates, with the
> label definition identified as the binding problem.

Governing note: [plan-review-v0.1.md](plan-review-v0.1.md). Scope unchanged:
the deliverable is a classifier of unsafe usage.

## 1. Fix-link dataset (`link_constructs.py`)

Source: `rust_ecosystem/compiler_result_v3`, where each advisory has a
**vulnerable** snapshot (`20/...`) and a **fixed** snapshot (`20_fix/...`) keyed
by the fix commit, with per-function spans and per-file unsafe-block spans.
Verified against git: the vulnerable snapshot's line numbers match the fix
commit's parent, and `20_fix` matches the commit.

A construct is **positive** when its vulnerable-state span intersects a line
the fix deleted or modified (`git diff --unified=0 <parent> <commit>`); the
**negatives** are every other unsafe construct in the same crate at the same
commit. A fix whose hunks only add lines cannot touch a construct this way;
those are counted separately and, when the added lines fall inside exactly one
function, that function is added as a fn-level positive and its blocks are
excluded rather than labelled negative.

| quantity | value |
|---|---:|
| advisory-commit links attempted | 549 |
| … skipped: 9 repos without a mirror, 127 advisory dirs without a commit dir | — |
| links with a vulnerable snapshot | 448 |
| … skipped: crate has no unsafe construct at all | 101 |
| links with ≥1 positive | 66 (14.7 %) |
| … with ≥1 positive whose deleted lines are unsafe-relevant | 51 |
| constructs (rows) | 128 488 |
| positives | 390 (387 modified, 3 addition) |
| … unsafe-relevant positives | 262 |
| negatives | 128 005 |
| excluded (block inside an addition-positive fn) | 93 |
| links with any positive but no unsafe-relevant positive | 15 |

Interpretive limits: 58 % of linked fixes never delete a line from `.rs`
content (`2651` add-only hunks), 69 links have only add-only hunks, and
`ambiguous_additions` (207) are hunks that overlap more than one function and
are dropped. The yield is therefore an upper bound on "advisory → unsafe site"
supervision available from fix commits, and it is far below what the plan
assumed when it expected the 766 fix commits to carry the H2 signal.

## 2. Ranker v1 (G1 on its own task)

Input: `out/fix_link_features_v1.jsonl` — 37 510 constructs from the 66
positive-bearing links, with the **pre-fix** text of each construct (sliced from
`<parent>:<path>`) and structural features (kind, span length, path depth,
test-path flag). Protocol: repository-grouped 5-fold CV, per-crate AUC and
recall@10 %, bootstrap over crates.

| feature block | per-crate AUC |
|---|---:|
| char n-grams + structure | **0.633** |
| text only | 0.608 |
| structure only | 0.593 |

| metric | learned ranker | hazard-rule prior | difference (95 % CI) |
|---|---:|---:|---|
| per-crate AUC | 0.633 | 0.581 | +0.052 [−0.023, +0.131] |
| per-crate recall@10 % | 0.230 | 0.231 | −0.001 [−0.089, +0.096] |

**G1 is not met as written**: the paired bootstrap interval includes 0 on both
metrics. The point estimate favours the learned ranker on AUC (+0.05) and ties
on recall@10 %, but 390 positives over 62 crates cannot separate them.

## 3. Fresh holdout (`make_holdout_pool.py`, `holdout_eval.py`)

149 unsafe sites from 32 crates that appear in **no** corpus (not the 962-row
transitions, not the fix-link overlay), sampled from the mirrors, filtered to
the 19 judged KB APIs, and detected with `detect.py --no-lsp`. Labels: five
blind batches of 30, plus a blind second pass over batch 01 (30 sites).

| label | count |
|---|---:|
| M | 56 |
| N | 77 |
| Y | 10 |
| U | 6 |

Detector verdicts on the same sites: Y 10, M 138, N 1 — the rule detector
abstains on 93 % of real sites, the same operating point as the frozen split.

### Label reliability

| comparison | raw agreement | κ |
|---|---:|---:|
| 3-class (Y/M/N/U) | 0.667 | **0.432** |
| Y vs rest | 0.900 | 0.609 |
| Y+M vs N | 0.667 | 0.387 |

The M/N boundary is the unstable axis: 7 of 10 disagreements are N↔M. This
matches the transition corpus's own finding that M/N is not reproducible
(`label_reliability.json`). "Encapsulation is plausible" is a design judgment,
not an observable property of the code, so it cannot carry a model metric
without an adjudication protocol.

### Ranking on the holdout

| task | fix-link ranker | detector rule verdict |
|---|---:|---:|
| Y vs rest | 0.481 [0.275, 0.755] | 0.523 [0.443, 0.659] |
| Y+M vs N | 0.386 [0.226, 0.547] | 0.477 [0.403, 0.537] |

The fix-link ranker does **not transfer** to remediation class: it is at chance
for Y vs rest and below the rule verdict for Y+M vs N. This is not surprising
in hindsight — "the maintainer fixed this construct" and "a safe replacement
exists at this site" are different questions — but it falsifies the P1 → H2
bridge as stated in the plan. A vulnerability-site ranker is not a
remediation-class classifier.

## 4. What this means for the plan

1. **P1 does not currently clear G1**, on either its own task (interval includes
   0) or the transfer to the deliverable's task (below the rule baseline).
2. **The binding constraint is the target definition, not the model size.**
   Three-annotator evidence at this point: real sites are M/N-heavy (only 7 %
   Y), the detector abstains on 93 %, and the M/N boundary has κ 0.43.
3. **The fix-link dataset survives as an artifact**: 51 advisory links with
   unsafe-relevant positives are a real, verifiable resource, and the 15 links
   with only spurious positives show why the audit matters.
4. Per the plan's own gate wording, the branch is: **pivot to P2 (features) and
   revisit labels**, not scale P1.

## 5. Next steps (ordered)

1. **Fix the target before the model.** Either (a) evaluate only `Y` vs `N`
   (the axis with 0.90 raw agreement) on an *enriched* site sample (sample by
   API family weighted toward replaceable operations, ~400 sites), or (b) run a
   two-pass adjudication protocol on M/N and keep a documented decision rule.
   **Decision 2026-12-03: (a), binary `Y` vs not-`Y`; (b) is dropped.** See
   [plan-review-v0.1.md](plan-review-v0.1.md) §3.7; executed as holdout v2
   (Y-enriched pool at the site level, same blind protocol).
2. **Y-enriched sampling**: the current pool is 7 % Y; a 400-site pool from
   `set_len`/`as_ref`/`deref`/`transmute`-heavy files should reach 40+ Y.
   Measured basis: v1's Y sites were concentrated in `as_ref`, `CStr::from_ptr`,
   `CString::from_raw`, `assume_init`, `offset_from`, so those get the higher
   quota; the achieved rate is reported.
3. **P2 first feature**: provenance/guard features that the rule verdict lacks
   (the rule arm is currently right more often than the learned arm, so the
   learned arm needs information the rules do not have).
4. Do not grow the taxonomy and do not scale P1 further before 1–2 land.

## Artifacts

- `safeify-data/transitions/link_constructs.py` → `out/fix_link_v1.jsonl`
  (git-ignored, regenerable) + `out/fix_link_v1_stats.json`
- `make_fix_link_features.py` → `out/fix_link_features_v1.jsonl`
- `baseline_ranker.py` → `out/ranker_v1.{json,md}`, `out/ranker_v1_holdout.jsonl`
- `make_holdout_pool.py` → `out/holdout_pool_v1.jsonl` + manifest (sha256)
- `make_holdout_batches.py`, `adjudication/holdout_v1/` (rubric, 5 batches,
  primary labels, second pass)
- `holdout_eval.py` → `out/holdout_v1.{json,md}`
