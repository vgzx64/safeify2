"""Phase C: build a fresh finding-level holdout pool (sites, no labels).

The learned unit is an **unsafe site**: a call inside an `unsafe` region, as
`safeify-ai/detect.py` finds it. The existing 105-sink gold set is synthetic
SafeNet testdata; a pool is real code from crates that appear in *none* of our
corpora (not in the 962-row transition corpus, not in the fix-link overlay), so
it can hold out against both.

Tags:
  - `v1` — the frozen pilot (149 sites, 32 crates, uniform API quotas);
  - `v2` — the binary-target sample (plan-review-v0.1 §3.7): fresh repos
    (other pools' repos are excluded) and, with `--enrich`, a higher site quota
    for the APIs that produced `Y` in v1, so the `Y` rate rises above 6.7 %.

Stages (idempotent, cached under .cache/holdout[_<tag>]/):
  1. repos: mirrors minus corpus mirrors minus overlay repos (by repo URL)
  2. files: `git grep` for the 18 judged APIs at the default-branch head
  3. extract with `git show <commit>:<path>` into .cache/holdout[_<tag>]/src/
  4. `detect.py --no-lsp` over the extracts, keep judged APIs
  5. write out/holdout_pool_<tag>.jsonl + out/holdout_pool_<tag>_manifest.json

Sites carry no verdict: labels are added blind in a separate pass
(`make_holdout_batches.py`).

Usage:
    python make_holdout_pool.py --repos 40 --files-per-repo 4          # v1
    python make_holdout_pool.py --tag v2 --enrich --repos 60 \\
        --files-per-repo 8 --per-api 20 --per-api-y 60 --per-repo 24
    python make_holdout_pool.py --tag v2 --stage sinks   # rerun detection only
"""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import subprocess
import sys
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from repo_identity import canon_url  # noqa: E402

ROOT = HERE.parents[1]
MIRROR = Path("/mnt/tc2015_p5/Code/rust_ecosystem/repos_mirror")
OVERLAY = Path("/mnt/tc2015_p5/Code/rust_ecosystem/compiler_result_v3")
CORPUS = HERE / "out/mechanism_dataset_v05.jsonl"
OUT = HERE / "out"
CACHE = ROOT / ".cache/holdout"
PY = ROOT / ".venv/bin/python"

# The judged API set is the KB's; one source of truth.
KB = ROOT / "safeify-data/synth/splits/kb_verdicts.json"
_KB_APIS = json.loads(KB.read_text())["apis"]
APIS = sorted(a for a in _KB_APIS if not a.startswith("_"))


def api_family(api: str) -> str | None:
    if api in APIS:
        return api
    tail = api.split("::")[-1]
    hits = [a for a in APIS if a.split("::")[-1] == tail]
    return hits[0] if len(hits) == 1 else None


GREP_PAT = "|".join(sorted({re.escape(a) for a in APIS}))
# Site-level enrichment for the binary `Y` target: APIs that produced `Y` in the
# v1 holdout at or above its 6.7 % base rate (as_ref 2/23, CStr::from_ptr 2/15,
# CString::from_raw 2/3, assume_init 1/6, offset_from 1/1). File-level weighting
# by API is useless here because `as_ref` alone matches most unsafe files.
Y_BIAS = ("as_ref", "CStr::from_ptr", "CString::from_raw", "assume_init",
          "offset_from")


def git(repo: Path, *args: str, timeout: int = 120):
    return subprocess.run(["git", "-C", str(repo), *args], capture_output=True,
                          text=True, errors="replace", timeout=timeout)


def fresh_repos(exclude: set[str]) -> list[Path]:
    corpus = {r["repo_key"] for r in map(json.loads, CORPUS.open())
              if r.get("repo_key")}
    overlay = {p.name for p in OVERLAY.iterdir() if p.is_dir()}
    out = []
    for repo in sorted(p for p in MIRROR.iterdir() if p.is_dir()):
        if repo.name in overlay or repo.name in exclude:
            continue
        url = git(repo, "config", "--get", "remote.origin.url").stdout.strip()
        if canon_url(url) in corpus:
            continue
        out.append(repo)
    return out


def head_commit(repo: Path) -> str | None:
    r = git(repo, "rev-parse", "HEAD")
    if r.returncode == 0 and r.stdout.strip():
        return r.stdout.strip()
    r = git(repo, "for-each-ref", "--count=1", "--format=%(objectname)", "refs/heads")
    return r.stdout.split()[0] if r.stdout.split() else None


