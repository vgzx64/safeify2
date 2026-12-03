"""Attach pre-fix text to the linked constructs (the ranker's input).

For every construct in a fix-link whose advisory has at least one positive,
read the file at the *parent* commit (`git show <parent>:<path>`, one call per
file) and slice the construct's span. Nothing after the fix is used: the
features are what a reviewer could see before the vulnerability was fixed.

Rows with label `excl` are dropped (their status is unknowable from the diff).

Writes out/fix_link_features_v1.jsonl.
"""

from __future__ import annotations

import json
import subprocess
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
MIRROR = Path("/mnt/tc2015_p5/Code/rust_ecosystem/repos_mirror")
SRC = OUT / "fix_link_v1.jsonl"
STATS = OUT / "fix_link_v1_stats.json"
DEST = OUT / "fix_link_features_v1.jsonl"
MAX_CHARS = 1800


def show(repo: str, commit: str, path: str) -> list[str] | None:
    r = subprocess.run(["git", "-C", str(MIRROR / repo), "show",
                        f"{commit}:{path}"], capture_output=True, text=True,
                       errors="replace")
    if r.returncode != 0:
        return None
    return r.stdout.splitlines()


def clip(lines: list[str]) -> str:
    text = "\n".join(lines)
    if len(text) <= MAX_CHARS:
        return text
    cut = text[:MAX_CHARS]
    return cut[: cut.rfind("\n")] + "\n..."


def main() -> int:
    stats = json.loads(STATS.read_text())
    keep = {(a["repo"] + "/" + a["advisory"], a["commit"])
            for a in stats["advisories"]
            if a["pos_modified"] + a["pos_addition"]}
    cache: dict[tuple[str, str, str], list[str] | None] = {}
    counts = Counter()
    with DEST.open("w") as out:
        for line in SRC.open():
            r = json.loads(line)
            link = (r["advisory_key"], r["commit"])
            if link not in keep or r["label"] == "excl":
                continue
            key = (r["repo"], r["parent"], r["path"])
            if key not in cache:
                cache[key] = show(*key)
            lines = cache[key]
            if lines is None:
                counts["missing_file"] += 1
                continue
            start, end = r["span"]
            if start > len(lines):
                counts["span_past_eof"] += 1
                continue
            snippet = clip(lines[start - 1:min(end, len(lines))])
            if not snippet.strip():
                counts["empty"] += 1
                continue
            testish = any(seg in r["path"] for seg in ("/tests/", "/benches/",
                                                       "/examples/", "tests/"))
            out.write(json.dumps({
                "id": f"{r['advisory_key']}@{r['commit'][:8]}:{r['path']}:{start}",
                "link": link[0],
                "repo": r["repo"],
                "commit": r["commit"],
                "kind": r["kind"],
                "name": r["name"],
                "path": r["path"],
                "span_lines": end - start + 1,
                "path_depth": r["path"].count("/"),
                "testish": testish,
                "snippet": snippet,
                "label": r["label"],
            }, ensure_ascii=False) + "\n")
            counts["written"] += 1
    pos = sum(1 for x in DEST.open() if json.loads(x)["label"] == "pos")
    print(dict(counts), "positives:", pos)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
