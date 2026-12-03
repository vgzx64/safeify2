"""Ranker v1 on the fix-linked constructs (P1 / H2 core).

Task: within one advisory's crate, rank the unsafe constructs by how likely they
are to be the site the vulnerability fix touched. Positives are constructs the
fix modified at the line level; negatives are the other unsafe constructs in the
same crate at the same parent commit.

Paired comparison (G1): the trained ranker vs a rule baseline that scores the
same constructs with the hazard rules, on the same rows and the same metric.
Metric is per-crate ranking quality, aggregated macro over crates, with a
bootstrap over crates (crates, not rows, are the unit of variation).

Writes out/ranker_v1.{json,md}.
"""

from __future__ import annotations

import argparse
import json
from collections import Counter
from pathlib import Path

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import roc_auc_score
from sklearn.model_selection import GroupKFold
from sklearn.preprocessing import OneHotEncoder

import hazard_taxonomy

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
SRC = OUT / "fix_link_features_v1.jsonl"
SEED = 0
N_BOOT = 2000
N_SAFE_HAZARDS = {"unsafe_call", "unknown"}  # delegated/unclear: lower risk prior


def load():
    rows = [json.loads(x) for x in SRC.open() if x.strip()]
    for r in rows:
        r["y"] = int(r["label"] == "pos")
    return rows


def rule_score(r: dict) -> float:
    """Hazard rules as a triage prior: a site whose unsafety is delegated to an
    unchecked candidate is less likely to be the fixed site than one that shows
    a concrete hazard (reinterpretation, capacity, raw memory, FFI)."""
    hazard = hazard_taxonomy.classify(r["snippet"])[0]
    r["hazard"] = hazard
    return 0.2 if hazard in N_SAFE_HAZARDS else 1.0


def per_crate_auc(rows, scores):
    by = {}
    for r, s in zip(rows, scores):
        by.setdefault(r["link"], []).append((r["y"], s))
    aucs = {}
    for link, pairs in by.items():
        y = [p[0] for p in pairs]
        if 0 < sum(y) < len(y):
            aucs[link] = roc_auc_score(y, [p[1] for p in pairs])
    return aucs


def recall_at(rows, scores, frac=0.1):
    by = {}
    for r, s in zip(rows, scores):
        by.setdefault(r["link"], []).append((r["y"], s))
    out = {}
    for link, pairs in by.items():
        n_pos = sum(p[0] for p in pairs)
        if not n_pos:
            continue
        k = max(1, int(round(len(pairs) * frac)))
        top = sorted(pairs, key=lambda p: -p[1])[:k]
        out[link] = sum(p[0] for p in top) / n_pos
    return out


def boot_diff(a: dict, b: dict, seed: int = SEED):
    keys = sorted(set(a) & set(b))
    rng = np.random.default_rng(seed)
    d = np.array([a[k] - b[k] for k in keys])
    idx = rng.integers(0, len(d), size=(N_BOOT, len(d)))
    means = d[idx].mean(axis=1)
    return float(d.mean()), float(np.percentile(means, 2.5)), float(np.percentile(means, 97.5))


def matrix(rows):
    """Sparse char n-grams + a small categorical block."""
    text = [r["snippet"] for r in rows]
    cat = [[r["kind"], "1" if r["testish"] else "0",
            "short" if r["span_lines"] <= 5 else
            "mid" if r["span_lines"] <= 50 else "long"] for r in rows]
    return text, cat


class Cat:
    """Wrap text and categorical columns so one Pipeline can hold both."""

    def __init__(self, use_text: bool = True, use_cat: bool = True):
        self.use_text, self.use_cat = use_text, use_cat
        self.tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 4),
                                     min_df=3, max_features=6000, sublinear_tf=True)
        self.ohe = OneHotEncoder(handle_unknown="ignore")

    def fit(self, text, cat):
        if self.use_text:
            self.tfidf.fit(text)
        if self.use_cat:
            self.ohe.fit([tuple(c) for c in cat])
        return self

    def transform(self, text, cat):
        from scipy.sparse import hstack
        blocks = []
        if self.use_text:
            blocks.append(self.tfidf.transform(text))
        if self.use_cat:
            blocks.append(self.ohe.transform([tuple(c) for c in cat]))
        return hstack(blocks).tocsr()


def cross_validate(rows, use_text=True, use_cat=True):
    """Repo-grouped CV: a repo may hold several advisories, so group by repo."""
    groups = np.array([r["repo"] for r in rows])
    y = np.array([r["y"] for r in rows])
    text, cat = matrix(rows)
    n_splits = min(5, len(set(groups)))
    oof = np.zeros(len(rows))
    for tr, te in GroupKFold(n_splits=n_splits).split(text, y, groups):
        feat = Cat(use_text, use_cat).fit([text[i] for i in tr],
                                          [cat[i] for i in tr])
        clf = LogisticRegression(max_iter=2000, class_weight="balanced",
                                 random_state=SEED)
        clf.fit(feat.transform([text[i] for i in tr], [cat[i] for i in tr]),
                y[tr])
        oof[te] = clf.predict_proba(
            feat.transform([text[i] for i in te], [cat[i] for i in te]))[:, 1]
    return oof


