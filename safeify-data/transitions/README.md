# safeify-data/transitions — CVE transition mining

> **Scope:** the learned deliverable is a **classifier of unsafe usage** (hazard
> category and/or remediation class, `retain` when none applies), not a code
> generator or repair pipeline. The pair-ranker and compiler-verification
> material below is auxiliary analysis of labels and candidates; do not build it
> out as the model's product.

> **Status: v0.2 FROZEN · 2026-11-08 · 433 rows · 8 gates pass · split leakage 0 · binary label target verified by two blind spot-checks**
>
> Design: [transition dataset plan](../../notes/transition-corpus.md)
> Findings: [pilot report](../../notes/transition-corpus.md)

This directory contains three independent extractors over
`rust_ecosystem/CVEfixes.db` and the cloned repositories:

- `extract_candidates.py` — analyzer-first. Starts from `unsafe_block`, keeps
  blocks whose exact key is absent from `unsafe_block_fix` while the function
  still exists, then checks the real parent/fix snapshots and the diff.
- `mine_diff.py` — diff-first. Starts from `file_change.diff`, isolates the
  deleted lines that contain `unsafe`, and keeps hunks whose added code is
  safe (or still unsafe) and whose before/after text is present in the
  repository objects.
- `mine_patterns.py` — targeted API patterns (`set_len`, `get_unchecked`,
  `uninit`, `from_raw*`, `Pin::new_unchecked`, ...). It also records
  `conditional` rows where the unsafe API disappears but unsafe code remains.

All three write one row per candidate with commit, parent, path, function, spans,
old/new snippets, and a provisional type. `build_manifest.py` merges them,
deduplicates by the actual old text, joins CVE metadata, and writes the audit
CSVs.

## Commands

```bash
cd safeify-data/transitions
python extract_candidates.py
python mine_diff.py
python mine_patterns.py
python build_manifest.py
python cap_negatives.py
python zero_shot_eval.py
python collect_hunks.py
python adjudication/make_queue.py --pilot 30 --name pilot_002
python rebuild_v01.py
python check_split_leakage.py
python baseline_tfidf.py
python train_model.py
python score_spotcheck.py
python label_reliability.py
python freeze_v02.py
# baseline suite (2026-11-21): no GPU, no external drive needed
python baseline_suite.py            # TF-IDF / GB / RF, repo-grouped CV + valid
python embed_modernbert.py          # frozen ModernBERT-base cache (CPU ~24 min)
python baseline_embeddings.py       # linear / kNN probes on the cache
python baseline_concat.py           # char TF-IDF + embedding concat probe
```

The DB is opened read-only. Parent commits come from `ext_commits`, because
`git rev-parse <hash>^` fails for some of the local mirrors.

## Outputs

