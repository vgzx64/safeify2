# Hazard test worksheet — rubric

For each site, label **why the unsafe operation is needed** with one of the
12 classes below. Judge the snippet; `U`/`unknown` only when the snippet does
not show enough. If the operation delegates its contract to a call whose body
or contract is not visible, the class is `unsafe_call`.

| class | definition |
|---|---|
| `raw_ownership` | raw parts converted into an owned value: `from_raw_parts`, `Box/Vec/...::from_raw`, `into_raw`, `ManuallyDrop` |
| `manual_capacity` | manual length/capacity over unsafe memory: `set_len`, `with_capacity` + unsafe writes |
| `raw_memory` | raw pointer read/write/copy/swap: `ptr::read/write/copy/swap`, `copy_nonoverlapping` |
| `uninit_memory` | `uninitialized`, `zeroed`, `MaybeUninit`, `assume_init` |
| `reinterpret` | `transmute`, cast to reference, `from_utf8_unchecked`, `from_bytes_with_nul_unchecked` |
| `raw_deref` | dereference/mutation through a raw pointer (`&*p`, `*p = ...`) |
| `unchecked_index` | `get_unchecked`, pointer `add`/`offset`/`sub` |
| `ffi_boundary` | `extern "C"`, `#[no_mangle]`, libc/winapi boundaries |
| `unsafe_trait` | `unsafe impl` / `unsafe trait` |
| `unsafe_contract` | `unsafe fn` whose contract the caller upholds |
| `unsafe_call` | unsafe operation delegated to a call whose contract is not visible |
| `unknown` | neither a hazard nor a call visible |

Write one class name per numbered line in the worksheet's Answers block:

```
3. raw_memory
7. unsafe_call
```

The existing labels are in another directory and stay hidden; this is a blind
pass. Use the exact class names above.
