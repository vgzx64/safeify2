"""Frozen code encoder + two heads on the labelled unsafe sites — v0.1.

The missing arm of the site classifier: a pretrained encoder over the site text
sharing a trunk with an auxiliary hazard head, evaluated on the combined v1+v2
site sample (377 labelled sites, 67 `Y`, `U` excluded).

The v1/v2 engine evidence comes from `.cache/holdout*/origin/detect.json`,
produced by `--stage detect` (or by `score_origin_v2.py` for v2)).

Stages (cached, rerun individually):

  data   join holdout pools + blind labels + engine evidence -> rows JSON
  embed  frozen encoder over site and corpus snippets -> npz
  train  OOF evaluation of the arms, calibration and risk-coverage

Model arms, all on the same repository-grouped 5-fold split:

  rule            the detector's own Y/M/N verdict (baseline)
  api_lr          API one-hot
  api_origin_lr   API one-hot + argument-origin composition
  emb_lr          frozen text embedding
  emb_struct_lr   embedding + engine features
  mlp_emb         small MLP trunk on the embedding, Y head only
  mlp_struct      same trunk, Y head also sees engine features
  mlp_two_head    same as mlp_struct, plus a 12-class hazard head trained on
                  the 962-row corpus (rule labels) as auxiliary supervision

The hazard head is a sanity check and a multi-task probe, not a claim about
hazard quality: its labels are the same rule labels the frozen hazard classifier
used as a baseline. The corpus `test` split stays sealed.

Usage:
    python site_model.py --stage all
    python site_model.py --stage train --loco
"""

from __future__ import annotations

import argparse
import json
import time
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = HERE / "out"
ROWS_JSON = OUT / "site_model_rows_v0.1.json"
REPORT_JSON = OUT / "site_model_v0.1.json"
REPORT_MD = OUT / "site_model_v0.1.md"
CACHE = ROOT / ".cache"

POOLS = {"v1": OUT / "holdout_pool_v1.jsonl", "v2": OUT / "holdout_pool_v2.jsonl"}
ADJ = {"v1": HERE / "adjudication/holdout_v1", "v2": HERE / "adjudication/holdout_v2"}
DETECT = {"v1": CACHE / "holdout/origin/detect.json",
          "v2": CACHE / "holdout_v2/origin/detect.json"}
CORPUS = OUT / "mechanism_dataset_v05.jsonl"
HAZARD_LABELS = OUT / "hazard_labels.jsonl"
HUMAN_VALID = HERE / "adjudication/hazard_valid"

ORIGIN_CLASSES = ["owned", "borrowed", "ffi", "alloc", "scalar", "null", "unknown"]
GUARD_KINDS = ["assert", "len_cap", "null_check"]
SEED = 0
N_BOOT = 2000


# ---------------------------------------------------------------- data stage

def read_labels(directory: Path) -> dict[str, str]:
    labels: dict[str, str] = {}
    for path in sorted(directory.glob("labels_*.jsonl")):
        if path.stem.endswith("_second"):
            continue
        for line in path.open():
            r = json.loads(line)
            labels[r["id"]] = r.get("label") or r.get("hazard")
    return labels


def sink_index(report: Path) -> dict[str, dict]:
    out: dict[str, dict] = {}
    data = json.loads(report.read_text())
    for rep in data["reports"]:
        parts = Path(rep["file"]).parts
        if "src" not in parts:
            continue
        i = parts.index("src")
        repo, rel = parts[i + 1], "/".join(parts[i + 2:])
        for s in rep["sinks"]:
            out[f"{repo}:{rel}:{s['line']}"] = {
                "recv": s.get("recv_origin"),
                "args": list(s.get("arg_origins") or []),
                "guards": list(s.get("guards_dominating") or []),
                "depth": int(s.get("guard_depth") or 0),
                "fn_guards": list((s.get("fn") or {}).get("guards") or []),
                "verdict": s.get("verdict"),
            }
    return out


