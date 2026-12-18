#!/usr/bin/env python3
"""Build the seven-type safety-contract dataset from the published std annotations.

Input:
  external/safety_tags_std_52077ed.json  (Rao et al., commit 52077ed...)
  out/functions.jsonl                    (extract_functions.rs output)

Output:
  out/dataset.jsonl, out/label_mapping.json, out/splits.json,
  out/build_stats.json, out/build_stats.md

The published keys are joined to extracted source functions by qualified-path
candidates. Exact token-normalised duplicates are collapsed; one representative
keeps the union of labels. Only functions with at least one of the seven target
types are retained (the plan's scope). Functions with no target type are counted
and reported.
"""

from __future__ import annotations

import collections
import hashlib
import itertools
import json
import random
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
LABELS_PATH = ROOT / "external" / "safety_tags_std_52077ed.json"
FUNCTIONS_PATH = OUT / "functions.jsonl"

TYPES = [
    "ValidPointer",
    "Aligned",
    "InBounds",
    "NumericRange",
    "Initialized",
    "AliasOwnership",
    "ValidValue",
]

# Frozen tag-to-contract-type mapping. See label_mapping.json for provenance.
MAPPING = {
    "ValidPointer": {"ValidPtr", "!Null", "Allocated", "Ptr2Ref", "Null"},
    "Aligned": {"Aligned", "Layout", "Size", "DoubleAligned"},
    "InBounds": {"InBounded", "NonOverlap", "!Size"},
    "NumericRange": {"ValidNum"},
    "Initialized": {"Init"},
    "AliasOwnership": {"Alias", "Owning", "Alive"},
    "ValidValue": {
        "Typed",
        "ValidString",
        "ValidCStr",
        "Unwrap",
        "ValidSlice",
        "ValidTraitObj",
        "Unreachable",
    },
}


def sha256(path: Path) -> str:
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def load_labels():
    return json.loads(LABELS_PATH.read_text())


def normalized_tags(label_entry) -> set[str]:
    """Union parameter-level tag lists and normalise the published spellings."""
    out = set()
    for labels in label_entry.values():
        for tag in labels:
            tag = tag.strip()
            if not tag:
                continue
            tag = tag.replace("Ownning", "Owning").rstrip("|").strip()
            if tag:
                out.add(tag)
    return out


def tag_types(tags: set[str]) -> list[str]:
    return [t for t in TYPES if tags & MAPPING[t]]


def candidate_paths(row) -> set[str]:
    """Rustdoc-style path candidates for one extracted function."""
    mod, fn = row["module"], row["fn"]
    owner, trait = row.get("type") or "", row.get("trait") or ""
    out = {f"{mod}::{fn}"}
    if owner:
        out.add(f"{mod}::{owner}::{fn}")
    if trait:
        out.add(f"{mod}::{trait}::{fn}")
    if owner and trait:
        out.add(f"{mod}::{trait}::{owner}::{fn}")
        out.add(f"{mod}::{owner}::{trait}::{fn}")
    return out


def matches_labels(funcs, labels):
    by_key = collections.defaultdict(list)
    for idx, row in enumerate(funcs):
        for key in candidate_paths(row):
            by_key[key].append(idx)
    func_to_keys = collections.defaultdict(list)
    key_instances = collections.defaultdict(list)
    for key in labels:
        hits = by_key.get(key, [])
        key_instances[key] = hits
        for idx in hits:
            func_to_keys[idx].append(key)
    return func_to_keys, key_instances


def normalized_code(row) -> str:
    text = (row.get("signature", "") + " " + row.get("body", "")).lower()
    return re.sub(r"\s+", " ", text).strip()


def code_hash(row) -> str:
    return hashlib.sha256(normalized_code(row).encode()).hexdigest()


def make_id(row) -> str:
    base = "::".join(
        x for x in [row["module"], row.get("type", ""), row.get("trait", ""), row["fn"]] if x
    )
    return re.sub(r"[^A-Za-z0-9_:]+", "_", base)


def build_rows(funcs, labels):
    func_to_keys, key_instances = matches_labels(funcs, labels)
    rows = []
    for idx, keys in func_to_keys.items():
        tags = set()
        label_keys = []
        for key in keys:
            label_keys.append(key)
            tags |= normalized_tags(labels[key])
        row = dict(funcs[idx])
        row["label_keys"] = sorted(label_keys)
        row["tags"] = sorted(tags)
        row["labels"] = tag_types(tags)
        row["group"] = "::".join(row["module"].split("::")[:2])
        row["id"] = make_id(row)
        row["code_hash"] = code_hash(row)
        rows.append(row)

    # Collapse exact token-normalised duplicate code. One representative keeps
    # the union of labels; all member identities are retained for audit.
    by_hash = collections.defaultdict(list)
    for row in rows:
        by_hash[row["code_hash"]].append(row)
    dedup = []
    conflicts = 0
    for shash, members in by_hash.items():
        member_labels = {tuple(sorted(m["labels"])) for m in members}
        if len(member_labels) > 1:
            conflicts += 1
        rep = dict(members[0])
        rep["labels"] = sorted({t for m in members for t in m["labels"]})
        rep["tags"] = sorted({t for m in members for t in m["tags"]})
        rep["label_keys"] = sorted({k for m in members for k in m["label_keys"]})
        rep["duplicate_instances"] = [
            {
                "module": m["module"],
                "fn": m["fn"],
                "type": m.get("type", ""),
                "trait": m.get("trait", ""),
                "file": m["file"],
            }
            for m in members
        ]
        dedup.append(rep)

    return {
        "func_to_keys": func_to_keys,
        "key_instances": key_instances,
        "all_rows": rows,
        "dedup_rows": dedup,
        "dedup_conflicts": conflicts,
    }


