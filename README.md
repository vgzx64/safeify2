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
- **NIRM 4 (active, re-scoped 2026-12-17):** the deliverable is a classifier of
  unsafe sites; the target is the **hazard / safety-property class** of the
  site (12-class frozen taxonomy; primary metric the 10 determinable classes).
  The binary `Y` replaceability target was closed as a negative result: API
  identity alone carries the signal (0.869 grouped AUC), the independent sample
  is 218 distinct snippets / 40 distinct `Y`, and frozen-encoder, two-head,
  guard and fix-link additions are inside noise. See
  [`notes/ml-plan.md`](notes/ml-plan.md) §3.8 and
  [`notes/site-classifier.md`](notes/site-classifier.md).
- **Hazard study v0.2 (2026-12-17):** joined `safeify-lint` inventory evidence
  (argument/receiver origins, guards, region, function; 584/745 train and
  77/87 valid rows matched) to the snippet text; LR / RF / HGB, ablations,
  grouped CV, paired crate-clustered CIs. Text-only LR is best at **0.772
  accuracy / 0.593 macro-F1** on the 10-class annotation valid set (n=79);
  the rule labeller is 0.772 / 0.650; engine evidence and RF/GB add nothing
  measurable. See [`notes/hazard-classifier.md`](notes/hazard-classifier.md).
- **Annotation labels are AI-produced:** every annotation file in this
  repository was written by the assistant in-session, not by a human
  annotator. A student-labelled blind hazard test set is the remaining
  prerequisite before any human-accuracy claim.
- **Fix-link supervision:** linking fix commits to unsafe constructs does not
  transfer to the site target (ranker AUC 0.33 vs 0.49 rule); reported as a
  negative result. See [`notes/fix-link-supervision.md`](notes/fix-link-supervision.md).
- **Encoder model v0.1 (2026-12-05, closed):** the first model on the combined
  358-site sample — frozen ModernBERT + a shared trunk with a `Y` head and an
  auxiliary hazard head. It matches the engine-feature baseline (0.828 vs
  0.834 AUC, CI includes 0) and improves calibration (ECE 0.113 vs 0.160);
  the frozen encoder adds no ranking power at 67 positives. Kept as part of
  the closed `Y` negative result. See [`notes/site-classifier.md`](notes/site-classifier.md) §8.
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
