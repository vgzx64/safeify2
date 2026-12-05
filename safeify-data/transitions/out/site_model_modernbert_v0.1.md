# Site model v0.1 — frozen encoder + two heads

Encoder: `modernbert` (768-d, frozen). 358 sites / 58 crates / 67 `Y`; 832 corpus rows for the auxiliary head (rule labels; test split sealed).

Repository-grouped 5-fold OOF, crate bootstrap 2000 resamples.

| arm | AUC | 95% CI | acc@0.5 | ECE |
|---|---:|---|---:|---:|
| rule | 0.493 | [0.466, 0.528] | 0.782 | 0.218 |
| api_lr | 0.696 | [0.490, 0.849] | 0.723 | 0.188 |
| api_origin_lr | 0.834 | [0.678, 0.917] | 0.885 | 0.160 |
| emb_lr | 0.667 | [0.555, 0.746] | 0.654 | 0.282 |
| emb_struct_lr | 0.837 | [0.679, 0.917] | 0.897 | 0.161 |
| mlp_single | 0.816 | [0.601, 0.934] | 0.880 | 0.110 |
| mlp_two_head | 0.828 | [0.628, 0.935] | 0.880 | 0.113 |
| api_origin_lr_loco | 0.845 | [0.684, 0.922] | 0.894 | 0.159 |
| emb_struct_lr_loco | 0.843 | [0.681, 0.922] | 0.897 | 0.155 |

Auxiliary hazard head: accuracy 0.448 / macro-F1 0.415 on 87 human valid labels (trained on rule labels; not comparable to the human-supervised hazard classifier).

Paired crate-bootstrap AUC differences:

- mlp_two_head - mlp_single: +0.012 [-0.006, +0.041]
- mlp_two_head - api_origin_lr: -0.006 [-0.089, +0.058]
- mlp_two_head - rule: +0.323 [+0.138, +0.450]
