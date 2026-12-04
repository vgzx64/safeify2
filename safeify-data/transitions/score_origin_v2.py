"""Measure the P2 origin feature on the frozen binary holdout (pool v2).

Stage `detect` re-runs `detect.py --no-lsp` over the 351 v2 source files with
the rebuilt engine, so every sink carries `arg_origins` (see
`safeify-lint/src/origin.rs`). Chunks are cached under
`.cache/holdout_v2/origin/chunks`, so a killed run resumes.

Stage `report` joins the pool rows, the blind labels and the new origins and
writes `out/holdout_v2_origin.{json,md}`:

  * coverage: how many sites get a known origin at all;
  * per-API origin distribution and the `Y` rate per origin;
  * a first feasibility model: API one-hot vs API + origin composition, with
    repository-grouped 5-fold CV and a crate bootstrap over the out-of-fold
    predictions. This is a measurement of the feature, not the deliverable
    model: 228 sites / 26 crates is small and the interval is the point.

Usage:
    python score_origin_v2.py --stage all
    python score_origin_v2.py --stage report      # reuse the detect cache
"""

from __future__ import annotations

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import StratifiedGroupKFold
from scipy.sparse import csr_matrix, hstack

import make_holdout_pool as pool_mod
from holdout_eval import load_labels

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
CACHE = ROOT / ".cache/holdout_v2"
ORIGIN_DIR = CACHE / "origin"
ADJ = HERE / "adjudication/holdout_v2"
CLASSES = ["owned", "borrowed", "ffi", "alloc", "scalar", "null", "unknown"]
KNOWN = set(CLASSES) - {"unknown"}
N_BOOT = 2000
SEED = 0


def detect(files: list[Path], report: Path, jobs: int) -> None:
    if report.exists() and report.stat().st_size > 0:
        print(f"detect cache exists: {report}", flush=True)
        return
    pool_mod.run_detect(files, report, jobs=jobs)


def origins_of(report: Path) -> dict[str, dict]:
    """id -> {"recv", "args", "guards", "depth"} (origin and guard evidence)."""
    out: dict[str, dict] = {}
    for rep in json.loads(report.read_text())["reports"]:
        parts = Path(rep["file"]).parts
        if "src" not in parts:
            continue
        i = parts.index("src")
        repo, rel = parts[i + 1], "/".join(parts[i + 2:])
        for s in rep["sinks"]:
            out[f"{repo}:{rel}:{s['line']}"] = {
                "recv": s.get("recv_origin"),
                "args": list(s.get("arg_origins") or []),
                "guards": list(s.get("guards_dominating") or []),
                "depth": int(s.get("guard_depth") or 0),
                "fn_guards": list((s.get("fn") or {}).get("guards") or []),
            }
    return out


def load_rows() -> list[dict]:
    pool = [json.loads(x) for x in (OUT / "holdout_pool_v2.jsonl").open() if x.strip()]
    labels: dict[str, str] = {}
    for f in sorted(ADJ.glob("labels_0*.jsonl")):
        if f.stem.endswith("_second"):
            continue
        labels.update(load_labels(f))
    origin = origins_of(ORIGIN_DIR / "detect.json")
    rows = []
    for r in pool:
        lab = labels.get(r["id"])
        if lab is None:
            continue
        got = origin.get(r["id"]) or {"recv": None, "args": [], "guards": [],
                                     "depth": 0, "fn_guards": []}
        # Method receivers are the value the method acts on; count them as
        # argument 0, as Rust does for `self`.
        combined = ([got["recv"]] if got["recv"] else []) + got["args"]
        r = dict(r, label=lab, origins=combined, recv_origin=got["recv"],
                 guards=got["guards"], guard_depth=got["depth"],
                 fn_guards=got["fn_guards"])
        rows.append(r)
    return rows


def matrix(rows: list[dict], use_origin: bool, use_api: bool):
    if use_api:
        apis = sorted({r["api_family"] for r in rows})
        index = {a: i for i, a in enumerate(apis)}
        api = np.zeros((len(rows), len(apis)))
        for i, r in enumerate(rows):
            api[i, index[r["api_family"]]] = 1.0
        blocks = [csr_matrix(api)]
    else:
        blocks = []
    if use_origin:
        comp = np.zeros((len(rows), len(CLASSES) + 1))
        for i, r in enumerate(rows):
            c = Counter(r["origins"])
            n = max(1, len(r["origins"]))
            for j, name in enumerate(CLASSES):
                comp[i, j] = c.get(name, 0) / n
            comp[i, len(CLASSES)] = min(len(r["origins"]), 4) / 4
        blocks.append(csr_matrix(comp))
    return hstack(blocks).tocsr() if len(blocks) > 1 else blocks[0]


