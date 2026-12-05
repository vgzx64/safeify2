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

- **safeify-lint:** `rust-analyzer` semantic engine implemented and tested; it
  emits the unsafe-site inventory the ML line consumes.
- **safeify-ai:** rule-based replaceability detector from NIRM 3; it is the
  baseline the learned classifier has to beat, not the takeaway.
- **safeify-data:** frozen transition corpora (v0.2: 433 rows; v0.5: 962 rows,
  318 train `Y`) and the frozen site holdouts.
- **NIRM 4 (active):** the deliverable is a classifier of unsafe sites, target
  binary — `Y` = a safe `std`/`core` API does the same job here vs not-`Y`
  (`M`/`N` collapsed, `U` excluded). The rule verdict does not predict `Y`
  (AUC 0.49); API identity plus argument origin does (0.87 API-only, 0.92 with
  origin on holdout v2), but the marginal over API is inconclusive
  (+0.06 [−0.01, +0.19]). See [`notes/site-classifier.md`](notes/site-classifier.md).
- **Fix-link supervision:** linking fix commits to unsafe constructs does not
  transfer to the site target (ranker AUC 0.33 vs 0.49 rule); reported as a
  negative result. See [`notes/fix-link-supervision.md`](notes/fix-link-supervision.md).
- **Encoder model v0.1 (2026-12-05):** the first model on the combined 358-site
  sample — frozen ModernBERT + a shared trunk with a `Y` head and an auxiliary
  hazard head. It matches the engine-feature baseline (0.828 vs 0.834 AUC, CI
  includes 0) and improves calibration (ECE 0.113 vs 0.160); the frozen encoder
  adds no ranking power at 67 positives. See [`notes/site-classifier.md`](notes/site-classifier.md) §8.
- **Hazard target:** the 12-class hazard taxonomy is frozen and classifiable
  (0.696 accuracy / 0.550 macro-F1 against human labels); it is a second head,
  not the main target. See [`notes/hazard-classifier.md`](notes/hazard-classifier.md).
- **Pair model:** dormant line, frozen data, model never trained; not the
  deliverable. See [`notes/pair-model.md`](notes/pair-model.md).

## Key documentation

- [`notes/README.md`](notes/README.md) — notes index and reading order
- [`notes/glossary.md`](notes/glossary.md) — terms, stage names, label definitions
- [`notes/ml-plan.md`](notes/ml-plan.md) — governing ML plan, decisions, gates
- [`notes/site-classifier.md`](notes/site-classifier.md) — the current target and its evidence
- [`notes/semantic-engine.md`](notes/semantic-engine.md) — semantic engine documentation
- [`notes/counterexample-lints.md`](notes/counterexample-lints.md) — safe-Rust counterexample design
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
