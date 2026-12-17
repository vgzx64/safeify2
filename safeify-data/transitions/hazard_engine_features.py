"""Join the hazard corpus to safeify-lint inventory evidence.

For every row of `mechanism_dataset_v05.jsonl`, resolve the pre-fix source file
that the row was mined from (crate cache for crates.io / version pairs, git
mirrors for advisory-fix commits and history rows), run `safeify-lint
--inventory` once per unique source, and select the unsafe region / call that
the recorded line span points at. The flattened engine evidence is written to
`out/hazard_engine_features_v0.1.jsonl`.

This is the static-analysis half of the hazard study: argument origins,
receiver origin, dominating guards, region structure and the enclosing
function's context, all computed by the Rust engine rather than by regex over
the snippet.

Usage:
    python hazard_engine_features.py --stage features [--jobs 3] [--limit N]
    python hazard_engine_features.py --stage stats
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
CACHE = ROOT / ".cache/hazard_engine"
SRC = CACHE / "src"
INV = CACHE / "inv"
MIRROR = Path("/mnt/tc2015_p5/Code/rust_ecosystem/repos_mirror")
EXT = HERE / "external/crates"
ENGINE = ROOT / ".tools/cargo-target/engine/release/safeify-lint"
CORPUS = OUT / "mechanism_dataset_v05.jsonl"
CORE = OUT / "transitions_core_v0.3_draft.jsonl"
DEST = OUT / "hazard_engine_features_v0.1.jsonl"
ORIGINS = ("owned", "borrowed", "ffi", "alloc", "scalar", "null", "unknown")


def git_show(repo: str, rev: str, path: str) -> str | None:
    if not (MIRROR / repo).is_dir():
        return None
    p = subprocess.run(["git", "-C", str(MIRROR / repo), "show", f"{rev}:{path}"],
                       capture_output=True, text=True, errors="replace")
    return p.stdout if p.returncode == 0 and p.stdout else None


def line_range_from_id(rid: str) -> tuple[int, int, int | None] | None:
    """`...:path:313:6` (line, line, col) or `...:path:239-283` (line span)."""
    m = re.search(r":(\d+):(\d+)$", rid)
    if m:
        return int(m.group(1)), int(m.group(1)), int(m.group(2))
    m = re.search(r":(\d+)-(\d+)$", rid)
    if m:
        return int(m.group(1)), int(m.group(2)), None
    return None


def resolve(row: dict, core: dict | None) -> dict | None:
    src, rid = row["source"], row["id"]
    if src in ("cratesio", "versions"):
        m = re.match(r"(?:cratesio:[^:]+|ver):([^:]+):([^>]+)->[^:]+:(.+):(\d+):(\d+)$", rid)
        if not m:
            return None
        pkg, old, path, line, col = m.groups()
        base = EXT / pkg / old
        for p in (base / f"{pkg}-{old}" / path, base / path):
            if p.exists():
                return {"spec": f"crate:{pkg}@{old}:{path}", "text": p.read_text(errors="replace"),
                        "line": int(line), "line_end": int(line), "col": int(col)}
        return None
    if src == "git":
        m = re.match(r"git:([^:]+):([0-9a-f]+):(.+):(\d+)$", rid)
        if not m:
            return None
        repo, commit, path, line = m.groups()
        text = git_show(repo, commit, path)
        if text is None:
            return None
        return {"spec": f"git:{repo}@{commit}:{path}", "text": text,
                "line": int(line), "line_end": int(line), "col": None}
    if src == "cvefixes":
        if not (core and core.get("repo_name") and core.get("path")):
            return None
        repo, path = core["repo_name"], core["path"]
        span = core.get("span_start"), core.get("span_end")
        if not span[0]:
            lr = line_range_from_id(rid)
            span = (lr[0], lr[1]) if lr else (1, 1)
        revs = [core.get("parent_commit")]
        if core.get("commit"):
            revs += [core["commit"] + "^", core["commit"]]
        for rev in revs:
            if not rev:
                continue
            text = git_show(repo, rev, path)
            if text is not None:
                return {"spec": f"git:{repo}@{rev}:{path}", "text": text,
                        "line": int(span[0]), "line_end": int(span[1] or span[0]), "col": None}
        return None
    if src == "rustsec":
        if not (core and core.get("repo_name") and core.get("path")):
            return None
        repo, path = core["repo_name"], core["path"]
        text = git_show(repo, "HEAD", path)
        if text is None:
            return None
        lr = line_range_from_id(rid)
        if lr:
            line, line_end, col = lr
        else:
            line = core.get("span_start") or 1
            line_end, col = line, None
        return {"spec": f"git:{repo}@HEAD:{path}", "text": text,
                "line": int(line), "line_end": int(line_end), "col": col}
    return None


def byte_line_starts(text: str) -> list[int]:
    starts, pos = [], 0
    for line in text.splitlines(keepends=True):
        starts.append(pos)
        pos += len(line.encode("utf-8"))
    return starts


def target_byte_range(text: str, line: int, line_end: int, col: int | None) -> tuple[int, int]:
    starts = byte_line_starts(text)
    n = len(starts)
    a = max(1, min(line, n))
    b = max(a, min(line_end or a, n))
    start = starts[a - 1]
    end = (starts[b - 1] + len(text.splitlines(keepends=True)[b - 1].encode("utf-8")))
    if col and col >= 0:
        # the column is a 1-based character offset in the line for some sources;
        # if it lands inside the line, narrow the start to that byte position
        line_bytes = text.splitlines(keepends=True)[a - 1].encode("utf-8")
        c = min(max(col, 0), len(line_bytes) - 1)
        # only narrow when col actually points inside the line (not a column 0)
        if c >= 0:
            start = min(max(start + c, start), end - 1)
    return start, end


def byte_to_line(text: str, offset: int) -> int:
    return text.encode("utf-8")[:offset].count(b"\n") + 1


def overlaps(a: tuple[int, int], b: tuple[int, int]) -> int:
    return max(0, min(a[1], b[1]) - max(a[0], b[0]))


def api_tail(api: str | None) -> str:
    if not api:
        return ""
    return api.split("::")[-1].strip()


def select(region: dict, target: tuple[int, int], api: str) -> tuple[dict | None, dict | None]:
    """Pick the call / deref in `region` that the row's API and span point at."""
    calls = region.get("calls") or []
    best, best_score = None, None
    tail = api_tail(api)
    for c in calls:
        sp = (c["span"][0], c["span"][1])
        score = overlaps(sp, target)
        callee = (c.get("callee") or "").split("::")[-1]
        resolved = (c.get("resolved") or "")
        if tail and (callee == tail or resolved.split("::")[-1] == tail):
            score += 1000
        if best is None or score > best_score:
            best, best_score = c, score
    deref, dscore = None, None
    for d in region.get("derefs") or []:
        sp = (d["offset"], d["offset"] + len((d.get("snippet") or "").encode("utf-8")))
        score = overlaps(sp, target)
        if tail in ("deref", "ptr::deref", "dereference"):
            score += 1000
        if deref is None or score > dscore:
            deref, dscore = d, score
    return best, deref


