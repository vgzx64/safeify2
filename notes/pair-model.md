# Pair model: SafeNet-style unsafe→safe snippet retrieval

> **Status: retrieval study revived · 2026-12-18.** The approved task is SafeNet's
> original goal: recommend safe Rust code for an unsafe query. A new
> safety-filtered retrieval baseline now runs on the rebuilt corpus. No sealed
> test was scored.

The rebuilt data pipeline and held-out artifacts are retained; this note now
records the active retrieval experiment, proxy labels, and limitations.

## 1. What this note answers

- **What is the task?** Given an unsafe Rust query, rank safe candidate examples.
  The current development relevance proxy is same `(api, pattern_id)` with a
  SafeNet `Y` verdict; this is not independent proof of semantic equivalence.
- **What data existed?** A deterministic synthesis pipeline plus vendored
  SafeNet: 595 real snippets, 333 surviving synthetic snippets, and four pair
  CSVs whose largest holds **8,580 clean pairs** (2026-11-18 rebuild).
- **What runs now?** Safe-only/Y-only TF-IDF retrieval and a pairwise
  logistic-regression reranker, with a validation-selected abstention threshold.
- **What remains?** A fresh real query/candidate holdout and independent
  relevance judgments before making recommendation-quality claims.

**Do not use the vendor SafeNet pair scores as a baseline.** The new script is a
separate implementation over the rebuilt Safeify corpus. The SafeNet test
examples were inspected during data construction, so their results are only
development evidence.

## 2. Why this line exists but is not the deliverable

- The site hazard/replaceability classifiers remain separate from this work.
- This study is **candidate retrieval**: an unsafe query is ranked against a
  gallery of safe examples, and the system may abstain. A pairwise model scores
  query/candidate relevance; the retrieved artifact must be safe and applicable.
- An earlier auxiliary pair-ranker on another construction stayed auxiliary
  too: hard-negative AUC 0.97, shallow signal, near-miss at chance.

## 3. Dataset sources and sizes

The dataset combines one real query corpus, one curated knowledge base, and a
deterministic synthesis pipeline; nothing comes from outside vendored SafeNet,
and no language model generates data. For scale: SafeNet as a whole supplied
**472 snippets** and a **124-case knowledge base** — small for a modern model,
which is why synthesis was considered at all.

| # | source | role | raw size | usable |
|---|---|---|---|---:|
| S1 | `vendors/SafeNet/testdata/` (GitHub) | real **queries**, held-out | 474 `.rs`, 18 APIs, 76 (api, pattern) cells | 454 |
| S2 | `vendors/SafeNet/knowledgebase/` | fixed retrieval gallery, gold verdicts, real training rows | 142 `.rs`, 18 APIs | 141 |
| S3a | counterfactual injection (5 safe seeds) | synthetic safe→unsafe pairs | 174 candidates | 57 kept |
| S3b | rule templates (42 rule cells) | synthetic unsafe / safe / encapsulated variants | 2,250 candidates | 276 kept |

**S1 — GitHub queries.** 474 hand-curated examples named
`testdata/<api>/<pattern>-<k>[-safe].rs`: the API directory and numeric prefix
give the gold `(api, pattern_id)` cell, a `-safe` suffix marks the safe
counterpart. Eighteen APIs span 76 cells; these are the only *queries* ever
evaluated.

**S2 — Knowledge base.** 142 files documenting the same 18 APIs with prose
contracts and the benchmark's Y/M/N verdicts (Y = replaceable, M = conditional,
N = irreplaceable). Never a query: it is the fixed retrieval gallery (141 usable
entries) and the source of per-cell gold verdicts, transcribed verbatim into
`splits/kb_verdicts.json`. Fifteen knowledge-base cells have no counterpart in
`testdata/` (e.g. `Box::from_raw/p6`, `mem::transmute/p4`, `ptr::read/p3`);
five have synthetic rules too, ten only appear in the gallery.

**S3 — deterministic synthesis**, two strategies implementing "ground truth by
construction":

- **Injection (S3a)** starts from five safe seed programs (`cast_transmute`,
  `bytes_transmute`, `slice_unchecked`, `rc_roundtrip`, `zeroed_init`) and
  applies the known inverse of a safe idiom — `as` → `transmute`,
  `from_le_bytes` → `transmute`, bounds-checked indexing → `get_unchecked`,
  `clone` → `into_raw`/`from_raw`, literal/`Default` → `zeroed` — emitting the
  unmodified safe render as the label-1 counterpart.
