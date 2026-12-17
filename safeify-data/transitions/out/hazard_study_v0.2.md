# Hazard study v0.2 — static-analysis evidence + text

Engine evidence matched 584/745 train and 77/87 valid rows. Valid annotation labels: 87 rows; rule vs annotation agreement 0.793.

## 10_annotation

| arm | train | valid | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule_labeller | 0 | 79 | 0.772 | 0.650 |
| text|lr | 262 | 79 | 0.772 | 0.593 |
| text+api+engine|hgb | 262 | 79 | 0.734 | 0.588 |
| text+api|hgb | 262 | 79 | 0.696 | 0.553 |
| text+api|lr | 262 | 79 | 0.696 | 0.550 |
| text+api|baseline_lr_full | 262 | 79 | 0.696 | 0.550 |
| text+api+engine|lr | 262 | 79 | 0.684 | 0.545 |
| text+engine|hgb | 262 | 79 | 0.684 | 0.530 |
| text+api|rf | 262 | 79 | 0.671 | 0.512 |
| api+engine|rf | 262 | 79 | 0.633 | 0.510 |
| text+engine|lr | 262 | 79 | 0.608 | 0.498 |
| text|hgb | 262 | 79 | 0.620 | 0.497 |
| api+engine|lr | 262 | 79 | 0.633 | 0.495 |
| text+api+engine|rf | 262 | 79 | 0.646 | 0.494 |
| api+engine|hgb | 262 | 79 | 0.557 | 0.446 |
| text+engine|rf | 262 | 79 | 0.544 | 0.419 |
| text|rf | 262 | 79 | 0.557 | 0.412 |
| api|rf | 262 | 79 | 0.570 | 0.406 |
| api|lr | 262 | 79 | 0.557 | 0.391 |
| engine|hgb | 262 | 79 | 0.456 | 0.365 |
| engine|lr | 262 | 79 | 0.430 | 0.344 |
| engine|rf | 262 | 79 | 0.367 | 0.293 |
| api|hgb | 262 | 79 | 0.443 | 0.290 |

## 12_annotation

| arm | train | valid | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule_labeller | 0 | 87 | 0.793 | 0.591 |
| text+api|lr | 300 | 87 | 0.690 | 0.502 |
| text+api|baseline_lr_full | 300 | 87 | 0.690 | 0.502 |
| text+api+engine|hgb | 300 | 87 | 0.678 | 0.495 |
| text|lr | 300 | 87 | 0.678 | 0.484 |
| text+api+engine|lr | 300 | 87 | 0.621 | 0.475 |
| text+api|hgb | 300 | 87 | 0.621 | 0.458 |
| text+engine|lr | 300 | 87 | 0.575 | 0.457 |
| text+api+engine|rf | 300 | 87 | 0.632 | 0.454 |
| text+api|rf | 300 | 87 | 0.621 | 0.449 |
| text|hgb | 300 | 87 | 0.598 | 0.433 |
| api+engine|rf | 300 | 87 | 0.575 | 0.431 |
| text+engine|hgb | 300 | 87 | 0.575 | 0.412 |
| api+engine|hgb | 300 | 87 | 0.517 | 0.394 |
| api+engine|lr | 300 | 87 | 0.517 | 0.394 |
| text|rf | 300 | 87 | 0.575 | 0.380 |
| text+engine|rf | 300 | 87 | 0.552 | 0.372 |
| engine|lr | 300 | 87 | 0.391 | 0.329 |
| engine|rf | 300 | 87 | 0.368 | 0.320 |
| engine|hgb | 300 | 87 | 0.391 | 0.316 |
| api|rf | 300 | 87 | 0.345 | 0.269 |
| api|lr | 300 | 87 | 0.333 | 0.248 |
| api|hgb | 300 | 87 | 0.230 | 0.174 |

## 10_rule

