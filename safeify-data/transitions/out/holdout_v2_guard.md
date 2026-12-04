# P2 guard-dominance depth on holdout v2

215 sites · 26 crates · 57 `Y` · labels without `U`

Dominating guard on **15 of 215** sites; depth distribution {0: 200, 1: 15}.

## Guard kinds

| kind | sites | Y |
|---|---:|---:|
| assert | 11 | 0 |
| len_cap | 3 | 3 |
| null_check | 1 | 0 |

| site | sites | Y | rate |
|---|---:|---:|---:|
| dominating guard | 15 | 3 | 20.0% |
| no dominating guard | 200 | 54 | 27.0% |
| guard anywhere in the function (old summary) | 54 | 10 | 18.5% |

## Model (repo-grouped OOF AUC)

| features | AUC [95 % crate boot CI] |
|---|---|
| api_plus_origin | 0.922 [0.814, 0.978] |
| api_plus_origin_plus_guard | 0.926 [0.822, 0.979] |
| guard_only | 0.625 [0.504, 0.777] |
| api_plus_origin_plus_guard_loco | 0.916 [0.803, 0.974] |

Guard minus no guard: **+0.005 [+0.000, +0.016]**.

Guards answer a different question than replacement: a checked
precondition supports `retain behind a wrapper`, not `safe API does
the same job`. The interval, not the point, is the result.