- **Templates (S3b)** render 42 YAML rule files, one per `(api, pattern_id)`
  cell, pinning replaceability and contract and carrying a parameter grid plus
  `unsafe`, `safe` (Y cells) and, where defined, `encap` templates (unsafe
  wrapped in a checked `pub unsafe fn` with `assert!` and a `SAFETY` comment).

Every record is emitted in three structural contexts — plain, inside
`mod synth_m1 {…}`, and inside `mod synth_m1 { mod synth_m2 {…} }` — because
identifier- and type-only variation is normalised away, so nesting is the only
augmentation axis producing distinct sequences. Before filtering: 2,424
candidates (2,250 template, 174 injection).

## 4. Construction gates

The pipeline is deterministic and CPU-local: same inputs, seed and tools give
byte-identical artifacts.

### 4.1 Representation

Snippets are parsed with `syn 1.0.72`, converted to the baseline AST form by a
port of SafeNet's `simplifyast.py` and `addnumtree.py`, and serialised as a
whitespace-separated preorder token sequence (`varN` for identifiers and type
names, `*_token` for punctuation/keywords), preserving shipped conventions
including known identifiers and the prefix-collision quirk.

### 4.2 Per-source filters

- **S1.** Usable only with a numeric pattern id in the filename **and** a
  non-empty token sequence. 454 of 474; the 20 exclusions are one pattern-less
  file (`Rc::from_raw/pending.rs`) and 19 pre-existing parse failures (lex
  errors, truncations, e.g. `ptr::write_bytes/2-1.rs`, `set_len/1-5.rs`),
  itemised in `splits/stats.json`.
- **S2.** 142 files yield 141 usable sequences; `CStr::from_ptr/1-funparraw-unsafe.rs`
  has no obtainable token sequence.
- **S3.** Each candidate must pass `rustc --edition 2021 --crate-type lib
  --emit=metadata` (2,424/2,424 pass), AST extraction and preprocessing, and
  exact-sequence dedup within its `(api, kind)` cell; a compile-broken file can
  never reserve a slot. Dedup removes 2,091 of 2,424 (86.2 %), since grids
  varying only names collapse to one sequence; 333 remain (276 template, 57
  injection). All 2,424 attempts stay in the provenance manifest with
  `ok`/`dropped` flags and verification records (`compile` true; `miri`,
  `tests`, `clippy` deliberately null).

### 4.3 Labels

No per-file labels are assigned by hand. The `(api, pattern_id)` cell comes
from the filename (S1) or rule file (S3); the Y/M/N verdict is transcribed from
the knowledge-base README (S2). A pair is labelled **+1 iff both snippets carry
the same `(api, pattern_id)` cell**, −1 otherwise — the shipped
`converttrainset.py` semantics extended with the API, since one pattern number
means different things in different APIs. Encapsulated variants are
`encapsulatable`: unsafe kept, wrapped in a checked safe API.

Fourteen duplicate groups carry identical sequences under conflicting gold
pattern ids (a known corpus defect, e.g. `ptr::copy/4-13.rs` versus
`ptr::copy/1-2(4-14).rs`); `stats.json` itemises them, and they stay within one
split so no conflicting label crosses the held-out boundary.

## 5. Frozen split

454 usable queries are partitioned 70/10/20 **per `(api, pattern_id)` stratum**
with a per-file stable seed (1234, no global RNG state), so assignment is
byte-identical across runs and machines; duplicate groups stay atomic.

| split | files | replaceable (Y) | conditional (M) | irreplaceable (N) | cells |
|---|---:|---:|---:|---:|---:|
| train | 288 | 188 | 23 | 77 | 76 |
| valid | 69 | 44 | 6 | 19 | 64 |
| test | 97 | 65 | 9 | 23 | 68 |

Membership lists, per-file sequence hashes and the stratum table are committed;
`python splits/make_splits.py --check` verifies the freeze. The leakage audit
finds **0 same-API sequence overlaps**; six cross-API identical sequences and
the 14 label-conflict groups are informational (the six are also removed from
training rows) — the same-API audit is the one that matters for generalisation.
Frozen files are evaluation-only: never paired into training CSVs.

