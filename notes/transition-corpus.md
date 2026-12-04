# Transition corpus (unsafe → safe fixes)

> **Status: v0.2 frozen · 2026-12-04.** How the unsafe→safe transition corpus was built, what is
> frozen (the v0.2 transition core and the v0.5 expansion), what its labels mean, and what it cannot be used for.

## What this note answers

This note documents a corpus of real Rust changes in which an `unsafe` operation was removed or replaced by
a safe one: the unit, the labelling rules, the sources, the pipeline, the two frozen versions (433-row v0.2
transition core, 962-row v0.5 mechanism expansion), the evidence that the labels are reproducible, the
splits, and the limits that make it a *secondary* corpus rather than a headline result. Read it as a data
note, not a model note. The main target of this project is a different classifier — the
unsafe-site / hazard verdict in `notes/site-classifier.md` and `notes/hazard-classifier.md`. This corpus is
a secondary and pretraining resource for that work, and a source of external validation pairs for a
pair-level model (see `notes/ml-plan.md`); it is not the project's primary deliverable.

Concretely: what one row is and why the trainable label is binary; which sources contributed rows and what
each may and may not be used for; what is frozen, with counts, gates, and artifact names; what the labels are
worth (blind agreement and kappa); and what the corpus cannot support — three-class accuracy, a claim that a
patch compiles or is correct, or a one-sided trained model on real fixes.

## The unit and the label

