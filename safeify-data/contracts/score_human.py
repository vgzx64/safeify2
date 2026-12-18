#!/usr/bin/env python3
"""Score the author's blinded, code-only labels against the published labels.

Run after `out/human_test/labels_template.csv` has been filled. The script
also compares the final code-only model on the same 45 test functions.
"""

from __future__ import annotations

import csv
import json
from pathlib import Path

import numpy as np
from sklearn.metrics import precision_recall_fscore_support

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
HUMAN = OUT / "human_test"
TYPES = [
    "ValidPointer",
    "Aligned",
    "InBounds",
    "NumericRange",
    "Initialized",
    "AliasOwnership",
    "ValidValue",
]


def metrics(y_true, y_pred):
    p, r, f, s = precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0
    )
    return {
        "per_type": {
            t: {
                "precision": float(p[i]),
                "recall": float(r[i]),
                "f1": float(f[i]),
                "support": int(s[i]),
            }
            for i, t in enumerate(TYPES)
        },
        "macro_f1": float(np.mean(f)),
        "macro_precision": float(np.mean(p)),
        "macro_recall": float(np.mean(r)),
    }


def main():
    gold = json.loads((HUMAN / "gold.json").read_text())
    id_map = json.loads((HUMAN / "id_map.json").read_text())
    with (HUMAN / "labels_template.csv").open(newline="") as f:
        rows = list(csv.DictReader(f))
    filled = [r for r in rows if any(r[t].strip() for t in TYPES)]
    if len(filled) != len(rows):
        print(
            f"{len(filled)}/{len(rows)} rows have human labels; fill the template first."
        )
        return 0

    results = json.loads((OUT / "results.json").read_text())
    # Select the best code-only feature arm by CV macro-F1. The first pass's
    # pre-registered full model was not the best arm; the signature-only LR was.
    code_only_arms = {"sig", "body", "full", "full_no_name", "full_no_precondition"}
    code_only_keys = [
        key
        for key in results["cv"]
        if key.split(":", 1)[1] in code_only_arms
        and key.split(":", 1)[0] in {"lr", "rf", "hgb"}
    ]
    model_key = max(
        code_only_keys, key=lambda key: results["cv"][key]["mean_macro_f1"]
    )
    preds = {
        rec["id"]: rec["preds"][model_key]
        for rec in (json.loads(line) for line in (OUT / "test_predictions.jsonl").open())
    }

    ids = sorted(gold)
    y_gold = np.array([[1 if t in gold[i]["labels"] else 0 for t in TYPES] for i in ids])
    y_human = np.array(
        [
            [
                1 if next(r for r in rows if r["id"] == tid)[t].strip() == "1" else 0
                for t in TYPES
            ]
            for tid in ids
        ]
    )
    y_model = np.array(
        [
            [
                1 if preds[id_map[tid]][t] >= 0.5 else 0
                for t in TYPES
            ]
            for tid in ids
        ]
    )
    human_metrics = metrics(y_gold, y_human)
    model_metrics = metrics(y_gold, y_model)
    agreement = float((y_human == y_model).mean())
    result = {
        "n": len(ids),
        "selected_model": model_key,
        "human_vs_gold": human_metrics,
        "model_vs_gold": model_metrics,
        "human_model_cell_agreement": agreement,
    }
    (HUMAN / "human_score.json").write_text(json.dumps(result, indent=2) + "\n")
    md = [
        "# Code-only human check (45 frozen test functions)",
        "",
        f"Selected code-only model: `{model_key}`",
        "",
        "| | macro-F1 | macro-precision | macro-recall |",
        "|---|---:|---:|---:|",
        f"| Author labels (code only) | {human_metrics['macro_f1']:.3f} | "
        f"{human_metrics['macro_precision']:.3f} | {human_metrics['macro_recall']:.3f} |",
        f"| Model labels | {model_metrics['macro_f1']:.3f} | "
        f"{model_metrics['macro_precision']:.3f} | {model_metrics['macro_recall']:.3f} |",
        "",
        f"Cell-level human/model agreement: {agreement:.3f}",
        "",
        "Both rows are scored against the published documentation tags. The human",
        "saw code only; this is an optimistic proxy for an expert working from",
        "undocumented source, not a replacement for the annotated test set.",
    ]
    (HUMAN / "human_score.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
