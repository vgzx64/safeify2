"""Safety-filtered lexical retrieval baseline for the SafeNet task.

This is an audit/baseline, not a validated recommendation system. It ranks
only candidates marked ``kind=safe`` and ``verdict=Y`` from the fixed SafeNet
knowledge base, optionally augmented with verified training-only synthetic
safe examples. A hit means same (api, pattern_id) as the SafeNet label; it does
not independently establish semantic equivalence.

Use the validation split while developing. The sealed test split requires the
explicit ``--score-test-once`` flag and must be run only after the method and
threshold are frozen.
"""

from __future__ import annotations

import argparse
import json
import math
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity
from sklearn.linear_model import LogisticRegression


HERE = Path(__file__).resolve().parent
SYNTH_ROOT = HERE.parent
REPO_ROOT = SYNTH_ROOT.parents[1]
SAFE_NET = REPO_ROOT / "vendors" / "SafeNet"
OUT = SYNTH_ROOT / "out"
MANIFEST = HERE / "manifest.json"
GALLERY = HERE / "gallery.json"
VERDICTS = HERE / "kb_verdicts.json"


def load_json(path: Path) -> Any:
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def load_queries(split: str) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Return query rows for split and train rows used only to fit vocabulary."""
    manifest = load_json(MANIFEST)
    verdicts = load_json(VERDICTS)["apis"]
    cache = OUT / "ast_json_real" / "gh"
    selected: dict[str, list[dict[str, Any]]] = {"train": [], split: []}
    for rec in manifest["files"]:
        group = rec.get("split")
        if group not in selected:
            continue
        rel_path = rec["rel_path"]
        cache_path = cache / Path(rel_path).with_suffix(".json")
        text = load_json(cache_path)
        verdict = verdicts.get(rec["api"], {}).get(str(rec["pattern_id"]))
        selected[group].append({
            "id": rel_path,
            "api": rec["api"],
            "pattern_id": int(rec["pattern_id"]),
            "kind": rec["kind"],
            "verdict": verdict,
            "text": text,
        })
    queries = selected[split]
    train_rows = selected["train"]
    if not queries:
        raise ValueError(f"No usable {split} queries found in {MANIFEST}")
    if any(row["kind"] != "unsafe" for row in queries):
        raise ValueError("The SafeNet replacement benchmark expects unsafe queries")
    if any(row["verdict"] not in ("Y", "M", "N") for row in queries):
        raise ValueError("A query is missing a SafeNet Y/M/N verdict")
    return queries, train_rows


def load_candidates(pool: str, heldout_texts: set[str]) -> tuple[list[dict[str, Any]], int]:
    """Load safe, Y-labelled candidates; reject any sequence retaining unsafe syntax."""
    gallery = load_json(GALLERY)["apis"]
    candidates: list[dict[str, Any]] = []
    unsafe_syntax_filtered = 0
    for api, records in gallery.items():
        for rec in records:
            if rec.get("kind") != "safe" or rec.get("verdict") != "Y":
                continue
            if rec["text"] in heldout_texts:
                continue
            if "unsafe_token" in rec["text"].split():
                unsafe_syntax_filtered += 1
                continue
            code_path = SAFE_NET / "knowledgebase" / f"{rec['id']}.rs"
            candidates.append({
                "id": rec["id"], "api": api,
                "pattern_id": int(rec["pattern_id"]), "text": rec["text"],
                "source": "safenet_kb", "code_path": code_path,
            })

    if pool == "kb+synth":
        manifest_path = OUT / "pairs_manifest.jsonl"
        with manifest_path.open(encoding="utf-8") as f:
            for line in f:
                rec = json.loads(line)
                if (not rec.get("ok") or rec.get("kind") != "safe"
                        or rec.get("replaceability") != "Y"):
                    continue
                seq_path = OUT / rec["ast_json"]
                text = load_json(seq_path)
                if text in heldout_texts:
                    continue
                if "unsafe_token" in text.split():
                    unsafe_syntax_filtered += 1
                    continue
                candidates.append({
                    "id": rec["id"], "api": rec["api"],
                    "pattern_id": int(rec["pattern_id"]), "text": text,
                    "source": rec["source"],
                    "code_path": OUT / rec["rel_path"],
                })

    # Exact normalized duplicates should not receive multiple chances in a
    # top-k list. Keep the first deterministic source and record provenance.
    deduped: dict[tuple[str, int, str], dict[str, Any]] = {}
    for candidate in sorted(candidates, key=lambda x: (x["api"], x["pattern_id"], x["id"])):
        key = (candidate["api"], candidate["pattern_id"], candidate["text"])
        if key not in deduped:
            candidate["sources"] = [candidate.pop("source")]
            deduped[key] = candidate
        else:
            source = candidate.pop("source")
            if source not in deduped[key]["sources"]:
                deduped[key]["sources"].append(source)

    result = list(deduped.values())
    if not result:
        raise ValueError(f"Candidate pool {pool!r} contains no safe Y candidates")
    return result, unsafe_syntax_filtered


def load_synthetic_queries(heldout_texts: set[str]) -> list[dict[str, Any]]:
    """Use only unique, verified unsafe synthetic rows for training augmentation."""
    rows = []
    with (OUT / "pairs_manifest.jsonl").open(encoding="utf-8") as f:
        for line in f:
            rec = json.loads(line)
            if (not rec.get("ok") or rec.get("kind") != "unsafe"
                    or rec.get("replaceability") not in ("Y", "M", "N")):
                continue
            text = load_json(OUT / rec["ast_json"])
            if text in heldout_texts:
                continue
            rows.append({
                "id": rec["id"], "api": rec["api"],
                "pattern_id": int(rec["pattern_id"]),
                "verdict": rec["replaceability"], "text": text,
                "source": "synthetic",
            })
    return rows


def fit_vectorizer(candidates: list[dict[str, Any]],
                   train_rows: list[dict[str, Any]]) -> TfidfVectorizer:
    """Fit vocabulary on candidates and train queries, never valid/test text."""
    corpus = [row["text"] for row in candidates]
    corpus.extend(row["text"] for row in train_rows)
    vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(3, 5), min_df=1,
        sublinear_tf=True, norm="l2",
    )
    vectorizer.fit(corpus)
    return vectorizer


def retrieve(queries: list[dict[str, Any]], candidates: list[dict[str, Any]],
             vectorizer: TfidfVectorizer, top_k: int = 5) -> list[dict[str, Any]]:
    """Rank safe candidates within the query's known SafeNet API family."""
    candidate_by_api: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        candidate_by_api[candidate["api"]].append(candidate)

    result = []
    for query in queries:
        pool = candidate_by_api.get(query["api"], [])
        if pool:
            qvec = vectorizer.transform([query["text"]])
            cvec = vectorizer.transform([x["text"] for x in pool])
            scores = cosine_similarity(qvec, cvec).ravel()
            order = sorted(range(len(pool)),
                           key=lambda i: (-float(scores[i]), pool[i]["id"]))
            ranked = []
            for i in order[:top_k]:
                candidate = pool[i]
                ranked.append({
                    "id": candidate["id"],
                    "api": candidate["api"],
                    "pattern_id": candidate["pattern_id"],
                    "score": float(scores[i]),
                    "sources": candidate["sources"],
                    "code_path": str(candidate["code_path"]),
                    "same_pattern": candidate["pattern_id"] == query["pattern_id"],
                })
        else:
            ranked = []
        result.append({
            "id": query["id"], "api": query["api"],
            "pattern_id": query["pattern_id"],
            "verdict": query["verdict"],
            "has_candidate": bool(ranked),
            "ranked": ranked,
        })
    return result