The corpus exists because the earlier RQ4 manifest was unusable: 114 candidate rows, all
`converted_to_safe=1`, from 29 CVEs, with 56/114 from two CVEs; of its 80 pair-text rows 36 have no safe
snippet and 2 have a "safe" snippet that still contains `unsafe`; and its label is function-level ("the
containing function has no unsafe blocks after the fix"), not proof that the block became safe. The
then-current detector also abstains on ~83.8% of sinks (LSP, 2026-11-18 post-fix) with FP-on-N 0/27 and
`recall_N` 0.37, so it cannot label automatically.

### Unit

The primary unit is one **unsafe sink or unsafe region** in a vulnerable snapshot, with repository,
CVE/advisory, fix commit, parent commit; file, function, span; API and pattern id where available; and the
unsafe snippet with its function context. File-level counts are context, not labels: a file-level or
whole-function disappearance of `unsafe` is a **candidate**, never a positive by itself.

### Positive

A positive requires all of: (1) the old unsafe operation is removed or replaced in the same function; (2) the
diff hunk overlaps the old span; (3) the safe snippet is non-empty and contains no `unsafe`; (4) the change is
not only a rename, move, or formatting change; (5) an LLM adjudicator applies the rubric
(`safeify-data/transitions/adjudication/RUBRIC.md`) and returns a replacement verdict with quoted old/new
evidence; (6) a human spot-check accepts the row (10–20% sample; 100% for the first 100 positives).

Compilation, tests, and Miri are **not** label gates: they answer "does this patch work?", not "does a safe
replacement exist?", and are optional checks for full-crate rows and a small high-risk audit subset.

### Negative

| Tier | Definition | Label |
|---|---|---|
| **Hard negative** | Same API/pattern and repository; the fix touches the function but leaves unsafe code; manual review confirms no safe replacement in this frame | `N` or action `keep` |
| **Control** | Same API/pattern; the fix does not touch the function; no evidence either way | `U` / `unknown`, **not** `N` |

A block replaced by a *different* unsafe operation is `different_unsafe`: not a safe positive and not an
irreplaceable negative.

### Labels

| Dimension | Values | Meaning |
|---|---|---|
| `replaceability` | `Y` | a reviewed safe replacement exists |
| | `M` | replacement exists but needs restructuring/preconditions |
| | `N` | no safe replacement in this frame |
| | `U` | insufficient evidence; do not train on it |
| `action` | `replace` | use the safe API/expression |
| | `guard` | add checks/contract and keep a narrower unsafe use |
| | `encapsulate` | keep unsafe inside a checked safe wrapper |
| | `keep` | no safe alternative; retain unsafe with justification |
| | `unknown` | unresolved |
| `scope` | `block` | exact region (preferred) |
| | `function` | whole-function evidence (weak) |
| | `file` | file-level count (weakest; not a label source) |

`encapsulateable` is an **action**, not a fourth replaceability class: a block can be `N` for direct
replacement and still have action `encapsulate`. SafeNet's `Y/M/N` maps to `replaceability`; the action
dimension is reviewed by the same rubric.

### The trainable target is binary

The frozen core trains and evaluates one label, `safe_replaceable` (`target`: `Y` = 1, `M`/`N` = 0). In v0.2
that is 109 positive / 324 negative rows. `M` stays in the schema only as a descriptor of "guard or
restructuring required"; it must not be used as a training class or reported as three-class accuracy. `U` rows
are excluded from training and evaluation and reported separately. The reason is empirical: the `M`/`N`
boundary is not reproducible across annotators (κ 0.42–0.52) while `Y`-vs-not-`Y` is (95.2% agreement, κ 0.82
over 83 rows). See "Label quality and agreement".

### Adjudication

Labels are decided by an LLM reviewer against the rubric, not by a compiler: quote the old unsafe
operation and the proposed replacement; state whether the replacement is semantically valid in this
function; check preconditions/guards and whether `unsafe` remains; assign `replaceability`, `action`, and
confidence (`high/medium/low`); return `U` when the diff context is insufficient and never guess `N`; a
human spot-check accepts/rejects a sample, and disagreements are adjudicated again with the quoted evidence.
The LLM is a **labelling aid, not an oracle**: the rubric version, reviewer prompt/model, confidence, and
human decision are stored with the row, and a row cannot enter the core corpus on an unreviewed LLM label alone.

### Row admissibility

A row is admissible only if `evidence.diff_aligned` is true and the hunk overlaps the sink; the LLM reviewer
returns a label with quoted old/new evidence and confidence; `safe_snippet` is non-empty, differs from the
unsafe snippet, and contains no `unsafe` (except an explicitly reviewed `encapsulate` case); the row is not a
rename/move/format-only change; the fixed analysis exists for that repo/commit/function; a human spot-check
accepts the row; and provenance (commit, parent, extractor version, rubric, reviewer) is complete. Rejected
rows belong in `rejects.jsonl` with a reason; the pilot persisted aggregate counts only, and per-row rejects
were a v0.2 requirement, not a pilot deliverable.

## Sources and provenance

### Roles

| Source | Role | Allowed use | Not allowed |
|---|---|---|---|
| `rust_ecosystem` fix commits | Primary real transitions | candidate generation, positives, hard negatives | auto-label without audit |
| `rust_ecosystem` vulnerable snapshots | Context and controls | function/file context, control sampling | treating "untouched" as `N` |
| SafeNet `testdata` (474; 97 test) | External benchmark | final test only | training after freeze |
| SafeNet `knowledgebase` (142) | Retrieval gallery | safe/unsafe examples | query/test leakage |
| `safeify-data/synth` (333 distinct) | Pretraining/curriculum | train only | valid/test |
| RustSec / OSV / GHSA | Provenance and gap filling | advisory IDs, patched versions, missing commits | duplicate counting |
| crates.io / docs.rs / `rust-src` | API contracts and alternatives | gallery candidates, guard rules | automatic labels |
| rustc test suite / Miri / UCG | Optional verification | compile/Miri/UB cases for selected full-crate rows | replacement labels |
| LLM reviewer | Label adjudication | rubric-based `Y/M/N/action` + confidence | unreviewed gold |
| Rust-for-Linux, Tokio, Actix, Rayon | Encapsulation examples | `encapsulate` candidates | unverified training data |
| CVEfixes / Big-Vul / CrossVul | Comparison | coverage checks | assumed Rust relevance |

OSV/GHSA is treated as already covered by CVEfixes/RustSec aliases; there is no separate artifact and it
must not be counted twice. The `vul_safe_unsafe` table (332 rows) is a **candidate filter only** — it does
not identify which block changed. Collected source counts are in
`safeify-data/transitions/out/source_inventory.json`. **Collection has no date cutoff.** Every available CVEfixes/RustSec/OSV/GHSA and commit example is used,
including 2026 and earlier. Dates define the evaluation holdout only; they never exclude training data.

### What the pilot actually had

The pilot ran against `CVEfixes.db` and the cloned repositories. The real table sizes, not the
documentation's summary:

| Item | Count |
|---|---:|
| Fix commits in `commits` | 742 |
| Distinct CVEs in `commits` | 576 |
| Distinct repositories | 382 |
| `file_change` rows with a diff | 3,255 |
| Distinct vulnerable unsafe blocks | 64,254 |
| Distinct fixed unsafe blocks | 64,380 |

The database documentation says 433 vulnerabilities / 300 repositories / 218 fix commits; the actual tables
are larger, and the current tables are the source of truth for this analysis. Parent commits come from
`ext_commits`, not `git rev-parse <hash>^`; file snapshots come from `repos_mirror/<owner>_<repo>` with
`git show <rev>:<path>`.

### Scale sources behind the v0.5 expansion

| Asset | Content | Use |
|---|---|---|
| `repos_mirror/` (41 GB, 811 bare git repos) | full commit history of vulnerable repositories | scale engine: every commit is an objective old→new transition, no CVE dependency, no network |
| `CVEfixes.db` (2.7 GB) | advisories, fix commits, `file_change` diffs, `unsafe_block`/`unsafe_block_fix` spans only | already the v0.2/v0.3 source; block tables carry no text, so they add locations, not labels |
| `compiler_result_v3/` (1.2 GB) | compiler-plugin output: functions, blocks, unsafe traits/impls with spans | structural features later; no verdicts |
| `repos_worktree/` (5.2 GB) | checked-out source trees at the studied versions | context windows and patch verification; no labels |
| `fix_pattern_analysis_by_type.csv`, `RQ/` | aggregate fix-pattern statistics | framing: fixes *add* unsafe blocks far more often than they remove them (Resource Management: 97.6% of blocks added) |


## Construction pipeline

### Core pipeline

1. **Candidate generation.** Join `commits`, `unsafe_block`, `unsafe_block_fix`, and `file_change`;
   require a fixed-version analysis output. A missing fixed analysis is never read as "no unsafe".
2. **Diff alignment.** Align the vulnerable span to the diff hunk; reject rows whose hunk does not overlap.
3. **Source extraction.** Read the parent and fix snapshots; extract the function and the aligned old/new
   lines. Reject renames and moves.
4. **Label assignment.** Apply the positive/negative/adjudication rules. Default to `U`, never to `N`.
5. **Negative mining.** For each positive, sample 2–3 hard negatives from the same repository/API and 1
   control; match on function size and context.
6. **Label adjudication.** Run the LLM reviewer on the aligned pair; quote evidence, assign `Y/M/N` +
   action + confidence, mark `U` when context is insufficient.
7. **Deduplication.** Normalize AST/sequence; collapse duplicates; keep the best-provenance row.
8. **Manual audit.** Review every core row; double-review 10% for agreement.
9. **Freeze.** Write `manifest.jsonl`, `stats.json`, `splits.json`, and hashes.

### Extractors

- **Analyzer-first** (`extract_candidates.py`): start from a distinct `unsafe_block` key; keep it only if
  the exact key is absent from `unsafe_block_fix` while the same `(cve, hash, fn_id, path)` function is
  still present; load real parent/fix snapshots; reject if the old block text still appears in the fixed
  file; require a hunk that overlaps the block and fully deletes the old text; classify added lines as
  safe, still-unsafe, or empty.
- **Diff-first** (`mine_diff.py`): parse every `file_change.diff` hunk; keep hunks whose deleted lines
  contain a concrete `unsafe { ... }`, `unsafe fn`, or a known unsafe API; isolate a window around the
  unsafe deletion; validate deleted/added lines at their diff line numbers; classify as `diff_safe`,
  `diff_unsafe`, or `diff_removed`.
- **Pattern pass** (`mine_patterns.py`): targeted matches for `set_len`, `uninit`/`assume_init`,
  `get_unchecked`, `from_raw*`, `ptr::read`/`write`, `copy*`, `write_bytes`, `Pin::new_unchecked`, and
  `transmute`. A residual `unsafe` block or unsafe call makes the result `conditional`, not safe.

The analyzer-first pass caught **888** blocks whose analyzer span moved but whose code was retained. Its
rejects account for all 1,113 non-exact blocks: 888 retained text, 114 function removed or not analyzed,
48 old block not fully deleted, 4 no deleted lines.

### Data recovery

Two bugs hid existing rows; neither added new CVEs. Many `commits.repo_url` values are pull-request URLs
such as `https://github.com/google/flatbuffers/pull/7518`; the old mapper produced `pull_7518`, which does
not exist in `repos_mirror`, so normalizing `/pull/<n>`, `/issues/<n>`, `/commit/<sha>`, `/tree/...`, and
`/blob/...` to the repository root recovered those snapshots. Separately, the first diff pass required the
joined deleted text to be a substring of the parent file, which is wrong when a hunk has several deletion
regions; per-line validation at the diff line numbers recovered another large batch. These were not new
CVEs: they were already in CVEfixes, hidden by URL mapping and a too-strict alignment check.

| Metric | Initial | PR-URL fix | Line validation |
|---|---:|---:|---:|
| Diff candidates | 159 | 277 | **433** |
| Merged candidates | 183 | 300 | **454** |
| Clear positives | 38 | 44 | **74** |
| Missing before/after snapshots | 496 | 76 | **50** |

### Pilot yield

| Method (merged) | Candidates | Safe | Conditional | Unsafe | Removed |
|---|---:|---:|---:|---:|---:|
| Analyzer-first | 57 | 4 | 0 | 52 | 1 |
| Diff-first | 392 | 86 | 1 | 295 | 10 |
| Pattern pass | 5 | 0 | 5 | 0 | 0 |
| **Total** | **454** | **90** | **6** | **347** | **11** |

The targeted pattern pass produced 44 rows, but most duplicate an existing function; only five are new,
all conditional (they retain `ptr::copy_nonoverlapping`, `ptr::write`, or `from_raw_parts_mut`). The
pattern pass adds **no clear positives**.

All 90 safe rows were reviewed from the old/new snippets and source context:

| Label | Count | Meaning |
|---|---:|---|
| `safe_replacement` | **74** | a concrete safe replacement or safe guard replaces the unsafe operation |
| `unclear` | 6 | hunk mixes unrelated changes; pair is not clean |
| `false_positive` | 7 | `unsafe` in a comment, a truncated signature, or an unrelated hunk |
| `signature_change` | 1 | `unsafe fn` -> `fn`; a contract change, not a block replacement |
| `duplicate` | 2 | same fix as another reviewed row |

The 74 clear positives span **32 CVEs, 27 repositories, and 32 fix commits** — not 90, because
duplicates, false positives, and signature-only changes do not count.

| Mechanism | Count | Example |
|---|---:|---|
| checked indexing | 18 | `get_unchecked` / `ptr::read` -> `self.values[id].as_ref().unwrap()` |
| safe helper | 11 | Diesel raw libpq handling -> `rows_affected` / `get_bytes` |
| zero initialization | 8 | `set_len` / `uninitialized` -> `vec![0; n]` |
| pin API | 4 | `Pin::new_unchecked` -> `Pin::from` |
| resize / truncate | 4 | `set_len` -> `resize` or `truncate` |
| safe enum conversion | 4 | `from_bits_unchecked` -> `from_bits_truncate` |
| `RefCell` borrow | 3 | `UnsafeCell` helper -> `borrow_mut` |
| layout change | 3 | uninitialized writes -> iterator/collect |
| remove unnecessary `unsafe` | 3 | `unsafe { safe_call() }` -> `safe_call()` |
| other | 16 | cells, parser, UTF-8, owned Vec, slice, copy |

Representative clear positives: `badboy/lzf-rs` (`out.set_len(n)` and `mem::uninitialized()` -> `vec![0; n]`);
`andrewhickman/id-map` (`get_unchecked` / `ptr::read` -> checked indexing and `Option`); `actix-net`
(`Pin::new_unchecked(...)` -> `Pin::from(...)`); `lexical` (`MaybeUninit::uninit().assume_init()` -> `[0u8; N]`);
`tokio` (raw `UnsafeCell` clone/write -> safe slot clone/assignment); `diesel` (raw libpq strings and slices ->
safe helper methods); and `flatbuffers` (`from_bits_unchecked` -> `from_bits_truncate`, generated test fixtures,
so four rows are not four independent patterns).

Syntax gate: **82/90** fixed files parse with the bundled `syn 1.0.72` extractor. The eight failures are
mostly newer syntax, macro/truncated contexts, or false-positive hunks. This is a syntax check only, not
compilation, tests, or Miri.

### The unsafe-to-unsafe pool

The merged manifest has **347** unsafe-to-unsafe candidates across 71 CVEs, 63 repositories, and 88
commits, plus **6 conditional** rows. Automatic categories (provisional):

| Category | Count | What it looks like |
|---|---:|---|
| `signature` | 140 | `unsafe impl<T> Send` -> `unsafe impl<T: Send> Send` |
| `guard_or_init` | 38 | adds `assert!`, `resize`, `zeroed`, `catch_unwind` |
| `same_api_refactor` | 30 | same unsafe API, receiver/field renamed |
| `other` | 139 | mixed refactors, type changes, duplicate functions |

The pool is heavily concentrated: **127 rows are `google/flatbuffers`; 99 of those are signature-only.**
`pulse-binding` (27), `wasmtime` (26), `rustix` (23), and `risc0` (20) follow. Capping to at most three
non-signature rows per repository leaves **84 rows across 45 repositories**; a 28-row stratified sample of
that capped pool found 12 guard/initialization, 15 refactor-with-unsafe-retained, 1 different-unsafe API,
and **0 hard negatives**. The two known hard negatives come from the older pre-recovery sample (`actix-utils` `Cell` -> `RefCell`
while retaining `get_unchecked_mut`); the 347-row pool is therefore not a negative class, only a candidate
pool for manual review.

### The detector cannot label this corpus

The then-current detector (`--no-lsp`) was run on the 74 clear positives and nine pre-recovery
negative/guard samples:

| Group | Files | No sink | Has Y | Y sinks | M sinks | N sinks |
|---|---:|---:|---:|---:|---:|---:|
| Positives (expected Y) | 74 | 31 | 18 | 27 | 34 | 0 |
| Hard negatives (2) + guards (7) | 9 | 4 | 2 | 2 | 3 | 0 |

Only **18/74 (24%)** positives get a Y anywhere; **31/74 (42%)** produce no sink at all. Both hard negatives
(`actix-utils` `get_unchecked` / `get_unchecked_mut`) are predicted **Y** — the dangerous direction — and the
detector makes **zero N claims** on this set.

### Additional sources (2026-10-26)

- **crates.io version pairs**: 200 advisories paired, 872 unsafe-changing hunks, 191 safe candidates. A
  54-row adjudication gave 23 `Y`, 5 `M`, 3 `N`, 23 `U`/veto; these rows are included in the round-12
  276-row total. The miner is `mine_cratesio.py`; the first implementation had a path bug (tarball root
  included `<crate>-<version>`) that produced zero rows.
- **official Rust docs / rust-src 1.99.1**: 897 `# Safety` sections, 310 public contracts after filtering,
  469 doc examples. Contract/alternative data, not transition rows; not merged.
- **Rust-for-Linux**: 8 abstraction commits sampled, 3 unsafe-changing hunks (2 unsafe-added, 1 retained).
  No safe-candidate row in the sample; an `encapsulate` source, not a CVE-positive source. Adapter:
  `mine_rust_for_linux.py`.

crates.io mining uses advisory version ranges, not commits: last affected version -> first patched version,
immutable `.crate` tarballs, strict unsafe inventory on both versions, diff only changed files/functions.
Commits are optional provenance; tags are not reliable enough to be the primary key.

### RustSec and the adjudication queue

RustSec adds breadth but few positives: 1,332 advisories, 469 not in CVEfixes, 147 PR/commit diffs
fetched, 189 unsafe-changing hunks, 39 safe candidates; after strict dedupe only **12 clean candidates
across 6 repos**, adjudicated as 6 `Y`, 2 `M`, 4 `U` (4 vetoes). Resolving 144 issue URLs added 90
same-repo fixes, 59 hunks, and 4 further clean safe candidates (not adjudicated in that pass). The combined
adjudicated set at that point was **154 rows: 78 Y, 33 M, 25 N, 18 U, 18 vetoed**.

The curation queue is separate from the strict miner: **772 strict CVEfixes hunks** (after replacing
generic `ptr::deref` / `as_ref` heuristics with actual `unsafe` / known-unsafe-API checks) gave 121 safe
candidates, 366 unsafe-retained, 285 unsafe-added; the queue was **458 rows**: 92 safe candidates and 366
retained-unsafe rows.

The first 60-row queue was **not** usable: 31/60 were vetoed because the old `api_guess` matched safe
`as_ref`/pointer code. A human spot-check of five Y rows found one clipped-context overclaim (`crossbeam-epoch`
`mem::uninitialized` -> `MaybeUninit::uninit` with later unsafe writes not shown), corrected from Y to M.

The LLM `Y` labels are not the manual 74-positive set. Matching on `(commit, path, normalized old text)`:
**56 overlap**, **18 manual-only**, **16 LLM-only**, union of CVEfixes positives **90**. Adding the 7 RustSec
`Y` rows gives **102 candidate positives** across **94 families**, still below 100. The last 20-row safe batch
added 16 `Y` labels but only **one new unique positive**, so CVEfixes is saturated for this extraction scheme.
**Only 142/458 CVEfixes queue rows had been adjudicated** at that point; the retained-unsafe batches added
25 `N`, 8 `M`, and 6 `U`/veto — the first meaningful negative set.

### Draft core (unfrozen dry run)

An unfrozen draft was built from the positive union (112) and negative core (83): **231 rows** after
dedupe (118 Y, 57 M, 56 N), **97 repositories**, split by repository 82 train / 71 valid / 78 test. The
test split has **51 Y + 15 M + 12 N**; the valid split has 31 Y + 17 M + 23 N. Too small for a headline
result; a schema/split dry run. Files: `transitions_core_draft.jsonl`, `splits_draft.json`, and
`transitions_core_draft_stats.json`.

### Negative mining and the second expansion

The v0.2 expansion mined untouched candidate rows already written by the extractors and the crates.io miner:
`out/all_hunks.jsonl` (CVEfixes) 405, `out/cratesio_candidates.jsonl` 678, `out/rustsec_hunks.jsonl` + issue
hunks + Linux 205 — a raw pool of **1,288**, deduplicated by whitespace-normalised `old_snippet` (prefer
CVEfixes > RustSec > crates.io) to **835 distinct rows**. Each row inherited the frozen split of its canonical
repository; rows from new repositories stayed `unassigned` (train 458 / frozen valid 129 / sealed test 199 /
unassigned 49).

Ten batches of up to 48 rows (469 total) were adjudicated after dropping empty old/new snippets: **Y 30,
M 26, N 335, U 78**. By heuristic kind: `safe_candidate` 52 -> 30 Y / 1 M / 8 N / 13 U; `unsafe_retained` 265
-> 0 Y / 18 M / 239 N / 8 U; `unsafe_added` 152 -> 0 Y / 7 M / 88 N / 57 U. Two readings: "unsafe disappeared"
is right about 58% of the time (close to the 77% manual rate of the v0.2 `safe` pool, not good enough to label
unreviewed), and `unsafe_added` hunks are mostly `U` (57/152) — the fix touched `unsafe` code in another
function, not the warning.

## Frozen versions (v0.2 core and v0.5 expansion)

### Gate thresholds


| Gate | Threshold | If missed |
|---|---|---|
| Core positives | ≥100 | do not train; use as stress test |
| Core negatives | ≥300 | expand matched sampling before training |
| Repositories in core | ≥20 | report per-repo results only; no global claim |
| Test repositories | ≥5 | rely on external SafeNet/RustSec test |
| Auto-label precision | ≥80% | manual audit more; do not scale |
| Per-API support | ≥5 core rows | leave that API out of the headline |

### v0.2: the frozen transition core

The gate-closing run (2026-11-07, round 13) added 331 rows — 161 unreviewed CVEfixes queue rows across all
118 remaining families, plus 170 untouched crates.io/RustSec retained families — closing the two failing
gates. Eleven LLM batches of 27–29 rows were adjudicated, merged with strict id-set validation, and QC'd
for evidence quotes and Y-with-unsafe-new. One new Y claim (RUSTSEC-2021-0144 pointer cast) was demoted to
`M` on spot-check because the shown cast keeps `T: ?Sized`; the correction is in
`safeify-data/transitions/out/spotcheck_gate.json`.

Result: **607 reviewed rows** (+331), 76 vetoed, labels 104 `Y`, 166 `M`, 259 `N`, 78 `U`. Negative core
425 rows (259 `N` / 166 `M`); positive union 120 rows / 110 families. The draft then collapsed families to
435 rows (110 Y / 194 N / 131 M) across 154 canonical repositories, split 218 train / 87 valid / 130 test.
Verification changed two labels and dropped one row, giving the frozen core:

- **433 rows**: 109 Y, 193 N, 131 M; 109 positive families.
- **154 canonical repositories**; split **216 train / 87 valid / 130 test** (49.9 / 20.1 / 30.0),
  positives 54 / 22 / 33 (50/20/30).
- Valid: 22 Y + 36 N + 29 M; test: 33 Y + 39 N + 58 M.
- Binary target: `safe_replaceable` (Y = 1, M/N = 0); 109 positive / 324 negative rows.

All eight gates pass in `safeify-data/transitions/out/transitions_core_v0.2_quality.json`:

- positive families >= 100: **true** (109)
- negative rows >= 300: **true** (324)
- test rows >= 50: **true** (130)
- queue coverage >= 80%: **true** (367/458 = 80.1%)
- manual/LLM tracks reconciled: **true**
- split leakage zero: **true**
- blind spot-check binary agreement >= 85%: **true** (95.2% over 83 rows)
- blind spot-check binary kappa >= 0.60: **true** (0.818)

Queue coverage is 367/458 = 80.1%; the freeze manifest with sha256 is
`safeify-data/transitions/out/manifest_v0.2.json`. The frozen v0.2 core is
`safeify-data/transitions/out/transitions_core_v0.2.jsonl`; its corrections live in
`safeify-data/transitions/adjudication/corrections.jsonl`, applied by `rebuild_v01.py` and
`build_family_core.py`.

### v0.3: the audit expansion (not the corpus of record)

An intermediate 676-row expansion (459 train / 87 valid / 130 test, 84 train Y, 173 repositories) added 243
usable audited rows (30 Y) with valid/test held frozen. It established the recipe used by v0.5 — keep frozen
rows untouched, drop `U`, map Y→1 / M,N→0, place new-repository rows in train, cap negatives at 20 per
repository — but it did not move held-out quality, so cite v0.2 or v0.5, not 676.

### v0.5: the 962-row mechanism expansion

The frozen v0.5 corpus is the current secondary/pretraining corpus: **962 rows (745 train / 87 valid / 130
test; 373 Y rows, train Y 318)**. It is a superset built on the frozen v0.2/v0.3 base by adding audited rows
from crates.io version pairs and from mining `repos_mirror/` with `git log -p --no-merges -Gunsafe -- '*.rs'`,
keeping hunks where the deleted code has an unsafe operation and the added code does not.

| Quantity | Value |
|---|---:|
| repositories with mined rows | 569 |
| mined pairs | 17,276 |
| unique new after dedupe vs corpus/version pairs | 13,298 |
| rows after 4-per-repository cap | 1,641 |
| sampled and audited | 220 |

Four 40-row batches and three 20-row batches completed; three subagent batches were killed mid-run, so 220
of the 240 sampled rows were audited. Audit verdicts: **166 Y / 0 M / 23 N / 31 U**. The zero-M result is
expected: commit-to-commit hunks that remove unsafe rarely add a guard instead.

| Split | Rows | Y rows |
|---|---:|---:|
| train | 745 | 318 |
| valid (frozen) | 87 | 22 |
| test (sealed) | 130 | 33 |
| **total** | **962** | **373** |

Train Y growth across scale points: 84 (v0.1) -> 185 (v0.2) -> 318 (v0.3/v0.5). The valid split is the
same frozen 87 rows (22 Y); the test split is the same sealed 130 rows. v0.5 does not relabel v0.2: it
keeps the frozen rows and their labels, drops `U`, dedupes, drops rows from repositories already in
valid/test, and adds a mechanism descriptor for the added rows. The corpus is also the input to the frozen
300-row human hazard labelling (`safeify-data/transitions/out/hazard_labels.jsonl`, 962 rows).

**What "frozen" means here.** v0.2 is immutable: a changed label requires a new version, a recorded
correction, and a regenerated manifest. Split files are frozen and must pass their leakage check before
every run. v0.3/v0.5 may add rows to train only; they may not move rows into or out of the frozen
valid/test sets, and the test split stays sealed. Earlier drafts (231-row, 435-row) are superseded and
must not be cited as results.

## Label quality and agreement

After the gate-closing run, 607 reviewed rows were made up of 367 CVEfixes, 194 crates.io, 45 RustSec, 1
Rust-for-Linux, with labels 104 `Y` / 166 `M` / 259 `N` / 78 `U` and 76 vetoed; the reconciled positive
union is 120 rows / 110 families.

Blind spot-checks:

- **First verification:** two blind spot-checks plus a focused M/N re-label changed two labels and dropped
  one row, over 83 rows: binary agreement 95.2%, κ 0.818.
- **Second/third spot-check (2026-11-08):** an independent annotator relabelled a blind 36-row sample
  (12 Y / 12 M / 12 N, all sources) against the rubric, agreeing on 31/35 decidable rows (88.6%), κ 0.83
  three-class, 91.4% binary. That pass exposed the `M` boundary: 7/12 `M` agreed, and every disagreement
  was the same failure (the second annotator read a retained unsafe call as `N`, or a `Y` where unsafe
  remained).
- **Focused 24-row `M`/`N` sample:** pass A agreed on all 12 `M` rows but only 5/12 `N` rows: 70.8% raw,
  κ 0.42. Every disagreement was the "guard/restructuring vs keep" line — adding `T: Send` bounds, turning
  a function into `unsafe fn`, threading an alignment field into the same `from_raw_parts`.
- **Rubric rules 9 and 10** were added (M needs a quotable check or enforced precondition; when torn,
  choose N) and the same 24 rows were relabelled blind by a fresh annotator: 75% raw, κ 0.52. The residual
  disagreements flipped both ways (`memoffset` `field_check!` added, `rusqlite` length-bounded
  `from_raw_parts`), so the boundary is genuinely fuzzy, not just under-specified.

**Conclusion: `Y` vs not-`Y` is reproducible (95.2% binary agreement, κ 0.82 over 83 rows); `M` vs `N` is
not (κ 0.42–0.52).** That is why the corpus trains and evaluates a binary target and keeps `M` as an
annotation descriptor. The labels are semantic LLM decisions verified by two independent blind
spot-checks and one focused re-label — five corrections in total, three in the final round — with no
compile/test/Miri gate by design.

Corrections applied in v0.2 (`safeify-data/transitions/adjudication/corrections.jsonl`):

| Row | Change | Reason |
|---|---|---|
| `rustsec:RUSTSEC-2026-0300:src/skip_map/filter.rs` | `M` -> drop (`U`) | clipped to a bare `unsafe {` and an argument fragment |
| `cratesio:RUSTSEC-2020-0045:actix-utils:...:src/oneshot.rs` | `N` -> `M` | borrow/length guard added, `get_unchecked_mut` remains |
| `hunk:675:...:src/unix.rs` | `Y` -> `M` | `ptr::write` replaced but `mremap`/`from_raw_parts` remain |

## Splits

Rules: group by **repository + CVE + fix commit**, never splitting a group; prefer a **time holdout** for
the external test (recent advisories) in addition to repository grouping; `train` gets `rust_ecosystem`
train repos/CVEs + SafeNet train + synthetic; `valid` gets held-out repos/CVEs and is used for thresholds
and model selection only; `test` gets the core holdout + SafeNet test + a fresh external holdout. No
normalized-AST duplicate across all sources, and no same function, same CVE, or same repository may cross
splits; synthetic rows appear only in `train`. Whole repositories are the split unit; rows are placed
positive-first into the split with the largest positive deficit that still has row capacity.

The previous split key was `repo_name`, which differs per source: CVEfixes stores `owner_repo`, crates.io a
package name, RustSec a fix URL, so the same repository could land on both sides. `repo_identity.py` resolves
every row to `host/owner/repo`, trying in order: CVEfixes `repo_url`; RustSec fix/issue URL; current crates.io
`repository` metadata (cached in `safeify-data/transitions/out/repo_identity.json`); the historical
`Cargo.toml` in the mined version tarball; then a `pkg:`/`name:` fallback. Current crates.io metadata follows
repository moves such as `jgallagher/rusqlite` -> `rusqlite/rusqlite` and
`rust-lang-nursery/futures-rs` -> `rust-lang/futures-rs`.

- 189 source-level names collapse to **154 canonical repositories**; 30 alias groups merge, including
  `servo_rust-smallvec`/`smallvec`, `image-rs_image`/`image`, `Amanieu_parking_lot`/`lock_api`,
  `google_flatbuffers`/`flatbuffers`.
- `check_split_leakage.py` reports **0 cross-split duplicate groups** and **0 repo/commit/CVE overlap** on
  every split pair (`safeify-data/transitions/out/split_leakage.json`).
- 3 rows keep a fallback identity (`torvalds_linux`, `abox`, `atom`); none collide across sources.
- Frozen split: 216 train / 87 valid / 130 test (49.9 / 20.1 / 30.0), positives 54 / 22 / 33 (50/20/30).
  It is by whole repository, not source-stratified: every split contains CVEfixes, crates.io and RustSec
  rows, but the source mix is not forced.
- v0.5 keeps the same 87-row valid (22 Y) and sealed 130-row test; only train grows (745 rows / 318 Y).
  v0.3 and v0.5 inherit the frozen split of each row's canonical repository; new repositories join `train`.
  A 20% repo split of the current 29-CVE RQ4 set is about six CVEs — a smoke test, not a benchmark; if the
  core set misses the gates, the external SafeNet/RustSec test is the only defensible test set.

## Known limits

### One-sided models do not transfer yet

Baseline smoke test (`baseline_tfidf.py`: char TF-IDF + logistic regression on `old_snippet` only, binary
Y vs {N,M}, evaluated on `valid`; test untouched):

| Metric | Value |
|---|---:|
| Train rows / positives | 218 / 55 |
| Valid rows / positives | 87 / 22 |
| Accuracy | 0.759 |
| Majority accuracy | 0.747 |
| Precision (Y) | 0.538 |
| Recall (Y) | 0.318 |
| F1 (Y) | 0.400 |
| ROC AUC | 0.665 |
| Confusion (tn/fp/fn/tp) | 59 / 6 / 15 / 7 |

A snippet-only linear model is marginally above the majority class (+1.2 pp) with weak ranking (AUC 0.665),
so the labels carry little signal in raw hunk text: deciding replaceability needs API/safety-contract context.
This is a smoke test on 87 rows, not a model-quality claim.

First training run (`train_model.py`; snippet vs pre-fix 60-line context, char TF-IDF + logistic
regression):

| Input | CV pooled AUC | CV F1 (Y) | Valid AUC | Valid F1 (Y) |
|---|---:|---:|---:|---:|
| old snippet | 0.831 | 0.714 | 0.665 | 0.400 |
| snippet + 60-line context | 0.780 | 0.558 | 0.388 | 0.176 |

Valid AUC by source (snippet model): CVEfixes 0.635 (46 rows / 16 Y), crates.io 0.911 (33 / 3), RustSec
0.333 (8 / 3). The crates.io and RustSec numbers rest on 3 positives each and are not interpretable.

Reading: grouped CV says 0.831 AUC, but the same model drops to 0.665 on unseen repositories; a raw
60-line context window drops it to 0.388. Raw neighbouring code is mostly repository-specific noise at
this sample size. With 55 training positives across 43 repositories (54 positives over 22 of the 42
training repositories after the final row drop), no one-sided trained model is trustworthy yet. Training
is not the bottleneck; labels and positives are.

### More rows did not buy quality

The v0.3 audit added 243 usable rows (30 Y). Valid AUC moved 0.641 -> 0.624 (char TF-IDF; CV 0.868 ->
0.762), valid F1(Y) 0.444, AP flat. 95% bootstrap intervals still overlap chance (char TF-IDF AUC
0.483–0.761, AP 0.237–0.613). The highest precision reachable at *any* operating point on valid was 0.571
(v0.2) and 0.625 (v0.3): precision 0.7 is unreachable, let alone 0.8–0.9, so there is no high-precision
region to calibrate an abstaining tool against and a GPU fine-tune would buy noise, not signal.

The longer mechanism track on v0.5 lands in the same place: conditional top-1 0.591, top-3 0.864, family top-1
0.682 / top-3 0.955 on the frozen 22 valid Y rows, against a constant baseline of 0.455 / 0.500 / 0.136 / 0.636.
Fine-grained top-1 saturates near ~0.6 from the snippet alone; only the family view and top-3 keep improving.

### Label and composition limits

- **The three-class target is not reproducible.** `M`/`N` κ 0.42–0.52. Only the binary
  `safe_replaceable` target is trainable; do not report three-class accuracy or per-class `M` scores.
- **No semantic execution gate.** Compilation, tests, and Miri are not labels; a `Y` row means "a reviewed
  safe replacement exists", not "this patch works". The 82/90 `syn` result is a syntax check, not a proof.
- **Positives are small and partly duplicated.** 109 families / 109 rows: 68 manual + 41 LLM-only.
  Duplicates remain in id-map/diesel/smallvec/crates.io.
- **Negatives are concentrated.** 324 rows across 128 canonical repos, but `google/flatbuffers` alone is
  57 rows (17.6%) because its `fn` -> `unsafe fn` lint refactor produced many near-identical `N` rows. In
  the split it is 18.2% of negatives; a hunk-heavy repo can still dominate, which is why a per-repo cap is
  pending.
- **Queue coverage just passes.** 80.1% is one row over the line; 91 CVEfixes queue rows remain
  unlabelled.
- **crates.io is low-yield.** 200 advisories -> 23 `Y`; the 170 new rows came from version-pair retained
  hunks, not new positives.
- **`transitions-wide` is not a result.** The wide tier (all block-level candidates from the 350 CVEs with
  unsafe blocks) is automatic and weak: pretraining and coverage analysis only. `transitions-core` is the
  only tier that can support a headline number.
- **No trained model exists for this target.** The core is frozen and the test split is sealed; the v0.5
  expansion exists to feed a pair-level model and a different classifier, not to claim this task is solved.
- **What it cannot be used for:** three-class `Y/M/N` evaluation; a claim that a fix compiles or is
  correct; a claim that an unsafe block is irreplaceable in general (only "no replacement in this frame");
  training on `U` rows; or a headline from the wide tier.

## Artifact map

All paths are repo-relative; `out/` means `safeify-data/transitions/out/`.

| Artifact | Holds |
|---|---|
| `safeify-data/transitions/adjudication/RUBRIC.md` | the labelling rubric and rules 9/10 |
| `safeify-data/transitions/adjudication/corrections.jsonl` | the 3 v0.2 label corrections |
| `safeify-data/transitions/adjudication/gate_batches.json` | gate-closing batch manifest (161 + 170 rows) |
| `safeify-data/transitions/out/source_inventory.json` | collected source counts |
| `safeify-data/transitions/out/positive_union.jsonl` | positive union: 119 rows |
| `safeify-data/transitions/out/negative_core.jsonl` | negative core: 425 rows |
| `safeify-data/transitions/out/transitions_core_v0.2.jsonl` | **frozen v0.2 core: 433 rows** |
| `safeify-data/transitions/out/transitions_core_v0.2_quality.json` | the eight gates and label verification |
| `safeify-data/transitions/out/manifest_v0.2.json` | freeze manifest with sha256 |
| `safeify-data/transitions/out/splits_v0.2.json` | frozen 216 / 87 / 130 split |
| `safeify-data/transitions/out/split_leakage.json` | 0 duplicate groups, 0 repo/commit/CVE overlap |
| `safeify-data/transitions/out/repo_identity.json` | canonical `host/owner/repo` cache (189 -> 154) |
| `safeify-data/transitions/out/label_reliability.json` | blind spot-check agreement and kappa |
| `safeify-data/transitions/out/spotcheck_gate.json` | the gate-run Y→M correction |
| `safeify-data/transitions/out/baseline_valid.json` | valid-split baseline metrics |
| `safeify-data/transitions/out/context_v0.2.jsonl` | 60-line context feature cache |
| `safeify-data/transitions/out/train_v0.2.json` | first training run (0.831 CV / 0.665 valid / 0.388 context) |
| `safeify-data/transitions/out/transitions_core_draft.jsonl` | superseded 231-row schema/split dry run |
| `safeify-data/transitions/out/splits_draft.json` | superseded draft split |
| `safeify-data/transitions/out/transitions_core_draft_stats.json` | superseded draft counts |
| `safeify-data/transitions/out/expansion_pool_draft.jsonl` | v0.3 expansion pool (1,288 raw -> 835 distinct) |
| `safeify-data/transitions/out/expansion_pool_stats.json` | v0.3 expansion pool counts |
| `safeify-data/transitions/out/transitions_core_v0.3_draft.jsonl` | superseded 676-row v0.3 draft |
| `safeify-data/transitions/out/transitions_core_v0.3_stats.json` | v0.3 draft counts |
| `safeify-data/transitions/out/baseline_suite_v0.3.json` | v0.3 baseline suite |
| `safeify-data/transitions/out/mechanism_dataset_v05.jsonl` | **frozen v0.5 corpus: 962 rows** |
| `safeify-data/transitions/out/mechanism_dataset_v05_stats.json` | v0.5 stats (745 / 87 / 130; train Y 318) |
| `safeify-data/transitions/out/hazard_labels.jsonl` | 962-row hazard labels for the v0.5 corpus |
| `safeify-data/transitions/out/git_history_pairs.jsonl` | mined mirror pairs (31 MB, git-ignored, regenerable) |
| `safeify-data/synth/out/train_mixed.csv` | safeify-data/synth pretraining pairs (8,580 clean after the 2026-11-18 rebuild) |
| `safeify-data/synth/splits/check_train_leakage.py` | pair-corpus leakage check |
| `safeify-data/synth/splits/valid_pairs_full.csv` | 839 valid pairs, 34 both-N negatives |
| `safeify-data/synth/splits/test_pairs_full.csv` | sealed pair-test pairs |

Related project notes: `notes/README.md` (index), `notes/ml-plan.md` (how this corpus feeds the modelling
line), `notes/site-classifier.md` (the main target), `notes/hazard-classifier.md` (hazard taxonomy and
labels), `notes/fix-link-supervision.md` (how fix commits are linked to unsafe constructs).
