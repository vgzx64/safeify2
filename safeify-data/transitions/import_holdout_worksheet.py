"""Import filled worksheet_NN.md answers back to labels_NN.jsonl.

Usage: python import_holdout_worksheet.py --tag v3 [--batch 01]

Reads the "## Answers" block of each worksheet; every line must be
`<n>. <Y|N|U> <safe API if Y> — <reason>`. Writes labels_NN.jsonl next to the
batches and validates ids against batch_NN.jsonl. Refuses to write if any
site is unanswered or out of range.
"""

from __future__ import annotations

import argparse
import json
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
LINE = re.compile(r"^\s*(\d+)\.\s*([YNUynu])\b\s*(.*)$")


def parse_answers(md: str) -> dict[int, tuple[str, str]]:
    block = md.split("## Answers", 1)[1].split("## Sites", 1)[0]
    out = {}
    for line in block.splitlines():
        m = LINE.match(line)
        if m:
            out[int(m.group(1))] = (m.group(2).upper(), m.group(3).strip())
    return out


def split_note(label: str, rest: str) -> tuple[str | None, str]:
    rest = re.sub(r"^[—–-]\s*", "", rest.strip())
    if not rest:
        return None, ""
    if label == "Y":
        parts = re.split(r"\s+[—–-]\s+|\s+-\s+", rest, maxsplit=1)
        if len(parts) == 2:
            return parts[0].strip(), parts[1].strip()
        return rest.strip(), ""
    return None, rest


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v3")
    ap.add_argument("--batch")
    args = ap.parse_args()
    dest = HERE / f"adjudication/holdout_{args.tag}"
    for md_path in sorted(dest.glob("worksheet_*.md")):
        nn = md_path.stem.split("_")[1]
        if args.batch and nn != args.batch:
            continue
        batch = [json.loads(x) for x in
                 (dest / f"batch_{nn}.jsonl").open() if x.strip()]
        ans = parse_answers(md_path.read_text())
        missing = [str(i) for i in range(1, len(batch) + 1) if i not in ans]
        extra = [str(i) for i in ans if i < 1 or i > len(batch)]
        if missing or extra:
            print(f"{md_path.name}: missing {missing or 'none'}, "
                  f"out of range {extra or 'none'} — not writing")
            return 1
        labels = []
        for i, row in enumerate(batch, 1):
            label, rest = ans[i]
            safe_alt, why = split_note(label, rest)
            if label == "Y" and not safe_alt:
                print(f"{md_path.name}: site {i} is Y without a safe API — not writing")
                return 1
            labels.append({"id": row["id"], "label": label, "why": why,
                           "safe_alt": safe_alt, "confidence": None})
        out = dest / f"labels_{nn}.jsonl"
        with out.open("w") as f:
            for r in labels:
                f.write(json.dumps(r, ensure_ascii=False) + "\n")
        print(out.name, len(labels), "labels")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