| arm | train | valid | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule_labeller | 0 | 79 | 0.772 | 0.650 |
| text|lr | 418 | 79 | 0.684 | 0.533 |
| text+api|lr | 418 | 79 | 0.684 | 0.519 |
| text+api|baseline_lr_full | 418 | 79 | 0.684 | 0.519 |
| text+api+engine|lr | 418 | 79 | 0.595 | 0.518 |
| text+api|hgb | 418 | 79 | 0.658 | 0.487 |
| text+api+engine|hgb | 418 | 79 | 0.633 | 0.464 |
| text+engine|lr | 418 | 79 | 0.506 | 0.453 |
| text+api|rf | 418 | 79 | 0.608 | 0.444 |
| text+api+engine|rf | 418 | 79 | 0.608 | 0.442 |
| text|rf | 418 | 79 | 0.608 | 0.441 |
| text+engine|hgb | 418 | 79 | 0.620 | 0.439 |
| api+engine|lr | 418 | 79 | 0.494 | 0.430 |
| text|hgb | 418 | 79 | 0.595 | 0.420 |
| api|lr | 418 | 79 | 0.570 | 0.406 |
| api|rf | 418 | 79 | 0.570 | 0.406 |
| text+engine|rf | 418 | 79 | 0.532 | 0.401 |
| api+engine|rf | 418 | 79 | 0.418 | 0.359 |
| engine|lr | 418 | 79 | 0.392 | 0.344 |
| api|hgb | 418 | 79 | 0.506 | 0.338 |
| api+engine|hgb | 418 | 79 | 0.354 | 0.308 |
| engine|hgb | 418 | 79 | 0.253 | 0.218 |
| engine|rf | 418 | 79 | 0.241 | 0.211 |

## 10_combined

| arm | train | valid | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule_labeller | 0 | 79 | 0.772 | 0.650 |
| text|lr | 430 | 79 | 0.759 | 0.599 |
| text+api+engine|hgb | 430 | 79 | 0.747 | 0.590 |
| text+api+engine|lr | 430 | 79 | 0.722 | 0.574 |
| text+api|hgb | 430 | 79 | 0.734 | 0.560 |
| text+engine|hgb | 430 | 79 | 0.709 | 0.553 |
| text+api|lr | 430 | 79 | 0.709 | 0.551 |
| text+api|baseline_lr_full | 430 | 79 | 0.709 | 0.551 |
| text|hgb | 430 | 79 | 0.709 | 0.546 |
| text+api|rf | 430 | 79 | 0.696 | 0.525 |
| text+api+engine|rf | 430 | 79 | 0.658 | 0.504 |
| api+engine|lr | 430 | 79 | 0.620 | 0.480 |
| text+engine|lr | 430 | 79 | 0.582 | 0.474 |
| text+engine|rf | 430 | 79 | 0.595 | 0.465 |
| text|rf | 430 | 79 | 0.620 | 0.461 |
| api+engine|rf | 430 | 79 | 0.532 | 0.456 |
| api+engine|hgb | 430 | 79 | 0.494 | 0.408 |
| api|lr | 430 | 79 | 0.570 | 0.406 |
| api|rf | 430 | 79 | 0.570 | 0.406 |
| engine|lr | 430 | 79 | 0.468 | 0.393 |
| api|hgb | 430 | 79 | 0.506 | 0.338 |
| engine|rf | 430 | 79 | 0.354 | 0.320 |
| engine|hgb | 430 | 79 | 0.354 | 0.302 |

## 12_rule

| arm | train | valid | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule_labeller | 0 | 87 | 0.793 | 0.591 |
| text+api|lr | 745 | 87 | 0.701 | 0.514 |
| text+api|baseline_lr_full | 745 | 87 | 0.701 | 0.514 |
| text|lr | 745 | 87 | 0.667 | 0.482 |
| text+api+engine|lr | 745 | 87 | 0.540 | 0.436 |
| text+api+engine|hgb | 745 | 87 | 0.563 | 0.405 |
| text+engine|lr | 745 | 87 | 0.506 | 0.405 |
| text+api|hgb | 745 | 87 | 0.563 | 0.401 |
| api+engine|lr | 745 | 87 | 0.425 | 0.358 |
| text+engine|hgb | 745 | 87 | 0.506 | 0.346 |
| text|hgb | 745 | 87 | 0.494 | 0.345 |
| api|rf | 745 | 87 | 0.529 | 0.344 |
| text+api|rf | 745 | 87 | 0.448 | 0.336 |
| api|lr | 745 | 87 | 0.517 | 0.325 |
| api+engine|rf | 745 | 87 | 0.379 | 0.300 |
| api+engine|hgb | 745 | 87 | 0.368 | 0.299 |
| engine|lr | 745 | 87 | 0.299 | 0.276 |
| text+api+engine|rf | 745 | 87 | 0.368 | 0.273 |
| api|hgb | 745 | 87 | 0.460 | 0.270 |
| text|rf | 745 | 87 | 0.356 | 0.263 |
| text+engine|rf | 745 | 87 | 0.333 | 0.226 |
| engine|hgb | 745 | 87 | 0.218 | 0.206 |
| engine|rf | 745 | 87 | 0.218 | 0.186 |

