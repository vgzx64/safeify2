# Holdout v2 — binary `Y` vs not-`Y`

228 labeled sites · 26 crates · labels 57 Y / 158 not-Y / 13 U

Achieved `Y` rate **25.0%** (uniform v1 base: 6.7 %).

## Label reliability (blind second pass)

77 sites: agreement 0.948, κ **0.788** (binary Y vs not-Y).

## Detector rule verdict (Y=1, M=0.5, N=0)

| arm | AUC [95 % boot CI] |
|---|---|
| rule | 0.493 [0.467, 0.524] |
| score | 0.331 [0.225, 0.498] |

Rule says `Y` on 7 of 228 sites (221 M, 0 N).
