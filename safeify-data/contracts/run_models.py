#!/usr/bin/env python3
"""Evaluate rules, delegation, LR, RF and HGB for the seven contract types.

All learned models are trained inside each training fold only. The frozen test
set is evaluated once for the final model families; no hyperparameter search is
performed. This script writes human-readable and JSON result files.
"""

from __future__ import annotations

import collections
import json
import math
import re
import warnings
from pathlib import Path

import numpy as np
import scipy
import scipy.sparse as sp
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import average_precision_score, precision_recall_fscore_support

warnings.filterwarnings("ignore")

ROOT = Path(__file__).resolve().parent
OUT = ROOT / "out"
LABELS_PATH = ROOT / "external" / "safety_tags_std_52077ed.json"

TYPES = [
    "ValidPointer",
    "Aligned",
    "InBounds",
    "NumericRange",
    "Initialized",
    "AliasOwnership",
    "ValidValue",
]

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

LR_ARMS = ["sig", "body", "full", "full_no_name", "full_no_precondition", "assisted"]
TREE_ARMS = ["full", "assisted"]
SEED = 20261217


def blank_string_contents(text: str) -> str:
    out = []
    i, n = 0, len(text)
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


def remove_macro(text: str, name: str) -> str:
    out, i = [], 0
    while True:
        j = text.find(name, i)
        if j < 0:
            out.append(text[i:])
            break
        out.append(text[i:j])
        k = j + len(name)
        while k < len(text) and text[k].isspace():
            k += 1
        if k >= len(text) or text[k] != "!":
            out.append(name)
            i = j + len(name)
            continue
        k += 1
        while k < len(text) and text[k].isspace():
            k += 1
        if k >= len(text) or text[k] not in "([{":
            out.append(name)
            i = j + len(name)
            continue
        opener = text[k]
        closer = {"(": ")", "[": "]", "{": "}"}[opener]
        depth = 0
        end = k
        while end < len(text):
            if text[end] == opener:
                depth += 1
            elif text[end] == closer:
                depth -= 1
                if depth == 0:
                    break
            end += 1
        if depth == 0:
            i = end + 1
        else:
            out.append(name)
            i = j + len(name)
    return "".join(out)


def extract_params(signature: str, fn: str) -> str:
    m = re.search(r"\bfn\s+" + re.escape(fn) + r"\b", signature)
    start = m.end() if m else 0
    open_at = signature.find("(", start)
    if open_at < 0:
        return ""
    depth = 0
    for i in range(open_at, len(signature)):
        if signature[i] == "(":
            depth += 1
        elif signature[i] == ")":
            depth -= 1
            if depth == 0:
                return signature[open_at + 1 : i]
    return ""


def signature_flags(signature: str, fn: str):
    params = extract_params(signature, fn)
    output = signature.split(")", 1)[1] if ")" in signature else ""
    return np.array(
        [
            bool(re.search(r"\*\s*(?:const|mut)\b", params)),
            bool(re.search(r"\*\s*mut\b", params)),
            bool(re.search(r"\b(len|length|count|size|offset|idx|index|new_size)\b", params)),
            bool(re.search(r"->\s*&", signature)),
            "MaybeUninit" in signature,
            bool(re.search(r"\b(str|char|u8|bool|NonZero)\b", params + " " + output)),
            bool(re.search(r"\bfn\s+\w+\s*<", signature)),
            "Allocator" in signature,
            bool(re.search(r"\bfn\s*\(", signature)),
        ],
        dtype=np.float32,
    )


def label_types_from_tags(tags):
    return [t for t in TYPES if tags & MAPPING[t]]


def normalized_tags(entry):
    out = set()
    for labels in entry.values():
        for tag in labels:
            tag = tag.strip()
            if tag:
                tag = tag.replace("Ownning", "Owning").rstrip("|").strip()
                if tag:
                    out.add(tag)
    return out


def build_callee_resolver():
    entries = json.loads(LABELS_PATH.read_text())
    by_last = collections.defaultdict(list)
    types_by_key = {}
    for key, entry in entries.items():
        labels = label_types_from_tags(normalized_tags(entry))
        types_by_key[key] = tuple(labels)
        by_last[key.split("::")[-1]].append(key)
    return by_last, types_by_key


