"""Evaluate the holdout v1 sites: label reliability + ranker vs rule verdict.

Sites come from out/holdout_pool_v1.jsonl (149 fresh sites, 32 crates outside
every corpus). Labels come from the five blind batches plus one blind second
pass over batch 01. Scores come from
  - the fix-link ranker (out/ranker_v1_holdout.jsonl),
  - the detector's own rule verdict (Y=1, M=0.5, N=0), read from the detect
    report that built the pool.

The metric is AUC with a bootstrap over crates, not rows: crates are the unit
of variation, and one crate contributes many sites.

Writes out/holdout_v1.{json,md}.
"""

from __future__ import annotations

import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
ADJ = HERE / "adjudication/holdout_v1"
DETECT = HERE.parents[1] / ".cache/holdout/detect.json"
SEED = 0
N_BOOT = 2000
RULE_SCORE = {"Y": 1.0, "M": 0.5, "N": 0.0}


def load_labels(path: Path):
    return {r["id"]: r["label"] for r in map(json.loads, path.open())}


def kappa(x: dict, y: dict) -> tuple[float, float]:
    ids = sorted(set(x) & set(y))
    if not ids:
        return 0.0, 0.0
    n = len(ids)
    po = sum(1 for i in ids if x[i] == y[i]) / n
    ca, cb = Counter(x[i] for i in ids), Counter(y[i] for i in ids)
    pe = sum(ca[k] * cb[k] for k in set(ca) | set(cb)) / (n * n)
    return po, (po - pe) / (1 - pe) if pe < 1 else 1.0


def verdicts(detect: Path = DETECT) -> dict[str, str]:
    """id -> detector rule verdict, from the report that produced the pool."""
    out = {}
    if not detect.exists():
        return out
    for rep in json.loads(detect.read_text())["reports"]:
        path = Path(rep["file"])
        parts = path.parts
        if "src" not in parts:
            continue
        i = parts.index("src")
        repo, rel = parts[i + 1], "/".join(parts[i + 2:])
        for s in rep["sinks"]:
            out[f"{repo}:{rel}:{s['line']}"] = s["verdict"]["v"]
    return out


def auc_by_cluster(rows, score_key, label_fn, seed=SEED):
    subset = [r for r in rows if label_fn(r["label"]) is not None]
    if len({label_fn(r["label"]) for r in subset}) < 2:
        return None, None, None
    y = [label_fn(r["label"]) for r in subset]
    s = [r[score_key] for r in subset]
    point = roc_auc_score(y, s)
    clusters = sorted({r["repo"] for r in subset})
    by = {c: [i for i, r in enumerate(subset) if r["repo"] == c] for c in clusters}
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(clusters, size=len(clusters), replace=True)
        idx = [i for c in pick for i in by[c]]
        ys = [y[i] for i in idx]
        if 0 < sum(ys) < len(ys):
            boots.append(roc_auc_score(ys, [s[i] for i in idx]))
    lo, hi = (np.percentile(boots, [2.5, 97.5]) if boots else (np.nan, np.nan))
    return float(point), float(lo), float(hi)


def main() -> int:
    pool = [json.loads(x) for x in (OUT / "holdout_pool_v1.jsonl").open()]
    labels = {}
    for f in sorted(ADJ.glob("labels_0*.jsonl")):
        if f.name.endswith("_second.jsonl"):
            continue
        labels.update(load_labels(f))
    second = load_labels(ADJ / "labels_01_second.jsonl")
    prim01 = load_labels(ADJ / "labels_01.jsonl")
    v = verdicts()
    ranker = {r["id"]: r["score"] for r in map(json.loads,
               (OUT / "ranker_v1_holdout.jsonl").open())}

    rows = []
    for r in pool:
        lab = labels.get(r["id"])
        if lab is None or r["id"] not in v or r["id"] not in ranker:
            continue
        rows.append({"id": r["id"], "repo": r["repo"], "label": lab,
                     "rule": RULE_SCORE[v[r["id"]]], "rule_v": v[r["id"]],
                     "ranker": ranker[r["id"]]})

    agree3 = kappa({i: prim01[i] for i in prim01 if i in second},
                   {i: second[i] for i in prim01 if i in second})
    ym = lambda lab: None if lab == "U" else {"Y": 1, "M": 1, "N": 0}[lab]
    yv = lambda lab: None if lab == "U" else (1 if lab == "Y" else 0)

    results = {
        "sites": len(rows),
        "repos": len({r["repo"] for r in rows}),
        "label_counts": dict(Counter(r["label"] for r in rows)),
        "detector_verdict_counts": dict(Counter(r["rule_v"] for r in rows)),
        "reliability_30": {
            "agree_3class": round(agree3[0], 3), "kappa_3class": round(agree3[1], 3),
            "kappa_y_vs_rest": round(kappa(
                {i: ("Y" if prim01[i] == "Y" else "notY") for i in prim01 if i in second},
                {i: ("Y" if second[i] == "Y" else "notY") for i in prim01 if i in second})[1], 3),
            "kappa_ym_vs_n": round(kappa(
                {i: ("YM" if prim01[i] in "YM" else ("N" if prim01[i] == "N" else "U")) for i in prim01 if i in second},
                {i: ("YM" if second[i] in "YM" else ("N" if second[i] == "N" else "U")) for i in prim01 if i in second})[1], 3),
        },
        "auc": {},
    }
    for task, fn in (("Y_vs_rest", yv), ("YM_vs_N", ym)):
        for key in ("ranker", "rule"):
            results["auc"][f"{task}:{key}"] = auc_by_cluster(rows, key, fn)

    agree_pairs = [r for r in rows if r["id"] in second and prim01.get(r["id"]) == r["label"]]
    results["simple_metrics"] = {
        "ranker_fires_Y_above_0.5": sum(1 for r in rows if r["ranker"] > 0.5),
        "rule_says_Y": sum(1 for r in rows if r["rule_v"] == "Y"),
        "n_agree_subset": len(agree_pairs),
    }
    (OUT / "holdout_v1.json").write_text(json.dumps(results, indent=1))

    lines = ["# Holdout v1 — fresh real-code sites (pilot)", "",
             f"{results['sites']} sites · {results['repos']} crates outside every corpus · "
             f"labels {results['label_counts']}", "",
             "## Label reliability (30 sites, second blind pass)", "",
             f"- 3-class agreement {results['reliability_30']['agree_3class']:.3f}, "
             f"κ **{results['reliability_30']['kappa_3class']:.3f}**",
             f"- Y vs rest κ {results['reliability_30']['kappa_y_vs_rest']:.3f}",
             f"- Y+M vs N κ {results['reliability_30']['kappa_ym_vs_n']:.3f}", "",
             "## Ranking (AUC, bootstrap over crates)", "",
             "| task | fix-link ranker | detector rule verdict |",
             "|---|---:|---:|"]
    for task in ("Y_vs_rest", "YM_vs_N"):
        cells = []
        for key in ("ranker", "rule"):
            got = results["auc"][f"{task}:{key}"]
            cells.append("n/a" if got[0] is None else
                         f"{got[0]:.3f} [{got[1]:.3f}, {got[2]:.3f}]")
        lines.append(f"| {task} | {cells[0]} | {cells[1]} |")
    (OUT / "holdout_v1.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(results, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
