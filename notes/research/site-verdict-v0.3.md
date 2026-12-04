# Guard-dominance depth — v0.3 (2026-12-04)

> **Status: Active.** P2's second named feature, implemented in the semantic
> inventory and measured on the frozen binary holdout. It is a negative result
> for the binary target: guards are rare in the sample (15 of 215 sites) and add
> nothing to the model (Δ AUC +0.005). The feature is kept because it answers a
> different question — whether the operation's *precondition* is checked before
> the site — which belongs to triage, not to replaceability.

Governing notes: [site-verdict-v0.1.md](site-verdict-v0.1.md) (sample and
labels), [site-verdict-v0.2.md](site-verdict-v0.2.md) (origin feature),
[plan-review-v0.1.md](plan-review-v0.1.md) §3.7 and §5.

## 1. What was added (engine)

`safeify-lint --inventory` now reports, per call and per deref,
`guards_dominating` and `guard_depth`. A check *dominates* a site when its scope
encloses the site and its failure exits before the site:

| form | dominates |
|---|---|
| `if <guard> { return/panic!/break!/continue!; }` | the rest of the enclosing block |
| `if <guard> { ..site.. }` | the then-branch |
| `assert!(..)` / `assert_eq!(..)` statements | the rest of the enclosing block |

`<guard>` is a condition containing a resolved guard call (`is_null`, `len`,
`capacity`, `checked_*`, `with_capacity`, …), the same classification the
function-level summary uses. The difference is *coverage*: `FnContext.guards`
says a check exists somewhere in the function; `guards_dominating` says it
covers the site. `guard_depth` is the number of dominating guard scopes.

Negated conditions (`if !p.is_null() { return }` establishes the opposite) and
conditions containing `&&`/`||` (one conjunct does not establish the other) are
skipped rather than guessed. Statement-level detection also handles tail
expressions, so `if .. { .. }` as the last statement of a block is not lost.
Covered by `safeify-lint/fixtures/guard_snippet.rs` (8 cases: early-return,
nested depth 2, assert, positive branch, check after the site, inverted, chained,
unguarded); all 12 engine tests pass.

## 2. Coverage on the frozen sample

215 labeled v2 sites (`U` excluded), 26 crates, 57 `Y`:

| scope | sites |
|---|---:|
| dominating guard | **15** |
| … `assert` | 11 |
| … `len_cap` | 3 |
| … `null_check` | 1 |
| guard anywhere in the function (the old summary) | 54 |
| no dominating guard | 200 |

Only depth 1 occurs; no site in the sample has two dominating guards. The
sample is FFI- and snippet-heavy, so most sites sit in functions with no earlier
check on the relevant value — the 54 function-level guards are mostly on other
values, negated, or after the site.

## 3. Result on the binary target

| site | sites | `Y` | `Y` rate |
|---|---:|---:|---:|
| dominating guard | 15 | 3 | 20.0 % |
| no dominating guard | 200 | 54 | 27.0 % |
| guard anywhere in the function | 54 | 10 | 18.5 % |

Guard kinds: `len_cap` 3/3 `Y` (the small, sensible cluster), `assert` 0/11,
`null_check` 0/1.

| features | AUC [95 % crate boot CI] |
|---|---:|
| API + origin | 0.922 [0.814, 0.978] |
| API + origin + guard | 0.926 [0.822, 0.979] |
| guard only | 0.625 [0.504, 0.777] |
| API + origin + guard (leave-one-crate-out) | 0.916 [0.803, 0.974] |

Guard minus no guard: **+0.005 [−0.000, +0.016]** — no measurable signal.

## 4. Interpretation

This is the result the feature semantics predict. `Y` asks "does a safe
`std`/`core` API do the same job at this site?"; a dominating guard says "the
precondition was checked before the call". A checked precondition supports
**keeping** the unsafe operation behind a boundary (the `M` descriptor we folded
into not-`Y`), not replacing it with a safe API. The two questions are
orthogonal, so the guard block does not move `Y`.

Keep the feature anyway:

1. it is the natural evidence for the **M/triage** axis, which was dropped from
   the target only because its labels are not reproducible (κ 0.42–0.52); if a
   triage protocol is ever added, this is the first feature to use;
2. it is cheap (resolved, already in the inventory) and costs the classifier two
   near-zero coefficients when it is useless;
3. the negative result itself is reportable: guard presence is not evidence of
   replaceability, which the plan's feature list assumed.

## 5. Limits

- **Coverage.** 15 sites is too few to estimate the effect; the interval spans
  0.0–0.02, i.e. "no effect" at this sample size.
- **Under-detection.** Guards are attributed only when the condition contains a
  resolved guard *call*. `let n = v.len(); if i >= n { return }` is not seen
  (the predicate is a variable), and a guard on a different value is attributed
  to the site even when the site's own argument is unchecked. A `prov`-style
  one-level evaluation of the predicate (the machinery exists for the safe-code
  lints) would close the first gap; linking the guard to the site's argument
  would close the second.
- **Negation and boolean chains are skipped** by construction, not because they
  cannot be handled: `if p.is_null() || q.is_null() { return }` establishes both
  non-null and could be added safely; the cost was not worth it before the
  feature showed signal.

## 6. Next steps

1. **Site classifier** on the frozen v1+v2 labels with API + origin (guards
   reserved for triage), repo-grouped CV and risk-coverage against the rule arm
   (G1/G2). This is the deliverable's first real model; the API-only level
   (0.87) says it has signal to work with.
2. Interprocedural depth is the third named P2 feature; it is only worth
   building if the classifier shows the residual errors are about caller/callee
   contracts (the `ptr::deref` and unknown-origin sites).
3. Keep `M`/`N` dropped until a triage protocol exists.

## Artifacts

- `safeify-lint/src/inventory.rs` (`guard_events`, `statement_block`,
  `predicate_kinds`), `safeify-lint/fixtures/guard_snippet.rs`,
  `safeify-lint/tests/inventory.rs` (4 inventory tests, 12 engine tests total)
- `safeify-ai/semantic_inventory.py`, `safeify-ai/detect.py` —
  `guards_dominating`, `guard_depth` in the JSON report
- `safeify-data/transitions/score_guard_v2.py` → `out/holdout_v2_guard.{json,md}`
- detection cache: `.cache/holdout_v2/origin/detect.json` (regenerable,
  git-ignored)