| File | Content |
|---|---|
| `out/candidates.jsonl` | analyzer-first candidates (59) |
| `out/diff_candidates.jsonl` | diff-first candidates (433) |
| `out/pattern_candidates.jsonl` | targeted pattern candidates (44) |
| `out/manifest.jsonl` | merged, deduplicated candidates (454) |
| `labels_safe.csv` | stable manual labels for 90 safe + 6 conditional rows (replayed by `build_manifest.py`) |
| `out/safe_audit.csv` | safe candidates with manual labels |
| `out/conditional_audit.csv` | 6 conditional/guard candidates |
| `out/unsafe_audit.csv` | unsafe-to-unsafe candidates, unreviewed |
| `out/negative_sample_audit.csv` | 29-row pre-recovery negative audit |
| `out/negative_pool_capped.csv` | capped non-signature negative pool (84) |
| `out/negative_audit_v2_sample.csv` | 28-row capped negative audit |
| `out/zero_shot/summary.json` | detector zero-shot results |
| `out/all_hunks.jsonl` | 772 strict unsafe-changing CVEfixes hunks |
| `adjudication/queue.jsonl` | 458-row LLM adjudication queue |
| `adjudication/labels_002.jsonl` | 30 clean pilot labels |
| `out/rustsec_hunks.jsonl` | 189 unsafe-changing RustSec PR/commit hunks |
| `out/source_inventory.json` | counts for CVEfixes, SafeNet, synth, RustSec, crates.io, docs, Linux |
| `adjudication/reviewed_all.jsonl` | 607 adjudicated rows (CVEfixes + crates.io + RustSec + Linux) |
| `adjudication/reviewed_all_stats.json` | 104 Y / 166 M / 259 N / 78 U, 76 vetoed |
| `out/positive_union.jsonl` | 119 candidate positives / 109 families |
| `out/negative_core.jsonl` | 425 reviewed M/N rows (259 N, 166 M) |
| `out/transitions_core_draft.jsonl` | 231-row unfrozen core draft (118 Y / 57 M / 56 N) |
| `out/transitions_core_v0.2_draft.jsonl` | 433-row pre-freeze draft (109 Y / 193 N / 131 M) |
| `out/transitions_core_v0.2.jsonl` | **frozen** 433-row core, binary `target` field, `frozen: true` |
| `out/transitions_core_v0.2_quality.json` | gate report: 8 gates pass, 0 split leakage, label verification |
| `out/manifest_v0.2.json` | freeze manifest (sha256 of core + quality) |
| `out/splits_v0.2.json` | canonical-repository split (216/87/130) |
| `out/label_reliability.json` | three blind spot-check passes and the binary-vs-M/N finding |
| `adjudication/corrections.jsonl` | reviewer corrections replayed on every rebuild |
| `adjudication/spotcheck2_*.jsonl`, `spotcheck3*_*.jsonl` | blind samples and second-annotator labels |
| `out/repo_identity.json` | cached crates.io package -> repository identity |
| `out/baseline_valid.json` | valid-split smoke-test baseline (TF-IDF + logistic regression) |
| `out/context_v0.2.jsonl` | 60-line pre-fix context window per row (`train_model.py`) |
| `out/train_v0.2.json` | first training run: snippet vs context, grouped CV + valid |
| `out/baseline_suite_v0.2.json` + `.md` | 2026-11-21 baseline suite: majority, TF-IDF (word/char/union) + LR, TF-IDF+SVD + GB/RF; repo-grouped CV + valid |
| `out/baseline_modernbert_v0.2.json` + `.md` | frozen ModernBERT-base embeddings + linear/kNN probes, same protocol |
| `out/baseline_concat_v0.2.json` + `.md` | char TF-IDF + embedding concatenation probe |
| `out/expansion_pool_draft.jsonl` + `out/expansion_pool_stats.json` | 835 deduplicated, still-unlabelled candidates from the three extractors and the crates.io miner |
| `adjudication/expansion/` | v0.3 audit: queue, ten batches, labels, merged `labeled.jsonl`, label stats |
| `out/transitions_core_v0.3_draft.jsonl` + `out/transitions_core_v0.3_stats.json` | v0.3 draft: 676 rows = frozen v0.2 + 243 audited expansion rows, 0 split leakage |
| `out/baseline_suite_v0.3.json` + `.md` | v0.2 protocol re-run on the v0.3 draft (same frozen valid 87, test sealed) |
| `mechanism_taxonomy.py` | canonical safe-remediation mechanisms and families, plus the mapping from the old free-text labels |
| `adjudication/mechanisms/` | 71-row mechanism audit for Y rows without a `labels_safe.csv` mechanism |
| `out/mechanism_dataset.jsonl` + `out/mechanism_dataset_stats.json` | every v0.3 row with `mechanism`/`family`; M/N are `retain` |
| `out/baseline_mechanism_v0.3.json` + `.md` | mechanism classifier baselines: joint (mechanism or retain) and conditional on Y |
| `mechanism_rules.py` + `out/mechanism_rules_score.json` | rule labeller for old→new pairs; 47% coverage, 0.65 fine / 0.71 family precision vs the audit |
| `mine_version_history.py` + `out/version_pairs.jsonl` | 383 unsafe→safe pairs mined from consecutive crate releases (62 crates, objective transitions) |
| `adjudication/version_audit/` | 240 audited version pairs (153 Y / 6 M / 47 N / 34 U) with mechanisms |
| `out/mechanism_dataset_plus.jsonl` + stats | v0.3 mechanism data + 137 audited version rows; train Y 84 → 185, valid/test frozen |
| `out/baseline_mechanism_v0.4-plus.json` + `.md` | re-evaluation on the plus dataset |
| `mine_git_history.py` | mines unsafe→safe pairs from the rust_ecosystem bare mirrors (17,276 pairs, 569 repos; raw pool git-ignored) |
| `adjudication/git_audit/`, `adjudication/git_audit_small/` | 200 audited git-commit pairs (155 Y / 20 N / 25 U) |
| `out/mechanism_dataset_v05.jsonl` + stats | base + version + git rows: 962 rows, train Y 318, valid/test frozen |
| `out/baseline_mechanism_v0.5.json` + `.md` | third scale point (conditional top-1 0.591, family 0.682) |
| `baseline_abstention.py` + `out/abstention_v0.1.{json,md}` | abstention policies (argmax, margin, two-stage gate) with risk-coverage on valid |
| `baseline_pair.py` + `out/baseline_pair_v0.1.{json,md}` | pair-level ranker `(old, candidate_new)` with natural and hard negatives, feature ablation |
| `baseline_classification.py` + `out/baseline_classification_v0.5.{json,md}` | classifier view: binary, family and mechanism levels with per-class metrics |
| `hazard_taxonomy.py`, `baseline_hazard.py` + `out/baseline_hazard_v0.1.{json,md}` | 12-class hazard taxonomy and classifier (the working target) |
| `make_hazard_audit.py`, `score_hazard_agreement.py`, `make_hazard_valid_batches.py`, `hazard_human_eval.py` | rule labels, blind 60-row agreement, 87-row human valid labels, model-vs-human evaluation |
| `make_hazard_train_batches.py`, `hazard_train_eval.py` + `out/hazard_human_train_v0.1.{json,md}` | 300 blind human hazard train labels and the human-supervised classifier run |
| `hazard_engine_features.py` + `out/hazard_engine_features_v0.1.jsonl` | hazard study v0.2 engine evidence: 890/962 rows resolved to pre-fix source, `safeify-lint --inventory` over 665 files, region/call matched (584/745 train, 77/87 valid) |
| `hazard_study.py` + `out/hazard_study_v0.2.{json,md}` | hazard classifier v0.2: text/API/engine blocks × LR/RF/HGB, ablations, grouped CV, paired crate-clustered CIs; text LR 0.772/0.593, rule labeller 0.772/0.650, engine evidence no gain |
| `link_constructs.py` + `out/fix_link_v1_stats.json` | P1: fix commit -> unsafe construct linkage over `compiler_result_v3` (448 links, 66 with a positive; output git-ignored, 30+ MB) |
| `make_fix_link_features.py` + `out/fix_link_features_v1.jsonl` | pre-fix text + structure for the 66 positive-bearing links (37 510 constructs) |
| `baseline_ranker.py` + `out/ranker_v1.{json,md}`, `out/ranker_v1_holdout.jsonl` | ranker v1: per-crate AUC 0.633 vs 0.581 hazard prior (CI includes 0); feature ablation |
| `make_holdout_pool.py` + `out/holdout_pool_v1.jsonl`, `_manifest.json` | fresh holdout pool: 149 sites / 32 crates outside every corpus, sha256 manifest |
| `make_holdout_batches.py`, `adjudication/holdout_v1/` | rubric, 5 blind label batches, a blind second pass over batch 01 |
| `holdout_eval.py` + `out/holdout_v1.{json,md}` | label reliability (3-class kappa 0.432) and ranker-vs-rule AUC on the holdout |
| `make_holdout_pool.py --tag v2 --enrich` + `out/holdout_pool_v2.jsonl`, `_manifest.json` | binary-target sample: 228 fresh sites / 26 crates, site-level Y-enriched quota (Y rate 6.7 % -> 25.0 %) |
| `make_holdout_batches.py --tag v2`, `adjudication/holdout_v2/` | binary rubric, 6 blind batches, blind second pass over batches 01–02 |
| `holdout_binary_eval.py` + `out/holdout_v2_binary.{json,md}`, `out/holdout_v1_plus_v2_binary.{json,md}` | binary label reliability (kappa 0.788) and rule/ranker AUC on v2 and v1+v2 |
| `out/ranker_v1_holdout_v2.jsonl` | P1 ranker scored on the v2 sites (transfer test) |
| `score_origin_v2.py` + `out/holdout_v2_origin.{json,md}` | P2 origin feature: re-detect v2 with argument/receiver origins, coverage + within-family tables + feasibility AUC (API 0.87, API+origin 0.92) |
| `score_guard_v2.py` + `out/holdout_v2_guard.{json,md}` | P2 guard-dominance depth: 15/215 sites guarded, no marginal signal (+0.005 AUC); guards reserved for M/N triage |
| `site_model.py` + `out/site_model_modernbert_v0.1.{json,md}`, `out/site_model_minilm_v0.1.{json,md}` | first model arm: frozen encoder + two heads on 358 combined sites; engine features 0.834 AUC, encoder adds nothing (0.828), calibration improves |
| `make_holdout_pool.py --tag v3 --enrich` + `out/holdout_pool_v3.jsonl`, `_manifest.json` | untouched test sample: 169 fresh sites / 27 crates, excluded from corpus, overlay and pools v1/v2; annotation stopped 2026-12-17 with the `Y` line (batch 1 recorded) |
| `write_holdout_worksheet.py`, `import_holdout_worksheet.py`, `adjudication/holdout_v3/` | human-readable worksheets (`worksheet_NN.md`), blind 5 batches + rubric, and the importer that turns filled answers into `labels_NN.jsonl` |
| `features_unsafe.py`, `baseline_features.py` + `out/baseline_features_v0.5.{json,md}` | fingerprint features (unsafe API, FFI, pointers, memory shape) for binary classification |
| `make_agreement_sample.py`, `score_agreement.py` + `adjudication/agreement/` | blind 60-row re-annotation: binary κ 0.96, mechanism κ 0.80 |
| `adjudication/gate_batches.json` | gate-closing run: 161 queue rows + 170 expansion families |
| `adjudication/labels_gate_*.jsonl` | 11 adjudication batch outputs (331 rows) |
| `out/spotcheck_gate.json` | documented spot-check correction (1 Y -> M) |
| `out/split_leakage.json` | repo-alias/cross-split duplicate audit (`check_split_leakage.py`) |
| `out/splits_draft.json` | repo-level 70/10/20 draft split |
| `out/stats.json`, `out/diff_stats.json`, `out/pattern_stats.json` | extractor counters and rejects |
| `out/manifest_stats.json` | merged distributions |