## 12_combined

| arm | train | valid | accuracy | macro F1 |
|---|---:|---:|---:|---:|
| rule_labeller | 0 | 87 | 0.793 | 0.591 |
| text+api|lr | 745 | 87 | 0.724 | 0.520 |
| text+api|baseline_lr_full | 745 | 87 | 0.724 | 0.520 |
| text|lr | 745 | 87 | 0.667 | 0.496 |
| text+api+engine|lr | 745 | 87 | 0.586 | 0.463 |
| text+api|hgb | 745 | 87 | 0.609 | 0.430 |
| text+api+engine|hgb | 745 | 87 | 0.609 | 0.427 |
| text+engine|lr | 745 | 87 | 0.517 | 0.419 |
| api+engine|lr | 745 | 87 | 0.494 | 0.405 |
| text+engine|hgb | 745 | 87 | 0.529 | 0.359 |
| text|hgb | 745 | 87 | 0.529 | 0.359 |
| api|rf | 745 | 87 | 0.529 | 0.344 |
| api|lr | 745 | 87 | 0.517 | 0.326 |
| engine|lr | 745 | 87 | 0.379 | 0.322 |
| api+engine|hgb | 745 | 87 | 0.402 | 0.318 |
| api+engine|rf | 745 | 87 | 0.379 | 0.296 |
| text+api|rf | 745 | 87 | 0.414 | 0.291 |
| text|rf | 745 | 87 | 0.379 | 0.271 |
| engine|hgb | 745 | 87 | 0.310 | 0.271 |
| api|hgb | 745 | 87 | 0.460 | 0.270 |
| text+api+engine|rf | 745 | 87 | 0.333 | 0.249 |
| text+engine|rf | 745 | 87 | 0.299 | 0.212 |
| engine|rf | 745 | 87 | 0.195 | 0.180 |

## Repository-clustered 95 % CIs (annotation train, 10 classes)

| arm | accuracy | 95 % CI | macro F1 | 95 % CI |
|---|---:|---|---:|---|
| rule_labeller | 0.772 | [0.659, 0.886] | 0.650 | [0.503, 0.726] |
| text|lr | 0.772 | [0.679, 0.868] | 0.593 | [0.448, 0.655] |
| text+api+engine|hgb | 0.734 | [0.609, 0.828] | 0.588 | [0.424, 0.644] |
| text+api|hgb | 0.696 | [0.565, 0.800] | 0.553 | [0.366, 0.619] |
| text+api|lr | 0.696 | [0.568, 0.813] | 0.550 | [0.373, 0.634] |
| text+api|baseline_lr_full | 0.696 | [0.568, 0.813] | 0.550 | [0.373, 0.634] |
| text+api+engine|lr | 0.684 | [0.577, 0.787] | 0.545 | [0.418, 0.609] |
| text+engine|hgb | 0.684 | [0.556, 0.785] | 0.530 | [0.390, 0.593] |
| text+api|rf | 0.671 | [0.537, 0.797] | 0.512 | [0.369, 0.604] |
| api+engine|rf | 0.633 | [0.506, 0.741] | 0.510 | [0.375, 0.574] |
| text+engine|lr | 0.608 | [0.479, 0.710] | 0.498 | [0.369, 0.571] |
| text|hgb | 0.620 | [0.474, 0.733] | 0.497 | [0.357, 0.553] |
| api+engine|lr | 0.633 | [0.518, 0.754] | 0.495 | [0.379, 0.547] |
| text+api+engine|rf | 0.646 | [0.520, 0.788] | 0.494 | [0.394, 0.567] |
| api+engine|hgb | 0.557 | [0.418, 0.670] | 0.446 | [0.308, 0.533] |
| text+engine|rf | 0.544 | [0.397, 0.680] | 0.419 | [0.271, 0.510] |
| text|rf | 0.557 | [0.397, 0.699] | 0.412 | [0.255, 0.512] |
| api|rf | 0.570 | [0.429, 0.732] | 0.406 | [0.294, 0.466] |
| api|lr | 0.557 | [0.424, 0.721] | 0.391 | [0.283, 0.442] |
| engine|hgb | 0.456 | [0.322, 0.559] | 0.365 | [0.236, 0.443] |
| engine|lr | 0.430 | [0.306, 0.534] | 0.344 | [0.221, 0.397] |
| engine|rf | 0.367 | [0.244, 0.507] | 0.293 | [0.193, 0.378] |
| api|hgb | 0.443 | [0.314, 0.627] | 0.290 | [0.224, 0.344] |