def pair_text(query: dict[str, Any], candidate: dict[str, Any]) -> str:
    """Order-sensitive pair representation for the learned reranker."""
    return f"<QUERY> {query['text']} <CANDIDATE> {candidate['text']}"


def train_pair_reranker(train_queries: list[dict[str, Any]],
                        candidates: list[dict[str, Any]]) -> tuple[TfidfVectorizer, LogisticRegression]:
    """Fit a sparse pairwise LR reranker on API-matched candidate pairs."""
    by_api: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        by_api[candidate["api"]].append(candidate)

    texts, labels = [], []
    for query in train_queries:
        for candidate in by_api.get(query["api"], []):
            texts.append(pair_text(query, candidate))
            labels.append(int(query["verdict"] == "Y"
                              and query["pattern_id"] == candidate["pattern_id"]))
    if not texts or len(set(labels)) < 2:
        raise ValueError("Training data must contain both relevant and irrelevant pairs")

    vectorizer = TfidfVectorizer(
        analyzer="char_wb", ngram_range=(2, 5), min_df=2,
        max_features=100_000, sublinear_tf=True, norm="l2",
    )
    matrix = vectorizer.fit_transform(texts)
    model = LogisticRegression(
        class_weight="balanced", max_iter=2000, C=1.0, random_state=1234,
    )
    model.fit(matrix, labels)
    return vectorizer, model