## Baseline suite (2026-11-21)

All three suites use the same protocol: repository-grouped 5-fold CV on
`train` (216 rows / 54 positives), fit on `train`, score `valid` (87 rows /
22 positives), `test` (130 rows) sealed. Input is `old_snippet` only.

| probe | CV AUC | valid AUC | valid F1(Y) | valid AP |
|---|---:|---:|---:|---:|
| majority | 0.500 | 0.500 | 0.000 | 0.253 |
| char TF-IDF + LR | 0.868 | 0.641 | 0.378 | 0.397 |
| word TF-IDF + LR | 0.716 | 0.544 | 0.256 | 0.317 |
| TF-IDF + SVD + GB | 0.582 | 0.601 | 0.138 | 0.335 |
| TF-IDF + SVD + RF | 0.563 | 0.559 | 0.000 | 0.302 |
| frozen ModernBERT + LR | 0.716 | 0.634 | 0.400 | 0.412 |
| char TF-IDF + ModernBERT | 0.699 | 0.633 | 0.391 | 0.415 |

The CV-to-valid drop is the point: grouped CV over `train` repositories is
optimistic, and no representation transfers cleanly to the 31 unseen
`valid` repositories. All valid 95% bootstrap CIs overlap (AUC ~0.49-0.78),
so the differences between the best probes are inside noise. This is a
baseline report, not a model claim; the frozen encoder is not yet worth
fine-tuning on this label budget (109 positives total), and the next lever is
label expansion plus audit, not architecture.