## Paired differences (annotation train, 10 classes, crate-clustered bootstrap)

| comparison | accuracy diff | 95 % CI | macro F1 diff | 95 % CI |
|---|---:|---|---:|---|
| text|lr vs text+api|lr | +0.076 | [-0.021, +0.200] | +0.043 | [-0.066, +0.175] |
| text|lr vs text+engine|lr | +0.165 | [+0.031, +0.322] | +0.095 | [-0.037, +0.199] |
| text|lr vs text+api+engine|hgb | +0.038 | [-0.039, +0.154] | +0.005 | [-0.064, +0.122] |
| text+api|lr vs text+api+engine|hgb | -0.038 | [-0.123, +0.052] | -0.038 | [-0.137, +0.063] |
| text|lr vs text+api+engine|lr | +0.089 | [-0.027, +0.221] | +0.047 | [-0.065, +0.152] |
| text|lr vs rule_labeller | +0.000 | [-0.146, +0.136] | -0.058 | [-0.200, +0.037] |
| text+api+engine|hgb vs rule_labeller | -0.038 | [-0.200, +0.093] | -0.062 | [-0.235, +0.048] |

## Grouped CV (annotation, 10 classes)

| arm | n | accuracy | macro F1 |
|---|---:|---:|---:|
| text|lr | 262 | 0.672 | 0.630 |
| text+api|lr | 262 | 0.630 | 0.637 |
| text+api+engine|lr | 262 | 0.527 | 0.505 |
| text+engine|lr | 262 | 0.420 | 0.387 |
| text+api+engine|rf | 262 | 0.584 | 0.510 |
| text+api+engine|hgb | 262 | 0.576 | 0.506 |

## Best engine arm on 10_annotation: text+api+engine|hgb

| hazard | precision | recall | F1 | support |
|---|---:|---:|---:|---:|
| raw_ownership | 0.643 | 0.750 | 0.692 | 12 |
| manual_capacity | 0.800 | 0.800 | 0.800 | 5 |
| raw_memory | 0.600 | 0.429 | 0.500 | 7 |
| uninit_memory | 1.000 | 0.750 | 0.857 | 12 |
| reinterpret | 0.800 | 0.800 | 0.800 | 5 |
| raw_deref | 0.600 | 0.667 | 0.632 | 9 |
| unchecked_index | 0.000 | 0.000 | 0.000 | 0 |
| ffi_boundary | 0.750 | 0.643 | 0.692 | 14 |
| unsafe_trait | 0.875 | 0.933 | 0.903 | 15 |
| unsafe_contract | 0.000 | 0.000 | 0.000 | 0 |

Top confusions:

- raw_memory -> ffi_boundary: 3
- uninit_memory -> raw_ownership: 2
- ffi_boundary -> raw_ownership: 2
- ffi_boundary -> raw_deref: 2
- raw_ownership -> manual_capacity: 1
- raw_ownership -> raw_memory: 1
- raw_ownership -> unsafe_contract: 1
- manual_capacity -> unsafe_trait: 1
