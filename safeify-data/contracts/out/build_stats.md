# Day-1 build stats

- Published label entries: 310
- Label keys with an extracted source function: 246/310
- Matched source instances (before dedupe): 268
- Deduplicated instances: 247 (conflicting-label groups: 1)
- Typed functions (>=1 of the seven): **220**
- No-target-type functions (excluded): 27
- Top-level module groups: 31

## Support (typed functions)

| Type | Typed support | Test support |
|---|---:|---:|
| ValidPointer | 117 | 22 |
| Aligned | 88 | 21 |
| InBounds | 43 | 9 |
| NumericRange | 67 | 16 |
| Initialized | 44 | 10 |
| AliasOwnership | 39 | 10 |
| ValidValue | 59 | 13 |

Frozen test groups: `alloc::alloc, alloc::sync, core::intrinsics, core::io, core::slice, std::alloc`
Test rows: 45; train rows: 175.

## Notes

- The published labels are the Rao et al. `data/std.json` annotations at commit `52077ed`.
- 27 deduplicated functions have only out-of-scope tags (CopyTrait, Function_sp, System_sp, Opened, NonVolatile, Pinned) and are excluded, per the plan.
- The source extraction is `safeify-data/contracts/out/functions.jsonl` from the syn 3 parser.
- Deviation from the plan's 240 gate: 268 matched instances, 247 after dedupe, 220 typed (20 below the 240 target; the 200 floor is passed). The frozen test set has 45 functions, not the 50 human-label target; the human worksheet covers all 45.