## v0.3 expansion (2026-11-22)

The 469 auditable untouched rows (frozen train repositories plus 36 rows from
new repositories) were adjudicated in ten LLM batches under the same rubric: 30 Y, 26 M, 335 N, 78 U.
Only 58 % of `safe_candidate` hunks were real Y, and `unsafe_added` hunks were
mostly unrelated (57 U). The draft adds 243 rows (30 Y) after dropping 78 U and
capping negatives at 20 per repository; valid/test stay frozen.

| model | CV AUC | valid AUC | valid F1(Y) | valid AP |
|---|---:|---:|---:|---:|
| majority | 0.500 | 0.500 | 0.000 | 0.253 |
| char TF-IDF + LR | 0.762 | 0.624 | 0.444 | 0.392 |
| word TF-IDF + LR | 0.715 | 0.569 | 0.412 | 0.347 |
| TF-IDF + SVD + GB | 0.608 | 0.497 | 0.286 | 0.357 |

Expansion did not move ranking quality (AUC 0.641 -> 0.624, AP flat); the
threshold operating point improved slightly (precision 0.467 -> 0.571,
recall 0.318 -> 0.364 at 0.5). The hard ceiling is that **no operating point
on valid reaches precision 0.7** (max 0.625), so there is nothing to calibrate
a high-precision abstaining tool on. No GPU fine-tune; the next lever is more
audited positives (crates.io advisory pairs) and a pair-classification setup.
Write-up archived in git history (transition-expansion-v0.3.md).

## Mechanism model (2026-11-23)

The binary target was replaced by **which safe mechanism the fix uses** (or
`retain` when unsafe stays). 139 Y rows carry a mechanism: 68 from
`labels_safe.csv`, 71 newly adjudicated. Protocol is the same: fit train, score
the frozen 87-row valid, test sealed, input `old_snippet` + `api_guess`.

| task | model | result |
|---|---|---|
| joint (10 mechanisms + retain) | char TF-IDF + api + LR | acc 0.667, macro-F1 0.242; 12 mechanisms suggested on M/N |
| joint | char TF-IDF + LR | acc 0.747, macro-F1 0.200; 4 mechanisms on M/N, 15 retain on Y |
| conditional on 22 valid Y | conditional_char_lr (84 train Y) | top-1 0.455 (CI 0.227-0.636), top-3 0.864, macro-F1 0.338 |
| conditional baseline | constant top-3 from train | top-1 0.000, top-3 0.591 |