def retrieve_pair_reranker(queries: list[dict[str, Any]],
                           candidates: list[dict[str, Any]],
                           vectorizer: TfidfVectorizer,
                           model: LogisticRegression,
                           top_k: int = 5) -> list[dict[str, Any]]:
    """Rank the safe candidate pool using learned pair relevance scores."""
    by_api: dict[str, list[dict[str, Any]]] = defaultdict(list)
    for candidate in candidates:
        by_api[candidate["api"]].append(candidate)

    result = []
    for query in queries:
        pool = by_api.get(query["api"], [])
        if pool:
            pair_matrix = vectorizer.transform([pair_text(query, c) for c in pool])
            scores = model.predict_proba(pair_matrix)[:, 1]
            order = sorted(range(len(pool)),
                           key=lambda i: (-float(scores[i]), pool[i]["id"]))
            ranked = []
            for i in order[:top_k]:
                candidate = pool[i]
                ranked.append({
                    "id": candidate["id"], "api": candidate["api"],
                    "pattern_id": candidate["pattern_id"],
                    "score": float(scores[i]),
                    "sources": candidate["sources"],
                    "code_path": str(candidate["code_path"]),
                    "same_pattern": candidate["pattern_id"] == query["pattern_id"],
                })
        else:
            ranked = []
        result.append({
            "id": query["id"], "api": query["api"],
            "pattern_id": query["pattern_id"], "verdict": query["verdict"],
            "has_candidate": bool(ranked), "ranked": ranked,
        })
    return result


def metrics(predictions: list[dict[str, Any]],
            threshold: float | None = None) -> dict[str, Any]:
    eligible = [p for p in predictions if p["ranked"]]
    y_queries = [p for p in eligible if p["verdict"] == "Y"]
    non_y = [p for p in eligible if p["verdict"] in ("M", "N")]
    topk = {}
    for k in (1, 3, 5):
        hits = sum(any(c["same_pattern"] for c in p["ranked"][:k])
                   for p in y_queries)
        topk[str(k)] = {
            "hits": hits,
            "n": len(y_queries),
            "recall": hits / len(y_queries) if y_queries else 0.0,
        }

    out: dict[str, Any] = {
        "queries": len(predictions),
        "candidate_coverage": len(eligible),
        "candidate_coverage_rate": len(eligible) / len(predictions) if predictions else 0.0,
        "Y_queries_with_candidates": len(y_queries),
        "M_or_N_queries_with_candidates": len(non_y),
        "recall_at_k_on_Y": topk,
        "mrr_on_Y": (
            sum(1.0 / next((i + 1 for i, c in enumerate(p["ranked"])
                            if c["same_pattern"]), math.inf)
                for p in y_queries) / len(y_queries) if y_queries else 0.0
        ),
    }
    if threshold is not None:
        recommended = [p for p in eligible
                       if p["ranked"][0]["score"] >= threshold]
        correct = [p for p in recommended
                   if p["verdict"] == "Y" and p["ranked"][0]["same_pattern"]]
        out["threshold"] = None if math.isinf(threshold) else threshold
        out["coverage"] = len(recommended) / len(predictions) if predictions else 0.0
        out["accepted_precision"] = len(correct) / len(recommended) if recommended else 0.0
        total_y = sum(p["verdict"] == "Y" for p in predictions)
        out["Y_recall"] = len(correct) / total_y if total_y else 0.0
        out["recommendation_rate_on_MN"] = (
            sum(p["verdict"] in ("M", "N") for p in recommended) / len(non_y)
            if non_y else 0.0
        )
    return out


def select_threshold(valid: list[dict[str, Any]]) -> tuple[float, dict[str, Any]]:
    scores = sorted({p["ranked"][0]["score"] for p in valid if p["ranked"]})
    if not scores:
        return math.inf, metrics(valid, math.inf)
    scored = [(metrics(valid, threshold), threshold) for threshold in [math.inf, *scores]]

    # Maximize F1 of accepting only correct Y replacements; break ties toward
    # higher precision and then lower coverage to bias the prototype to abstain.
    def key(item: tuple[dict[str, Any], float]) -> tuple[float, float, float]:
        result, _threshold = item
        precision, recall = result["accepted_precision"], result["Y_recall"]
        f1 = 2 * precision * recall / (precision + recall) if precision + recall else 0.0
        return f1, precision, -result["coverage"]

    best_metrics, best_threshold = max(scored, key=key)
    return best_threshold, best_metrics


