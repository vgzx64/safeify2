# Holdout v3 rubric — binary replaceability

You are labeling **real unsafe Rust sites** from crates that are not part of any
training corpus. There is exactly one question:

> **Can the unsafe call at this site be replaced by a safe `std`/`core` API that
> does the same job with the same semantics?**

| Label | Meaning |
|---|---|
| `Y` | **Replace.** A safe `std`/`core` API does the same job at this site; the unsafe call can be swapped for it without changing behaviour. |
| `N` | **No replacement.** No drop-in safe API does the same job: a checked wrapper/redesign would be needed, or the operation is inherently unsafe (raw FFI, allocator, volatile/provenance, caller-owned or externally-owned memory, external contract). |
| `U` | **Undetermined.** The snippet does not carry enough information (types, ownership, callers unknown) to decide. Use sparingly and say what is missing. |

There is no "encapsulate" category. "A wrapper could contain this" is **`N`**:
`Y` is about a replacement **API at this site**, not a redesign around it.

## Procedure

1. Identify the unsafe operation and the API (`api`, `call_text`, `args`).
2. Name a concrete safe API that does the same job: e.g. `get_unchecked` →
   `get`/`get_mut` (same result, bounds-checked); `mem::transmute` between
   pointer types → a safe cast; `from_raw_parts` on a `Vec` that owns its
   allocation → `Vec::from`/`into_boxed_slice`. If the safe API changes
   semantics (panics instead of UB is fine; different value is not), it is `N`.
3. If no safe API does the same job, ask whether the unsafe operation is
   genuinely required by the surrounding contract (FFI, allocator, external
   ownership, volatile) → `N`. If the answer depends on unknown caller code →
   `U`.
4. Do not infer "no safe alternative" from silence alone: an unknown type is
   `U`, not `N`.
5. A `// SAFETY` comment is not evidence that the site is sound; judge the code.
6. `Y` must name the safe replacement in `safe_alt` and in `why`.

## Output

One JSON object per input row, same `id`, in order:

```json
{"id": "...", "label": "Y|N|U", "why": "<=160 chars", "safe_alt": "api or null", "confidence": "high|med|low"}
```