Top-3 is clearly above the constant baseline, so the ranking carries signal;
top-1 is at the dominant-class rate and the label budget (84 train Y) is the
limit. Train/valid mechanism mixes differ sharply (`checked_api` 20 train vs 0
valid), so the estimate is fragile. Next: scale mechanism labels from crate
version history. Write-up archived in git history (mechanism-model-v0.1.md).

## Mechanism scaling (2026-11-23, v0.2)

Consecutive published crate versions mined as objective old→new pairs
(`mine_version_history.py`: 383 pairs, 62 crates). 240 sampled pairs were
audited (153 Y) and added to the mechanism data; train Y goes 84 → 185 while
valid/test stay frozen. Conditional on the 22 frozen valid Y rows:

| model | top-1 | top-3 | family top-1 |
|---|---:|---:|---:|
| v0.1 (84 train Y) | 0.455 | 0.864 | 0.409 |
| v0.2 (185 train Y) | **0.636** | 0.864 | **0.636** |
| constant baseline | 0.455 | 0.500 | 0.136 |

First positive scaling signal in this track: the 84-row ceiling was data, not
architecture. Abstention in the joint task regressed (26 mechanism suggestions
on 65 M/N valid rows), so that still needs a calibrated stage. The rule labeller
is too weak (0.65 fine precision at 47 % coverage) to supervise training; it is
used only for sampling strata. Write-up archived in git history (mechanism-model-v0.2.md).

## Mechanism scaling from rust_ecosystem (2026-11-23, v0.3)

The `repos_mirror` bare clones (811 repos) are the scale source: full commit
history, no network, every unsafe→safe hunk an objective pair. 17,276 mined
pairs were deduplicated to 13,298 new; 220 audited (166 Y) were added.

| train Y | conditional top-1 | macro-F1 | family top-1 | family top-3 |
|---:|---:|---:|---:|---:|
| 84 | 0.455 | 0.338 | 0.409 | - |
| 185 | 0.636 | 0.438 | 0.636 | 0.909 |
| 318 | 0.591 | 0.480 | 0.682 | 0.955 |

Fine top-1 saturates after ~185 Y while the family view keeps improving; the
representation, not the label count, is now the limit. The joint model's
abstention got worse (47/65 M/N rows get a mechanism), so the next problem is a
calibration stage, then a pair-level ranker. The vulnerability study's
`compiler_result_v3` spans and `repos_worktree` trees are structural material
for later features; `CVEfixes.db` block tables carry spans but no text.
Write-up archived in git history (mechanism-model-v0.3.md).

## Abstention (2026-11-23)

Precision-first requirement: a suggested mechanism should be right ≥ 80 % of the
time; silence is cheap. Policies tuned on grouped out-of-fold train predictions
and scored once on valid:

| policy | flagged/87 | suggestion precision | recall | mechanism top-1 |
|---|---:|---:|---:|---:|
| argmax (balanced) | 66 | 0.288 | 0.864 | 0.212 |
| margin +0.55 (balanced) | 11 | 0.545 | 0.273 | 0.545 |
| argmax (unbalanced) | 12 | 0.500 | 0.273 | 0.333 |
| two-stage gate | 0 | n/a | 0.000 | n/a |

The CV-selected margin reaches 0.806 precision at 4.8 % coverage, but on valid
it flags 11 rows at 0.545; no margin gets above 0.545. Calibration cannot create
the missing signal. The next lever is a pair-level ranker that receives the
candidate fix as an input. Write-up archived in git history (abstention-v0.1.md).

## Pair-level ranker (2026-11-23)

Given `(old_snippet, candidate_new)`, is the candidate a valid safe
replacement? Valid AUC 0.97-0.99 on hard negatives, but the ablation is the
point: char TF-IDF alone scores 0.31, while six numeric pair features
(identifier Jaccard/containment, length ratio, unsafe presence, safe markers)
score 0.986. The ranker is a shallow compatibility filter, not a semantic
verifier; natural negatives are trivially separable (single unsafe-presence
feature: AUC 0.962). On near-miss negatives (same old snippet, perturbed
candidate) the ranker is at chance: real above perturbed in 0.611 of 36
comparisons, and it prefers a guard-dropped candidate 75 % of the time. The
compiler/tests must therefore be the verification authority; the model is a
compatibility ranker.
Write-up archived in git history (pair-ranker-v0.1.md).

## Classification view (2026-11-23)

The deliverable is a classifier. On the frozen valid split: binary AUC 0.655
(CI 0.529-0.779) with fingerprint features + gradient boosting; family macro-F1
0.322; mechanism macro-F1 0.237. A blind 60-row re-annotation reproduces the
labels (binary κ 0.96, mechanism κ 0.80), so the weakness is not label noise —
the labels describe the fix while the model sees only the warning. The proposed
well-posed target is the **hazard category** of the unsafe site (ffi_boundary,
unchecked_index, uninit_memory, manual_capacity, raw_ownership, reinterpret,
unsafe_trait, unsafe_contract), with the mechanism kept as a conditional second
stage. Archived in git history (`classification-v0.1.md`).

