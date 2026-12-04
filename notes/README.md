# Notes

Working notes for the dissertation and the SafeNet experiments.

## Status legend

- **Active** — current source of truth; update it when the underlying work changes.
- **Historical / archived** — retained for provenance only; do not cite as current.
- **Provisional** — produced before a freeze/commit; must be re-run before being
  treated as a result.
- **Draft** — a proposed design; not a protocol until its freeze gates are met.
- **Planned** — an agreed next step or approach; no implementation/results yet.

## Notes index

### Current notes (active, frozen, draft, provisional, planned)

| Note | Status | Scope |
|---|---|---|
| [nirm3/README.md](nirm3/README.md) | Active | NIRM 3 scope, Definition of Done, readiness blockers, next actions |
| [nirm3/report.md](nirm3/report.md) | Draft | Supervisor report: scope, protocol, 2026-11-18 post-fix results, safety claim, NIRM 4 handoff |
| [nirm3/signoff-request.md](nirm3/signoff-request.md) | Draft | Three decisions requested from the supervisor (re-scope, test reuse, DoD #3 substitution) |
| [nirm3/results.md](nirm3/results.md) | Provisional | Frozen-split protocol, 2026-11-18 post-fix rerun, per-class/CIs, superseded history, limitations |
| [research/counterexamples.md](research/counterexamples.md) | Active | Safe-Rust counterexample lints (ASEW '24): rules, provenance lattice, threat model, corpus pilot, limitations |
| [research/engine.md](research/engine.md) | Active | Semantic engine: rust-analyzer as a library, resolved rules, interprocedural summaries, parity migration |
| [research/bert-pair-model.md](research/bert-pair-model.md) | Planned | Pair model (BERT/retrieval line; not NIRM 4): state, frozen-BERT cache plan, gates |
| [research/pair-dataset.md](research/pair-dataset.md) | Active | Pair dataset (separate line; not NIRM 4): sources, construction gates, frozen split, final sizes |
| [research/research-vectors.md](research/research-vectors.md) | Active | Research directions beyond the SafeNet baseline |
| [research/synthetic-data-theory.md](research/synthetic-data-theory.md) | Active | Why and how to build synthetic data without a circular evaluation |
| [research/transition-dataset.md](research/transition-dataset.md) | Active | Classification/retrieval dataset plan; `transitions-core` v0.2 frozen |
| [research/transition-dataset-pilot.md](research/transition-dataset-pilot.md) | Frozen | v0.2 frozen: 433 rows; 8 gates pass; leakage 0; binary target verified (kappa 0.82); M/N not reproducible; one-sided model does not transfer |
| [research/hazard-classifier-v0.1.md](research/hazard-classifier-v0.1.md) | Active | Hazard taxonomy (12 classes), rule labels, blind human agreement, hazard classifier (0.696 acc / 0.550 macro F1, human-supervised) |
| [research/plan-review-v0.1.md](research/plan-review-v0.1.md) | Active | Review of the Nov 2026 ML plan: unit = unsafe-site verdicts, five corrections, amended Phase 0/1 and restated gates |
| [research/p1-fix-link-v0.1.md](research/p1-fix-link-v0.1.md) | Active | P1 fix-commit linkage (448 links, 66 with positives), ranker v1 (AUC 0.633, G1 not met), fresh 149-site holdout, label reliability κ 0.432 |
| [research/site-verdict-v0.1.md](research/site-verdict-v0.1.md) | Active | Binary `Y` vs not-`Y` target: 228 fresh sites (57 `Y`), blind κ 0.788; rule verdict AUC 0.493, fix-link ranker 0.331 — no transfer |
| [research/site-verdict-v0.2.md](research/site-verdict-v0.2.md) | Active | P2 origin feature (owned/borrowed/ffi/alloc/scalar/null/unknown): API-only AUC 0.87 (LOCO 0.82) vs rule 0.49; origin resolves within-family confusion, marginal +0.06 [−0.01, +0.19] |
| [research/site-verdict-v0.3.md](research/site-verdict-v0.3.md) | Active | P2 guard-dominance depth: 15/215 sites with a dominating guard; no signal on the binary target (+0.005 AUC), kept for M/N triage; limits and next steps |

### Historical notes (provenance only; do not cite as current)

| Note | Status | Scope |
|---|---|---|
| [research/gnn-coder-evaluation.md](research/historical/gnn-coder-evaluation.md) | Historical | 2026-09-22 evaluation of GNN-Coder as a research candidate |
| [research/transition-expansion-v0.3.md](research/historical/transition-expansion-v0.3.md) | Historical | v0.3 draft: 469 audited expansion rows; held-out AUC flat; no high-precision operating point |
| [research/mechanism-model-v0.1.md](research/historical/mechanism-model-v0.1.md) | Historical | Mechanism taxonomy + first mechanism classifier (139 Y; conditional top-1 0.455) |
| [research/mechanism-model-v0.2.md](research/historical/mechanism-model-v0.2.md) | Historical | Version-history scale-up (train Y 84 -> 185; conditional top-1 0.636) |
| [research/mechanism-model-v0.3.md](research/historical/mechanism-model-v0.3.md) | Historical | rust_ecosystem git-mirror scale-up (train Y 318; fine top-1 saturates, family improves) |
| [research/abstention-v0.1.md](research/historical/abstention-v0.1.md) | Historical | Precision-first abstention: best valid suggestion precision 0.545 vs target 0.80 |
| [research/pair-ranker-v0.1.md](research/historical/pair-ranker-v0.1.md) | Historical | Auxiliary pair-ranker analysis: hard-negative AUC 0.97 but signal is shallow; near-miss at chance. Not the deliverable |
| [research/classification-v0.1.md](research/historical/classification-v0.1.md) | Historical | Classifier view (binary/family/mechanism), blind label reliability, hazard-category target proposal |

## Historical material

Historical snapshots live in [`research/historical/`](research/historical/); git history preserves them too. They are listed in the table above and are retained for provenance only — do not cite them as current.

## Scope of the learned model

The learned deliverable is a **classifier of unsafe usage** (classify a site's
hazard category and/or remediation class; `retain` when none applies). It is
not a code generator, not a patch ranker, and not a compiler-verification
pipeline. Notes that framed the model as a repair assistant are historical:
[abstention-v0.1.md](research/historical/abstention-v0.1.md) and
[pair-ranker-v0.1.md](research/historical/pair-ranker-v0.1.md) are auxiliary analyses of
labels and candidates, not the product.

## Conventions

- One fact lives in one canonical note; other notes link to it.
- Put a status/date line at the top when a note can go stale.
- Use repository-relative artifact paths, not `/tmp`.
- Do not present synthetic-only measurements as results.
- Keep the formal task and deadlines in
  [papers/my_dissertation_plan.md](../papers/my_dissertation_plan.md); notes may
  quote them but must not silently re-scope them.

## Project layout

- [`safeify-ai/`](../safeify-ai/README.md) — replaceability judgments
- [`safeify-lint/`](../safeify-lint/README.md) — safe-Rust counterexample lints
- [`safeify-data/`](../safeify-data/README.md) — mining and dataset work
- [`experiments/gnn/`](../experiments/gnn/README.md) — non-production GNN experiment
