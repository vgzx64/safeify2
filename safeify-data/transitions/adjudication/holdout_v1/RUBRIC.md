# Holdout v1 rubric — unsafe-site remediation class

You are labeling **real unsafe Rust sites** from crates that are not part of any
training corpus. For each site decide what should happen to it.

| Label | Meaning |
|---|---|
| `Y` | **Replace.** A safe `std`/`core` API does the same job at this site; the unsafe call can be replaced by it without changing behaviour. |
| `M` | **Encapsulate.** The unsafe operation is genuinely needed here, but the invariants it relies on can be checked at a boundary, so it can live behind a safe, checked interface. |
| `N` | **Retain.** The site is inherently unsafe and no safe replacement or checked wrapper is available: raw FFI, allocator, volatile/provenance work, caller-owned or externally-owned memory, `unsafe` required by an external contract. |
| `U` | **Undetermined.** The snippet does not carry enough information (types, ownership, callers unknown) to decide. Use sparingly and say what is missing. |

## Procedure

1. Identify the unsafe operation and the API (`api`, `call_text`, `args`).
2. Ask whether a safe API does the **same job with the same semantics**: e.g. a
   manual length write → `Vec::set_len` has no safe equivalent → `N`; indexing
   with `get_unchecked` → `get`/`get_mut` do the same job, bounds-checked → `Y`;
   `from_raw_parts` on a `Vec` that owns its allocation → `Vec::from`/`into_boxed_slice` class `Y`,
   but on memory owned elsewhere → `N`.
3. If no drop-in safe API exists, ask whether a cheap check at the boundary makes
   the unsafety contained (`M`) or whether the operation's preconditions are
   wholly outside this code's control (`N`).
4. Do not infer "no safe alternative" from silence alone: an unknown type is
   `U`, not `N`.
5. Do not count "the code compiles and has a `// SAFETY` comment" as evidence:
   the comment may be wrong.
6. `Y` must name the safe replacement in `why`.
7. Reserve `M` for cases where the wrapper is plausible **and** the unsafe core
   stays inside it; a site that is really `N` should not be promoted just
   because a wrapper could exist in principle.

## Output

One JSON object per input row, same `id`, in order:

```json
{"id": "...", "label": "Y|M|N|U", "why": "<=160 chars", "safe_alt": "api or null", "confidence": "high|med|low"}
```