def score_holdout(rows, pool_path: Path, scores_path: Path) -> None:
    """Fit on all linked constructs, score a fresh holdout pool."""
    text, cat = matrix(rows)
    feat = Cat().fit(text, cat)
    clf = LogisticRegression(max_iter=2000, class_weight="balanced",
                             random_state=SEED)
    clf.fit(feat.transform(text, cat), [r["y"] for r in rows])
    pool = [json.loads(x) for x in pool_path.open() if x.strip()]
    h_text = [r["snippet"] for r in pool]
    h_cat = [[r.get("region_kind") or "unknown", "0",
              "short" if r["snippet"].count("\n") <= 5 else
              "mid" if r["snippet"].count("\n") <= 50 else "long"] for r in pool]
    scores = clf.predict_proba(feat.transform(h_text, h_cat))[:, 1]
    with scores_path.open("w") as f:
        for r, sc in zip(pool, scores):
            f.write(json.dumps({"id": r["id"], "score": float(sc)}) + "\n")
    print(f"holdout scored: {len(pool)} sites")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--holdout", action="store_true",
                    help="also score a fresh holdout pool")
    ap.add_argument("--holdout-pool", default="out/holdout_pool_v1.jsonl")
    ap.add_argument("--holdout-scores", default="out/ranker_v1_holdout.jsonl")
    args = ap.parse_args()
    rows = load()
    pos = sum(r["y"] for r in rows)
    links = len({r["link"] for r in rows})
    reps = sum(1 for r in rows if "testish" and r["testish"])
    print(f"rows {len(rows)} positives {pos} links {links} testish {reps}")

    oof = cross_validate(rows)
    rule = np.array([rule_score(r) for r in rows])

    model_auc = per_crate_auc(rows, oof)
    rule_auc = per_crate_auc(rows, rule)
    model_r10 = recall_at(rows, oof)
    rule_r10 = recall_at(rows, rule)

    d_auc, lo_auc, hi_auc = boot_diff(model_auc, rule_auc)
    d_r10, lo_r10, hi_r10 = boot_diff(model_r10, rule_r10, seed=SEED + 1)

    ablations = {}
    for name, ut, uc in (("text+cat", True, True), ("cat_only", False, True),
                         ("text_only", True, False)):
        ab = cross_validate(rows, use_text=ut, use_cat=uc)
        ablations[name] = float(np.mean(list(per_crate_auc(rows, ab).values())))

    result = {
        "rows": len(rows), "positives": pos, "links": links,
        "ablation_auc": ablations,
        "protocol": "repo-grouped 5-fold CV on the 66 fix-linked crates; "
                    "per-crate AUC and recall@10%; bootstrap over crates",
        "model_auc_mean": float(np.mean(list(model_auc.values()))),
        "rule_auc_mean": float(np.mean(list(rule_auc.values()))),
        "auc_diff": [d_auc, lo_auc, hi_auc],
        "model_recall10_mean": float(np.mean(list(model_r10.values()))),
        "rule_recall10_mean": float(np.mean(list(rule_r10.values()))),
        "recall10_diff": [d_r10, lo_r10, hi_r10],
        "hazard_distribution": dict(Counter(r["hazard"] for r in rows)),
        "positives_by_kind": {f"{k[0]}/{k[1]}": v for k, v in
                                Counter((r["kind"], r["y"]) for r in rows).items()},
    }
    (OUT / "ranker_v1.json").write_text(json.dumps(result, indent=1))

    md = ["# Ranker v1 — fix-link supervision (P1)", "",
          "| feature block | per-crate AUC |", "|---|---:|",
          *[f"| {k} | {v:.3f} |" for k, v in ablations.items()], "",
          f"Rows {len(rows)} · positives {pos} · crates {links} · "
          "repo-grouped 5-fold CV", "",
          "| metric | learned ranker | hazard-rule prior | difference (95% CI) |",
          "|---|---:|---:|---|",
          f"| per-crate AUC | {result['model_auc_mean']:.3f} | "
          f"{result['rule_auc_mean']:.3f} | {d_auc:+.3f} "
          f"[{lo_auc:+.3f}, {hi_auc:+.3f}] |",
          f"| per-crate recall@10% | {result['model_recall10_mean']:.3f} | "
          f"{result['rule_recall10_mean']:.3f} | {d_r10:+.3f} "
          f"[{lo_r10:+.3f}, {hi_r10:+.3f}] |", ""]
    (OUT / "ranker_v1.md").write_text("\n".join(md))
    if args.holdout:
        pool, scores = Path(args.holdout_pool), Path(args.holdout_scores)
        score_holdout(rows, pool if pool.is_absolute() else HERE / pool,
                      scores if scores.is_absolute() else HERE / scores)
    print(json.dumps({k: v for k, v in result.items()
                      if k not in ("hazard_distribution", "positives_by_kind")},
                     indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