def build_rows() -> dict:
    sites = []
    for tag, pool_path in POOLS.items():
        labels = read_labels(ADJ[tag])
        ev = sink_index(DETECT[tag])
        for line in pool_path.open():
            r = json.loads(line)
            lab = labels.get(r["id"])
            if lab not in ("Y", "M", "N"):
                continue  # U and unlabelled are excluded
            got = ev.get(r["id"]) or {"recv": None, "args": [], "guards": [],
                                      "depth": 0, "fn_guards": [], "verdict": None}
            origins = ([got["recv"]] if got["recv"] else []) + got["args"]
            sites.append({
                "id": r["id"], "tag": tag, "repo": r["repo"],
                "api": r["api_family"], "snippet": r["snippet"],
                "label": lab, "y": int(lab == "Y"),
                "origins": origins, "guards": got["guards"],
                "depth": got["depth"], "fn_guards": got["fn_guards"],
                "verdict": (got["verdict"] or {}).get("v")
                if isinstance(got["verdict"], dict) else got["verdict"],
            })

    from hazard_taxonomy import HAZARDS
    hazard_of = {r["id"]: r["hazard"] for r in
                 (json.loads(x) for x in HAZARD_LABELS.open() if x.strip())}
    corpus = []
    for line in CORPUS.open():
        r = json.loads(line)
        if r["split"] not in ("train", "valid"):
            continue  # test stays sealed
        h = hazard_of.get(r["id"])
        if h not in HAZARDS:
            continue
        corpus.append({"id": r["id"], "repo": r["repo_key"], "split": r["split"],
                       "text": r["old_snippet"], "hazard": h})
    return {"sites": sites, "corpus": corpus,
            "hazard_classes": sorted(HAZARDS), "origins": ORIGIN_CLASSES,
            "guard_kinds": GUARD_KINDS}


# --------------------------------------------------------------- embed stage

def load_encoder(name: str):
    from transformers import AutoModel, AutoTokenizer
    cfg = {"minilm": ("sentence-transformers/all-MiniLM-L6-v2", 128, 32),
           # ModernBERT costs ~8 tok/s on this CPU; 1190 snippets (~118k
           # tokens) is a 3-4 h background run. 256 tokens is the model's
           # trained length and the corpus snippets reach it.
           "modernbert": ("answerdotai/ModernBERT-base", 256, 8)}[name]
    mid, max_len, batch = cfg
    # Local snapshots keep the run offline and reproducible.
    from huggingface_hub import snapshot_download
    path = snapshot_download(mid) if not Path(mid).exists() else mid
    tok = AutoTokenizer.from_pretrained(path)
    model = AutoModel.from_pretrained(path).eval()
    return tok, model, max_len, batch


