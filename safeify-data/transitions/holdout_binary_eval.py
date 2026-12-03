"""Evaluate the binary `Y` vs not-`Y` holdout.

Target decided 2026-12-03 (plan-review-v0.1 §3.7): `Y` = a safe API does the same
job at this site; `M`/`N` collapse to not-`Y`; `U` is excluded and reported.

Inputs, per tag (v1, v2, ...)
  out/holdout_pool_<tag>.jsonl          sites, no labels
  adjudication/holdout_<tag>/labels_*.jsonl          primary blind labels
  adjudication/holdout_<tag>/labels_*_second.jsonl   optional second blind pass
  .cache/holdout[_<tag>]/detect.json    detector verdicts (Y=1, M=0.5, N=0)
  optional --scores JSONL               learned arm, {id, score}

Tags can be combined (`--tags v1,v2`) because the pools sample disjoint repos.

Writes out/holdout_<name>_binary.{json,md}.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

from holdout_eval import auc_by_cluster, kappa, load_labels, verdicts

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
RULE_SCORE = {"Y": 1.0, "M": 0.5, "N": 0.0}


def yv(lab: str | None):
    if lab is None or lab == "U":
        return None
    return 1 if lab == "Y" else 0


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tags", default="v2", help="comma-separated pool tags")
    ap.add_argument("--name", default="")
    ap.add_argument("--scores", default="", help="JSONL {id, score} for a learned arm")
    args = ap.parse_args()
    tags = [t.strip() for t in args.tags.split(",") if t.strip()]
    name = args.name or "+".join(tags)

    pool, labels, second, v = [], {}, {}, {}
    pool_of = {}
    for tag in tags:
        pool += [json.loads(x) for x in
                 (OUT / f"holdout_pool_{tag}.jsonl").open() if x.strip()]
        adj = HERE / f"adjudication/holdout_{tag}"
        for f in sorted(adj.glob("labels_*.jsonl")):
            if f.stem.endswith("_second"):
                continue
            lab = load_labels(f)
            labels.update(lab)
            pool_of.update({i: tag for i in lab})
        for f in sorted(adj.glob("labels_*_second.jsonl")):
            second.update(load_labels(f))
        cache = ROOT / (".cache/holdout" if tag == "v1"
                        else f".cache/holdout_{tag}")
        v.update(verdicts(cache / "detect.json"))
    second = {i: l for i, l in second.items() if i in labels}

    scores: dict[str, float] = {}
    if args.scores:
        scores = {r["id"]: float(r["score"])
                  for r in map(json.loads, Path(args.scores).open())}

    rows = []
    for r in pool:
        lab = labels.get(r["id"])
        if lab is None:
            continue
        rule = v.get(r["id"])
        rows.append({"id": r["id"], "repo": r["repo"], "label": lab,
                     "rule": RULE_SCORE.get(rule), "rule_v": rule,
                     "score": scores.get(r["id"]),
                     "pool": pool_of.get(r["id"], "?")})

    pairs = [i for i in second if labels[i] != "U" and second[i] != "U"]
    agree = (sum(1 for i in pairs if labels[i] == second[i]) / len(pairs)
             if pairs else 0.0)
    k_bin = kappa({i: "Y" if labels[i] == "Y" else "notY" for i in pairs},
                  {i: "Y" if second[i] == "Y" else "notY" for i in pairs})

    by_pool = {}
    for tag in tags:
        sub = [r for r in rows if r["pool"] == tag]
        if sub:
            by_pool[tag] = {
                "sites": len(sub),
                "Y": sum(1 for r in sub if r["label"] == "Y"),
                "y_rate": round(sum(1 for r in sub if r["label"] == "Y")
                                / len(sub), 3),
            }

    results = {
        "pools": tags,
        "sites_in_pool": len(pool),
        "sites_labeled": len(rows),
        "repos": len({r["repo"] for r in rows}),
        "label_counts": dict(Counter(r["label"] for r in rows)),
        "by_pool": by_pool,
        "y_rate": round(sum(1 for r in rows if r["label"] == "Y") / len(rows), 3)
        if rows else None,
        "detector_verdict_counts": dict(Counter(r["rule_v"] for r in rows)),
        "reliability_second_pass": {
            "n": len(pairs),
            "agree": round(agree, 3),
            "kappa_binary": round(k_bin[1], 3),
        },
        "auc": {},
    }
    rule_rows = [r for r in rows if r["rule"] is not None]
    got = auc_by_cluster(rule_rows, "rule", yv)
    if got[0] is not None:
        results["auc"]["rule"] = got
    if scores:
        got = auc_by_cluster([r for r in rows if r["score"] is not None],
                             "score", yv)
        if got[0] is not None:
            results["auc"]["score"] = got
    (OUT / f"holdout_{name}_binary.json").write_text(
        json.dumps(results, indent=1))

    lc = results["label_counts"]
    lines = [f"# Holdout {name} — binary `Y` vs not-`Y`", "",
             f"{results['sites_labeled']} labeled sites · {results['repos']} crates · "
             f"labels {lc.get('Y', 0)} Y / "
             f"{lc.get('N', 0) + lc.get('M', 0)} not-Y"
             + (f" ({lc['M']} M descriptor)" if lc.get("M") else "")
             + (f" / {lc['U']} U" if lc.get("U") else ""),
             "",
             f"Achieved `Y` rate **{results['y_rate']:.1%}** "
             f"(uniform v1 base: 6.7 %).", ""]
    if len(by_pool) > 1:
        lines += ["| pool | sites | Y | Y rate |", "|---|---:|---:|---:|"]
        for tag, s in by_pool.items():
            lines.append(f"| {tag} | {s['sites']} | {s['Y']} | {s['y_rate']:.1%} |")
        lines.append("")
    if pairs:
        lines += ["## Label reliability (blind second pass)", "",
                  f"{len(pairs)} sites: agreement {agree:.3f}, "
                  f"κ **{k_bin[1]:.3f}** (binary Y vs not-Y).", ""]
    lines += ["## Detector rule verdict (Y=1, M=0.5, N=0)", "",
              "| arm | AUC [95 % boot CI] |", "|---|---|"]
    for key, r in results["auc"].items():
        lines.append(f"| {key} | {r[0]:.3f} [{r[1]:.3f}, {r[2]:.3f}] |")
    lines += ["", f"Rule says `Y` on {sum(1 for r in rows if r['rule_v'] == 'Y')} "
              f"of {len(rows)} sites "
              f"({sum(1 for r in rows if r['rule_v'] == 'M')} M, "
              f"{sum(1 for r in rows if r['rule_v'] == 'N')} N)."]
    (OUT / f"holdout_{name}_binary.md").write_text("\n".join(lines) + "\n")
    print(json.dumps(results, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