### 5.1 Pair assembly

Training pairs come in four variants from training rows only:

| file | construction | pairs |
|---|---|---:|
| `train_synth.csv` | within-API pairs among synthetic rows (333 rows) | 2,628 (1,314/1,314) |
| `train_real.csv` | within-API pairs among real rows: 141 KB + 282 usable GitHub train snippets (**423 rows**) | 2,688 (1,344/1,344) |
| `train_mixed.csv` | real + synthetic within-API pairs (423 + 333 = 756 rows) | **8,580** (4,290/4,290) |
| `train_hard.csv` | cross-API negatives only: 500 same-pattern-id pairs (adversarial — the number matches across APIs) + 500 random cross-API pairs, ≥1 side synthetic | 1,000 (0/1,000) |

Within-API pairs are enumerated exhaustively, labelled by cell identity, then
balanced 50/50 (keeping `min(#positive, #negative)` per file) and shuffled with
seed 1234; format is byte-compatible with the shipped `train.csv`
(`,text1,text2,label`). The 288 training files lose six whose normalised
sequence also occurs in valid or test, dropped in the 2026-11-18 rebuild.
Contamination is checked twice — an in-memory assertion before writing, an
independent re-check of the CSVs — both reporting **0/69 valid and 0/97 test
snippets in every file**. The shipped `train.csv` is unused: it contains 25 test
and 23 validation snippets.

### 5.2 Evaluation sets

Two protocols score the frozen queries, both under `safeify-data/synth/splits/`.
**Small sets** pair held-out snippets with each other only: 10 validation pairs
(5/5) and 76 test pairs (38/38); the test set has no both-N *negatives* (its
three both-N pairs are gold positives). **Enlarged sets**
(`splits/make_eval_full.py`) add, per query, pairs against the fixed
training-side gallery (the deployment task) plus within-split pairs:

| stratum | test | valid |
|---|---:|---:|
| POS-QG — query × gallery, same cell | 174 | 118 |
| POS-QQ — query × query, same cell | 38 | 5 |
| NEG-HARD-QG — query × gallery, same API, different pattern | 581 | 405 |
| NEG-HARD-QQ — query × query, same API, different pattern | 199 | 104 |
| NEG-XAPI-QG — query × gallery, different API (3 per query) | 291 | 207 |
| **total** | **1,283** | **839** |

Test: 212 positives / 1,071 negatives (16.5 % positive), 44 both-N negatives,
140 recommend-on-irreplaceable pairs (N query × Y/M gallery, same API). Valid:
123/716 (14.7 %), 34 both-N negatives, 111 recommend-on-irreplaceable pairs.

**The evaluation protocol rule:** construction rule and seed were fixed before
any model scored these files; the small sets stay byte-identical for backward
compatibility; only the test full set's 38 held-out QQ positives support a
generalisation claim; the test set is scored **once per model**, never during
tuning. Metrics exclude the 8 test and 6 validation pairs whose two texts are
identical.

**Circularity caveats that must not be lost:**

- QG strata pair a held-out query with a **training-seen** gallery: the
  deployment task, not held-out generalisation.
- Only 5 of the 123 validation positives are QQ, so the validation full set
  selects the retrieval threshold and estimates the safety FP rate, not held-out
  generalisation. Grouped CV on `train` (groups = source file/API) remains the
  held-out tuning signal.
- Full-set numbers are **not comparable** with the 76/10-pair numbers, and the
  set is imbalanced (~17 % positive): raw accuracy is prevalence-driven
  (all-negative scores 0.8348), so report macro-F1 and per-stratum metrics.
- The 97 queries are the honest sample size for query-level claims — pairs
  sharing a query are correlated — so intervals bootstrap by query cluster, and
  even that is optimistic for QQ because both endpoints are shared.
- All pair files are hash-pinned: each manifest records the CSV's SHA-256, a
  mismatch is rejected, and `make_eval_full.py --check` rebuilds all four
  artifacts byte-for-byte.

## 6. Retrieval baseline (validation only, 2026-12-18)

Implemented in `safeify-data/synth/splits/retrieval_baseline.py`:

- Candidate eligibility requires `kind=safe`, SafeNet verdict `Y`, and no
  `unsafe_token` in the normalized AST sequence. Exact duplicate candidates are
  collapsed. Held-out valid/test query sequences are excluded from synthetic
  candidates.
