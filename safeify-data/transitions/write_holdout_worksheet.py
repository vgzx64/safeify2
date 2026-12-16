"""Render blind batch JSONL as a human-readable markdown worksheet.

Usage: python write_holdout_worksheet.py --tag v3
Input : adjudication/holdout_<tag>/batch_NN.jsonl
Output: adjudication/holdout_<tag>/worksheet_NN.md

The annotator fills one line per site in the "Answers" block; the labels can
then be imported mechanically. The worksheet carries no model score and no hint.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent

HEADER = """# Holdout {tag} — batch {n:02d} ({k} sites)

One question per site: **can the unsafe call be replaced by a safe
`std`/`core` API that does the same job?**

Fill the answer block, one line per site, for example:

```
12. Y Vec::as_ref — ptr is owned by the Vec and dropped with it
13. N — pointer comes from FFI, ownership lives in C
14. U — caller's type/lifetime is not visible in the snippet
```

- `Y` — a safe `std`/`core` API does the same job at this site; name it on
  the line. Panicking instead of UB is allowed; different values are not.
- `N` — no drop-in safe API exists (FFI, allocator, external ownership,
  volatile, raw memory). "A wrapper could contain it" is `N`.
- `U` — the snippet does not carry enough information. Use sparingly.
- Judge the code, not a `// SAFETY` comment. Unknown type → `U`, not `N`.

Full rubric: RUBRIC.md

## Answers

{answers}

## Sites

"""


def render_site(n: int, r: dict) -> str:
    parts = [f"### {n}. `{r['api']}` — `{r['id']}`", ""]
    meta = [f"**Call:** `{r['call_text']}`"]
    if r.get("args"):
        meta.append("**Args:** " + ", ".join(f"`{a}`" for a in r["args"]))
    meta.append(f"**Guards:** {'none' if not r.get('guards') else r['guards']}")
    parts.append(" · ".join(meta))
    parts.append("")
    if r.get("fn_signature"):
        parts.append(f"**Function:** `{r['fn_signature']}`")
        parts.append("")
    parts.append("```rust")
    parts.append(r["snippet"].rstrip())
    parts.append("```")
    parts.append("")
    return "\n".join(parts)


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--tag", default="v3")
    args = ap.parse_args()
    dest = HERE / f"adjudication/holdout_{args.tag}"
    batches = sorted(dest.glob("batch_*.jsonl"))
    if not batches:
        print(f"no batches in {dest}")
        return 1
    for b in batches:
        rows = [json.loads(x) for x in b.open() if x.strip()]
        n = int(b.stem.split("_")[1])
        answers = "\n".join(f"{i}." for i in range(1, len(rows) + 1))
        text = HEADER.format(tag=args.tag, n=n, k=len(rows), answers=answers)
        text += "\n".join(render_site(i + 1, r) for i, r in enumerate(rows))
        out = dest / f"worksheet_{n:02d}.md"
        out.write_text(text)
        print(out.name, len(rows), "sites")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
