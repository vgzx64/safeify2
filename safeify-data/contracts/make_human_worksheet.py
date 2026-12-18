#!/usr/bin/env python3
"""Write the blinded code-only human-label worksheet for the frozen test set.

The worksheet contains sanitized signatures and bodies (string literal contents
removed, no documentation) and opaque test ids. Gold labels are written to a
separate file for later scoring; do not open it while labelling.
"""

from __future__ import annotations

import csv
import json
import re
from pathlib import Path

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


def blank_string_contents(text: str) -> str:
    # Token streams produced by quote are valid Rust tokens. Remove the content
    # of normal and raw string literals, leaving the literal delimiters.
    out = []
    i = 0
    n = len(text)
    while i < n:
        if text[i] == '"':
            out.append('""')
            i += 1
            while i < n:
                if text[i] == "\\":
                    i += 2
                    continue
                if text[i] == '"':
                    i += 1
                    break
                i += 1
            continue
        # Raw strings: r"..." or r#"..."#
        if text.startswith("r", i):
            j = i + 1
            while j < n and text[j] == "#":
                j += 1
            if j < n and text[j] == '"':
                k = text.find('"' + "#" * (j - i - 1), j + 1)
                if k != -1:
                    out.append('""')
                    i = k + 1 + (j - i - 1)
                    continue
        out.append(text[i])
        i += 1
    return "".join(out)


def main():
    rows = [json.loads(line) for line in (OUT / "dataset.jsonl").open() if line.strip()]
    test_rows = sorted(
        [r for r in rows if r["split"] == "test"], key=lambda r: r["id"]
    )
    HUMAN.mkdir(parents=True, exist_ok=True)
    id_map = {}
    gold = {}
    md = [
        "# Code-only human labels: safety contract types",
        "",
        "Label each function **from the signature and body alone**. The original",
        "Rust documentation is deliberately removed. The string contents of the code",
        "are removed in the same way as in the model input.",
        "",
        "For each function, mark 1 for each contract type it places on its caller,",
        "and 0 otherwise. A function may have several types. There is no 'none'",
        "column here: every test function has at least one of these seven types in its",
        "documented safety contract, though you should mark what the code supports,",
        "not what you guess the documentation says.",
        "",
        "Types (the definitions and mapped safety tags are in `out/label_mapping.json`:",
        "",
        "- **ValidPointer**: pointer is non-null/valid/allocated for the operation",
        "- **Aligned**: pointer/layout alignment (including valid Layout/size)",
        "- **InBounds**: pointer/slice bounds or non-overlap",
        "- **NumericRange**: arithmetic/length/index value is in range and does not overflow",
        "- **Initialized**: memory/value is initialized",
        "- **AliasOwnership**: aliasing, lifetime, ownership or allocation-ownership constraints",
        "- **ValidValue**: the value/bit pattern/type/trait is valid (UTF-8, bool, type constraint, reachability, etc.)",
        "",
        "Write your answers into `labels_template.csv` using ids T001, T002, ...",
        "Do not open `gold.json` while labelling.",
        "",
    ]
    for n, row in enumerate(test_rows, 1):
        tid = f"T{n:03d}"
        id_map[tid] = row["id"]
        gold[tid] = {"id": row["id"], "labels": row["labels"]}
        code = blank_string_contents(row["signature"] + " " + row["body"])
        md.extend(
            [
                f"## {tid}",
                "",
                "```rust",
                code,
                "```",
                "",
            ]
        )

    (HUMAN / "worksheet.md").write_text("\n".join(md) + "\n")
    (HUMAN / "id_map.json").write_text(json.dumps(id_map, indent=2) + "\n")
    (HUMAN / "gold.json").write_text(json.dumps(gold, indent=2) + "\n")
    with (HUMAN / "labels_template.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["id", *TYPES, "notes"])
        for tid in id_map:
            w.writerow([tid, *[""] * len(TYPES), ""])
    print(f"wrote {len(test_rows)} test functions to {HUMAN}")


if __name__ == "__main__":
    main()