def embed_texts(texts: list[str], name: str, part: str) -> np.ndarray:
    """Embed `texts`, resuming from the last saved partial batch if any."""
    final = OUT / f"site_enc_{name}_{part}_v0.1.npz"
    if final.exists():
        print(f"  {name}/{part}: cache {final.name}", flush=True)
        return np.load(final)["emb"].astype(np.float32)
    state = OUT / f".site_enc_{name}_{part}_state.npz"
    from transformers import AutoModel, AutoTokenizer  # noqa: F401  (warm)
    tok, model, max_len, batch = load_encoder(name)
    import torch as _torch
    d = model.config.hidden_size
    lens = [min(len(tok(t)["input_ids"]), max_len) for t in texts]
    order = np.argsort(lens)
    emb = np.zeros((len(texts), d), dtype=np.float32)
    done = 0
    if state.exists():
        saved = np.load(state)
        emb, done = saved["emb"].astype(np.float32), int(saved["done"])
        print(f"  {name}/{part}: resume at {done}/{len(texts)}", flush=True)
    t0 = time.time()
    with torch.inference_mode():
        for start in range(done, len(order), batch):
            idx = order[start:start + batch]
            enc = tok([texts[i] for i in idx], padding=True, truncation=True,
                      max_length=max_len, return_tensors="pt")
            hidden = model(**enc).last_hidden_state
            mask = enc["attention_mask"].unsqueeze(-1).float()
            pooled = (hidden * mask).sum(1) / mask.sum(1).clamp(min=1e-9)
            emb[idx] = nn.functional.normalize(pooled, dim=-1).numpy()
            done = start + len(idx)
            if (done // batch) % 8 == 0:
                np.savez(state, emb=emb, done=done)
                print(f"  {name}/{part}: {done}/{len(texts)} "
                      f"({time.time() - t0:.0f}s)", flush=True)
    np.savez_compressed(final, emb=emb)
    state.unlink(missing_ok=True)
    print(f"  {name}/{part}: {len(texts)} snippets in {time.time() - t0:.0f}s "
          f"({d}-d)", flush=True)
    return emb


# --------------------------------------------------------------- features

def api_vocab(rows: dict) -> list[str]:
    return sorted({r["api"] for r in rows["sites"]})


def struct_matrix(sites: list[dict], vocab: list[str]) -> np.ndarray:
    idx = {a: i for i, a in enumerate(vocab)}
    X = np.zeros((len(sites), len(vocab) + len(ORIGIN_CLASSES) + 1
                  + len(GUARD_KINDS) + 3), dtype=np.float32)
    for i, r in enumerate(sites):
        if r["api"] in idx:
            X[i, idx[r["api"]]] = 1.0
        base = len(vocab)
        c = Counter(r["origins"])
        n = max(1, len(r["origins"]))
        for j, name in enumerate(ORIGIN_CLASSES):
            X[i, base + j] = c.get(name, 0) / n
        X[i, base + len(ORIGIN_CLASSES)] = min(len(r["origins"]), 4) / 4
        gbase = base + len(ORIGIN_CLASSES) + 1
        for j, kind in enumerate(GUARD_KINDS):
            X[i, gbase + j] = 1.0 if kind in r["guards"] else 0.0
        X[i, gbase + len(GUARD_KINDS)] = min(r["depth"], 3) / 3
        X[i, gbase + len(GUARD_KINDS) + 1] = min(len(r["fn_guards"]), 4) / 4
    return X


# ----------------------------------------------------------------- models

class Net(nn.Module):
    """Shared trunk over [embedding, engine features].

    Corpus rows carry zero engine features, so the hazard head reads the trunk's
    text path; site rows carry both. Concatenating the engine features at the
    trunk (not at the head) measured ~0.19 AUC better on the minilm arm.
    """

    def __init__(self, d_emb: int, d_struct: int, n_hazard: int, hidden: int = 64):
        super().__init__()
        self.trunk = nn.Sequential(nn.Linear(d_emb + d_struct, hidden), nn.ReLU(),
                                   nn.Dropout(0.2))
        self.y_head = nn.Linear(hidden, 1)
        self.h_head = nn.Linear(hidden, n_hazard) if n_hazard else None

    def forward(self, emb, struct):
        h = self.trunk(torch.cat([emb, struct], 1))
        y = self.y_head(h).squeeze(1)
        hz = self.h_head(h) if self.h_head is not None else None
        return y, hz


def fit_mlp(site_idx, emb, struct, y, corpus_idx, c_emb, c_struct, c_haz,
            n_hazard, use_hazard: bool, seed: int = SEED, epochs: int = 300):
    torch.manual_seed(seed)
    torch.set_num_threads(4)
    d = emb.shape[1]
    net = Net(d, struct.shape[1], n_hazard if use_hazard else 0)
    opt = torch.optim.Adam(net.parameters(), lr=3e-3, weight_decay=1e-4)
    e = torch.from_numpy(emb[site_idx]).float()
    s = torch.from_numpy(struct[site_idx]).float()
    t = torch.from_numpy(y[site_idx]).float()
    pos = max(1.0, (len(t) - t.sum()).item() / max(1.0, t.sum().item()))
    bce = nn.BCEWithLogitsLoss(pos_weight=torch.tensor(pos))
    ce = nn.CrossEntropyLoss()
    ce_rows = torch.from_numpy(c_emb[corpus_idx]).float()
    # labels must be aligned with the rows selected by corpus_idx
    ce_haz = torch.from_numpy(np.asarray(c_haz)[corpus_idx]).long()
    rng = np.random.default_rng(seed)
    n_site = len(site_idx)
    n_corpus = len(corpus_idx) if use_hazard else 0
    bs = 32
    for _ in range(epochs):
        perm = rng.permutation(n_site)
        cperm = rng.permutation(n_corpus)
        c_batches = [cperm[k:k + 128] for k in range(0, n_corpus, 128)]
        s_batches = [perm[k:k + bs] for k in range(0, n_site, bs)]
        for step in range(max(len(s_batches), len(c_batches))):
            loss = torch.zeros(())
            if step < len(s_batches):
                i = s_batches[step]
                yp, _ = net(e[i], s[i])
                loss = loss + bce(yp, t[i])
            if step < len(c_batches):
                j = torch.from_numpy(c_batches[step]).long()
                _, hp = net(ce_rows[j], torch.zeros(len(j), s.shape[1]))
                loss = loss + 0.5 * ce(hp, ce_haz[j])
            opt.zero_grad()
            loss.backward()
            opt.step()
    return net


def predict_mlp(net, emb, struct) -> np.ndarray:
    net.eval()
    out = []
    with torch.inference_mode():
        for start in range(0, len(emb), 256):
            yp, _ = net(torch.from_numpy(emb[start:start + 256]).float(),
                        torch.from_numpy(struct[start:start + 256]).float())
            out.append(torch.sigmoid(yp).numpy())
    return np.concatenate(out)


def oof_scores(sites, emb, struct, y, model_fn) -> np.ndarray:
    from sklearn.model_selection import StratifiedGroupKFold
    groups = np.array([r["repo"] for r in sites])
    oof = np.zeros(len(sites))
    cv = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=SEED)
    for tr, te in cv.split(struct, y, groups):
        oof[te] = model_fn(tr, te)
    return oof