def fn_context(inv: dict, offset: int) -> dict | None:
    covering = [f for f in inv.get("functions") or []
                if f["span"][0] <= offset < f["span"][1]]
    if not covering:
        return None
    return min(covering, key=lambda f: f["span"][1] - f["span"][0])


def row_features(row: dict, inv: dict, text: str, line: int, line_end: int,
                 col: int | None) -> dict:
    target = target_byte_range(text, line, line_end, col)
    regions = inv.get("regions") or []
    candidates = []
    for r in regions:
        ov = overlaps((r["start"], r["end"]), target)
        if ov > 0:
            candidates.append((ov, r))
    match = "region"
    distance = 0
    if not candidates:
        match = "nearest"
        tl = byte_to_line(text, target[0])
        nearest = []
        for r in regions:
            rl = byte_to_line(text, r["start"])
            rl_end = byte_to_line(text, max(r["end"] - 1, r["start"]))
            dist = 0 if rl <= tl <= rl_end else min(abs(rl - tl), abs(rl_end - tl))
            nearest.append((-dist, r))
        nearest.sort(key=lambda x: -x[0])
        distance = -nearest[0][0] if nearest else 999
        candidates = nearest
    if not candidates:
        return {"engine_ok": True, "matched": "none"}
    # prefer a region whose call matches the row's api, then overlap
    def region_score(item):
        ov, r = item
        tail = api_tail(row.get("api_guess"))
        hit = 0
        for c in r.get("calls") or []:
            callee = (c.get("callee") or "").split("::")[-1]
            resolved = c.get("resolved") or ""
            if tail and (callee == tail or resolved.split("::")[-1] == tail):
                hit = 1
        return (hit, ov, -abs(r["end"] - r["start"]))
    candidates.sort(key=region_score, reverse=True)
    ov, region = candidates[0]
    call, deref = select(region, target, row.get("api_guess") or "")
    fn = fn_context(inv, region["start"])
    origins = Counter()
    if call:
        for o in call.get("arg_origins") or []:
            origins[o] += 1
    guards = sorted(set((call or {}).get("guards_dominating") or []))
    fn_guards = sorted(set((fn or {}).get("guards") or []))
    return {
        "engine_ok": True,
        "matched": match if candidates else "none",
        "match_distance_lines": distance,
        "region_kind": region.get("kind"),
        "region_lines": byte_to_line(text, max(region["end"] - 1, region["start"]))
                        - byte_to_line(text, region["start"]) + 1,
        "region_calls": len(region.get("calls") or []),
        "region_derefs": len(region.get("derefs") or []),
        "call_present": call is not None,
        "call_callee": (call or {}).get("callee"),
        "call_resolved": (call or {}).get("resolved"),
        "call_is_method": bool((call or {}).get("is_method")),
        "call_n_args": len((call or {}).get("args") or []),
        "arg_origins": {o: origins.get(o, 0) for o in ORIGINS},
        "recv_origin": (call or {}).get("recv_origin"),
        "guards_dominating": guards,
        "guard_depth": int((call or {}).get("guard_depth") or (deref or {}).get("guard_depth") or 0),
        "deref_present": deref is not None,
        "deref_raw_ptr": (deref or {}).get("raw_ptr"),
        "fn_name": (fn or {}).get("name"),
        "fn_is_unsafe": (fn or {}).get("is_unsafe"),
        "fn_is_pub": (fn or {}).get("is_pub"),
        "fn_signature": (fn or {}).get("signature") or "",
        "fn_guards": fn_guards,
        "fn_guards_n": len(fn_guards),
    }


