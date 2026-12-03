"""P1 linker: fix commit -> unsafe constructs (positives) vs untouched ones.

Source of the unit: `compiler_result_v3/<repo>/<adv>/<commit>/<adv>/`
holds the analysis of the **vulnerable** state (functions with `header_span`/
`body_span`/`unsafety`, and unsafe blocks with `block_span`), and
`<repo>/<adv>_fix/...` holds the **fixed** state, both keyed by the fix commit.

A construct is a **positive** when its span in the vulnerable state intersects a
line the fix commit deleted or modified (the old side of a `git diff` hunk in
the same file); every other unsafe construct in that crate at that commit is a
**negative**. The negatives are the hard part: they sit in the same crate, same
file often, same rule surface, and were never fixed.

A fix that only *adds* lines (a new guard) touches no old line, so it produces
no positive under this rule. Those advisories are counted separately
(`add_only`), because the number decides whether P1's supervision has yield.

Usage:
    python link_constructs.py                 # full run
    python link_constructs.py --limit 20      # quick pass
    python link_constructs.py --selftest      # fixture check, no host data

Writes out/fix_link_v1.jsonl and out/fix_link_v1_stats.json.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

from mechanism_rules import UNSAFE  # noqa: E402

OVERLAY = Path("/mnt/tc2015_p5/Code/rust_ecosystem/compiler_result_v3")
MIRROR = Path("/mnt/tc2015_p5/Code/rust_ecosystem/repos_mirror")
OUT = Path(__file__).resolve().parent / "out"

SPAN_RE = re.compile(r"^(?P<path>.+?):\s*(?P<start>\d+)(?:\s*-\s*(?P<end>\d+))?$")


def parse_span(text: str):
    m = SPAN_RE.match(text.strip())
    if not m:
        return None
    start = int(m.group("start"))
    end = int(m.group("end") or start)
    return m.group("path"), start, end


def parse_json_objects(text: str):
    """The function file is a `# count` header followed by concatenated JSON."""
    dec = json.JSONDecoder()
    i, n = 0, len(text)
    while i < n:
        while i < n and text[i] in " \t\r\n":
            i += 1
        if i >= n:
            break
        if text[i] != "{":
            nl = text.find("\n", i)
            i = n if nl < 0 else nl + 1
            continue
        obj, i = dec.raw_decode(text, i)
        yield obj


def load_functions(path: Path):
    for obj in parse_json_objects(path.read_text(errors="replace")):
        span = parse_span(obj.get("body_span") or obj.get("header_span") or "")
        if not span:
            continue
        file, start, end = span
        yield {
            "kind": "fn",
            "path": file,
            "start": start,
            "end": end,
            "name": obj.get("node_id") or obj.get("name") or "",
            "unsafety": bool(obj.get("unsafety")),
        }


def load_blocks(path: Path):
    for line in path.read_text(errors="replace").splitlines():
        line = line.strip()
        if not line.startswith("["):
            continue
        try:
            items = json.loads(line)
        except json.JSONDecodeError:
            continue
        for obj in items:
            span = parse_span(obj.get("block_span") or "")
            if not span:
                continue
            file, start, end = span
            yield {
                "kind": "block",
                "path": file,
                "start": start,
                "end": end,
                "name": obj.get("fn_id") or "",
                "unsafety": bool(obj.get("unsafety")),
            }


def load_constructs(vuln_dir: Path):
    out = []
    for f in sorted(vuln_dir.glob("**/*_functions_*")):
        out.extend(load_functions(f))
    for f in sorted(vuln_dir.glob("**/*_blocks_in_function_*")):
        out.extend(load_blocks(f))
    return out


HUNK_RE = re.compile(r"^@@ -(?P<os>\d+)(?:,(?P<oc>\d+))? \+(?P<ns>\d+)(?:,(?P<nc>\d+))? @@")


def parse_diff(text: str):
    """deleted: path -> [(start, end, deleted_text)] for deleted/modified old
    lines. added: path -> [(start, end)] for add-only hunks, new coordinates."""
    deleted: dict[str, list[tuple[int, int, str]]] = {}
    added: dict[str, list[tuple[int, int]]] = {}
    old_path = new_path = None
    pending: list[tuple[int, int, int]] = []  # (index into deleted[path])
    for line in text.splitlines():
        if line.startswith("diff --git "):
            old_path = new_path = None
        elif line.startswith("--- "):
            raw = line[4:].strip()
            old_path = None if raw == "/dev/null" else re.sub(r"^[ab]/", "", raw)
        elif line.startswith("+++ "):
            raw = line[4:].strip()
            new_path = None if raw == "/dev/null" else re.sub(r"^[ab]/", "", raw)
        elif line.startswith("@@"):
            m = HUNK_RE.match(line)
            if not m:
                continue
            os_, oc = int(m.group("os")), int(m.group("oc") or 1)
            ns, nc = int(m.group("ns")), int(m.group("nc") or 1)
            if oc and os_:
                bucket = deleted.setdefault(old_path, [])
                bucket.append((os_, os_ + oc - 1, ""))
                pending = [(old_path, len(bucket) - 1)]
            elif nc and ns:
                added.setdefault(new_path or old_path, []).append((ns, ns + nc - 1))
                pending = []
            else:
                pending = []
        elif line.startswith("-") and pending:
            path, idx = pending[0]
            st, en, txt = deleted[path][idx]
            deleted[path][idx] = (st, en, txt + line[1:] + "\n")
    return deleted, added


def git(repo: Path, *args: str) -> subprocess.CompletedProcess:
    return subprocess.run(["git", "-C", str(repo), *args],
                          capture_output=True, text=True, errors="replace")


def match_path(overlay_path: str, hunks: dict[str, list[tuple[int, int]]]):
    if overlay_path in hunks:
        return overlay_path
    for hunk_path in hunks:
        if hunk_path.endswith("/" + overlay_path) or overlay_path.endswith("/" + hunk_path):
            return hunk_path
    return None


def snapshot_dir(repo_dir: Path, adv: str, commit: str):
    base = repo_dir / adv / commit
    for root in [base, *(p for p in base.glob("**") if p.is_dir())]:
        if any(root.glob("*_functions_*")):
            return root
    return None


def link_advisory(repo_dir: Path, adv: str, commit: str, repo: Path):
    """Returns (rows, stats) for one advisory-commit, or (None, reason)."""
    vuln_dir = snapshot_dir(repo_dir, adv, commit)
    if vuln_dir is None:
        return None, "no_vuln_snapshot"

    constructs = [c for c in load_constructs(vuln_dir) if c["unsafety"]]
    if not constructs:
        return None, "no_unsafe_constructs"

    parents = git(repo, "rev-list", "--parents", "-n", "1", commit).stdout.split()
    if len(parents) < 2:
        return None, "no_parent"
    parent = parents[1]

    diff = git(repo, "diff", "--unified=0", "--no-color", "--no-ext-diff",
               parent, commit, "--", "*.rs")
    if diff.returncode != 0:
        return None, "diff_failed"
    deleted, added = parse_diff(diff.stdout)

    # fn-level positives for add-only hunks: the fix added lines inside an
    # existing vulnerable function, so that function is the site.
    fix_dir = snapshot_dir(repo_dir, adv + "_fix", commit)
    added_fns: set[tuple[str, str]] = set()
    ambiguous = 0
    if fix_dir is not None and added:
        fix_fns = [c for c in load_functions_any(fix_dir) if c["kind"] == "fn"]
        for path, ranges in added.items():
            for ns, ne in ranges:
                hits = {c["name"] for c in fix_fns
                        if match_path(c["path"], {path: []}) and
                        c["start"] <= ne and c["end"] >= ns}
                if len(hits) == 1:
                    added_fns.add((path, hits.pop()))
                elif hits:
                    ambiguous += 1

    rows = []
    pos_mod = pos_add = excl = del_unsafe = 0
    for c in constructs:
        key = match_path(c["path"], deleted)
        overlap, touched_text = 0, []
        if key:
            for hs, he, txt in deleted[key]:
                ov = max(0, min(c["end"], he) - max(c["start"], hs) + 1)
                if ov:
                    overlap += ov
                    touched_text.append(txt)
        label, via = "neg", ""
        if overlap > 0:
            label, via = "pos", "modified"
            pos_mod += 1
        elif c["kind"] == "fn" and any(
                (c["path"], c["name"]) == pair for pair in added_fns):
            label, via = "pos", "addition"
            pos_add += 1
        elif c["kind"] == "block" and any(
                c["path"] == path and c["name"] == fname
                for path, fname in added_fns):
            # the enclosing function is the site; this block's own status is
            # not knowable from the diff, so it is excluded, never a negative.
            label, via = "excl", "addition_enclosing"
            excl += 1
        rows.append({
            "advisory": adv,
            "repo": repo_dir.name,
            "commit": commit,
            "parent": parent,
            "path": c["path"],
            "kind": c["kind"],
            "name": c["name"],
            "span": [c["start"], c["end"]],
            "label": label,
            "via": via,
            "overlap_lines": overlap,
            **({"del_unsafe": bool(UNSAFE.search("".join(touched_text))),
                "del_snippet": "".join(touched_text)[:300]}
               if label == "pos" and via == "modified" else {}),
        })
    del_unsafe = sum(1 for r in rows
                     if r.get("del_unsafe") and r["label"] == "pos")
    stats = {"hunks": sum(len(v) for v in deleted.values()),
             "add_only_hunks": sum(len(v) for v in added.values()),
             "ambiguous_additions": ambiguous,
             "constructs": len(rows), "pos_modified": pos_mod,
             "pos_addition": pos_add, "excluded": excl,
             "pos_del_unsafe": del_unsafe,
             "neg": len(rows) - pos_mod - pos_add - excl}
    return rows, stats


def load_functions_any(snap: Path):
    out = []
    for f in sorted(snap.glob("**/*_functions_*")):
        out.extend(load_functions(f))
    return out


def discover(limit: int | None):
    """One entry per (repo, advisory, commit); advisories can be fixed in
    several commits, each with its own before/after snapshot."""
    advisories, skipped = [], Counter()
    for repo_dir in sorted(p for p in OVERLAY.iterdir() if p.is_dir()):
        mirror = MIRROR / repo_dir.name
        if not mirror.exists():
            skipped["no_mirror_repo"] += 1
            continue
        for adv_dir in sorted(p for p in repo_dir.iterdir() if p.is_dir()):
            adv = adv_dir.name
            if adv.endswith("_fix"):
                continue
            commits = sorted(p.name for p in adv_dir.iterdir() if p.is_dir())
            if not commits:
                skipped["no_commit"] += 1
                continue
            for commit in commits:
                advisories.append((repo_dir, adv, commit, mirror))
    if limit:
        advisories = advisories[:limit]
    return advisories, skipped


def selftest(tmp: Path):
    """One fixture: a fix that deletes an unsafe block -> exactly one positive."""
    import tempfile

    with tempfile.TemporaryDirectory() as td:
        root = Path(td)
        repo = root / "mirror"
        repo.mkdir()
        subprocess.run(["git", "-C", str(repo), "init", "-q", "--bare"], check=True)
        work = root / "work"
        subprocess.run(["git", "clone", "-q", str(repo), str(work)], check=True)
        for cfg in (("user.email", "t@t"), ("user.name", "t")):
            subprocess.run(["git", "-C", str(work), "config", *cfg], check=True)
        src = work / "src"
        src.mkdir()
        (src / "lib.rs").write_text(
            "unsafe fn raw_read(p: *const u8) -> u8 {\n"
            "    unsafe { *p }\n"
            "}\n"
            "fn safe_read(p: &u8) -> u8 {\n"
            "    *p\n"
            "}\n")
        subprocess.run(["git", "-C", str(work), "add", "-A"], check=True)
        subprocess.run(["git", "-C", str(work), "commit", "-qm", "vuln"], check=True)
        parent = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
        (src / "lib.rs").write_text(
            "fn safe_read(p: &u8) -> u8 {\n    *p\n}\n")
        subprocess.run(["git", "-C", str(work), "commit", "-qam", "fix"], check=True)
        commit = subprocess.run(["git", "-C", str(work), "rev-parse", "HEAD"],
                                capture_output=True, text=True).stdout.strip()
        subprocess.run(["git", "-C", str(repo), "fetch", "-q", str(work), commit], check=True)

        overlay = root / "overlay" / "fixture_repo" / "7" / commit / "7"
        overlay.mkdir(parents=True)
        (overlay / "01_functions_1").write_text(
            "# of safe function: 1\n# of unsafe function: 1\n"
            '{\n  "name": "raw_read",\n  "node_id": "lib::raw_read",\n'
            '  "header_span": "src/lib.rs: 1-1",\n  "body_span": "src/lib.rs: 1-3",\n'
            '  "unsafety": true\n}\n'
            '{\n  "name": "safe_read",\n  "node_id": "lib::safe_read",\n'
            '  "header_span": "src/lib.rs: 4-4",\n  "body_span": "src/lib.rs: 4-6",\n'
            '  "unsafety": false\n}\n')
        (overlay / "02_blocks_in_function_1").write_text(
            '[{"fn_id":"lib::raw_read","block_span":"src/lib.rs: 2-2","unsafety":true}]\n'
            '[{"fn_id":"lib::safe_read","block_span":"src/lib.rs: 5-5","unsafety":false}]\n')

        repo_dir = overlay.parents[2]  # overlay/<repo>/<adv>/<commit>/<files>
        rows, stats = link_advisory(repo_dir, "7", commit, repo)
        assert rows is not None, stats
        pos = [r for r in rows if r["label"] == "pos"]
        names = sorted(r["name"] for r in pos)
        assert names == ["lib::raw_read", "lib::raw_read"], names
        assert stats["pos_modified"] == 2 and stats["neg"] == 0, stats
        assert all(r["via"] == "modified" for r in pos)
    print("selftest ok: deleted unsafe fn and its block are the positives")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--limit", type=int)
    ap.add_argument("--out", type=Path, default=OUT / "fix_link_v1.jsonl")
    ap.add_argument("--stats", type=Path, default=OUT / "fix_link_v1_stats.json")
    ap.add_argument("--selftest", action="store_true")
    args = ap.parse_args()

    if args.selftest:
        selftest(OUT)
        return

    reasons = Counter()
    all_rows, advisories = [], []
    entries, disc_skipped = discover(args.limit)
    for repo_dir, adv, commit, mirror in entries:
        rows, stats = link_advisory(repo_dir, adv, commit, mirror)
        if rows is None:
            reasons[stats] += 1
            continue
        key = (repo_dir.name, adv, commit[:8])
        all_rows.extend({**r, "advisory_key": f"{repo_dir.name}/{adv}"} for r in rows)
        advisories.append({"repo": repo_dir.name, "advisory": adv,
                           "commit": commit, **stats})
        print(f"{key[0]}/{key[1]}@{key[2]}: {stats['constructs']} unsafe, "
              f"{stats['pos_modified']} pos(mod) +{stats['pos_addition']} (add), "
              f"{stats['excluded']} excl; hunks {stats['hunks']}"
              f" (+{stats['add_only_hunks']} add-only)", flush=True)

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w") as f:
        for r in all_rows:
            f.write(json.dumps(r) + "\n")

    n_pos = sum(1 for r in all_rows if r["label"] == "pos")
    n_neg = sum(1 for r in all_rows if r["label"] == "neg")
    with_pos = sum(1 for a in advisories if a["pos_modified"] + a["pos_addition"])
    links = len(advisories)
    summary = {
        "advisories_seen": len(entries) + sum(disc_skipped.values()),
        "advisories_dirs": len(entries),
        "skipped_by_discovery": dict(disc_skipped),
        "advisories_linked": links,
        "skipped_after_link": dict(reasons),
        "advisories_with_positive": with_pos,
        "positive_rate": with_pos / links if links else 0.0,
        "constructs": len(all_rows),
        "positives": n_pos,
        "positives_modified": sum(1 for r in all_rows if r["via"] == "modified"),
        "positives_addition": sum(1 for r in all_rows if r["via"] == "addition"),
        "excluded": sum(1 for r in all_rows if r["label"] == "excl"),
        "negatives": n_neg,
        "advisories_all_hunks_add_only": sum(
            1 for a in advisories
            if a["pos_modified"] + a["pos_addition"] == 0 and a["hunks"] == 0),
        "by_kind": {f"{k[0]}/{k[1]}": v for k, v in
                    Counter((r["kind"], r["label"]) for r in all_rows).items()},
        "totals": {k: sum(a[k] for a in advisories)
                   for k in ("hunks", "add_only_hunks", "ambiguous_additions")},
        "advisories": advisories,
    }
    args.stats.write_text(json.dumps(summary, indent=1))
    print(json.dumps({k: v for k, v in summary.items() if k != "advisories"}, indent=1))


if __name__ == "__main__":
    main()
