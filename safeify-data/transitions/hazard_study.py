"""Hazard study v0.2 — static-analysis evidence + text, RF/GB models.

Target: the hazard class of an unsafe site (why the unsafe operation is
needed). Primary task: the 10 locally determinable hazards; secondary: all 12.
Training labels: blind annotation (300), rule labels (745), or both combined
(annotation where available, rule otherwise). Evaluation labels: the blind
annotation on the frozen valid split (87 rows).

Feature blocks:
  text   — char n-gram TF-IDF of the pre-fix snippet
  api    — api_guess one-hot
  engine — safeify-lint inventory evidence: argument/receiver origins,
           dominating guards, region structure, enclosing function
           (`out/hazard_engine_features_v0.1.jsonl`)

Models: logistic regression (baseline), random forest, histogram gradient
boosting. Protocol: fit on train, score on the frozen valid split; repository
grouped 5-fold CV on the annotation-labelled train set.

Writes out/hazard_study_v0.2.{json,md}.
"""

from __future__ import annotations

import json
from pathlib import Path

import numpy as np
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.ensemble import HistGradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, confusion_matrix, f1_score,
                             precision_recall_fscore_support)
from sklearn.model_selection import StratifiedGroupKFold
from sklearn.preprocessing import MultiLabelBinarizer, OneHotEncoder, StandardScaler

from baseline_hazard import DETERMINABLE, ALL_CLASSES, model as baseline_model

HERE = Path(__file__).resolve().parent
OUT = HERE / "out"
TRAIN_LABELS = HERE / "adjudication/hazard_train"
VALID_LABELS = HERE / "adjudication/hazard_valid"
ENGINE_FEATURES = OUT / "hazard_engine_features_v0.1.jsonl"
ORIGINS = ("owned", "borrowed", "ffi", "alloc", "scalar", "null", "unknown")
N_BOOT = 1000
SEED = 0
FEATURE_SETS = [("text",), ("api",), ("engine",), ("text", "api"),
                ("text", "engine"), ("api", "engine"), ("text", "api", "engine")]
MODELS = ("lr", "rf", "hgb")


def read_labels(directory: Path) -> dict[str, str]:
    out = {}
    for path in sorted(directory.glob("labels_batch_*.jsonl")):
        for r in (json.loads(x) for x in path.open() if x.strip()):
            out[r["id"]] = r.get("hazard") or r.get("label")
    return out


def engine_tokens(row: dict, eng: dict) -> tuple[list[str], list[str], list[float]]:
    e = eng.get(row["id"]) or {}
    known = bool(e.get("engine_ok")) and e.get("matched") in ("region", "nearest")
    if known:
        cats = [
            f"region_kind={e.get('region_kind')}",
            f"recv_origin={e.get('recv_origin')}",
            f"matched={e.get('matched')}",
            f"fn_unsafe={e.get('fn_is_unsafe')}",
            f"fn_pub={e.get('fn_is_pub')}",
            f"deref_raw={e.get('deref_raw_ptr')}",
            f"callee={e.get('call_callee')}",
        ]
        guards = [f"dom_guard={g}" for g in e.get("guards_dominating") or []]
        guards += [f"fn_guard={g}" for g in e.get("fn_guards") or []]
    else:
        cats = [f"{k}=missing" for k in ("region_kind", "recv_origin", "matched",
                                         "fn_unsafe", "fn_pub", "deref_raw", "callee")]
        guards = []
    o = (e.get("arg_origins") or {}) if known else {}
    nums = [
        float(known),
        float(e.get("region_lines") or 0),
        float(e.get("region_calls") or 0),
        float(e.get("region_derefs") or 0),
        float(e.get("call_n_args") or 0),
        float(bool(e.get("call_is_method"))),
        float(e.get("guard_depth") or 0),
        float(len(e.get("guards_dominating") or [])),
        float(e.get("fn_guards_n") or 0),
        float(bool(e.get("deref_present"))),
        float(bool(e.get("call_present"))),
        float(bool(e.get("call_resolved"))),
        *[float(o.get(k, 0)) for k in ORIGINS],
    ]
    return cats, guards, nums


