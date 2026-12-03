# Ranker v1 — fix-link supervision (P1)

| feature block | per-crate AUC |
|---|---:|
| text+cat | 0.633 |
| cat_only | 0.593 |
| text_only | 0.608 |

Rows 37510 · positives 390 · crates 62 · repo-grouped 5-fold CV

| metric | learned ranker | hazard-rule prior | difference (95% CI) |
|---|---:|---:|---|
| per-crate AUC | 0.633 | 0.581 | +0.052 [-0.023, +0.131] |
| per-crate recall@10% | 0.230 | 0.231 | -0.001 [-0.089, +0.096] |