def choose_test_groups(typed_rows, k=6, target_rows=48, min_per_type=6):
    """Deterministic subset search over top-level module groups.

    This is a stratified group split: it uses only labels and group membership
    to ensure the frozen test set has support for every target type. It does
    not use any model result.
    """
    by_group = collections.defaultdict(list)
    for row in typed_rows:
        by_group[row["group"]].append(row)
    groups = sorted(by_group)
    positives = {t: sum(t in r["labels"] for r in typed_rows) for t in TYPES}
    total = len(typed_rows)
    best = None
    for combo in itertools.combinations(range(len(groups)), k):
        chosen = [groups[i] for i in combo]
        rows = [r for g in chosen for r in by_group[g]]
        n = len(rows)
        if not (target_rows - 3 <= n <= target_rows + 3):
            continue
        counts = collections.Counter(t for r in rows for t in r["labels"])
        if any(counts[t] < min_per_type for t in TYPES):
            continue
        score = ((n - target_rows) / target_rows) ** 2
        for t in TYPES:
            expected = 0.2 * positives[t]
            score += ((counts[t] - expected) / max(expected, 1.0)) ** 2
        if best is None or (score, chosen) < (best[0], best[1]):
            best = (score, chosen, rows, counts)
    if best is None:
        raise SystemExit("no acceptable test split under the pre-registered constraints")
    return best


def assign_cv_folds(groups, by_group, seed):
    """Greedy five-fold group assignment balancing size and type counts."""
    rng = random.Random(seed)
    order = sorted(groups, key=lambda g: (-len(by_group[g]), g))
    rng.shuffle(order)
    order.sort(key=lambda g: -len(by_group[g]))
    fold_rows = {i: [] for i in range(5)}
    fold_types = {i: collections.Counter() for i in range(5)}
    assignment = {}
    for group in order:
        rows = by_group[group]
        counts = collections.Counter(t for r in rows for t in r["labels"])
        best_fold, best_score = None, None
        for fold in range(5):
            size = len(fold_rows[fold])
            # Balance total rows and each type's count across validation folds.
            score = (size + len(rows)) ** 2
            for t in TYPES:
                score += 4 * (fold_types[fold][t] + counts[t]) ** 2
            if best_score is None or (score, fold) < (best_score, best_fold):
                best_score, best_fold = score, fold
        assignment[group] = best_fold
        fold_rows[best_fold].extend(rows)
        fold_types[best_fold].update(counts)
    return assignment, fold_rows, fold_types


def support(rows):
    return {t: sum(t in r["labels"] for r in rows) for t in TYPES}


