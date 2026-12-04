# P2 origin feature on holdout v2

215 sites · 26 crates · 57 `Y` · labels without `U`

Coverage: 185 sites have argument origins, 117 at least one known class (98 unknown-only).

## `Y` rate per first-argument origin

| origin | sites | Y | rate |
|---|---:|---:|---:|
| owned | 66 | 28 | 42.4% |
| borrowed | 13 | 4 | 30.8% |
| ffi | 7 | 0 | 0.0% |
| alloc | 1 | 0 | 0.0% |
| scalar | 14 | 14 | 100.0% |
| null | 1 | 0 | 0.0% |
| unknown | 83 | 9 | 10.8% |
| missing | 30 | 2 | 6.7% |

## Mixed API families: first-argument origin vs label

| API | origin | sites | Y |
|---|---|---:|---:|
| Box::from_raw | unknown | 16 | 1 |
| Box::from_raw | ffi | 2 | 0 |
| Box::from_raw | owned | 1 | 0 |
| Box::from_raw | borrowed | 1 | 0 |
| CStr::from_ptr | owned | 4 | 4 |
| CStr::from_ptr | unknown | 19 | 1 |
| CStr::from_ptr | missing | 1 | 0 |
| CStr::from_ptr | null | 1 | 0 |
| CStr::from_ptr | ffi | 5 | 0 |
| as_ref | missing | 2 | 2 |
| as_ref | unknown | 22 | 1 |
| as_ref | borrowed | 1 | 1 |
| ptr::copy_nonoverlapping | unknown | 13 | 3 |
| ptr::copy_nonoverlapping | borrowed | 3 | 3 |
| ptr::copy_nonoverlapping | owned | 1 | 0 |
| set_len | owned | 5 | 2 |
| set_len | unknown | 1 | 0 |

## Feasibility model (repo-grouped OOF AUC)

| features | AUC [95 % crate boot CI] |
|---|---|
| api_only | 0.869 [0.656, 0.975] |
| api_plus_origin | 0.922 [0.814, 0.978] |
| origin_only | 0.836 [0.699, 0.933] |
| api_only_loco | 0.823 [0.573, 0.963] |

API + origin minus API only: **+0.057 [-0.012, +0.188]**.

Small sample (26 crates, 57 `Y`): the interval, not the point, is the result. Detector rule baseline on the same labels: 0.493.