class Blocks:
    """Feature blocks fitted on one training set, applied to train and valid."""

    def __init__(self, train_rows, valid_rows, eng):
        texts_tr = [r["old_snippet"] for r in train_rows]
        texts_va = [r["old_snippet"] for r in valid_rows]
        self.tfidf = TfidfVectorizer(analyzer="char_wb", ngram_range=(2, 5),
                                     sublinear_tf=True, min_df=2)
        Xt_tr = self.tfidf.fit_transform(texts_tr)
        Xt_va = self.tfidf.transform(texts_va)
        self.text_lr = (Xt_tr, Xt_va)
        ncomp = min(120, Xt_tr.shape[1] - 1, max(2, len(train_rows) - 1))
        if ncomp > 1:
            self.svd = TruncatedSVD(n_components=ncomp, random_state=SEED)
            self.text_dense = (self.svd.fit_transform(Xt_tr),
                               self.svd.transform(Xt_va))
        else:
            self.text_dense = (np.zeros((len(train_rows), 0)),
                               np.zeros((len(valid_rows), 0)))
        self.api = OneHotEncoder(handle_unknown="ignore")
        A_tr = self.api.fit_transform([[r.get("api_guess") or "unknown"]
                                       for r in train_rows])
        A_va = self.api.transform([[r.get("api_guess") or "unknown"]
                                   for r in valid_rows])
        self.api_dense = (A_tr.toarray(), A_va.toarray())

        tok_tr = [engine_tokens(r, eng) for r in train_rows]
        tok_va = [engine_tokens(r, eng) for r in valid_rows]
        self.cat = MultiLabelBinarizer()
        cat_tr = self.cat.fit_transform([t[0] for t in tok_tr])
        cat_va = self.cat.transform([t[0] for t in tok_va])
        self.guard = MultiLabelBinarizer()
        guard_tr = self.guard.fit_transform([t[1] for t in tok_tr])
        guard_va = self.guard.transform([t[1] for t in tok_va])
        self.scaler = StandardScaler()
        N_tr = self.scaler.fit_transform(np.asarray([t[2] for t in tok_tr], dtype=float))
        N_va = self.scaler.transform(np.asarray([t[2] for t in tok_va], dtype=float))
        self.engine_dense = (np.hstack([cat_tr, guard_tr, N_tr]),
                             np.hstack([cat_va, guard_va, N_va]))
        self.engine_sparse = (sparse.csr_matrix(self.engine_dense[0]),
                              sparse.csr_matrix(self.engine_dense[1]))

    def sparse(self, blocks):
        parts_tr, parts_va = [], []
        for name in blocks:
            if name == "text":
                parts_tr.append(self.text_lr[0]); parts_va.append(self.text_lr[1])
            elif name == "api":
                A_tr, A_va = self.api_dense
                parts_tr.append(sparse.csr_matrix(A_tr))
                parts_va.append(sparse.csr_matrix(A_va))
            elif name == "engine":
                parts_tr.append(self.engine_sparse[0]); parts_va.append(self.engine_sparse[1])
        return sparse.hstack(parts_tr).tocsr(), sparse.hstack(parts_va).tocsr()

    def dense(self, blocks):
        parts_tr, parts_va = [], []
        for name in blocks:
            if name == "text":
                parts_tr.append(self.text_dense[0]); parts_va.append(self.text_dense[1])
            elif name == "api":
                parts_tr.append(self.api_dense[0]); parts_va.append(self.api_dense[1])
            elif name == "engine":
                parts_tr.append(self.engine_dense[0]); parts_va.append(self.engine_dense[1])
        return np.hstack(parts_tr), np.hstack(parts_va)


def make_model(kind: str):
    if kind == "lr":
        return LogisticRegression(class_weight="balanced", max_iter=3000, C=1.0,
                                  random_state=SEED)
    if kind == "rf":
        return RandomForestClassifier(n_estimators=400, class_weight="balanced_subsample",
                                      min_samples_leaf=1, random_state=SEED, n_jobs=-1)
    if kind == "hgb":
        return HistGradientBoostingClassifier(
            max_iter=200, learning_rate=0.05, max_leaf_nodes=15,
            min_samples_leaf=5, l2_regularization=1.0,
            class_weight="balanced", early_stopping=False, random_state=SEED)
    raise ValueError(kind)


def predict(b, tr, va, fs, kind, y_tr):
    if kind == "baseline_lr_full":
        m = baseline_model()
        m.fit([{"old_snippet": r["old_snippet"], "api_guess": r.get("api_guess")}
               for r in tr], y_tr)
        return m.predict([{"old_snippet": r["old_snippet"],
                           "api_guess": r.get("api_guess")} for r in va])
    X_tr, X_va = b.sparse(fs) if kind == "lr" else b.dense(fs)
    m = make_model(kind)
    m.fit(X_tr, y_tr)
    return m.predict(X_va)


