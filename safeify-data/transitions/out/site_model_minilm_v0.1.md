# Site model v0.1 — frozen encoder + two heads

Encoder: `minilm` (384-d, frozen). 358 sites / 58 crates / 67 `Y`; 832 corpus rows for the auxiliary head (rule labels; test split sealed).

Repository-grouped 5-fold OOF, crate bootstrap 2000 resamples.

| arm | AUC | 95% CI | acc@0.5 | ECE |
|---|---:|---|---:|---:|
| rule | 0.493 | [0.466, 0.528] | 0.782 | 0.218 |
| api_lr | 0.696 | [0.490, 0.849] | 0.723 | 0.188 |
| api_origin_lr | 0.834 | [0.678, 0.917] | 0.885 | 0.160 |
| emb_lr | 0.617 | [0.476, 0.717] | 0.690 | 0.238 |
| emb_struct_lr | 0.833 | [0.674, 0.914] | 0.883 | 0.128 |
| mlp_single | 0.812 | [0.650, 0.906] | 0.855 | 0.121 |
| mlp_two_head | 0.828 | [0.665, 0.918] | 0.863 | 0.112 |

Auxiliary hazard head: accuracy 0.609 / macro-F1 0.558 on 87 human valid labels (trained on rule labels; not comparable to the human-supervised hazard classifier).

Paired crate-bootstrap AUC differences:

- mlp_two_head - mlp_single: +0.015 [-0.003, +0.033]
- mlp_two_head - api_origin_lr: -0.007 [-0.063, +0.044]
- mlp_two_head - rule: +0.323 [+0.157, +0.428]