def oof_auc(rows: list[dict], X, y: np.ndarray) -> np.ndarray:
    """Repository-grouped OOF probabilities (crates are the unit of variation)."""
    groups = np.array([r["repo"] for r in rows])
    oof = np.zeros(len(rows))
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    for train, test in cv.split(X, y, groups):
        clf = LogisticRegression(max_iter=2000, class_weight="balanced",
                                 random_state=SEED)
        clf.fit(X[train], y[train])
        oof[test] = clf.predict_proba(X[test])[:, 1]
    return oof


def loco_auc(rows: list[dict], X, y: np.ndarray) -> np.ndarray:
    """Leave-one-crate-out predictions: the strictest generalisation check."""
    groups = np.array([r["repo"] for r in rows])
    oof = np.zeros(len(rows))
    for crate in sorted(set(groups)):
        train = groups != crate
        test = ~train
        if len(set(y[train])) < 2 or not test.any():
            oof[test] = float(y[train].mean()) if train.any() else float(y.mean())
            continue
        clf = LogisticRegression(max_iter=2000, class_weight="balanced",
                                 random_state=SEED)
        clf.fit(X[train], y[train])
        oof[test] = clf.predict_proba(X[test])[:, 1]
    return oof


def auc_ci(rows, scores, y, seed=SEED):
    point = roc_auc_score(y, scores)
    clusters = sorted({r["repo"] for r in rows})
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["repo"]].append(i)
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(clusters, size=len(clusters), replace=True)
        idx = [i for c in pick for i in by[c]]
        ys = y[idx]
        if 0 < ys.sum() < len(ys):
            boots.append(roc_auc_score(ys, scores[idx]))
    lo, hi = np.percentile(boots, [2.5, 97.5]) if boots else (np.nan, np.nan)
    return float(point), float(lo), float(hi)


