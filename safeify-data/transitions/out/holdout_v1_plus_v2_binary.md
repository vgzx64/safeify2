# Holdout v1_plus_v2 — binary `Y` vs not-`Y`

377 labeled sites · 58 crates · labels 67 Y / 291 not-Y (56 M descriptor) / 19 U

Achieved `Y` rate **17.8%** (uniform v1 base: 6.7 %).

| pool | sites | Y | Y rate |
|---|---:|---:|---:|
| v1 | 149 | 10 | 6.7% |
| v2 | 228 | 57 | 25.0% |

## Label reliability (blind second pass)

102 sites: agreement 0.892, κ **0.835** (binary Y vs not-Y).

## Detector rule verdict (Y=1, M=0.5, N=0)

| arm | AUC [95 % boot CI] |
|---|---|
| rule | 0.494 [0.467, 0.530] |
| score | 0.325 [0.236, 0.481] |

Rule says `Y` on 17 of 377 sites (359 M, 1 N).