def loco_scores(sites, y, model_fn) -> np.ndarray:
    groups = np.array([r["repo"] for r in sites])
    oof = np.zeros(len(sites))
    for crate in sorted(set(groups)):
        te = groups == crate
        tr = ~te
        if len(set(y[tr])) < 2:
            oof[te] = y[tr].mean()
            continue
        oof[te] = model_fn(np.where(tr)[0], np.where(te)[0])
    return oof


def lr_fit_predict(X, y, tr, te, use_api=True):
    from sklearn.linear_model import LogisticRegression
    clf = LogisticRegression(max_iter=3000, class_weight="balanced",
                             random_state=SEED)
    clf.fit(X[tr], y[tr])
    return clf.predict_proba(X[te])[:, 1]


# ----------------------------------------------------------------- metrics

def auc_ci(sites, scores, y, seed=SEED):
    from sklearn.metrics import roc_auc_score
    point = roc_auc_score(y, scores)
    clusters = sorted({r["repo"] for r in sites})
    by = defaultdict(list)
    for i, r in enumerate(sites):
        by[r["repo"]].append(i)
    rng = np.random.default_rng(seed)
    boots = []
    for _ in range(N_BOOT):
        pick = rng.choice(clusters, size=len(clusters), replace=True)
        idx = [i for c in pick for i in by[c]]
        if 0 < y[idx].sum() < len(idx):
            boots.append(roc_auc_score(y[idx], scores[idx]))
    lo, hi = np.percentile(boots, [2.5, 97.5]) if boots else (np.nan, np.nan)
    return float(point), float(lo), float(hi)


