# Notes

Working notes for the dissertation. Every file here answers one question and
is meant to be readable without project history; ambiguous vocabulary is
defined in [glossary.md](glossary.md).

## Status legend

- **Active** — current source of truth; update it when the underlying work changes.
- **Frozen** — a result or dataset that must not change; new work goes in a new note.
- **Dormant** — kept for the record and for the data it froze; not being pursued.
- **Provisional** — produced before a freeze/commit; must be re-run before being treated as a result.

## Read in this order

1. [glossary.md](glossary.md) — what `Y`/`M`/`N`, P1/P2, holdout v1/v2 and the
   gates mean.
2. [ml-plan.md](ml-plan.md) — the learned deliverable, target decision, phases,
   gates, parked directions.
3. [hazard-classifier.md](hazard-classifier.md) — the current NIRM 4 target:
   the hazard/safety-property class of an unsafe site, and what predicts it.
4. Then the supporting note for whatever you are touching.

## Notes index

| Note | Status | The question it answers |
|---|---|---|
| [glossary.md](glossary.md) | Active | What do the project's terms and stage names mean? |
| [ml-plan.md](ml-plan.md) | Active | What is the learned deliverable, what is the target, what counts as success? |
| [site-classifier.md](site-classifier.md) | Frozen (negative result) | Is `Y` vs not-`Y` measurable, which features predict it, and why was the line closed? |
| [transition-corpus.md](transition-corpus.md) | Frozen | How was the unsafe→safe transition corpus built and what may it be used for? |
| [hazard-classifier.md](hazard-classifier.md) | Active (NIRM 4 core) | What is the 12-class hazard target, how reliable are its labels, what does static-analysis evidence add, and how well does it classify? |
| [fix-link-supervision.md](fix-link-supervision.md) | Active | Does "this construct was touched by a fix" supervise the site verdict? (No.) |
| [semantic-engine.md](semantic-engine.md) | Active | How does the `rust-analyzer` inventory work, and what does it not implement? |
| [counterexample-lints.md](counterexample-lints.md) | Active | Which safe-Rust counterexample lints exist, with what provenance and limits? |
| [pair-model.md](pair-model.md) | Dormant | What was the SafeNet-style pair model, which data did it freeze, and why is it not the deliverable? |

## Conventions

- One fact lives in one note; other notes link to it.
- Put a status/date line at the top when a note can go stale.
- Use repository-relative artifact paths, not `/tmp`.
- Do not present synthetic-only measurements as results.
- Keep the formal task and deadlines in
  [papers/my_dissertation_plan.md](../papers/my_dissertation_plan.md); notes may
  quote them but must not silently re-scope them.
- Historical notes are deleted from the working tree and preserved in git
  history; a note that must stay cited moves into a current note first.

## Scope of the learned model

The learned deliverable is a **classifier of unsafe usage** (classify a site's
hazard category and/or its replaceability; `retain` when no replacement
applies). It is not a code generator, not a patch ranker, and not a
compiler-verification pipeline. The pair-model and fix-link notes analyse
labels and candidates; they are not the product.

## Project layout

- [`safeify-ai/`](../safeify-ai/README.md) — replaceability judgments
- [`safeify-lint/`](../safeify-lint/README.md) — safe-Rust counterexample lints
- [`safeify-data/`](../safeify-data/README.md) — mining and dataset work
- [`experiments/gnn/`](../experiments/gnn/README.md) — non-production GNN experiment