def metrics(y_true, y_pred, classes, rows=None, ci=False):
    y_true = np.asarray(y_true); y_pred = np.asarray(y_pred)
    p, r, f, s = precision_recall_fscore_support(y_true, y_pred, labels=classes,
                                                 zero_division=0)
    out = {
        "n": len(y_true),
        "accuracy": float(accuracy_score(y_true, y_pred)),
        "macro_f1": float(f1_score(y_true, y_pred, labels=classes, average="macro",
                                   zero_division=0)),
        "per_class": {c: {"precision": float(p[i]), "recall": float(r[i]),
                          "f1": float(f[i]), "support": int(s[i])}
                      for i, c in enumerate(classes)},
    }
    cm = confusion_matrix(y_true, y_pred, labels=classes)
    pairs = sorted(((classes[i], classes[j], int(cm[i, j]))
                    for i in range(len(classes)) for j in range(len(classes))
                    if i != j and cm[i, j]), key=lambda t: -t[2])[:8]
    out["top_confusions"] = [{"true": a, "pred": b, "n": n} for a, b, n in pairs]
    if ci and rows is not None:
        rng = np.random.default_rng(3)
        repos = sorted({r["repo_key"] for r in rows})
        by_repo = {rp: [i for i, r in enumerate(rows) if r["repo_key"] == rp]
                   for rp in repos}
        accs, f1s = [], []
        for _ in range(N_BOOT):
            pick = rng.choice(len(repos), len(repos), replace=True)
            idx = [i for j in pick for i in by_repo[repos[j]]]
            accs.append(accuracy_score(y_true[idx], y_pred[idx]))
            f1s.append(f1_score(y_true[idx], y_pred[idx], labels=classes,
                                average="macro", zero_division=0))
        out["ci95"] = {"accuracy": [float(np.percentile(accs, 2.5)),
                                    float(np.percentile(accs, 97.5))],
                       "macro_f1": [float(np.percentile(f1s, 2.5)),
                                    float(np.percentile(f1s, 97.5))],
                       "clusters": len(repos)}
    return out


def run_section(train, valid, train_labels, valid_labels, classes, eng, with_ci=False,
                with_baseline=True, rule_labels=None):
    tr = [r for r in train if train_labels.get(r["id"]) in classes]
    va = [r for r in valid if valid_labels.get(r["id"]) in classes]
    y_tr = [train_labels[r["id"]] for r in tr]
    y_va = [valid_labels[r["id"]] for r in va]
    b = Blocks(tr, va, eng)
    arms = {}
    preds = {}
    for fs in FEATURE_SETS:
        for kind in MODELS:
            pred = predict(b, tr, va, fs, kind, y_tr)
            res = metrics(y_va, pred, classes, rows=va, ci=with_ci)
            res["train_rows"] = len(tr); res["valid_rows"] = len(va)
            name = f"{'+'.join(fs)}|{kind}"
            arms[name] = res
            preds[name] = pred
    if with_baseline:
        pred = predict(b, tr, va, ("text", "api"), "baseline_lr_full", y_tr)
        res = metrics(y_va, pred, classes, rows=va, ci=with_ci)
        res["train_rows"] = len(tr); res["valid_rows"] = len(va)
        arms["text+api|baseline_lr_full"] = res
        preds["text+api|baseline_lr_full"] = pred
    if rule_labels is not None:
        rule_pred = [rule_labels[r["id"]] for r in va]
        res = metrics(y_va, rule_pred, classes, rows=va, ci=with_ci)
        res["train_rows"] = 0; res["valid_rows"] = len(va)
        arms["rule_labeller"] = res
        preds["rule_labeller"] = rule_pred
    if with_ci:
        comparisons = {
            "text|lr vs text+api|lr": ("text|lr", "text+api|lr"),
            "text|lr vs text+engine|lr": ("text|lr", "text+engine|lr"),
            "text|lr vs text+api+engine|hgb": ("text|lr", "text+api+engine|hgb"),
            "text+api|lr vs text+api+engine|hgb": ("text+api|lr", "text+api+engine|hgb"),
            "text|lr vs text+api+engine|lr": ("text|lr", "text+api+engine|lr"),
            "text|lr vs rule_labeller": ("text|lr", "rule_labeller"),
            "text+api+engine|hgb vs rule_labeller": ("text+api+engine|hgb", "rule_labeller"),
        }
        arms["_paired"] = {
            k: paired_diff(y_va, preds[a], preds[c], va, classes)
            for k, (a, c) in comparisons.items()
        }
    return arms