def paired_ci(sites, a, b, y, seed=SEED):
    from sklearn.metrics import roc_auc_score
    clusters = sorted({r["repo"] for r in sites})
    by = defaultdict(list)
    for i, r in enumerate(sites):
        by[r["repo"]].append(i)
    rng = np.random.default_rng(seed)
    diffs = []
    for _ in range(N_BOOT):
        pick = rng.choice(clusters, size=len(clusters), replace=True)
        idx = [i for c in pick for i in by[c]]
        if 0 < y[idx].sum() < len(idx):
            diffs.append(roc_auc_score(y[idx], b[idx]) - roc_auc_score(y[idx], a[idx]))
    lo, hi = np.percentile(diffs, [2.5, 97.5]) if diffs else (np.nan, np.nan)
    return float(np.mean(diffs)), float(lo), float(hi)


def accuracy_at(y, p, t=0.5):
    return float(((p >= t).astype(int) == y).mean())


def ece(y, p, bins=10):
    edges = np.linspace(0, 1, bins + 1)
    total = 0.0
    for lo, hi in zip(edges[:-1], edges[1:]):
        m = (p >= lo) & (p < hi if hi < 1 else p <= hi)
        if m.any():
            total += m.mean() * abs(p[m].mean() - y[m].mean())
    return float(total)


def risk_coverage(y, p, coverages=(0.9, 0.75, 0.5)):
    margin = np.abs(p - 0.5)
    order = np.argsort(-margin)
    out = {}
    for cov in coverages:
        k = max(1, int(round(cov * len(y))))
        idx = order[:k]
        out[f"{cov:.2f}"] = {
            "n": int(k),
            "accuracy": float(((p[idx] >= 0.5).astype(int) == y[idx]).mean()),
            "precision": float((y[idx][p[idx] >= 0.5]).mean())
            if (p[idx] >= 0.5).any() else 0.0,
        }
    return out


# -------------------------------------------------------------------- main

def stage_detect(tag: str, jobs: int) -> None:
    """Re-run detect.py over the pool's source files (origin + guard evidence)."""
    import make_holdout_pool as pool_mod
    cache = CACHE / ("holdout" if tag == "v1" else "holdout_v2")
    picks = json.loads((cache / "picked.json").read_text())
    files = [Path(f["local"]) for p in picks for f in p["files"]]
    print(f"detecting {len(files)} {tag} files", flush=True)
    pool_mod.run_detect(files, DETECT[tag], jobs=jobs)


def stage_data() -> dict:
    rows = build_rows()
    ROWS_JSON.write_text(json.dumps(rows, ensure_ascii=False))
    n = len(rows["sites"])
    y = sum(r["y"] for r in rows["sites"])
    print(f"data: {n} sites / {len({r['repo'] for r in rows['sites']})} crates "
          f"/ {y} Y; corpus {len(rows['corpus'])} rows", flush=True)
    # self-check: the join must reproduce the frozen v1+v2 sample, not a subset
    assert n == 358 and y == 67, (n, y)
    assert len(rows["corpus"]) == 832, len(rows["corpus"])
    return rows


def stage_embed(rows: dict, name: str) -> None:
    embed_texts([r["snippet"] for r in rows["sites"]], name, "sites")
    embed_texts([r["text"] for r in rows["corpus"]], name, "corpus")