def inventory_for(path: Path, spec: str) -> dict | None:
    key = hashlib.sha1(spec.encode()).hexdigest()
    cached = INV / f"{key}.json"
    if cached.exists():
        try:
            return json.loads(cached.read_text())
        except json.JSONDecodeError:
            pass
    if not ENGINE.exists():
        raise SystemExit(f"missing engine: {ENGINE}; build with safeify-lint/cargo.sh build --release")
    p = subprocess.run([str(ENGINE), "--inventory", str(path)],
                       capture_output=True, text=True, timeout=900)
    INV.mkdir(parents=True, exist_ok=True)
    if p.returncode != 0:
        cached.write_text(json.dumps({"error": p.stderr[-500:]}))
        return None
    data = json.loads(p.stdout)
    INV.mkdir(parents=True, exist_ok=True)
    cached.write_text(json.dumps(data))
    return data


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["features", "stats"], default="features")
    ap.add_argument("--jobs", type=int, default=3)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()
    rows = [json.loads(x) for x in CORPUS.open() if x.strip()]
    core = {r["id"]: r for r in
            (json.loads(x) for x in CORE.open() if x.strip())}
    if args.limit:
        rows = rows[:args.limit]

    resolved = {}
    for r in rows:
        got = resolve(r, core.get(r["id"]))
        if got:
            resolved[r["id"]] = got
    # write source files and collect unique specs
    specs = {}
    for i, got in resolved.items():
        key = hashlib.sha1(got["spec"].encode()).hexdigest()
        p = SRC / f"{key}.rs"
        specs.setdefault(got["spec"], p)
        if not p.exists():
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text(got["text"])
        got["path"] = p

    print(f"resolved {len(resolved)}/{len(rows)} rows, "
          f"{len(specs)} unique sources", flush=True)
    keys = list(specs)
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        list(pool.map(lambda k: inventory_for(specs[k], k), keys))

    out = []
    stats = Counter()
    for r in rows:
        got = resolved.get(r["id"])
        if not got:
            out.append({"id": r["id"], "source": r["source"], "engine_ok": False,
                        "matched": "unresolved"})
            stats["unresolved"] += 1
            continue
        inv_path = INV / f"{hashlib.sha1(got['spec'].encode()).hexdigest()}.json"
        inv = None
        if inv_path.exists():
            try:
                inv = json.loads(inv_path.read_text())
            except json.JSONDecodeError:
                inv = None
        if not inv or "regions" not in inv:
            out.append({"id": r["id"], "source": r["source"], "engine_ok": False,
                        "matched": "engine_error"})
            stats["engine_error"] += 1
            continue
        f = row_features(r, inv, got["text"], got["line"], got["line_end"], got["col"])
        f.update({"id": r["id"], "source": r["source"], "line": got["line"]})
        out.append(f)
        stats[f.get("matched", "?")] += 1
    DEST.write_text("\n".join(json.dumps(x, ensure_ascii=False) for x in out) + "\n")
    by_split = Counter()
    for r, f in zip(rows, out):
        by_split[r["split"]] += 1 if f.get("engine_ok") and f.get("matched") in ("region", "nearest") else 0
    print(json.dumps({"rows": len(rows), "match": dict(stats), "by_split_matched": dict(by_split)}, indent=1))
    if args.stage == "stats":
        (OUT / "hazard_engine_features_v0.1_stats.json").write_text(
            json.dumps({"rows": len(rows), "match": dict(stats),
                        "by_split_matched": dict(by_split)}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
