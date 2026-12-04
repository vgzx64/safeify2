# Safeify

Safeify is a Rust security research workspace organized around two implementation products and supporting data work.

## Products

| Area | Purpose |
|---|---|
| [`safeify-ai/`](safeify-ai/README.md) | Replaceable-unsafe judging: unsafe-region inventory, rust-analyzer evidence, Y/M/N verdicts, evaluation and retrieval exports |
| [`safeify-lint/`](safeify-lint/README.md) | Counterexamples-in-Safe-Rust analysis: semantic filesystem, process, environment and build-script lints |
| [`safeify-data/`](safeify-data/README.md) | Transition mining, CVE/RustSec provenance, synthetic data, split generation and dataset verification |
| [`experiments/gnn/`](experiments/gnn/README.md) | Experimental GNN-Coder/GNN+BERT research; not part of a product or frozen result |

`safeify-ai` consumes `safeify-lint --inventory` for its unsafe-region inventory. The two products have separate outputs: Y/M/N replaceability judgments versus deny/warn/info lint findings.

## Scope of the ML deliverable

The learned component is a **classifier of unsafe usage**, not a code generator
and not a repair pipeline:

- input: an unsafe site (snippet + the unsafe API it uses);
- output: a class label — the hazard category of the site, and/or its
  remediation class (`retain` when no safe replacement applies);
- out of scope for the model: generating replacement code, ranking candidate
  patches, and "verifying" patches. Pair-ranking and compiler/test checks
  appear in these notes only as auxiliary analyses of what the labels mean;
  they are not the deliverable and should not be built out as one.

This project has twice drifted towards "assistant that proposes a safe rewrite".
If a plan says generator, candidate fix, ranker, or compiler verification as
the model's job, it is out of scope: bring it back to classification.

## Current status

- **safeify-ai:** experimental; its fixed NIRM 3 report is superseded by no final sign-off result.
- **safeify-lint:** rust-analyzer semantic engine implemented and tested.
- **safeify-data:** transition and synthetic datasets exist; the frozen real-data split is available.
- **Pair model:** not trained (separate line; not NIRM 4); see [`notes/research/bert-pair-model.md`](notes/research/bert-pair-model.md).
- **NIRM 4** (ML warning classification for the hybrid system): not started.
- **Target decision + holdout v2 (2026-12-03):** the learned target is binary — `Y` (a safe API does the same job at this site) vs not-`Y` (`M`/`N` collapsed); the three-way Y/M/N target is not reproducible (M/N κ 0.42–0.52). Holdout v2: 228 fresh sites / 26 crates, 57 `Y`, blind binary κ 0.788. Neither current arm predicts it — the rule verdict is a constant `M` (AUC 0.493) and the fix-link ranker is anti-correlated (0.331) — so the next work is a provenance feature, not more P1 data. See [`notes/research/plan-review-v0.1.md`](notes/research/plan-review-v0.1.md) §3.7 and [`notes/research/site-verdict-v0.1.md`](notes/research/site-verdict-v0.1.md).
- **P2 origin feature (2026-12-04):** unsafe-site call arguments now carry an ownership origin (`owned`/`borrowed`/`ffi`/`alloc`/`scalar`/`null`/`unknown`) from the semantic inventory, receiver included; 117 of 215 labeled v2 sites get a known class. API identity alone predicts `Y` at 0.87 AUC (leave-one-crate-out 0.82) versus the rule verdict's 0.49, and origin resolves the families API cannot separate (`CStr::from_ptr` 4/4 owned vs 0/5 ffi; `copy_nonoverlapping` 3/3 borrowed vs 3/13 unknown). Marginal over API: +0.06 [−0.01, +0.19]. See [`notes/research/site-verdict-v0.2.md`](notes/research/site-verdict-v0.2.md).
- **P2 guard dominance (2026-12-04):** calls and derefs now report the guard kinds that dominate the site (`if <guard> { return }`, `if <guard> { ..site.. }`, `assert!`) and the depth of that stack, resolved per site instead of per function. On holdout v2 only 15 of 215 sites have a dominating guard and the feature adds nothing to the binary target (+0.005 AUC); a checked precondition supports keeping an operation behind a boundary, not replacing it. Kept for M/N triage. See [`notes/research/site-verdict-v0.3.md`](notes/research/site-verdict-v0.3.md).
- **Fix-link supervision (P1, 2026-12-03):** 448 fix-linked advisories → 66 with an unsafe-site positive; ranker v1 per-crate AUC 0.633 vs 0.581 for the hazard-rule prior (CI includes 0, G1 not met). The fresh 149-site holdout is only 7 % `Y` and its M/N axis is not reproducible (κ 0.432), which is why the target moved to binary `Y` vs not-`Y` (holdout v2). See [`notes/research/p1-fix-link-v0.1.md`](notes/research/p1-fix-link-v0.1.md).
- **Unsafe-usage classification (this line):** frozen core v0.2 (433 rows) and expanded v0.5 (962 rows, train Y 318). Hazard classifier (12 classes) is the working target: 0.696 accuracy / 0.550 macro F1 against human labels on the frozen valid split (human-supervised, 300 train labels); mechanism classifier is 0.237 macro F1 and stays a conditional second stage. Pair ranker and compiler verification are auxiliary analyses, not deliverables. See [`notes/research/hazard-classifier-v0.1.md`](notes/research/hazard-classifier-v0.1.md).

## Key documentation

- [`notes/README.md`](notes/README.md) — canonical notes index
- [`notes/nirm3/report.md`](notes/nirm3/report.md) — historical NIRM 3 supervisor report draft
- [`notes/nirm3/results.md`](notes/nirm3/results.md) — NIRM 3 result protocol and caveats
- [`notes/research/counterexamples.md`](notes/research/counterexamples.md) — Safe-Rust counterexample design
- [`notes/research/engine.md`](notes/research/engine.md) — semantic engine documentation
- [`notes/research/bert-pair-model.md`](notes/research/bert-pair-model.md) — planned pair-model work
- [`notes/research/pair-dataset.md`](notes/research/pair-dataset.md) — pair-classification dataset: sources, construction gates, final sizes
- [`notes/research/classification-v0.1.md`](notes/research/historical/classification-v0.1.md) — classifier view: binary/family/mechanism targets, label reliability, hazard-category proposal
- [`notes/research/hazard-classifier-v0.1.md`](notes/research/hazard-classifier-v0.1.md) — hazard taxonomy, label agreement, hazard classifier results
- [`papers/my_dissertation_plan.md`](papers/my_dissertation_plan.md) — formal milestones

## Shared inputs

- `vendors/SafeNet/` — upstream corpus and knowledge base
- `vendors/rust-analyzer/` — pinned semantic-analysis implementation
- `rust_ecosystem` — host-specific research checkout/symlink
- `.tools/` — generated rust-analyzer and Cargo tooling

## Ground rules

- Do not present synthetic-only measurements as real held-out results.
- Verify frozen splits before model or evaluation runs.
- Keep product code separate from experiments.
- Keep historical reports and superseded runs in dated artifacts or archives; never present them as current.