## Hazard classifier (2026-11-23)

The working classification target is the site's **hazard class** (12 classes,
`hazard_taxonomy.py`). Rule labels agree with blind humans at 0.793 (κ 0.765);
a classifier reaches 0.696 accuracy / 0.550 macro F1 against human valid labels
when trained on 300 blind human labels (rule-trained: 0.684 / 0.519), versus
0.237 macro F1 for the mechanism target. The
gap is `ffi_boundary` (rules cannot see C calls behind Rust wrappers) and
`unsafe_call` (42 % of the corpus delegates its contract). Full write-up:
[hazard-classifier-v0.1.md](../../notes/hazard-classifier.md).

## Important caveats

- **Frozen, with a binary target.** v0.2 is frozen at 433 rows and eight
  gates. The three-class Y/M/N target is *not* reproducible: two independent
  annotators agreed on 95% of the Y-vs-not-Y decisions (kappa 0.82) but only
  kappa 0.42-0.52 on M vs N. Train and report `target` (Y = 1, M/N = 0); use
  `M` only as a descriptor. Repository identity is canonical
  (`host/owner/repo`) via `repo_identity.py`; 30 alias groups merge into 154
  repositories and `check_split_leakage.py` reports 0 cross-split duplicates.
  Three rows keep a `pkg:`/`name:` fallback identity (`abox`, `atom`,
  `torvalds_linux`).
- **Split is label-stratified, not source-stratified.** 216 train / 87 valid /
  130 test by whole canonical repository, with positives 54 / 22 / 33; every
  split holds CVEfixes, crates.io and RustSec rows, but the mix is not forced.
- **Training does not transfer yet.** Grouped CV reaches 0.831 AUC on `train`,
  but the same model gets 0.665 on held-out repos and a 60-line context window
  drops to 0.388. Do not present a one-sided trained model as a result; 54
  training positives across 22 of the 42 training repositories is the ceiling.
  The next model trains on synthetic pairs (`research/synth`) and uses this
  core as external validation.
- **Early extraction had known noise.** The original 90 safe rows included 2
  duplicates, 7 false positives, 1 signature-only change, and 6 unclear rows;
  the 347 unsafe-to-unsafe rows were mostly refactors/signature changes. The
  strict hunk pass and LLM adjudication superseded that pool.
- **Hunk-level, not token-level.** A safe snippet is the added lines in the
  overlapping hunk; it is a semantic review of a diff pair, not a verified
  patch. LLM adjudication plus human spot-checks are mandatory.
- **Short hashes exist upstream.** Eight candidate rows carry a short commit
  hash from `commits`/`file_change`; resolve them to full hashes before a
  release (the v0.2 freeze keeps them as-is; they are stable row ids).
- **Missing snapshots.** 50 diff-mined hunks still had no loadable parent/fix
  file after PR-URL and path normalization; 360 were deleted/renamed files.
  These are skipped, not silently treated as conversions.
- **Syntax gate is partial.** 82/90 fixed files parse with the bundled
  `syn 1.0.72` extractor; 8 fail, usually because the parser is older than the
  source or the file is macro/truncated. Do not treat a parse failure as proof
  that the source is invalid.
- **Reject rows are aggregate only.** The pilot writes rejection counts to
  `stats.json`; it does not persist one row per rejected block. Per-row reject
  records are a v0.2 requirement.

LLM adjudication uses [adjudication/RUBRIC.md](adjudication/RUBRIC.md). The
first queue was contaminated by generic `ptr::deref`/`as_ref` matches (31/60
vetoes); the strict queue uses only actual `unsafe` keywords/known unsafe APIs.
The adjudicated set is 607 rows: 104 Y / 166 M / 259 N / 78 U, with 76 vetoes
(367 CVEfixes + 194 crates.io + 45 RustSec + 1 Rust-for-Linux). Queue coverage
is 367/458 (80.1%). The reconciled positive union is 120 candidates across
110 families.

The reviewed negative core is 425 rows (259 N, 166 M), collapsing to 325
families. The 2026-11-07 gate-closing run added 331 rows: 161 CVEfixes queue
rows and 170 crates.io/RustSec families. One new Y claim was demoted to M on
spot-check. The old 84-row capped audit found 12 guards, 15 refactors, 1
different-unsafe row, and 0 hard negatives; the newer retained batches added
real N/M rows. The detector zero-shot run on 74 positives produced no sink for
31, a Y for only 18, and predicted Y on both known hard negatives.