def pick_files(repo: Path, commit: str, n: int, rng: random.Random):
    r = git(repo, "grep", "-l", "-E", GREP_PAT, commit, "--", "*.rs", timeout=180)
    if r.returncode != 0:
        return []
    files = []
    for line in r.stdout.splitlines():
        parts = line.split(":", 1)
        if len(parts) == 2:
            files.append(parts[1])
    files = [f for f in files if "/tests/" not in f and not f.startswith("tests/")]
    rng.shuffle(files)
    return files[:n]


def extract(repo: Path, commit: str, rel: str, dest_root: Path) -> Path | None:
    r = git(repo, "show", f"{commit}:{rel}")
    if r.returncode != 0 or not r.stdout.strip():
        return None
    dest = dest_root / repo.name / rel
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(r.stdout)
    return dest


def clip(text: str, cap: int = 2600) -> str:
    lines = text.strip("\n").splitlines()
    out = "\n".join(lines[:45])
    if len(lines) > 45:
        out += "\n...\n" + "\n".join(lines[-12:])
    return out[:cap]


def run_detect(files: list[Path], report: Path, jobs: int = 2) -> dict:
    """detect.py costs ~9 s/file and ~1 GB while it runs. Chunks are cached on
    disk, so a killed run resumes instead of restarting."""
    from concurrent.futures import ThreadPoolExecutor

    chunk = 20
    cdir = report.parent / "chunks"
    cdir.mkdir(parents=True, exist_ok=True)

    def one(i: int):
        dest = cdir / f"chunk_{i:03d}.json"
        if dest.exists():
            return json.loads(dest.read_text())["reports"]
        part = files[i * chunk:(i + 1) * chunk]
        if not part:
            return []
        tmp = cdir / f"tmp_{i:03d}.json"
        cmd = [str(PY), str(ROOT / "safeify-ai/detect.py"), "--no-lsp",
               *map(str, part), "--json", str(tmp)]
        p = subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True)
        if not tmp.exists():
            print(f"detect chunk {i} failed: {p.stderr[-300:]}", flush=True)
            return []
        reports = json.loads(tmp.read_text())["reports"]
        dest.write_text(json.dumps({"reports": reports}))
        tmp.unlink()
        print(f"chunk {i:03d}: {len(reports)} files, "
              f"{sum(len(r['sinks']) for r in reports)} sinks", flush=True)
        return reports

    n = (len(files) + chunk - 1) // chunk
    with ThreadPoolExecutor(max_workers=jobs) as pool:
        reports = [r for part in pool.map(one, range(n)) for r in part]
    report.write_text(json.dumps({"reports": reports}, indent=1))
    return {"reports": reports}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--repos", type=int, default=40)
    ap.add_argument("--files-per-repo", type=int, default=4)
    ap.add_argument("--seed", type=int, default=2026)
    ap.add_argument("--stage", choices=["all", "sinks"], default="all")
    ap.add_argument("--per-api", type=int, default=25)
    ap.add_argument("--per-api-y", type=int, default=60,
                    help="cap for Y_BIAS APIs when --enrich")
    ap.add_argument("--per-repo", type=int, default=10)
    ap.add_argument("--jobs", type=int, default=2)
    ap.add_argument("--tag", default="v1", help="pool/cache suffix; v2 = Y-enriched sample")
    ap.add_argument("--enrich", action="store_true",
                    help="raise the site quota for APIs that produced Y in v1")
    args = ap.parse_args()

    cache = ROOT / (".cache/holdout" if args.tag == "v1" else f".cache/holdout_{args.tag}")
    cache.mkdir(parents=True, exist_ok=True)
    src = cache / "src"
    picked = cache / "picked.json"
    report = cache / "detect.json"

    # Repos already sampled by another pool are excluded, so each pool is fresh.
    # v1 is the frozen pilot: keep its documented rerun unchanged.
    exclude = set()
    if args.tag != "v1":
        for p in OUT.glob("holdout_pool_*.jsonl"):
            if p.stem == f"holdout_pool_{args.tag}":
                continue
            exclude |= {r["repo"] for r in map(json.loads, p.open())}
    print(f"excluding {len(exclude)} repos from other pools", flush=True)

    if args.stage == "all":
        rng = random.Random(args.seed)
        repos = fresh_repos(exclude)
        rng.shuffle(repos)
        picks, srcs = [], []
        for repo in repos:
            if len(picks) >= args.repos:
                break
            commit = head_commit(repo)
            if not commit:
                continue
            files = pick_files(repo, commit, args.files_per_repo, rng)
            if len(files) < 2:
                continue
            got = []
            for rel in files:
                dest = extract(repo, commit, rel, src)
                if dest:
                    got.append({"path": rel, "local": str(dest)})
            if len(got) < 2:
                continue
            picks.append({"repo": repo.name, "commit": commit, "files": got})
            srcs.extend(got)
            print(f"{repo.name}@{commit[:8]}: {len(got)} files", flush=True)
        picked.write_text(json.dumps(picks, indent=1))
        files = [Path(f["local"]) for f in srcs]
        print(f"extracted {len(files)} files from {len(picks)} repos", flush=True)
    else:
        picks = json.loads(picked.read_text())
        files = [Path(f["local"]) for p in picks for f in p["files"]]

    rep = run_detect(files, report, jobs=args.jobs)
    commit_of = {str(Path(f["local"])): (p["repo"], p["commit"], f["path"])
                 for p in picks for f in p["files"]}

    rows, by_api, by_repo = [], Counter(), Counter()
    for r in rep["reports"]:
        local = r["file"]
        repo, commit, rel = commit_of.get(local, ("", "", ""))
        if r["sinks"]:
            try:
                body = Path(local).read_text(errors="replace")
            except OSError:
                body = ""
        for s in r["sinks"]:
            api = s["api"]
            fam = api_family(api)
            if fam is None:
                continue
            cap = args.per_api_y if args.enrich and fam in Y_BIAS else args.per_api
            if by_api[fam] >= cap or by_repo[repo] >= args.per_repo:
                continue
            region_text = ""
            if s.get("region"):
                a, b = s["region"]["span"]
                region_text = body[a:b]
            snippet = region_text or body[
                max(0, s["span"][0] - 600): s["span"][1] + 600]
            row = {
                "id": f"{repo}:{rel}:{s['line']}",
                "repo": repo,
                "commit": commit,
                "path": rel,
                "line": s["line"],
                "api": api,
                "api_family": fam,
                "call_text": s["call_text"],
                "args": s["args"],
                "region_kind": (s["region"] or {}).get("kind"),
                "fn_name": (s["fn"] or {}).get("name"),
                "fn_signature": (s["fn"] or {}).get("signature"),
                "guards": (s["fn"] or {}).get("guards"),
                "snippet": clip(snippet),
                "label": None,
            }
            rows.append(row)
            by_api[fam] += 1
            by_repo[repo] += 1

    OUT.mkdir(exist_ok=True)
    dest = OUT / f"holdout_pool_{args.tag}.jsonl"
    with dest.open("w") as f:
        for r in sorted(rows, key=lambda r: (r["api_family"], r["id"])):
            f.write(json.dumps(r, ensure_ascii=False) + "\n")
    manifest = {
        "pool": str(dest.relative_to(ROOT)),
        "sha256": hashlib.sha256(dest.read_bytes()).hexdigest(),
        "rows": len(rows),
        "repos": len({r["repo"] for r in rows}),
        "by_api_family": dict(by_api),
        "by_repo": dict(by_repo),
        "excluded_repos": {"corpus": "out/mechanism_dataset_v05.jsonl repo_key",
                           "overlay": str(OVERLAY),
                           "other_pools": sorted(str(p.name) for p in
                                                 OUT.glob("holdout_pool_*.jsonl")
                                                 if p.name != dest.name)},
        "enrich": {"on": args.enrich, "y_bias_apis": list(Y_BIAS),
                   "y_bias_cap": args.per_api_y, "other_cap": args.per_api,
                   "basis": "APIs with Y rate >= v1 base rate 6.7 %"},
        "seed": args.seed,
        "sites": "safeify-ai/detect.py --no-lsp, api in API_FAMILY",
        "label_target": "binary Y vs not-Y (plan-review-v0.1 §3.7)",
    }
    (OUT / f"holdout_pool_{args.tag}_manifest.json").write_text(json.dumps(manifest, indent=1))
    print(json.dumps({k: v for k, v in manifest.items() if k != "by_repo"}, indent=1))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