def paired_diff(y_true, pred_a, pred_b, rows, classes, n_boot=N_BOOT):
    y_true = np.asarray(y_true); a = np.asarray(pred_a); b = np.asarray(pred_b)
    rng = np.random.default_rng(5)
    repos = sorted({r["repo_key"] for r in rows})
    by_repo = {rp: [i for i, r in enumerate(rows) if r["repo_key"] == rp]
               for rp in repos}
    da, df = [], []
    for _ in range(n_boot):
        pick = rng.choice(len(repos), len(repos), replace=True)
        idx = [i for j in pick for i in by_repo[repos[j]]]
        da.append(accuracy_score(y_true[idx], a[idx]) - accuracy_score(y_true[idx], b[idx]))
        df.append(f1_score(y_true[idx], a[idx], labels=classes, average="macro", zero_division=0)
                  - f1_score(y_true[idx], b[idx], labels=classes, average="macro", zero_division=0))
    return {"accuracy_diff": float(np.mean([accuracy_score(y_true, a) - accuracy_score(y_true, b)])),
            "accuracy_ci95": [float(np.percentile(da, 2.5)), float(np.percentile(da, 97.5))],
            "macro_f1_diff": float(np.mean([f1_score(y_true, a, labels=classes, average="macro", zero_division=0)
                                             - f1_score(y_true, b, labels=classes, average="macro", zero_division=0)])),
            "macro_f1_ci95": [float(np.percentile(df, 2.5)), float(np.percentile(df, 97.5))]}


