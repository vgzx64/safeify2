# Safety-contract classifier: CV results

Threshold 0.5; macro-F1 over the seven types. Mean +/- sd over 3 repeated
five-fold group CV. CIs are 1000 group-bootstrap resamples on the first repeat.

| Model | mean macro-F1 | sd | bootstrap CI |
|---|---:|---:|---|
| hgb:assisted | 0.359 | 0.015 | 0.283-0.491 |
| hgb:full | 0.363 | 0.014 | 0.286-0.491 |
| lr:assisted | 0.468 | 0.001 | 0.404-0.580 |
| lr:body | 0.316 | 0.004 | 0.235-0.470 |
| lr:full | 0.467 | 0.003 | 0.407-0.625 |
| lr:full_no_name | 0.477 | 0.002 | 0.397-0.639 |
| lr:full_no_precondition | 0.477 | 0.002 | 0.409-0.584 |
| lr:sig | 0.508 | 0.001 | 0.433-0.631 |
| rf:assisted | 0.185 | 0.015 | 0.123-0.252 |
| rf:full | 0.181 | 0.013 | 0.109-0.282 |

## Baselines (train subset)

| Baseline | macro-F1 |
|---|---:|
| frequency | 0.101 |
| rules | 0.616 |
| delegation | 0.381 |
| rules_plus_delegation | 0.673 |
| signature_lr | 0.508 |

## Selected models

- Code-only family: **lr** (CV means: {'lr': 0.4669067430628118, 'rf': 0.1812240882536609, 'hgb': 0.3628823890637085})
- Assisted family: **lr** (CV means: {'lr': 0.46790144457012445, 'rf': 0.18501446897116272, 'hgb': 0.35873273909511433})
- Best code-only baseline: **rules**

## Frozen test set (45 functions; 6 groups)

| Model | macro-F1 | precision | recall |
|---|---:|---:|---:|
| hgb:assisted | 0.653 | 0.786 | 0.618 |
| hgb:full | 0.649 | 0.789 | 0.609 |
| lr:assisted | 0.725 | 0.680 | 0.784 |
| lr:body | 0.705 | 0.696 | 0.735 |
| lr:full | 0.693 | 0.665 | 0.744 |
| lr:full_no_name | 0.685 | 0.653 | 0.752 |
| lr:full_no_precondition | 0.718 | 0.700 | 0.753 |
| lr:sig | 0.756 | 0.751 | 0.773 |
| rf:assisted | 0.572 | 0.735 | 0.514 |
| rf:full | 0.614 | 0.882 | 0.531 |

Human-readable per-type detail is in `results.json`.

## Interpretation constraints

- Code-only excludes callee contract labels; the assisted arm adds them.
- The test set is only 45 functions and six groups; its intervals are wide.
- The published label set is the target; absence of a tag is not proof the
  requirement is absent from the code.