def paired_ci(rows, a, b, y, seed=SEED):
    """Crate-bootstrap interval for AUC(b) - AUC(a)."""
    clusters = sorted({r["repo"] for r in rows})
    by = defaultdict(list)
    for i, r in enumerate(rows):
        by[r["repo"]].append(i)
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(N_BOOT):
        pick = rng.choice(clusters, size=len(clusters), replace=True)
        idx = [i for c in pick for i in by[c]]
        ys = y[idx]
        if 0 < ys.sum() < len(ys):
            diffs.append(roc_auc_score(ys, b[idx]) - roc_auc_score(ys, a[idx]))
    lo, hi = np.percentile(diffs, [2.5, 97.5]) if diffs else (np.nan, np.nan)
    return float(np.mean(diffs)), float(lo), float(hi)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["all", "detect", "report"], default="all")
    ap.add_argument("--jobs", type=int, default=2)
    args = ap.parse_args()

    ORIGIN_DIR.mkdir(parents=True, exist_ok=True)
    report = ORIGIN_DIR / "detect.json"
    if args.stage in ("all", "detect"):
        picks = json.loads((CACHE / "picked.json").read_text())
        files = [Path(f["local"]) for p in picks for f in p["files"]]
        print(f"detecting {len(files)} files", flush=True)
        detect(files, report, args.jobs)
    if args.stage == "detect":
        return 0

    rows = load_rows()
    rows = [r for r in rows if r["label"] != "U"]
    y = np.array([1 if r["label"] == "Y" else 0 for r in rows])
    print(f"{len(rows)} labeled sites, {len({r['repo'] for r in rows})} crates, "
          f"{int(y.sum())} Y", flush=True)

    # Coverage and origin distribution.
    covered = [r for r in rows if r["origins"]]
    known = [r for r in rows if any(o in KNOWN for o in r["origins"])]
    by_api = defaultdict(Counter)
    for r in rows:
        by_api[r["api_family"]][r["origins"][0] if r["origins"] else "missing"] += 1

    # Per-API origin x label, for the API families where the labels are mixed.
    per_api_origin: dict[str, dict[str, dict]] = defaultdict(lambda: defaultdict(
        lambda: {"n": 0, "Y": 0}))
    for r in rows:
        key = r["origins"][0] if r["origins"] else "missing"
        cell = per_api_origin[r["api_family"]][key]
        cell["n"] += 1
        cell["Y"] += int(r["label"] == "Y")

    # Y rate per first-argument origin.
    per_origin = defaultdict(lambda: {"n": 0, "Y": 0})
    for r in rows:
        key = r["origins"][0] if r["origins"] else "missing"
        per_origin[key]["n"] += 1
        per_origin[key]["Y"] += int(r["label"] == "Y")

    # Feasibility models.
    X_api = matrix(rows, use_origin=False, use_api=True)
    X_both = matrix(rows, use_origin=True, use_api=True)
    X_origin = matrix(rows, use_origin=True, use_api=False)
    scores = {
        "api_only": oof_auc(rows, X_api, y),
        "api_plus_origin": oof_auc(rows, X_both, y),
        "origin_only": oof_auc(rows, X_origin, y),
        "api_only_loco": loco_auc(rows, X_api, y),
    }
    aucs = {name: auc_ci(rows, s, y) for name, s in scores.items()}
    diff = paired_ci(rows, scores["api_only"], scores["api_plus_origin"], y)

    results = {
        "sites": len(rows),
        "crates": len({r["repo"] for r in rows}),
        "Y": int(y.sum()),
        "coverage": {
            "with_arg_origins": len(covered),
            "with_known_origin": len(known),
            "unknown_only": len(rows) - len(known),
        },
        "origin_counts": dict(Counter(o for r in rows for o in r["origins"])),
        "per_origin_y_rate": {k: dict(v) for k, v in sorted(per_origin.items())},
        "per_api_first_origin": {k: dict(v) for k, v in sorted(by_api.items())},
        "per_api_origin_label": {api: {o: dict(c) for o, c in cells.items()}
                                 for api, cells in sorted(per_api_origin.items())},
        "model": {
            name: {"auc": auc[0], "ci95": [auc[1], auc[2]]}
            for name, auc in aucs.items()
        },
        "api_plus_origin_minus_api_only": {
            "mean": diff[0], "ci95": [diff[1], diff[2]],
        },
        "protocol": "repo-grouped 5-fold OOF, crate bootstrap; labels without U; "
                    "first-argument origin for the tables",
    }
    (OUT / "holdout_v2_origin.json").write_text(json.dumps(results, indent=1))

    lines = ["# P2 origin feature on holdout v2", "",
             f"{results['sites']} sites · {results['crates']} crates · "
             f"{results['Y']} `Y` · labels without `U`", "",
             f"Coverage: {len(covered)} sites have argument origins, "
             f"{len(known)} at least one known class "
             f"({len(rows) - len(known)} unknown-only).", "",
             "## `Y` rate per first-argument origin", "",
             "| origin | sites | Y | rate |", "|---|---:|---:|---:|"]
    for name in CLASSES + ["missing"]:
        got = per_origin.get(name)
        if not got:
            continue
        lines.append(f"| {name} | {got['n']} | {got['Y']} | "
                     f"{got['Y'] / got['n']:.1%} |")
    mixed = [(api, cells) for api, cells in sorted(per_api_origin.items())
             if sum(c["Y"] for c in cells.values()) > 0
             and sum(c["n"] - c["Y"] for c in cells.values()) > 0]
    if mixed:
        lines += ["", "## Mixed API families: first-argument origin vs label", "",
                  "| API | origin | sites | Y |", "|---|---|---:|---:|"]
        for api, cells in mixed:
            for origin, c in sorted(cells.items(), key=lambda kv: -kv[1]["Y"]):
                lines.append(f"| {api} | {origin} | {c['n']} | {c['Y']} |")
    lines += ["", "## Feasibility model (repo-grouped OOF AUC)", "",
              "| features | AUC [95 % crate boot CI] |", "|---|---|"]
    for name, got in results["model"].items():
        lines.append(f"| {name} | {got['auc']:.3f} "
                     f"[{got['ci95'][0]:.3f}, {got['ci95'][1]:.3f}] |")
    d = results["api_plus_origin_minus_api_only"]
    lines += ["", f"API + origin minus API only: **{d['mean']:+.3f} "
              f"[{d['ci95'][0]:+.3f}, {d['ci95'][1]:+.3f}]**.", "",
              "Small sample (26 crates, 57 `Y`): the interval, not the point, "
              "is the result. Detector rule baseline on the same labels: 0.493."]
    (OUT / "holdout_v2_origin.md").write_text("\n".join(lines) + "\n")
    print(json.dumps({k: results[k] for k in
                      ("sites", "crates", "Y", "coverage", "model",
                       "api_plus_origin_minus_api_only")}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