def main() -> int:
    rows = [json.loads(x) for x in (OUT / "mechanism_dataset_v05.jsonl").open() if x.strip()]
    rules = {r["id"]: r["hazard"] for r in
             (json.loads(x) for x in (OUT / "hazard_labels.jsonl").open() if x.strip())}
    ann_train = read_labels(TRAIN_LABELS)
    ann_valid = read_labels(VALID_LABELS)
    eng = {r["id"]: r for r in
           (json.loads(x) for x in ENGINE_FEATURES.open() if x.strip())}
    train = [r for r in rows if r["split"] == "train"]
    valid = [r for r in rows if r["split"] == "valid"]
    assert (len(rows), len(train), len(valid)) == (962, 745, 87)
    assert len(ann_valid) == 87
    assert len(eng) == 962
    combined = {r["id"]: ann_train.get(r["id"], rules[r["id"]]) for r in train}
    label_sets = {"annotation": ann_train, "rule": rules, "combined": combined}

    report = {
        "dataset": "out/mechanism_dataset_v05.jsonl",
        "engine_features": "out/hazard_engine_features_v0.1.jsonl",
        "rows": {"train": len(train), "valid": len(valid)},
        "label_sizes": {"annotation_train": len(ann_train),
                        "annotation_valid": len(ann_valid)},
        "engine_coverage": {
            "train_matched": sum(1 for r in train if (eng.get(r["id"]) or {}).get("matched")
                                 in ("region", "nearest")),
            "valid_matched": sum(1 for r in valid if (eng.get(r["id"]) or {}).get("matched")
                                 in ("region", "nearest")),
        },
        "rule_vs_annotation_valid": {
            "agreement": float(np.mean([rules[r["id"]] == ann_valid[r["id"]]
                                        for r in valid if r["id"] in ann_valid])),
        },
        "tasks": {},
    }
    for train_name in ("annotation", "rule", "combined"):
        for task_name, classes in (("10", DETERMINABLE), ("12", ALL_CLASSES)):
            report["tasks"][f"{task_name}_{train_name}"] = run_section(
                train, valid, label_sets[train_name], ann_valid, classes, eng,
                with_ci=(train_name == "annotation" and task_name == "10"),
                rule_labels=rules)

    # grouped CV on the annotation-labelled train set (10 classes)
    tr = [r for r in train if ann_train.get(r["id"]) in DETERMINABLE]
    y = np.array([ann_train[r["id"]] for r in tr])
    groups = np.array([r["repo_key"] for r in tr])
    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    cv_arms = [(("text",), "lr"), (("text", "api"), "lr"), (("text", "api", "engine"), "lr"),
               (("text", "engine"), "lr"), (("text", "api", "engine"), "rf"),
               (("text", "api", "engine"), "hgb")]
    cv_pred = {a: np.empty(len(y), dtype=object) for a in cv_arms}
    for a_idx, b_idx in skf.split(np.zeros(len(y)), y, groups):
        tr_rows = [tr[i] for i in a_idx]; va_rows = [tr[i] for i in b_idx]
        blocks = Blocks(tr_rows, va_rows, eng)
        for fs, kind in cv_arms:
            pred = predict(blocks, tr_rows, va_rows, fs, kind,
                           [ann_train[r["id"]] for r in tr_rows])
            cv_pred[(fs, kind)][b_idx] = pred
    report["cv_annotation_10"] = {
        f"{'+'.join(fs)}|{kind}": {
            "n": len(y),
            "accuracy": float(accuracy_score(y, p)),
            "macro_f1": float(f1_score(y, p, labels=DETERMINABLE, average="macro",
                                       zero_division=0)),
        } for (fs, kind), p in cv_pred.items()
    }
    json.dump(report, open(OUT / "hazard_study_v0.2.json", "w"),
              indent=2, ensure_ascii=False)

    md = ["# Hazard study v0.2 — static-analysis evidence + text", "",
          f"Engine evidence matched {report['engine_coverage']['train_matched']}/"
          f"{len(train)} train and {report['engine_coverage']['valid_matched']}/"
          f"{len(valid)} valid rows. Valid annotation labels: {len(ann_valid)} rows; "
          f"rule vs annotation agreement {report['rule_vs_annotation_valid']['agreement']:.3f}.",
          ""]
    for sec in ("10_annotation", "12_annotation", "10_rule", "10_combined",
                "12_rule", "12_combined"):
        md += [f"## {sec}", "",
               "| arm | train | valid | accuracy | macro F1 |", "|---|---:|---:|---:|---:|"]
        for k, v in sorted(((k, v) for k, v in report["tasks"][sec].items()
                            if k != "_paired"),
                           key=lambda kv: -kv[1]["macro_f1"]):
            md.append(f"| {k} | {v['train_rows']} | {v['valid_rows']} | "
                      f"{v['accuracy']:.3f} | {v['macro_f1']:.3f} |")
        md.append("")
    md += ["## Repository-clustered 95 % CIs (annotation train, 10 classes)", "",
           "| arm | accuracy | 95 % CI | macro F1 | 95 % CI |", "|---|---:|---|---:|---|"]
    for k, v in sorted(((k, v) for k, v in report["tasks"]["10_annotation"].items()
                        if k != "_paired"),
                       key=lambda kv: -kv[1]["macro_f1"]):
        ci = v.get("ci95")
        if ci:
            md.append(f"| {k} | {v['accuracy']:.3f} | "
                      f"[{ci['accuracy'][0]:.3f}, {ci['accuracy'][1]:.3f}] | "
                      f"{v['macro_f1']:.3f} | [{ci['macro_f1'][0]:.3f}, "
                      f"{ci['macro_f1'][1]:.3f}] |")
    md += ["", "## Paired differences (annotation train, 10 classes, crate-clustered bootstrap)", "",
           "| comparison | accuracy diff | 95 % CI | macro F1 diff | 95 % CI |", "|---|---:|---|---:|---|"]
    for k, v in report["tasks"]["10_annotation"].get("_paired", {}).items():
        md.append(f"| {k} | {v['accuracy_diff']:+.3f} | "
                  f"[{v['accuracy_ci95'][0]:+.3f}, {v['accuracy_ci95'][1]:+.3f}] | "
                  f"{v['macro_f1_diff']:+.3f} | "
                  f"[{v['macro_f1_ci95'][0]:+.3f}, {v['macro_f1_ci95'][1]:+.3f}] |")
    md += ["", "## Grouped CV (annotation, 10 classes)", "",
           "| arm | n | accuracy | macro F1 |", "|---|---:|---:|---:|"]
    for k, v in report["cv_annotation_10"].items():
        md.append(f"| {k} | {v['n']} | {v['accuracy']:.3f} | {v['macro_f1']:.3f} |")
    md.append("")
    sec = report["tasks"]["10_annotation"]
    best = max(((k, v) for k, v in sec.items()
                if "engine" in k and "baseline" not in k and "macro_f1" in v),
               key=lambda kv: kv[1]["macro_f1"])
    md += [f"## Best engine arm on 10_annotation: {best[0]}", "",
           "| hazard | precision | recall | F1 | support |", "|---|---:|---:|---:|---:|"]
    for c, v in best[1]["per_class"].items():
        md.append(f"| {c} | {v['precision']:.3f} | {v['recall']:.3f} | "
                  f"{v['f1']:.3f} | {v['support']} |")
    md += ["", "Top confusions:", ""]
    for c in best[1]["top_confusions"]:
        md.append(f"- {c['true']} -> {c['pred']}: {c['n']}")
    (OUT / "hazard_study_v0.2.md").write_text("\n".join(md) + "\n")
    print("\n".join(md[:80]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