Splits are keyed on canonical repository identity (`repo_identity.py`): 189
source-level names collapse to 154 repositories after 30 alias groups merge
(CVEfixes `owner_repo`, crates.io package, RustSec fix URL, and repository moves
such as `jgallagher/rusqlite` -> `rusqlite/rusqlite`). `check_split_leakage.py`
now reports 0 cross-split duplicate groups and 0 repo/commit/CVE overlap; the
old alias problem is gone. The frozen split is 216 train / 87 valid / 130 test
(49.9 / 20.1 / 30.0), with positives 54 / 22 / 33.

A smoke-test baseline (`baseline_tfidf.py`) trains on `old_snippet` only and
scores 0.759 accuracy, 0.400 F1(Y) and 0.665 AUC on `valid`, only 1.2 pp above
the 0.747 majority class. The first full training run (`train_model.py`) confirms
the gap: grouped CV 0.831 AUC, held-out valid 0.665; a pre-fix context window
around the hunk scores 0.388 on valid. Snippet text carries a shallow signal and
raw neighbouring code does not transfer, so the next model needs curated
API/contract features (and more positives) rather than a text window. The test
split is untouched and is reported only after freeze.

See the [pilot report](../../notes/transition-corpus.md) for the
counts, audit, examples, and decision.

## P1 fix-commit linkage and the fresh holdout (2026-12-03)

First measurement of the amended Phase 0/1 (review: [plan-review-v0.1.md](../../notes/ml-plan.md),
results: [p1-fix-link-v0.1.md](../../notes/fix-link-supervision.md)).

`link_constructs.py` reads `rust_ecosystem/compiler_result_v3`, where each
advisory has a vulnerable and a fixed snapshot keyed by the fix commit, and
labels a construct positive when its vulnerable-state span intersects a line the
fix deleted or modified. Negatives are the other unsafe constructs in the same
crate at the same commit.

| quantity | value |
|---|---:|
| advisory-commit links attempted / with a vulnerable snapshot | 549 / 448 |
| links with a positive | 66 (14.7 %) |
| … with an unsafe-relevant positive | 51 |
| constructs / positives / negatives | 128 488 / 390 / 128 005 |

Ranker v1 on the 66 positive-bearing links (repo-grouped 5-fold CV, per-crate
AUC, bootstrap over crates):

| metric | learned | hazard-rule prior | difference (95 % CI) |
|---|---:|---:|---|
| per-crate AUC | 0.633 | 0.581 | +0.052 [-0.023, +0.131] |
| recall@10 % | 0.230 | 0.231 | -0.001 [-0.089, +0.096] |