def main() -> int:
    funcs = [json.loads(line) for line in FUNCTIONS_PATH.open() if line.strip()]
    labels = load_labels()
    built = build_rows(funcs, labels)
    all_rows = built["all_rows"]
    dedup = built["dedup_rows"]
    typed = [r for r in dedup if r["labels"]]
    no_type = [r for r in dedup if not r["labels"]]

    # The plan's data gate.
    if len(typed) < 200:
        raise SystemExit(f"typed dataset too small: {len(typed)} < 200")
    for t in TYPES:
        if support(typed)[t] < 30:
            raise SystemExit(f"type {t} has <30 positives; use the five-category fallback")

    score, test_groups, test_rows, test_counts = choose_test_groups(typed)
    train_rows = [r for r in typed if r["group"] not in set(test_groups)]

    by_group = collections.defaultdict(list)
    for row in train_rows:
        by_group[row["group"]].append(row)
    train_groups = sorted(by_group)
    repeats = []
    for seed in [20261217, 20261218, 20261219]:
        assignment, fold_rows, fold_types = assign_cv_folds(train_groups, by_group, seed)
        repeats.append(
            {
                "seed": seed,
                "groups": assignment,
                "fold_sizes": {str(i): len(fold_rows[i]) for i in range(5)},
                "fold_support": {
                    str(i): {t: fold_types[i][t] for t in TYPES} for i in range(5)
                },
            }
        )

    # Give each retained row a stable dataset id; duplicate instances keep their
    # own ids in the audit, the representative id is the row's id.
    for row in typed:
        row["split"] = "test" if row["group"] in set(test_groups) else "train"

    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "dataset.jsonl").open("w") as f:
        for row in typed:
            f.write(json.dumps(row, ensure_ascii=False, sort_keys=True) + "\n")

    mapping = {
        "types": TYPES,
        "tag_to_type": {t: sorted(MAPPING[t]) for t in TYPES},
        "unmapped_tags": sorted(
            {
                tag
                for key in labels
                for tag in normalized_tags(labels[key])
                if not any(tag in MAPPING[t] for t in TYPES)
            }
        ),
        "rules": [
            "Parameter-level tag lists are unioned to a function-level tag set.",
            "Trailing '|' variants are merged; 'Ownning' is normalised to 'Owning'.",
            "A type is positive when at least one of its mapped tags is present.",
        ],
        "source": {
            "path": "external/safety_tags_std_52077ed.json",
            "repo": "https://github.com/safer-rust/safety-tags",
            "commit": "52077ed142e618ddf2e694c9f552fc2c860644f8",
            "paper": "https://arxiv.org/abs/2504.21312",
            "file": "data/std.json",
            "sha256": sha256(LABELS_PATH),
            "license": "no repository license returned by GitHub API on 2026-12-17",
        },
    }
    (OUT / "label_mapping.json").write_text(json.dumps(mapping, indent=2) + "\n")

    splits = {
        "test_groups": test_groups,
        "test_size": len(test_rows),
        "test_support": support(test_rows),
        "test_selection_score": score,
        "test_selection": {
            "k": len(test_groups),
            "target_rows": 48,
            "min_per_type": 6,
            "criterion": "search all 6-group subsets; minimise support/size imbalance subject to 45<=n<=51 and >=6 positives per type",
        },
        "cv_repeats": repeats,
        "group_counts": {
            "all_typed": len(typed),
            "train": len(train_rows),
            "test": len(test_rows),
            "groups_all": len({r["group"] for r in typed}),
            "groups_train": len(train_groups),
            "groups_test": len(test_groups),
        },
    }
    (OUT / "splits.json").write_text(json.dumps(splits, indent=2) + "\n")

    label_keys_matched = sum(1 for k, v in built["key_instances"].items() if v)
    label_keys_unmatched = sorted(k for k, v in built["key_instances"].items() if not v)
    stats = {
        "published_label_entries": len(labels),
        "published_tag_strings": len(
            {t for entry in labels.values() for t in normalized_tags(entry)}
        ),
        "label_keys_with_a_source_function": label_keys_matched,
        "source_instances_matched": len(all_rows),
        "deduplicated_instances": len(dedup),
        "dedup_conflicts": built["dedup_conflicts"],
        "typed_functions": len(typed),
        "no_target_type_functions": len(no_type),
        "typed_support": support(typed),
        "group_count": len({r["group"] for r in typed}),
        "test_groups": test_groups,
        "test_size": len(test_rows),
        "test_support": support(test_rows),
        "train_support": support(train_rows),
        "unmatched_label_key_examples": label_keys_unmatched[:20],
        "label_source_commit": "52077ed142e618ddf2e694c9f552fc2c860644f8",
        "labels_sha256": sha256(LABELS_PATH),
        "functions_sha256": sha256(FUNCTIONS_PATH),
        "dataset_sha256": sha256(OUT / "dataset.jsonl"),
        "splits_sha256": sha256(OUT / "splits.json"),
    }
    (OUT / "build_stats.json").write_text(json.dumps(stats, indent=2) + "\n")

    md = [
        "# Day-1 build stats",
        "",
        f"- Published label entries: {len(labels)}",
        f"- Label keys with an extracted source function: {label_keys_matched}/{len(labels)}",
        f"- Matched source instances (before dedupe): {len(all_rows)}",
        f"- Deduplicated instances: {len(dedup)} (conflicting-label groups: {built['dedup_conflicts']})",
        f"- Typed functions (>=1 of the seven): **{len(typed)}**",
        f"- No-target-type functions (excluded): {len(no_type)}",
        f"- Top-level module groups: {len({r['group'] for r in typed})}",
        "",
        "## Support (typed functions)",
        "",
        "| Type | Typed support | Test support |",
        "|---|---:|---:|",
    ]
    for t in TYPES:
        md.append(f"| {t} | {support(typed)[t]} | {support(test_rows)[t]} |")
    md += [
        "",
        f"Frozen test groups: `{', '.join(test_groups)}`",
        f"Test rows: {len(test_rows)}; train rows: {len(train_rows)}.",
        "",
        "## Notes",
        "",
        "- The published labels are the Rao et al. `data/std.json` annotations at commit `52077ed`.",
        "- 27 deduplicated functions have only out-of-scope tags (CopyTrait, Function_sp, System_sp, Opened, NonVolatile, Pinned) and are excluded, per the plan.",
        "- The source extraction is `safeify-data/contracts/out/functions.jsonl` from the syn 3 parser.",
        "- Deviation from the plan's 240 gate: 268 matched instances, 247 after dedupe, 220 typed (20 below the 240 target; the 200 floor is passed). The frozen test set has 45 functions, not the 50 human-label target; the human worksheet covers all 45.",
    ]
    (OUT / "build_stats.md").write_text("\n".join(md) + "\n")
    print("\n".join(md))
    return 0


if __name__ == "__main__":
    sys.exit(main())
