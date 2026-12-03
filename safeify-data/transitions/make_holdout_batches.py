"""Blind Y/N batches for a holdout pool.

Input : out/holdout_pool_<tag>.jsonl (sites, no labels)
Output: adjudication/holdout_<tag>/batch_NN.jsonl

The batches carry no model verdict, no repo-level label and no hint about which
class is common, so the annotator judges the site on its own.

Usage: python make_holdout_batches.py --tag v1 --size 30
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
KEEP = ("id", "api", "api_family", "call_text", "args", "region_kind",
        "fn_name", "fn_signature", "guards", "snippet")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v1")
    ap.add_argument("--size", type=int, default=30)
    args = ap.parse_args()

    rows = [json.loads(x) for x in
            (OUT / f"holdout_pool_{args.tag}.jsonl").open() if x.strip()]
    dest = HERE / f"adjudication/holdout_{args.tag}"
    dest.mkdir(parents=True, exist_ok=True)
    for old in dest.glob("batch_*.jsonl"):
        old.unlink()
    for i in range(0, len(rows), args.size):
        chunk = rows[i:i + args.size]
        name = dest / f"batch_{i // args.size + 1:02d}.jsonl"
        with name.open("w") as f:
            for r in chunk:
                f.write(json.dumps({k: r[k] for k in KEEP},
                                   ensure_ascii=False) + "\n")
        print(name.name, len(chunk))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