G1 is not met: the interval includes 0. The fresh holdout (149 sites / 32 crates
outside every corpus) shows why. Its blind labels are M 56 / N 77 / Y 10 / U 6,
the 3-class annotator kappa is **0.432** (Y-vs-rest 0.609; the M/N boundary is
the unstable axis), and the fix-link ranker does not transfer to remediation
class (Y+M vs N AUC 0.386 vs the rule verdict's 0.477). The rule detector
abstains on 93 % of real sites (M 138 / Y 10 / N 1).

Conclusion: fix-link supervision carries weak signal for "which construct was
fixed" and none for "what should be done here". The target definition, not the
model, was the binding constraint; it was resolved on 2026-12-03 as **binary `Y`
vs not-`Y`** (holdout v2, below), and P2 features are the next step.

## Binary target and holdout v2 (2026-12-03)

Target (plan-review-v0.1 §3.7): `Y` = a safe `std`/`core` API does the same job
at the site; `M`/`N` collapse to not-`Y`; `U` is excluded. Sample built with
`make_holdout_pool.py --tag v2 --enrich`: repos disjoint from v1 and from every
corpus, 351 files from 60 sampled crates, 784 judged-API sinks, quotas keeping
228 sites from 26 crates. Site-level enrichment (higher quota for the APIs that
produced `Y` in v1) raises the `Y` density from 6.7 % to **25.0 %**.

| label | v2 sites |
|---|---:|
| Y | 57 |
| N | 158 |
| U | 13 |

Blind second pass over batches 01–02 (80 sites): raw agreement 0.948, binary
kappa **0.788**. Combined with v1 (102 non-`U` pairs): 0.892 / **0.835**.

| sample | arm | AUC [95 % boot CI] |
|---|---|---:|
| v2 | detector rule verdict | 0.493 [0.467, 0.524] |
| v2 | P1 fix-link ranker | 0.331 [0.225, 0.498] |
| v1+v2 | detector rule verdict | 0.494 [0.467, 0.530] |
| v1+v2 | P1 fix-link ranker | 0.325 [0.236, 0.481] |

The rule detector says `M` on 221 of 228 sites (`Y` 7, `N` 0), so its binary
verdict carries no signal; the fix-link ranker is *anti*-correlated with
replaceability. `Y` clusters by API and pattern (`write_bytes` 20/20,
`transmute` 19/20, `assume_init` 0/31, `ptr::deref` 0/20), i.e. the missing
information is about provenance and ownership, which the rule inventory does
not emit. Full note: [site-verdict-v0.1.md](../../notes/site-classifier.md).

## P2 origin feature (2026-12-04)

`safeify-lint --inventory` now emits an ownership origin per call argument and
per method receiver (`safeify-lint/src/origin.rs`): `owned`, `borrowed`, `ffi`,
`alloc`, `scalar`, `null`, `unknown`. `score_origin_v2.py` re-detected the 228
v2 sites with the rebuilt engine and joined them to the blind labels (215 sites
without `U`, 57 `Y`).

| coverage | sites |
|---|---:|
| at least one argument/receiver origin | 185 |
| at least one known origin | 117 |
| `unknown` only | 98 |

`Y` rate by first-argument origin: `scalar` 14/14, `owned` 28/66, `borrowed`
4/13, `unknown` 9/83, `ffi` 0/7, `null`/`alloc` 0/2. The within-family cases
are the point: `CStr::from_ptr` with an `owned` origin is 4/4 `Y`, with `ffi`
0/5; `copy_nonoverlapping` with a `borrowed` origin is 3/3, with `unknown` 3/13.

Feasibility model (repo-grouped OOF AUC, crate bootstrap; features only):

| features | AUC [95 % CI] |
|---|---:|
| API family + origin | 0.922 [0.814, 0.978] |
| API family only | 0.869 [0.656, 0.975] |
| API family only (leave-one-crate-out) | 0.823 [0.573, 0.963] |
| origin only | 0.836 [0.699, 0.933] |
| detector rule verdict | 0.493 [0.467, 0.524] |

Origin's marginal over API is +0.057 [−0.012, +0.188] — directional at 26
crates. The level is the result: the binary target is learnable from API
identity at 0.87, while the rule verdict on the same labels is 0.49. Full note:
[site-verdict-v0.2.md](../../notes/site-classifier.md).

## P2 guard-dominance depth (2026-12-04)

Calls and derefs now carry `guards_dominating`/`guard_depth`: a check whose
scope encloses the site and whose failure exits before it (`if <guard> {
return }`, `if <guard> { ..site.. }`, `assert!`). This replaces the
function-level "a guard exists somewhere" summary for per-site use. Negated and
`&&`/`||` conditions are skipped rather than guessed.

On holdout v2 (215 labeled sites, 57 `Y`): **15 sites** have a dominating guard
(`assert` 11, `len_cap` 3, `null_check` 1), 54 have a guard somewhere in the
function. `Y` rate 20 % guarded vs 27 % unguarded; `len_cap` is 3/3. Model
(API + origin + guard) 0.926 [0.822, 0.979] versus API + origin 0.922 → marginal
**+0.005 [+0.000, +0.016]**. A checked precondition supports keeping an
operation behind a boundary (the dropped `M` descriptor), not replacing it with
a safe API, so the feature is kept for triage rather than the binary model.
Full note: [site-verdict-v0.3.md](../../notes/site-classifier.md).

## Model v0.1 (2026-12-05)

The first model on the combined v1+v2 site sample: a frozen pretrained encoder
(ModernBERT-base, 768-d; MiniLM-L6 as the cheap arm) feeding a shared trunk with
a binary `Y` head and an auxiliary 12-class hazard head trained on the 962-row
corpus. Site features (API, origin, guards) are concatenated into the trunk.
Protocol: repository-grouped 5-fold OOF, crate bootstrap 2 000, all arms on the
same folds.

| arm | AUC | 95 % CI |
|---|---:|---|
| rule verdict | 0.493 | [0.466, 0.528] |
| API + origin + guards (LR) | 0.834 | [0.678, 0.917] |
| frozen embedding only (LR) | 0.667 | [0.555, 0.746] |
| embedding + engine features (LR) | 0.837 | [0.679, 0.917] |
| MLP single head | 0.816 | [0.601, 0.934] |
| **MLP two heads** | **0.828** | [0.628, 0.935] |

Leave-one-crate-out (linear arms): API + origin + guards 0.845 [0.684, 0.922],
embedding + features 0.843 [0.681, 0.922]. Two heads over one head:
+0.012 [−0.006, +0.041]; two heads over the feature LR: −0.006 [−0.089, +0.058]. The encoder does not add ranking power at this label
mass; the MLP's contribution is calibration (ECE 0.113 vs 0.160). The corpus test
split stays sealed. Full note and reproduction:
[site-classifier.md §8](../../notes/site-classifier.md#8-model-v01--frozen-encoder--two-heads).