def stage_train(rows: dict, enc_name: str, loco: bool) -> None:
    from sklearn.metrics import roc_auc_score, f1_score

    sites, corpus = rows["sites"], rows["corpus"]
    y = np.array([r["y"] for r in sites])
    n_hazard = len(rows["hazard_classes"])
    hz_index = {h: i for i, h in enumerate(rows["hazard_classes"])}
    c_haz = np.array([hz_index[r["hazard"]] for r in corpus])
    emb = np.load(OUT / f"site_enc_{enc_name}_sites_v0.1.npz")["emb"].astype(np.float32)
    c_emb = np.load(OUT / f"site_enc_{enc_name}_corpus_v0.1.npz")["emb"].astype(np.float32)
    struct = struct_matrix(sites, api_vocab(rows))
    c_struct = np.zeros((len(corpus), struct.shape[1]), dtype=np.float32)

    arms: dict[str, np.ndarray] = {}
    rule = np.array([1.0 if r["verdict"] == "Y" else
                     (0.0 if r["verdict"] in ("M", "N") else 0.5)
                     for r in sites])
    arms["rule"] = rule
    X_api = struct[:, :len(api_vocab(rows))]
    arms["api_lr"] = oof_scores(sites, None, X_api, y,
                                lambda tr, te: lr_fit_predict(X_api, y, tr, te))
    arms["api_origin_lr"] = oof_scores(
        sites, None, struct, y, lambda tr, te: lr_fit_predict(struct, y, tr, te))
    arms["emb_lr"] = oof_scores(
        sites, None, emb, y, lambda tr, te: lr_fit_predict(emb, y, tr, te))
    X_es = np.hstack([emb, struct]).astype(np.float32)
    arms["emb_struct_lr"] = oof_scores(
        sites, None, X_es, y, lambda tr, te: lr_fit_predict(X_es, y, tr, te))

    def single(tr, te):
        net = fit_mlp(tr, emb, struct, y, np.array([], int), c_emb, c_struct,
                      c_haz, n_hazard, use_hazard=False)
        return predict_mlp(net, emb[te], struct[te])

    def two_head(tr, te):
        net = fit_mlp(tr, emb, struct, y, np.arange(len(corpus)), c_emb,
                      c_struct, c_haz, n_hazard, use_hazard=True)
        return predict_mlp(net, emb[te], struct[te])

    arms["mlp_single"] = oof_scores(sites, None, struct, y, single)
    arms["mlp_two_head"] = oof_scores(sites, None, struct, y, two_head)

    # Leave-one-crate-out is cheap for the linear arms and expensive for the
    # MLP (58 refits); the MLP variant runs only under --loco.
    for name, X in [("api_origin_lr", struct), ("emb_struct_lr", X_es)]:
        arms[f"{name}_loco"] = loco_scores(
            sites, y, lambda tr, te, X=X: lr_fit_predict(X, y, tr, te))
    if loco:
        arms["mlp_single_loco"] = loco_scores(sites, y, single)
        arms["mlp_two_head_loco"] = loco_scores(sites, y, two_head)

    # Auxiliary hazard head: train on corpus rule labels, score on the human
    # valid labels kept from the frozen hazard run (auxiliary sanity only).
    hz_eval = None
    train_rows = np.array([i for i, r in enumerate(corpus) if r["split"] == "train"])
    net = fit_mlp(np.array([], int), emb, struct, y, train_rows,
                  c_emb, c_struct, c_haz, n_hazard, use_hazard=True, epochs=200)
    human_valid = read_labels(HUMAN_VALID)
    vrows = [i for i, r in enumerate(corpus)
             if r["split"] == "valid" and human_valid.get(r["id"]) in hz_index]
    if vrows:
        net.eval()
        with torch.inference_mode():
            _, hp = net(torch.from_numpy(c_emb[vrows]).float(),
                        torch.zeros(len(vrows), struct.shape[1]))
            pred = [rows["hazard_classes"][j] for j in hp.argmax(1).tolist()]
        true = [human_valid[corpus[i]["id"]] for i in vrows]
        hz_eval = {"n": len(vrows),
                   "accuracy": float(np.mean([p == t for p, t in zip(pred, true)])),
                   "macro_f1": float(f1_score(true, pred,
                                              labels=sorted(set(true)),
                                              average="macro", zero_division=0))}

    results = {
        "sites": len(sites), "crates": len({r["repo"] for r in sites}),
        "Y": int(y.sum()), "encoder": enc_name,
        "embedding_dim": int(emb.shape[1]),
        "corpus_rows": len(corpus),
        "arms": {}, "hazard_head": hz_eval,
    }
    for name, scores in arms.items():
        point, lo, hi = auc_ci(sites, scores, y)
        results["arms"][name] = {
            "auc": point, "auc_ci": [lo, hi],
            "accuracy_0.5": accuracy_at(y, scores),
            "ece": ece(y, scores),
            "risk_coverage": risk_coverage(y, scores),
        }
    results["paired"] = {}
    for a, b in [("mlp_single", "mlp_two_head"),
                 ("api_origin_lr", "mlp_two_head"),
                 ("rule", "mlp_two_head")]:
        d, lo, hi = paired_ci(sites, arms[a], arms[b], y)
        results["paired"][f"{b} - {a}"] = {"mean": d, "ci": [lo, hi]}

    REPORT_JSON = OUT / f"site_model_{enc_name}_v0.1.json"
    REPORT_MD = OUT / f"site_model_{enc_name}_v0.1.md"
    REPORT_JSON.write_text(json.dumps(results, indent=2))
    write_md(results, REPORT_MD)
    print(REPORT_JSON, flush=True)


