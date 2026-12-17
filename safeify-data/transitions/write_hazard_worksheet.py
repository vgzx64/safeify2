"""Render the frozen hazard valid batches as human-readable worksheets.

Input : adjudication/hazard_valid/batch_NN.jsonl (id, old_snippet, repo)
Output: adjudication/hazard_human_valid/worksheet_NN.md + RUBRIC.md

The existing annotation labels stay hidden: a person labels the same 87 sites
blind, which turns the frozen valid split into a human-evaluated test set.
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
SRC = HERE / "adjudication/hazard_valid"
DEST = HERE / "adjudication/hazard_human_valid"

CLASSES = [
    ("raw_ownership", "raw parts converted into an owned value: `from_raw_parts`, `Box/Vec/...::from_raw`, `into_raw`, `ManuallyDrop`"),
    ("manual_capacity", "manual length/capacity over unsafe memory: `set_len`, `with_capacity` + unsafe writes"),
    ("raw_memory", "raw pointer read/write/copy/swap: `ptr::read/write/copy/swap`, `copy_nonoverlapping`"),
    ("uninit_memory", "`uninitialized`, `zeroed`, `MaybeUninit`, `assume_init`"),
    ("reinterpret", "`transmute`, cast to reference, `from_utf8_unchecked`, `from_bytes_with_nul_unchecked`"),
    ("raw_deref", "dereference/mutation through a raw pointer (`&*p`, `*p = ...`)"),
    ("unchecked_index", "`get_unchecked`, pointer `add`/`offset`/`sub`"),
    ("ffi_boundary", "`extern \"C\"`, `#[no_mangle]`, libc/winapi boundaries"),
    ("unsafe_trait", "`unsafe impl` / `unsafe trait`"),
    ("unsafe_contract", "`unsafe fn` whose contract the caller upholds"),
    ("unsafe_call", "unsafe operation delegated to a call whose contract is not visible"),
    ("unknown", "neither a hazard nor a call visible"),
]

RUBRIC = """# Hazard test worksheet — rubric

For each site, label **why the unsafe operation is needed** with one of the
12 classes below. Judge the snippet; `U`/`unknown` only when the snippet does
not show enough. If the operation delegates its contract to a call whose body
or contract is not visible, the class is `unsafe_call`.

| class | definition |
|---|---|
""" + "\n".join(f"| `{c}` | {d} |" for c, d in CLASSES) + """

Write one class name per numbered line in the worksheet's Answers block:

```
3. raw_memory
7. unsafe_call
```

The existing labels are in another directory and stay hidden; this is a blind
pass. Use the exact class names above.
"""

HEADER = """# Hazard test — batch {n:02d} ({k} sites)

Write the hazard class of each site's unsafe operation on its numbered line
in the Answers block (see `RUBRIC.md`).

## Answers

{answers}

## Sites
"""


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.parse_args()
    DEST.mkdir(parents=True, exist_ok=True)
    (DEST / "RUBRIC.md").write_text(RUBRIC)
    for b in sorted(SRC.glob("batch_*.jsonl")):
        rows = [json.loads(x) for x in b.open() if x.strip()]
        n = int(b.stem.split("_")[1])
        answers = "\n".join(f"{i}." for i in range(1, len(rows) + 1))
        parts = [HEADER.format(n=n, k=len(rows), answers=answers)]
        for i, r in enumerate(rows, 1):
            parts.append(f"### {i}. `{r['id']}`\n\n```rust\n{r['old_snippet'].rstrip()}\n```\n")
        out = DEST / f"worksheet_{n:02d}.md"
        out.write_text("\n".join(parts))
        print(out.name, len(rows), "sites")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