def resolve_callees(row, by_last, types_by_key):
    """Conservative call resolution: only use a callee contract when all
    matching published APIs agree. Ambiguous names are ignored."""
    target = row["fn"]
    resolved_sets = []
    resolved = 0
    for call in row.get("calls", []):
        parts = call.split("::")
        last = parts[-1]
        if last == target:
            continue
        candidates = []
        if len(parts) > 1:
            suffix = "::" + call
            candidates = [k for k in types_by_key if k.endswith(suffix) or k == call]
        if not candidates:
            candidates = by_last.get(last, [])
        label_sets = {
            tuple(types_by_key[k]) for k in candidates if tuple(types_by_key[k])
        }
        if len(label_sets) == 1:
            resolved_sets.append(set(next(iter(label_sets))))
            resolved += 1
    union = set().union(*resolved_sets) if resolved_sets else set()
    return union, resolved


def load_rows():
    return [json.loads(line) for line in (OUT / "dataset.jsonl").open() if line.strip()]


def prepare_rows(rows):
    by_last, types_by_key = build_callee_resolver()
    prepared = []
    for row in rows:
        sig_clean = blank_string_contents(row["signature"])
        body_clean = blank_string_contents(row["body"])
        name = row["fn"]
        sig_no_name = re.sub(r"\b" + re.escape(name) + r"\b", "FN", sig_clean)
        body_no_name = re.sub(r"\b" + re.escape(name) + r"\b", "FN", body_clean)
        body_no_pre = remove_macro(body_clean, "assert_unsafe_precondition")
        callee_types, n_resolved = resolve_callees(row, by_last, types_by_key)
        prepared.append(
            {
                "row": row,
                "texts": {
                    "sig": sig_clean,
                    "body": body_clean,
                    "full": sig_clean + " " + body_clean,
                    "full_no_name": sig_no_name + " " + body_no_name,
                    "full_no_precondition": sig_clean + " " + body_no_pre,
                    "assisted": sig_clean + " " + body_clean,
                },
                "sig_flags": signature_flags(row["signature"], name),
                "has_precondition": float("assert_unsafe_precondition" in row["body"]),
                "callee": np.array(
                    [1.0 if t in callee_types else 0.0 for t in TYPES]
                    + [1.0 if callee_types else 0.0],
                    dtype=np.float32,
                ),
                "callee_types": sorted(callee_types),
                "callee_resolved": n_resolved,
            }
        )
    return prepared


def rule_predict(row):
    """Frozen, documented subset of Rao-style signature/name rules.

    These patterns are an interpretable baseline, not a reimplementation of the
    complete inference system in Rao et al. (2025).
    """
    sig = row["signature"]
    fn = row["fn"].lower()
    params = extract_params(sig, row["fn"]).lower()
    out = set()
    has_raw = bool(re.search(r"\*\s*(?:const|mut)\b", params))
    if has_raw:
        out.add("ValidPointer")
    if "align" in fn or re.search(r"\blayout\b|\balignment\b", sig.lower()):
        out.add("Aligned")
    if re.search(
        r"(get_unchecked|get_unchecked_mut|from_raw_parts|set_len|split_at|"
        r"split_at_mut|sub_ptr|offset_from|offset|byte_offset|byte_add|byte_sub|"
        r"^add$|^sub$)",
        fn,
    ):
        out.add("InBounds")
    if re.search(
        r"(unchecked|offset|add|sub|len|size|align|overflow|count|index|layout)",
        fn,
    ) or re.search(r"\b(len|length|count|size|offset|idx|index|new_size)\b", params):
        out.add("NumericRange")
    if (
        "assume_init" in fn
        or "uninitialized" in fn
        or "MaybeUninit" in sig
        or fn.startswith("read")
    ):
        out.add("Initialized")
    if re.search(
        r"(from_raw|from_ptr|from_inner|from_raw_parts|from_boxed|from_vec|clone_to_uninit)",
        fn,
    ):
        out.add("AliasOwnership")
    if re.search(
        r"(from_u32|from_u8|from_utf8|from_ascii|from_encoded_bytes|write_bytes|align_to|"
        r"transmute|zeroed)",
        fn,
    ):
        out.add("ValidValue")
    if re.search(r"(read|write|copy|swap|replace|align_to|transmute|from_raw_parts)", fn):
        out.add("Aligned")
    return out


def binary_rows(predictions):
    return np.array(
        [[1 if t in p else 0 for t in TYPES] for p in predictions], dtype=np.int64
    )