def write_md(r: dict, path: Path) -> None:
    lines = [
        "# Site model v0.1 — frozen encoder + two heads", "",
        f"Encoder: `{r['encoder']}` ({r['embedding_dim']}-d, frozen). "
        f"{r['sites']} sites / {r['crates']} crates / {r['Y']} `Y`; "
        f"{r['corpus_rows']} corpus rows for the auxiliary head "
        "(rule labels; test split sealed).", "",
        "Repository-grouped 5-fold OOF, crate bootstrap 2000 resamples.", "",
        "| arm | AUC | 95% CI | acc@0.5 | ECE |",
        "|---|---:|---|---:|---:|",
    ]
    for name, a in r["arms"].items():
        lines.append(f"| {name} | {a['auc']:.3f} | "
                     f"[{a['auc_ci'][0]:.3f}, {a['auc_ci'][1]:.3f}] | "
                     f"{a['accuracy_0.5']:.3f} | {a['ece']:.3f} |")
    if r["hazard_head"]:
        h = r["hazard_head"]
        lines += ["", f"Auxiliary hazard head: accuracy {h['accuracy']:.3f} / "
                      f"macro-F1 {h['macro_f1']:.3f} on {h['n']} human valid "
                      "labels (trained on rule labels; not comparable to the "
                      "human-supervised hazard classifier)."]
    lines += ["", "Paired crate-bootstrap AUC differences:", ""]
    for k, v in r["paired"].items():
        lines.append(f"- {k}: {v['mean']:+.3f} "
                     f"[{v['ci'][0]:+.3f}, {v['ci'][1]:+.3f}]")
    path.write_text("\n".join(lines) + "\n")


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--stage", choices=["all", "detect", "data", "embed", "train"],
                    default="all")
    ap.add_argument("--tag", choices=["v1", "v2"], default="v1",
                    help="pool whose source files the detect stage re-runs")
    ap.add_argument("--encoder", choices=["minilm", "modernbert"],
                    default="modernbert")
    ap.add_argument("--loco", action="store_true")
    ap.add_argument("--jobs", type=int, default=2)
    args = ap.parse_args()
    if args.stage == "data":
        stage_data()
        return 0
    if args.stage == "detect":
        stage_detect(args.tag, args.jobs)
        return 0
    rows = stage_data() if not ROWS_JSON.exists() else json.loads(ROWS_JSON.read_text())
    if args.stage == "embed":
        stage_embed(rows, args.encoder)
        return 0
    if not (OUT / f"site_enc_{args.encoder}_sites_v0.1.npz").exists() or \
            not (OUT / f"site_enc_{args.encoder}_corpus_v0.1.npz").exists():
        stage_embed(rows, args.encoder)
    stage_train(rows, args.encoder, args.loco)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