def risk_coverage_curve(predictions: list[dict[str, Any]]) -> list[dict[str, float]]:
    """Return thresholded accepted precision / coverage trade-offs."""
    scores = sorted({p["ranked"][0]["score"] for p in predictions if p["ranked"]},
                    reverse=True)
    curve = []
    for threshold in [math.inf, *scores]:
        measured = metrics(predictions, threshold)
        curve.append({
            "threshold": None if math.isinf(threshold) else threshold,
            "coverage": measured["coverage"],
            "accepted_precision": measured["accepted_precision"],
            "Y_recall": measured["Y_recall"],
            "recommendation_rate_on_MN": measured["recommendation_rate_on_MN"],
        })
    return curve


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--split", choices=("valid", "test"), default="valid")
    parser.add_argument("--pool", choices=("kb", "kb+synth"), default="kb+synth")
    parser.add_argument("--model", choices=("cosine", "pair-lr"), default="cosine")
    parser.add_argument("--train-queries", choices=("real", "real+synth"),
                        default="real+synth",
                        help="training query source for pair-lr")
    parser.add_argument("--top-k", type=int, default=5)
    parser.add_argument("--score-test-once", action="store_true",
                        help="explicitly permit the one-shot sealed test evaluation")
    args = parser.parse_args()
    if args.split == "test" and not args.score_test_once:
        parser.error("test is sealed; pass --score-test-once only after freezing the method")
    if args.top_k < 1:
        parser.error("--top-k must be at least 1")

    queries, train_rows = load_queries(args.split)
    heldout_texts = set()
    for name in ("valid", "test"):
        heldout_rows, _ = load_queries(name)
        heldout_texts.update(row["text"] for row in heldout_rows)
    candidates, unsafe_syntax_filtered = load_candidates(args.pool, heldout_texts)

    if args.model == "cosine":
        vectorizer = fit_vectorizer(candidates, train_rows)
        predictions = retrieve(queries, candidates, vectorizer, args.top_k)
        model_info = "char_wb TF-IDF cosine, within-API ranking, safe/Y filter"
        valid_vectorizer = vectorizer
        valid_model = None
    else:
        train_queries, real_train = load_queries("train")
        if args.train_queries == "real+synth":
            train_queries += load_synthetic_queries(heldout_texts)
        pair_vectorizer, pair_model = train_pair_reranker(train_queries, candidates)
        predictions = retrieve_pair_reranker(
            queries, candidates, pair_vectorizer, pair_model, args.top_k)
        model_info = ("char_wb TF-IDF pairwise LogisticRegression, within-API "
                      "ranking, safe/Y filter; train_queries=" + args.train_queries)
        valid_vectorizer = pair_vectorizer
        valid_model = pair_model

    # The validation threshold is selected once and reused for any test score.
    valid_rows, _ = load_queries("valid")
    if args.split == "valid":
        valid_predictions = predictions
    elif args.model == "cosine":
        valid_vectorizer = fit_vectorizer(candidates, train_rows)
        valid_predictions = retrieve(valid_rows, candidates, valid_vectorizer, args.top_k)
    else:
        valid_predictions = retrieve_pair_reranker(
            valid_rows, candidates, valid_vectorizer, valid_model, args.top_k)
    selected_threshold, valid_metrics = select_threshold(valid_predictions)

    result = {
        "task": "SafeNet safe-code retrieval; exact (api, pattern_id) is a proxy relevance label",
        "split": args.split,
        "candidate_pool": args.pool,
        "method": model_info,
        "n_candidates": len(candidates),
        "candidates_filtered_for_unsafe_syntax": unsafe_syntax_filtered,
        "candidate_sources": dict(Counter(source for candidate in candidates
                                           for source in candidate["sources"])),
        "candidate_apis": len({candidate["api"] for candidate in candidates}),
        "selected_threshold_on_valid": (
            None if math.isinf(selected_threshold) else selected_threshold),
        "valid_metrics_at_selected_threshold": valid_metrics,
        "valid_risk_coverage_curve": risk_coverage_curve(valid_predictions),
        "split_metrics": metrics(predictions, selected_threshold),
        "limitations": [
            "SafeNet pattern labels are not independent review of candidate correctness.",
            "Synthetic candidates are generated from the same API/pattern taxonomy; this is a development baseline, not external generalization.",
            "The test corpus was inspected during dataset construction; use a fresh real repository/fix-commit holdout for publication claims.",
            "API family is taken from benchmark metadata, so this is API-conditioned retrieval, not end-to-end API identification.",
        ],
        "predictions": predictions,
    }
    out_dir = OUT / "retrieval_baseline"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / (f"{args.split}_{args.pool.replace('+', '_')}_"
                          f"{args.model}_{args.train_queries.replace('+', '_')}.json")
    out_path.write_text(json.dumps(result, indent=2, allow_nan=False), encoding="utf-8")
    summary = {key: result[key] for key in (
        "task", "split", "candidate_pool", "method", "n_candidates",
        "candidates_filtered_for_unsafe_syntax", "candidate_sources",
        "candidate_apis", "selected_threshold_on_valid",
        "valid_metrics_at_selected_threshold", "split_metrics",
    )}
    print(json.dumps(summary, indent=2, allow_nan=False))
    print(f"\nWrote {out_path.relative_to(SYNTH_ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())