def metrics(y_true, y_pred):
    p, r, f, s = precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0
    )
    out = {}
    for i, t in enumerate(TYPES):
        out[t] = {
            "precision": float(p[i]),
            "recall": float(r[i]),
            "f1": float(f[i]),
            "support": int(s[i]),
        }
    out["macro_f1"] = float(np.mean(f))
    out["macro_precision"] = float(np.mean(p))
    out["macro_recall"] = float(np.mean(r))
    out["micro_f1"] = float(
        precision_recall_fscore_support(y_true, y_pred, average="micro", zero_division=0)[2]
    )
    return out


def macro_f1(y_true, y_pred):
    _, _, f, _ = precision_recall_fscore_support(
        y_true, y_pred, average=None, zero_division=0
    )
    return float(np.mean(f))


def bootstrap_ci(y_true, y_pred, groups, n=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    unique = sorted(set(groups))
    by_group = {g: np.where(np.array(groups) == g)[0] for g in unique}
    vals = []
    for _ in range(n):
        chosen = rng.choice(unique, size=len(unique), replace=True)
        idx = np.concatenate([by_group[g] for g in chosen])
        vals.append(macro_f1(y_true[idx], y_pred[idx]))
    vals = np.array(vals)
    return {
        "mean": float(vals.mean()),
        "lo": float(np.percentile(vals, 2.5)),
        "hi": float(np.percentile(vals, 97.5)),
    }


def paired_diff_ci(y_true, pred_a, pred_b, groups, n=1000, seed=SEED):
    rng = np.random.default_rng(seed)
    unique = sorted(set(groups))
    by_group = {g: np.where(np.array(groups) == g)[0] for g in unique}
    diffs = []
    for _ in range(n):
        chosen = rng.choice(unique, size=len(unique), replace=True)
        idx = np.concatenate([by_group[g] for g in chosen])
        diffs.append(macro_f1(y_true[idx], pred_a[idx]) - macro_f1(y_true[idx], pred_b[idx]))
    diffs = np.array(diffs)
    return {
        "mean": float(diffs.mean()),
        "lo": float(np.percentile(diffs, 2.5)),
        "hi": float(np.percentile(diffs, 97.5)),
    }


class FeatureCache:
    def __init__(self, prepared):
        self.prepared = prepared

    def flags(self, idxs, arm):
        arrs = []
        for i in idxs:
            p = self.prepared[i]
            if arm == "body":
                continue
            sf = p["sig_flags"]
            if arm in ("sig",):
                arrs.append(sf)
            else:
                pre = 0.0 if arm == "full_no_precondition" else p["has_precondition"]
                arrs.append(np.concatenate([sf, np.array([pre], dtype=np.float32)]))
        if not arrs:
            return None
        return np.vstack(arrs)

    def callee(self, idxs):
        return np.vstack([self.prepared[i]["callee"] for i in idxs])

    def fit_matrices(self, train_idx, eval_idx, arm, family, seed=SEED):
        texts = [self.prepared[i]["texts"][arm] for i in train_idx]
        ev_texts = [self.prepared[i]["texts"][arm] for i in eval_idx]
        vectorizer = TfidfVectorizer(
            analyzer="char",
            ngram_range=(2, 5),
            min_df=2,
            sublinear_tf=True,
            lowercase=True,
        )
        X_train = vectorizer.fit_transform(texts)
        X_eval = vectorizer.transform(ev_texts)
        flags_train = self.flags(train_idx, arm)
        flags_eval = self.flags(eval_idx, arm)
        callee_train = self.callee(train_idx) if arm == "assisted" else None
        callee_eval = self.callee(eval_idx) if arm == "assisted" else None
        if family == "lr":
            blocks_train, blocks_eval = [X_train], [X_eval]
            if flags_train is not None:
                blocks_train.append(sp.csr_matrix(flags_train))
                blocks_eval.append(sp.csr_matrix(flags_eval))
            if callee_train is not None:
                blocks_train.append(sp.csr_matrix(callee_train))
                blocks_eval.append(sp.csr_matrix(callee_eval))
            return sp.hstack(blocks_train, format="csr"), sp.hstack(
                blocks_eval, format="csr"
            )
        n_comp = min(120, max(2, X_train.shape[1] - 1))
        svd = TruncatedSVD(n_components=n_comp, random_state=seed)
        dense_train = svd.fit_transform(X_train)
        dense_eval = svd.transform(X_eval)
        blocks_train, blocks_eval = [dense_train], [dense_eval]
        if flags_train is not None:
            blocks_train.append(flags_train)
            blocks_eval.append(flags_eval)
        if callee_train is not None:
            blocks_train.append(callee_train)
            blocks_eval.append(callee_eval)
        return np.hstack(blocks_train), np.hstack(blocks_eval)


def predict_family(X_train, X_eval, y_train, family, seed=SEED):
    probs = np.zeros((X_eval.shape[0], len(TYPES)), dtype=np.float64)
    for t_idx in range(len(TYPES)):
        y = y_train[:, t_idx]
        if y.sum() == 0:
            probs[:, t_idx] = 0.0
            continue
        if y.sum() == len(y):
            probs[:, t_idx] = 1.0
            continue
        if family == "lr":
            clf = LogisticRegression(
                C=1.0,
                class_weight="balanced",
                solver="liblinear",
                max_iter=2000,
                random_state=seed,
            )
        elif family == "rf":
            clf = RandomForestClassifier(
                n_estimators=400,
                class_weight="balanced",
                random_state=seed,
                n_jobs=-1,
            )
        elif family == "hgb":
            clf = HistGradientBoostingClassifier(
                max_iter=200,
                class_weight="balanced",
                random_state=seed,
                early_stopping=False,
            )
        else:
            raise ValueError(family)
        clf.fit(X_train, y)
        probs[:, t_idx] = clf.predict_proba(X_eval)[:, 1]
    return probs


def eval_probs(y_true, probs):
    pred = (probs >= 0.5).astype(np.int64)
    return metrics(y_true, pred), pred


def per_type_ap(y_true, probs):
    out = {}
    for i, t in enumerate(TYPES):
        out[t] = (
            float(average_precision_score(y_true[:, i], probs[:, i]))
            if y_true[:, i].sum() > 0
            else None
        )
    return out


def main():
    import sklearn

    rows = load_rows()
    splits = json.loads((OUT / "splits.json").read_text())
    train_rows = [r for r in rows if r["split"] == "train"]
    test_rows = [r for r in rows if r["split"] == "test"]
    prepared = prepare_rows(rows)
    id_to_index = {p["row"]["id"]: i for i, p in enumerate(prepared)}
    train_idx = np.array([id_to_index[r["id"]] for r in train_rows])
    test_idx = np.array([id_to_index[r["id"]] for r in test_rows])
    y_train_full = np.array(
        [[1 if t in r["labels"] else 0 for t in TYPES] for r in train_rows],
        dtype=np.int64,
    )
    y_test_full = np.array(
        [[1 if t in r["labels"] else 0 for t in TYPES] for r in test_rows],
        dtype=np.int64,
    )
    cache = FeatureCache(prepared)

    # Callee coverage.
    callee_rows = [p for p in prepared if p["row"]["split"] == "train"]
    coverage = {
        "train_rows": len(callee_rows),
        "rows_with_at_least_one_resolved_callee": sum(p["callee_resolved"] > 0 for p in callee_rows),
        "resolved_calls": sum(p["callee_resolved"] for p in callee_rows),
        "rows_by_callee_type": {
            t: sum(t in p["callee_types"] for p in callee_rows) for t in TYPES
        },
    }
    (OUT / "callee_coverage.json").write_text(json.dumps(coverage, indent=2) + "\n")

    # Baselines.
    rule_preds_train = binary_rows(
        [rule_predict(prepared[i]["row"]) for i in train_idx]
    )
    rule_preds_test = binary_rows(
        [rule_predict(prepared[i]["row"]) for i in test_idx]
    )
    delegation_preds_train = np.array(
        [
            [1 if t in prepared[i]["callee_types"] else 0 for t in TYPES]
            for i in train_idx
        ],
        dtype=np.int64,
    )
    delegation_preds_test = np.array(
        [
            [1 if t in prepared[i]["callee_types"] else 0 for t in TYPES]
            for i in test_idx
        ],
        dtype=np.int64,
    )
    combined_train = np.maximum(rule_preds_train, delegation_preds_train)
    combined_test = np.maximum(rule_preds_test, delegation_preds_test)

    baseline = {
        "rules": {
            "train": metrics(y_train_full, rule_preds_train),
            "test": metrics(y_test_full, rule_preds_test),
        },
        "delegation": {
            "train": metrics(y_train_full, delegation_preds_train),
            "test": metrics(y_test_full, delegation_preds_test),
        },
        "rules_plus_delegation": {
            "train": metrics(y_train_full, combined_train),
            "test": metrics(y_test_full, combined_test),
        },
    }
    # Frequency baseline per fold; all training priors here are far below 0.5,
    # so the prediction is all negative. Keep the implementation explicit.
    freq_train = np.zeros_like(y_train_full)
    freq_test = np.zeros_like(y_test_full)
    for t_idx in range(len(TYPES)):
        if y_train_full[:, t_idx].mean() > 0.5:
            freq_train[:, t_idx] = 1
            freq_test[:, t_idx] = 1
    baseline["frequency"] = {
        "train": metrics(y_train_full, freq_train),
        "test": metrics(y_test_full, freq_test),
    }

    # CV predictions.
    repeats = splits["cv_repeats"]
    # Structure: cv[family][arm][repeat] = (probs, y_true, groups, fold_scores)
    cv = collections.defaultdict(lambda: collections.defaultdict(dict))
    for rep in repeats:
        seed = int(rep["seed"])
        fold_of_group = rep["groups"]
        for arm in LR_ARMS:
            for family in ["lr"]:
                oof = np.zeros((len(train_rows), len(TYPES)), dtype=np.float64)
                fold_scores = []
                for fold in range(5):
                    val_groups = {g for g, f in fold_of_group.items() if f == fold}
                    val_pos = [
                        i for i, r in enumerate(train_rows) if r["group"] in val_groups
                    ]
                    tr_pos = [
                        i for i, r in enumerate(train_rows) if r["group"] not in val_groups
                    ]
                    if not val_pos:
                        continue
                    X_tr, X_va = cache.fit_matrices(
                        train_idx[tr_pos], train_idx[val_pos], arm, family, seed=seed
                    )
                    p = predict_family(
                        X_tr, X_va, y_train_full[tr_pos], family, seed=seed
                    )
                    oof[val_pos] = p
                    fold_scores.append(metrics(y_train_full[val_pos], (p >= 0.5).astype(int))["macro_f1"])
                cv[family][arm][str(seed)] = {
                    "oof": oof,
                    "fold_macro_f1": fold_scores,
                }
        for arm in TREE_ARMS:
            for family in ["rf", "hgb"]:
                oof = np.zeros((len(train_rows), len(TYPES)), dtype=np.float64)
                fold_scores = []
                for fold in range(5):
                    val_groups = {g for g, f in fold_of_group.items() if f == fold}
                    val_pos = [
                        i for i, r in enumerate(train_rows) if r["group"] in val_groups
                    ]
                    tr_pos = [
                        i for i, r in enumerate(train_rows) if r["group"] not in val_groups
                    ]
                    if not val_pos:
                        continue
                    X_tr, X_va = cache.fit_matrices(
                        train_idx[tr_pos], train_idx[val_pos], arm, family, seed=seed
                    )
                    p = predict_family(
                        X_tr, X_va, y_train_full[tr_pos], family, seed=seed
                    )
                    oof[val_pos] = p
                    fold_scores.append(metrics(y_train_full[val_pos], (p >= 0.5).astype(int))["macro_f1"])
                cv[family][arm][str(seed)] = {
                    "oof": oof,
                    "fold_macro_f1": fold_scores,
                }

    # Aggregate CV results, with bootstrap CIs on the first repeat.
    cv_summary = {}
    primary_seed = str(repeats[0]["seed"])
    train_groups = [r["group"] for r in train_rows]
    for family in cv:
        for arm in cv[family]:
            per_repeat = []
            for seed_str, item in sorted(cv[family][arm].items()):
                probs = item["oof"]
                m, pred = eval_probs(y_train_full, probs)
                per_repeat.append(
                    {
                        "seed": int(seed_str),
                        "metrics": m,
                        "fold_macro_f1": item["fold_macro_f1"],
                    }
                )
            primary = cv[family][arm][primary_seed]["oof"]
            m0, pred0 = eval_probs(y_train_full, primary)
            cv_summary[f"{family}:{arm}"] = {
                "repeats": per_repeat,
                "mean_macro_f1": float(
                    np.mean([x["metrics"]["macro_f1"] for x in per_repeat])
                ),
                "std_macro_f1": float(
                    np.std([x["metrics"]["macro_f1"] for x in per_repeat])
                ),
                "precision_at_0.5": m0,
                "bootstrap_macro_f1": bootstrap_ci(
                    y_train_full, pred0, train_groups
                ),
                "average_precision": per_type_ap(y_train_full, primary),
            }

    # Baseline CV evaluation: rules/delegation are fixed; frequency is OOF-like
    # (all zero here); the signature-only LR is the sig:lr CV result.
    baseline["signature_lr"] = {
        "train": cv_summary["lr:sig"]["precision_at_0.5"],
        "bootstrap_macro_f1": cv_summary["lr:sig"]["bootstrap_macro_f1"],
    }
    # Best code-only baseline by CV macro-F1.
    code_only_baselines = {
        "frequency": baseline["frequency"]["train"]["macro_f1"],
        "rules": baseline["rules"]["train"]["macro_f1"],
        "signature_lr": cv_summary["lr:sig"]["mean_macro_f1"],
    }
    best_baseline_name = max(code_only_baselines, key=code_only_baselines.get)

    # Select final model families by CV macro-F1 for code-only and assisted.
    code_only_families = {
        f: cv_summary[f"{f}:full"]["mean_macro_f1"] for f in ["lr", "rf", "hgb"]
    }
    assisted_families = {
        f: cv_summary[f"{f}:assisted"]["mean_macro_f1"] for f in ["lr", "rf", "hgb"]
    }
    selected_code_family = max(code_only_families, key=code_only_families.get)
    selected_assisted_family = max(assisted_families, key=assisted_families.get)

    # Test evaluation for all families/arms (descriptive) and selected models.
    test_results = {}
    all_test_preds = {}
    for arm in LR_ARMS:
        for family in ["lr"]:
            X_tr, X_te = cache.fit_matrices(train_idx, test_idx, arm, family, seed=SEED)
            probs = predict_family(X_tr, X_te, y_train_full, family, seed=SEED)
            m, pred = eval_probs(y_test_full, probs)
            test_results[f"{family}:{arm}"] = {
                "metrics": m,
                "average_precision": per_type_ap(y_test_full, probs),
            }
            all_test_preds[f"{family}:{arm}"] = probs
    for arm in TREE_ARMS:
        for family in ["rf", "hgb"]:
            X_tr, X_te = cache.fit_matrices(train_idx, test_idx, arm, family, seed=SEED)
            probs = predict_family(X_tr, X_te, y_train_full, family, seed=SEED)
            m, pred = eval_probs(y_test_full, probs)
            test_results[f"{family}:{arm}"] = {
                "metrics": m,
                "average_precision": per_type_ap(y_test_full, probs),
            }
            all_test_preds[f"{family}:{arm}"] = probs
    baseline["test"] = {k: v["test"] for k, v in baseline.items() if "test" in v}

    # Bootstrap the test set (six groups, wide intervals; reported, not primary).
    test_groups = [r["group"] for r in test_rows]
    selected_probs = all_test_preds[f"{selected_code_family}:full"]
    _, selected_pred = eval_probs(y_test_full, selected_probs)
    test_bootstrap = bootstrap_ci(y_test_full, selected_pred, test_groups)
    test_paired = {}
    for name, pred in [
        ("rules", rule_preds_test),
        ("delegation", delegation_preds_test),
        ("rules_plus_delegation", combined_test),
    ]:
        test_paired[name] = paired_diff_ci(y_test_full, selected_pred, pred, test_groups)
    # CV paired difference vs the best code-only baseline.
    model_pred = (
        cv[selected_code_family]["full"][primary_seed]["oof"] >= 0.5
    ).astype(np.int64)
    baseline_preds = {
        "rules": rule_preds_train,
        "delegation": delegation_preds_train,
        "rules_plus_delegation": combined_train,
        "frequency": freq_train,
        "signature_lr": (
            cv["lr"]["sig"][primary_seed]["oof"] >= 0.5
        ).astype(np.int64),
    }
    cv_paired = {
        name: paired_diff_ci(y_train_full, model_pred, pred, train_groups)
        for name, pred in baseline_preds.items()
    }

    # Save human-readable and JSON outputs.
    config = {
        "sklearn": sklearn.__version__,
        "numpy": np.__version__,
        "scipy": scipy.__version__,
        "models": {
            "lr": "LogisticRegression(C=1.0, class_weight=balanced, liblinear, max_iter=2000)",
            "rf": "RandomForestClassifier(n_estimators=400, class_weight=balanced, n_jobs=-1)",
            "hgb": "HistGradientBoostingClassifier(max_iter=200, class_weight=balanced, early_stopping=False)",
        },
        "text": "TfidfVectorizer(analyzer=char, ngram_range=(2,5), min_df=2, sublinear_tf=True)",
        "trees_svd": 120,
        "threshold": 0.5,
        "seed": SEED,
        "rule_baseline": "frozen subset of Rao-style signature/name rules",
        "callee_resolution": "all matching published APIs must agree; self-name calls ignored",
        "test_evaluation": "test set is the frozen 45-row six-group split",
    }
    (OUT / "model_config.json").write_text(json.dumps(config, indent=2) + "\n")
    result = {
        "baselines": baseline,
        "cv": cv_summary,
        "model_selection": {
            "code_only_families": code_only_families,
            "assisted_families": assisted_families,
            "selected_code_only": selected_code_family,
            "selected_assisted": selected_assisted_family,
            "best_code_only_baseline": best_baseline_name,
        },
        "test": test_results,
        "test_bootstrap": test_bootstrap,
        "test_paired": test_paired,
        "cv_paired": cv_paired,
    }
    (OUT / "results.json").write_text(json.dumps(result, indent=2) + "\n")

    with (OUT / "test_predictions.jsonl").open("w") as f:
        for j, r in enumerate(test_rows):
            rec = {
                "id": r["id"],
                "labels": r["labels"],
                "preds": {
                    key: {
                        TYPES[t]: float(probs[j, t])
                        for t in range(len(TYPES))
                    }
                    for key, probs in all_test_preds.items()
                },
            }
            f.write(json.dumps(rec) + "\n")

    # Markdown summary.
    lines = ["# Safety-contract classifier: CV results", ""]
    lines += [
        "Threshold 0.5; macro-F1 over the seven types. Mean +/- sd over 3 repeated",
        "five-fold group CV. CIs are 1000 group-bootstrap resamples on the first repeat.",
        "",
        "| Model | mean macro-F1 | sd | bootstrap CI |",
        "|---|---:|---:|---|",
    ]
    for key, v in sorted(cv_summary.items()):
        ci = v["bootstrap_macro_f1"]
        lines.append(
            f"| {key} | {v['mean_macro_f1']:.3f} | {v['std_macro_f1']:.3f} | "
            f"{ci['lo']:.3f}-{ci['hi']:.3f} |"
        )
    lines += [
        "",
        "## Baselines (train subset)",
        "",
        "| Baseline | macro-F1 |",
        "|---|---:|",
    ]
    for name in ["frequency", "rules", "delegation", "rules_plus_delegation"]:
        lines.append(f"| {name} | {baseline[name]['train']['macro_f1']:.3f} |")
    lines += [f"| signature_lr | {cv_summary['lr:sig']['mean_macro_f1']:.3f} |"]
    lines += [
        "",
        "## Selected models",
        "",
        f"- Code-only family: **{selected_code_family}** (CV means: {code_only_families})",
        f"- Assisted family: **{selected_assisted_family}** (CV means: {assisted_families})",
        f"- Best code-only baseline: **{best_baseline_name}**",
        "",
        "## Frozen test set (45 functions; 6 groups)",
        "",
        "| Model | macro-F1 | precision | recall |",
        "|---|---:|---:|---:|",
    ]
    for key, v in sorted(test_results.items()):
        m = v["metrics"]
        lines.append(
            f"| {key} | {m['macro_f1']:.3f} | {m['macro_precision']:.3f} | {m['macro_recall']:.3f} |"
        )
    lines += [
        "",
        "Human-readable per-type detail is in `results.json`.",
        "",
        "## Interpretation constraints",
        "",
        "- Code-only excludes callee contract labels; the assisted arm adds them.",
        "- The test set is only 45 functions and six groups; its intervals are wide.",
        "- The published label set is the target; absence of a tag is not proof the",
        "  requirement is absent from the code.",
    ]
    (OUT / "results.md").write_text("\n".join(lines) + "\n")
    print("\n".join(lines))


if __name__ == "__main__":
    main()