- `kb` uses only the vendored SafeNet gallery. `kb+synth` adds compile-checked,
  train-side safe template and counterfactual examples from the rebuilt corpus.
  These candidate labels still come from the benchmark taxonomy, not
  independent reviewer judgments.
- `cosine` ranks char-boundary TF-IDF vectors. `pair-lr` trains a sparse
  pairwise logistic-regression reranker on API-matched candidate pairs.
- Threshold selection uses validation only. A test run requires
  `--score-test-once`; the sealed test was not scored.

The `kb+synth` pool contains 119 candidates across 20 API groups after
filtering one safe-labelled sequence that still contains `unsafe`. The
69-query validation set has candidate coverage 58/69. On the KB-derived proxy
relevance labels:

| model | Recall@1 (38 Y queries with candidates) | Recall@5 | accepted precision at selected threshold | M/N recommendation rate |
|---|---:|---:|---:|---:|
| TF-IDF cosine | 0.421 | 0.500 | 0.296 | 1.000 |
| pairwise LR, real+synth | 0.395 | 0.447 | 0.278 | 0.900 |

These are **development baselines, not performance claims**: the sample is
small, SafeNet examples/rules informed construction, labels are pattern-cell
proxies, and testdata is not a fresh external holdout. Low accepted precision
and high M/N recommendation rates show that safe-syntax filtering alone does
not establish applicability. The next architecture/data work must improve
contextual matching and abstention, not pair accuracy alone.

The original SafeNet model was not reused. Its pair labels, split, training
path, and candidate-safety behavior remain unsuitable as evidence.

## 7. Original planned model (never trained)

The chosen first approach was a **frozen-BERT embedding cache plus a pair
head** — explicitly the smallest CPU-feasible baseline, not the final model.

1. **BERT frozen.** Lock its weights; use it only to turn a snippet into a
   vector.
2. **Embedding cache.** Run BERT once on every *unique* training snippet and
   save `{snippet: vector}` to disk. The 8,580 pairs come from only **715
   unique snippets** (394 real + 321 synthetic), so BERT runs 715 times total,
   not once per pair per epoch.
3. **Pair head.** Train a small comparator — cosine score with a learned scale,
   or a one/two-layer MLP — on two cached vectors. A few thousand parameters,
   so it trains in minutes on CPU. Inference runs BERT once per new snippet,
   then compares against gallery/cached vectors.

**Why not a bigger model.** The blockers were hardware and tooling:

- **No GPU.** A synthetic BERT-base forward measured ~62.7 s at batch 16 × 100
  tokens on this machine; the vendor per-pair, per-epoch recipe is not usable.
- **No pinned checkpoint, broken vendor code.** SafeNet's custom `bert_wwm_mlm`
  checkpoint is absent and the pretrained directory empty; the training entry
  point references a missing `main.py`, and the code uses `transformers.AdamW`
  and `pad_to_max_length`, both removed in the installed `transformers` 5.x.
- **The selection set was too small** until 2026-11-21: the 10-pair valid file
  could not select a threshold or estimate the safety FP rate. The enlarged
  839-pair valid set replaced it, but only 5 of its 123 positives are held out.

**Known ceiling.** BERT never adapts to Rust unsafe patterns, so accuracy has a
limit, and a generic tokenizer may handle AST token sequences poorly.

Unresolved at freeze: checkpoint/tokenizer, head and loss, acceptance metrics.
Input stays the preorder AST-token sequence; raw Rust would forfeit SafeNet
comparability.

## 8. Synthetic data rules (the durable part)

These rules apply to any synthetic-data work in this project, not just this
line. **The one rule.** Train/augment on synthetic **plus** real; validate on real,
held-out vulnerability-fix commits. Synthetic data may never be the final
benchmark — training and evaluating only on data from your own generator is
circular, and a reviewer will say so.

**The four generation strategies:**

- **A. Counterfactual injection from safe code.** Take real safe Rust and
  inject an unsafe variant known to be replaceable; the original safe code is
  the ground-truth replacement. Strongest and most defensible: ground truth is
  real, compilable, often tested; no LLM hallucination in the label; cheap at
  scale. **Limits:** the injected unsafe may look artificial, the distribution
  may differ from real-world unsafe code, and it is for training, not final
  evaluation. This is what the pair dataset used (S3a).
