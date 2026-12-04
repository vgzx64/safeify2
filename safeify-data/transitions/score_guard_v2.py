"""Measure guard-dominance depth (P2's second named feature) on holdout v2.

A dominating guard is a check whose scope encloses the unsafe site and whose
failure exits before it: `if <guard> { return }`, `if <guard> { ..site.. }`, or
an `assert!` statement (see `safeify-lint/src/inventory.rs` `guard_events`).
It is resolved, per-site evidence — the function-level guards in `FnContext`
only say a check exists *somewhere* in the function.

Inputs: the detect report built by `score_origin_v2.py --stage all`
(`.cache/holdout_v2/origin/detect.json`) and the same pool/labels it uses.
Writes `out/holdout_v2_guard.{json,md}`.

Features per site: counts of dominating guard kinds + capped depth + has_guard.
Models (repo-grouped 5-fold OOF, crate bootstrap):
  api + origin            (baseline from the previous feature)
  api + origin + guard
  guard only
"""

from __future__ import annotations

import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from scipy.sparse import csr_matrix, hstack

from score_origin_v2 import (auc_ci, load_rows, loco_auc, matrix,
                             oof_auc, paired_ci)

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
GUARD_KINDS = ["null_check", "len_cap", "assert", "overflow_math",
               "with_capacity", "matches_macro"]
MAX_DEPTH = 4


def guard_matrix(rows: list[dict]):
    cols = len(GUARD_KINDS) + 2  # + has_guard, + depth
    out = np.zeros((len(rows), cols))
    for i, r in enumerate(rows):
        counts = Counter(r["guards"])
        for j, kind in enumerate(GUARD_KINDS):
            out[i, j] = counts.get(kind, 0)
        out[i, len(GUARD_KINDS)] = 1.0 if r["guards"] else 0.0
        out[i, len(GUARD_KINDS) + 1] = min(r["guard_depth"], MAX_DEPTH) / MAX_DEPTH
    return csr_matrix(out)


def main() -> int:
    rows = [r for r in load_rows() if r["label"] != "U"]
    y = np.array([1 if r["label"] == "Y" else 0 for r in rows])

    guarded = [r for r in rows if r["guards"]]
    by_kind = Counter(k for r in rows for k in set(r["guards"]))
    by_api_guarded = defaultdict(lambda: {"n": 0, "guarded": 0})
    for r in rows:
        cell = by_api_guarded[r["api_family"]]
        cell["n"] += 1
        cell["guarded"] += 1 if r["guards"] else 0

    per_kind = {}
    for kind in GUARD_KINDS:
        site = [r for r in rows if kind in r["guards"]]
        if site:
            per_kind[kind] = {"n": len(site),
                              "Y": sum(1 for r in site if r["label"] == "Y")}

    X_base = matrix(rows, use_origin=True, use_api=True)
    X_guard = guard_matrix(rows)
    X_both = hstack([X_base, X_guard]).tocsr()
    scores = {
        "api_plus_origin": oof_auc(rows, X_base, y),
        "api_plus_origin_plus_guard": oof_auc(rows, X_both, y),
        "guard_only": oof_auc(rows, X_guard, y),
        "api_plus_origin_plus_guard_loco": loco_auc(rows, X_both, y),
    }
    aucs = {name: auc_ci(rows, s, y) for name, s in scores.items()}
    diff = paired_ci(rows, scores["api_plus_origin"],
                     scores["api_plus_origin_plus_guard"], y)

    fn_guarded = [r for r in rows if r["fn_guards"]]
    results = {
        "sites": len(rows),
        "crates": len({r["repo"] for r in rows}),
        "Y": int(y.sum()),
        "coverage": {
            "with_dominating_guard": len(guarded),
            "guard_depth_counts": dict(Counter(r["guard_depth"] for r in rows)),
        },
        "kind_counts": dict(by_kind),
        "per_kind": per_kind,
        "y_rate_by_guard": {
            "guarded": {"n": len(guarded),
                        "Y": sum(1 for r in guarded if r["label"] == "Y")},
            "unguarded": {"n": len(rows) - len(guarded),
                          "Y": sum(1 for r in rows if not r["guards"]
                                   and r["label"] == "Y")},
        },
        "fn_level_guard": {
            "n": len(fn_guarded),
            "Y": sum(1 for r in fn_guarded if r["label"] == "Y"),
        },
        "per_api_guard_coverage": {api: dict(c) for api, c in
                                   sorted(by_api_guarded.items())},
        "model": {name: {"auc": a[0], "ci95": [a[1], a[2]]}
                  for name, a in aucs.items()},
        "guard_minus_no_guard": {"mean": diff[0], "ci95": [diff[1], diff[2]]},
        "protocol": "repo-grouped 5-fold OOF, crate bootstrap; labels without U",
    }
    (OUT / "holdout_v2_guard.json").write_text(json.dumps(results, indent=1))

    lines = ["# P2 guard-dominance depth on holdout v2", "",
             f"{results['sites']} sites · {results['crates']} crates · "
             f"{results['Y']} `Y` · labels without `U`", "",
             f"Dominating guard on **{len(guarded)} of {len(rows)}** sites; "
             f"depth distribution {results['coverage']['guard_depth_counts']}.", "",
             "## Guard kinds", "",
             "| kind | sites | Y |", "|---|---:|---:|"]
    for kind, got in sorted(per_kind.items(), key=lambda kv: -kv[1]["n"]):
        lines.append(f"| {kind} | {got['n']} | {got['Y']} |")
    gy, gu = results["y_rate_by_guard"]["guarded"], results["y_rate_by_guard"]["unguarded"]
    fg = results["fn_level_guard"]
    lines += ["", "| site | sites | Y | rate |", "|---|---:|---:|---:|",
              f"| dominating guard | {gy['n']} | {gy['Y']} | {gy['Y'] / max(1, gy['n']):.1%} |",
              f"| no dominating guard | {gu['n']} | {gu['Y']} | {gu['Y'] / max(1, gu['n']):.1%} |",
              f"| guard anywhere in the function (old summary) | {fg['n']} | {fg['Y']} | {fg['Y'] / max(1, fg['n']):.1%} |",
              "", "## Model (repo-grouped OOF AUC)", "",
              "| features | AUC [95 % crate boot CI] |", "|---|---|"]
    for name, got in results["model"].items():
        lines.append(f"| {name} | {got['auc']:.3f} "
                     f"[{got['ci95'][0]:.3f}, {got['ci95'][1]:.3f}] |")
    d = results["guard_minus_no_guard"]

    def fmt(x: float) -> str:
        return f"{0.0 if abs(x) < 5e-4 else x:+.3f}"

    lines += ["", f"Guard minus no guard: **{fmt(d['mean'])} "
              f"[{fmt(d['ci95'][0])}, {fmt(d['ci95'][1])}]**.", "",
              "Guards answer a different question than replacement: a checked",
              "precondition supports `retain behind a wrapper`, not `safe API does",
              "the same job`. The interval, not the point, is the result."]
    (OUT / "holdout_v2_guard.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: results[k] for k in
                      ("sites", "crates", "Y", "coverage", "kind_counts",
                       "y_rate_by_guard", "model", "guard_minus_no_guard")},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
