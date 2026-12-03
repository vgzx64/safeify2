# Holdout v1 — fresh real-code sites (pilot)

149 sites · 32 crates outside every corpus · labels {'M': 56, 'N': 77, 'Y': 10, 'U': 6}

## Label reliability (30 sites, second blind pass)

- 3-class agreement 0.667, κ **0.432**
- Y vs rest κ 0.609
- Y+M vs N κ 0.387

## Ranking (AUC, bootstrap over crates)

| task | fix-link ranker | detector rule verdict |
|---|---:|---:|
| Y_vs_rest | 0.481 [0.275, 0.755] | 0.523 [0.443, 0.659] |
| YM_vs_N | 0.386 [0.226, 0.547] | 0.477 [0.403, 0.537] |