- **B. Template and rule-based generation.** Use SafeNet's patterns, Rustdoc,
  safety properties and contract types to parameterise pairs per API and
  pattern: positive (replaceable), negative (irreplaceable or conditional), and
  encapsulation (safe wrapper with assertions) examples. Controlled,
  label-correct data; this is S3b.
- **C. LLM-generated synthetic data.** Generate unsafe snippets, safe
  replacements, hard negatives and project-like contexts. Every pair must be
  verified — compiles, MIRI-clean, tests pass, replacement actually safe,
  signature and semantics preserved — and only verified pairs kept.
- **D. Verification-guided preference pairs.** Sample `k` candidates, run
  compiler, Clippy, MIRI and tests, then label: passes all → preferred; MIRI
  fails → rejected; compile fail → rejected; new unsafe → rejected. Cheap
  preference data for DPO/ORPO or a ranker.

**Provenance and verification.** Every synthetic example should carry source
kind (injection / template / LLM / real commit), api, pattern, replaceability,
contract and flags (`compile`, `miri`, `tests`, `clippy`). The pair dataset does
this in `out/pairs_manifest.jsonl`, with `miri`/`tests`/`clippy` null: no MIRI
run is recorded, so injected code is compile-safe but not UB-proven.

**Label discipline.** Replaceable = a known safe transformation exists and
compiles; conditionally replaceable = it exists but may add overhead;
encapsulatable = unsafe is necessary but can be wrapped with checks;
irreplaceable = no safe replacement is known, and those need manual review,
because LLMs are bad at proving impossibility.

## 9. Where the artifacts live

All paths are repository-relative; everything sits under `safeify-data/synth/`.

| what | where |
|---|---|
| pipeline entry, rules, seeds | `build.py`, `gen/`, `rules/`, `seeds/`, `pipe/`, `verify/`, `tools/` |
| training artifacts | `out/` — snippets, AST cache, four pair CSVs, `pairs_manifest.jsonl` |
| frozen split and eval | `splits/` — `make_splits.py`, `make_eval_full.py`, `check_train_leakage.py`, `eval_protocol.py`, `holdout.py`, `gallery.json`, `kb_verdicts.json`, `stats.json`, `manifest.json`, the two eval manifests, `train/valid/test.txt`, the four pair CSVs |
| vendored source corpus | `vendors/SafeNet/` |

Reproduce from `safeify-data/synth` with `python build.py`, then
`splits/make_splits.py --check`, `splits/make_eval_full.py --check` (enlarged
pairs byte-identical), `splits/check_train_leakage.py` (0/69, 0/97) and
`splits/eval_protocol.py` (audit: sizes, leakage, verdict coverage).

Known defects, kept rather than repaired: 20 unusable GitHub files (19 parse
failures, one pattern-less), one unusable knowledge-base file, 14 label-conflict
groups, six cross-API duplicates removed from training, 15 knowledge-base-only
cells, no MIRI run, and `slice::from_raw_parts` excluded (no KB entry).

## 10. Remaining work and stop conditions

1. **Build a fresh real query/candidate holdout** this pipeline never touched.
  The current test split is SafeNet `testdata`, inspected during construction
  and partly mirrored by synthetic rules. A fresh fix-commit/repository holdout
  is mandatory for a publication claim.
2. Independently judge whether each candidate is safe and applicable to its
  query; retain rejected/ambiguous candidates and reasons for error analysis.
  Compiler success is useful evidence but not proof of semantic equivalence.
3. **Re-validate the gates after data changes:** `make_splits.py --check`,
  `check_train_leakage.py`, and `make_eval_full.py --check`. New synthetic rows
  must pass compilation, AST extraction, deduplication, and label checks.
4. Compare safe-filtered TF-IDF, the pairwise LR, and then one architecture
  change at a time (context-aware cross-encoder/reranker before graph models).
  Report Recall@k, accepted-safe precision, unsafe/M/N recommendation rate,
  risk–coverage, per-API support, and grouped uncertainty.
5. Only after a fresh external test and stable baselines consider pinning a
  pretrained encoder or GPU fine-tuning. Stop if candidate labels cannot be
  independently supported or the new architecture fails to improve accepted
  recommendations at comparable coverage.
