# Holdout v3 — batch 04 (40 sites)

One question per site: **can the unsafe call be replaced by a safe
`std`/`core` API that does the same job?**

Fill the answer block, one line per site, for example:

```
12. Y Vec::as_ref — ptr is owned by the Vec and dropped with it
13. N — pointer comes from FFI, ownership lives in C
14. U — caller's type/lifetime is not visible in the snippet
```

- `Y` — a safe `std`/`core` API does the same job at this site; name it on
  the line. Panicking instead of UB is allowed; different values are not.
- `N` — no drop-in safe API exists (FFI, allocator, external ownership,
  volatile, raw memory). "A wrapper could contain it" is `N`.
- `U` — the snippet does not carry enough information. Use sparingly.
- Judge the code, not a `// SAFETY` comment. Unknown type → `U`, not `N`.

Full rubric: RUBRIC.md

## Answers

1.
2.
3.
4.
5.
6.
7.
8.
9.
10.
11.
12.
13.
14.
15.
16.
17.
18.
19.
20.
21.
22.
23.
24.
25.
26.
27.
28.
29.
30.
31.
32.
33.
34.
35.
36.
37.
38.
39.
40.

## Sites

### 1. `ptr::copy_nonoverlapping` — `rust-lang_hashbrown:src/raw.rs:3060`

**Call:** `ptr::copy_nonoverlapping(i_p, new_i_p, size_of)` · **Args:** `i_p`, `new_i_p`, `size_of` · **Guards:** ['assert']

**Function:** `fn rehash_in_place(
        &mut self,
        hasher: &dyn Fn(&mut Self, usize) -> u64,
        size_of: usize,
        drop: Option<unsafe fn(*mut u8)>,
    )`

```rust
unsafe {
                        ptr::copy_nonoverlapping(i_p, new_i_p, size_of);
                    }
```

### 2. `ptr::deref` — `BahNahNah_rust-arch:alpm-rs/src/list.rs:98`

**Call:** `*self.item` · **Guards:** none

**Function:** `fn next(&mut self) -> Option<T>`

```rust
unsafe {
            if self.item == ptr::null_mut() {
                return None;
            }
            let data = T::new((*self.item).data);
            self.item = (*self.item).next;
            Some(data)
        }
```

### 3. `ptr::deref` — `BahNahNah_rust-arch:alpm-rs/src/list.rs:99`

**Call:** `*self.item` · **Guards:** none

**Function:** `fn next(&mut self) -> Option<T>`

```rust
unsafe {
            if self.item == ptr::null_mut() {
                return None;
            }
            let data = T::new((*self.item).data);
            self.item = (*self.item).next;
            Some(data)
        }
```

### 4. `ptr::deref` — `always-further_nono:bindings/c/src/query.rs:154`

**Call:** `*ctx` · **Guards:** ['null_check']

**Function:** `fn nono_query_context_query_path(
    ctx: *const NonoQueryContext,
    path: *const c_char,
    mode: u32,
    out_result: *mut NonoQueryResult,
) -> NonoErrorCode`

```rust
unsafe { &*ctx }
```

### 5. `ptr::deref` — `always-further_nono:bindings/c/src/query.rs:158`

**Call:** `*out_result` · **Guards:** ['null_check']

**Function:** `fn nono_query_context_query_path(
    ctx: *const NonoQueryContext,
    path: *const c_char,
    mode: u32,
    out_result: *mut NonoQueryResult,
) -> NonoErrorCode`

```rust
unsafe { *out_result = query_result_to_c(&result) }
```

### 6. `ptr::deref` — `always-further_nono:bindings/c/src/query.rs:180`

**Call:** `*ctx` · **Guards:** ['null_check']

**Function:** `fn nono_query_context_query_network(
    ctx: *const NonoQueryContext,
    out_result: *mut NonoQueryResult,
) -> NonoErrorCode`

```rust
unsafe { &*ctx }
```

### 7. `ptr::deref` — `always-further_nono:bindings/c/src/query.rs:184`

**Call:** `*out_result` · **Guards:** ['null_check']

**Function:** `fn nono_query_context_query_network(
    ctx: *const NonoQueryContext,
    out_result: *mut NonoQueryResult,
) -> NonoErrorCode`

```rust
unsafe { *out_result = query_result_to_c(&result) }
```

### 8. `ptr::deref` — `always-further_nono:bindings/c/src/query.rs:88`

**Call:** `*caps` · **Guards:** ['null_check']

**Function:** `fn nono_query_context_new(
    caps: *const NonoCapabilitySet,
) -> *mut NonoQueryContext`

```rust
unsafe { &*caps }
```

### 9. `ptr::deref` — `betrusted-io_xous-core:bao1x-boot/boot1/src/platform/bao1x/usb/handlers.rs:478`

**Call:** `*core::ptr::addr_of_mut!(*usb_ref)` · **Guards:** none

**Function:** `fn flush()`

```rust
unsafe {
        if let Some(ref mut usb_ref) = crate::platform::usb::USB {
            let usb = &mut *core::ptr::addr_of_mut!(*usb_ref);
            flush_tx(usb);
        }
    }
```

### 10. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:1006`

**Call:** `*ptr0.add(0).cast::<u8>()` · **Guards:** none

**Function:** `fn append_via_stream(&self) -> Result<OutputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.append-via-stream"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::OutputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 11. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:1010`

**Call:** `*ptr0.add(4).cast::<i32>()` · **Guards:** none

**Function:** `fn append_via_stream(&self) -> Result<OutputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.append-via-stream"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::OutputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 12. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:45`

**Call:** `*ptr0.add(0).cast::<i64>()` · **Guards:** none

**Function:** `fn now() -> Datetime`

```rust
unsafe {
                    #[repr(align(8))]
                    struct RetArea([::core::mem::MaybeUninit<u8>; 16]);
                    let mut ret_area = RetArea([::core::mem::MaybeUninit::uninit(); 16]);
                    let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                    #[cfg(target_arch = "wasm32")]
                    #[link(wasm_import_module = "wasi:clocks/wall-clock@0.2.0")]
                    extern "C" {
                        #[link_name = "now"]
                        fn wit_import(_: *mut u8);
                    }
                    #[cfg(not(target_arch = "wasm32"))]
                    fn wit_import(_: *mut u8) {
                        unreachable!()
                    }
                    wit_import(ptr0);
                    let l1 = *ptr0.add(0).cast::<i64>();
                    let l2 = *ptr0.add(8).cast::<i32>();
                    Datetime {
                        seconds: l1 as u64,
                        nanoseconds: l2 as u32,
                    }
                }
```

### 13. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:46`

**Call:** `*ptr0.add(8).cast::<i32>()` · **Guards:** none

**Function:** `fn now() -> Datetime`

```rust
unsafe {
                    #[repr(align(8))]
                    struct RetArea([::core::mem::MaybeUninit<u8>; 16]);
                    let mut ret_area = RetArea([::core::mem::MaybeUninit::uninit(); 16]);
                    let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                    #[cfg(target_arch = "wasm32")]
                    #[link(wasm_import_module = "wasi:clocks/wall-clock@0.2.0")]
                    extern "C" {
                        #[link_name = "now"]
                        fn wit_import(_: *mut u8);
                    }
                    #[cfg(not(target_arch = "wasm32"))]
                    fn wit_import(_: *mut u8) {
                        unreachable!()
                    }
                    wit_import(ptr0);
                    let l1 = *ptr0.add(0).cast::<i64>();
                    let l2 = *ptr0.add(8).cast::<i32>();
                    Datetime {
                        seconds: l1 as u64,
                        nanoseconds: l2 as u32,
                    }
                }
```

### 14. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:71`

**Call:** `*ptr0.add(0).cast::<i64>()` · **Guards:** none

**Function:** `fn resolution() -> Datetime`

```rust
unsafe {
                    #[repr(align(8))]
                    struct RetArea([::core::mem::MaybeUninit<u8>; 16]);
                    let mut ret_area = RetArea([::core::mem::MaybeUninit::uninit(); 16]);
                    let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                    #[cfg(target_arch = "wasm32")]
                    #[link(wasm_import_module = "wasi:clocks/wall-clock@0.2.0")]
                    extern "C" {
                        #[link_name = "resolution"]
                        fn wit_import(_: *mut u8);
                    }
                    #[cfg(not(target_arch = "wasm32"))]
                    fn wit_import(_: *mut u8) {
                        unreachable!()
                    }
                    wit_import(ptr0);
                    let l1 = *ptr0.add(0).cast::<i64>();
                    let l2 = *ptr0.add(8).cast::<i32>();
                    Datetime {
                        seconds: l1 as u64,
                        nanoseconds: l2 as u32,
                    }
                }
```

### 15. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:72`

**Call:** `*ptr0.add(8).cast::<i32>()` · **Guards:** none

**Function:** `fn resolution() -> Datetime`

```rust
unsafe {
                    #[repr(align(8))]
                    struct RetArea([::core::mem::MaybeUninit<u8>; 16]);
                    let mut ret_area = RetArea([::core::mem::MaybeUninit::uninit(); 16]);
                    let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                    #[cfg(target_arch = "wasm32")]
                    #[link(wasm_import_module = "wasi:clocks/wall-clock@0.2.0")]
                    extern "C" {
                        #[link_name = "resolution"]
                        fn wit_import(_: *mut u8);
                    }
                    #[cfg(not(target_arch = "wasm32"))]
                    fn wit_import(_: *mut u8) {
                        unreachable!()
                    }
                    wit_import(ptr0);
                    let l1 = *ptr0.add(0).cast::<i64>();
                    let l2 = *ptr0.add(8).cast::<i32>();
                    Datetime {
                        seconds: l1 as u64,
                        nanoseconds: l2 as u32,
                    }
                }
```

### 16. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:903`

**Call:** `*ptr0.add(0).cast::<u8>()` · **Guards:** none

**Function:** `fn read_via_stream(
                    &self,
                    offset: Filesize,
                ) -> Result<InputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.read-via-stream"]
                            fn wit_import(_: i32, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, _rt::as_i64(offset), ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::InputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 17. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:907`

**Call:** `*ptr0.add(4).cast::<i32>()` · **Guards:** none

**Function:** `fn read_via_stream(
                    &self,
                    offset: Filesize,
                ) -> Result<InputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.read-via-stream"]
                            fn wit_import(_: i32, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, _rt::as_i64(offset), ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::InputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 18. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:916`

**Call:** `*ptr0.add(4).cast::<u8>()` · **Guards:** none

**Function:** `fn read_via_stream(
                    &self,
                    offset: Filesize,
                ) -> Result<InputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.read-via-stream"]
                            fn wit_import(_: i32, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, _rt::as_i64(offset), ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::InputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 19. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:956`

**Call:** `*ptr0.add(0).cast::<u8>()` · **Guards:** none

**Function:** `fn write_via_stream(
                    &self,
                    offset: Filesize,
                ) -> Result<OutputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.write-via-stream"]
                            fn wit_import(_: i32, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, _rt::as_i64(offset), ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::OutputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 20. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:960`

**Call:** `*ptr0.add(4).cast::<i32>()` · **Guards:** none

**Function:** `fn write_via_stream(
                    &self,
                    offset: Filesize,
                ) -> Result<OutputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.write-via-stream"]
                            fn wit_import(_: i32, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, _rt::as_i64(offset), ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::OutputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 21. `ptr::deref` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:969`

**Call:** `*ptr0.add(4).cast::<u8>()` · **Guards:** none

**Function:** `fn write_via_stream(
                    &self,
                    offset: Filesize,
                ) -> Result<OutputStream, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.write-via-stream"]
                            fn wit_import(_: i32, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, _rt::as_i64(offset), ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<i32>();
                                    super::super::super::wasi::io0_2_0::streams::OutputStream::from_handle(
                                        l2 as u32,
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l3 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l3 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 22. `ptr::read` — `FractalFir_memory_pages:src/paged_vec.rs:190`

**Call:** `std::ptr::read(ptr)` · **Args:** `ptr` · **Guards:** none

**Function:** `fn remove(&mut self, index: usize) -> T`

```rust
unsafe {
            // the place we are taking from.
            let ptr = self.as_mut_ptr().add(index);
            // copy it out, unsafely having a copy of the value on
            // the stack and in the vector at the same time.
            ret = std::ptr::read(ptr);

            // Shift everything down to fill in that spot.
            std::ptr::copy(ptr.add(1), ptr, self.len - index - 1);
        }
```

### 23. `ptr::read` — `rust-lang_hashbrown:src/raw.rs:1465`

**Call:** `ptr::read(&raw const self.alloc)` · **Args:** `&raw const self.alloc` · **Guards:** none

**Function:** `fn into_allocation(self) -> Option<(NonNull<u8>, Layout, A)>`

```rust
unsafe { ptr::read(&raw const self.alloc) }
```

### 24. `ptr::read` — `rust-lang_hashbrown:src/scopeguard.rs:35`

**Call:** `ptr::read(&raw const guard.value)` · **Args:** `&raw const guard.value` · **Guards:** none

**Function:** `fn into_inner(guard: Self) -> T`

```rust
unsafe {
            let value = ptr::read(&raw const guard.value);
            // read the closure so that it is dropped
            let _ = ptr::read(&raw const guard.dropfn);
            value
        }
```

### 25. `ptr::read` — `rust-lang_hashbrown:src/scopeguard.rs:37`

**Call:** `ptr::read(&raw const guard.dropfn)` · **Args:** `&raw const guard.dropfn` · **Guards:** none

**Function:** `fn into_inner(guard: Self) -> T`

```rust
unsafe {
            let value = ptr::read(&raw const guard.value);
            // read the closure so that it is dropped
            let _ = ptr::read(&raw const guard.dropfn);
            value
        }
```

### 26. `ptr::write` — `FractalFir_memory_pages:src/paged_vec.rs:218`

**Call:** `std::ptr::write(end, t)` · **Args:** `end`, `t` · **Guards:** ['len_cap']

**Function:** `fn push(&mut self, t: T)`

```rust
unsafe {
            let end = self.as_mut_ptr().add(self.len);
            std::ptr::write(end, t);
            self.len += 1;
        }
```

### 27. `ptr::write` — `TimelyDataflow_abomonation:src/lib.rs:471`

**Call:** `std::ptr::write(self, String::from_raw_parts(mem::transmute(mine.as_ptr()), self.len(), self.len()))` · **Args:** `self`, `String::from_raw_parts(mem::transmute(mine.as_ptr()), self.len(), self.len())` · **Guards:** ['len_cap']

**Function:** `fn exhume<'a,'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]>`

```rust
unsafe fn exhume<'a,'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]> {
        if self.len() > bytes.len() { None }
        else {
            let (mine, rest) = bytes.split_at_mut(self.len());
            std::ptr::write(self, String::from_raw_parts(mem::transmute(mine.as_ptr()), self.len(), self.len()));
            Some(rest)
        }
    }
```

### 28. `ptr::write` — `TimelyDataflow_abomonation:src/lib.rs:496`

**Call:** `std::ptr::write(self, Vec::from_raw_parts(slice.as_mut_ptr(), self.len(), self.len()))` · **Args:** `self`, `Vec::from_raw_parts(slice.as_mut_ptr(), self.len(), self.len())` · **Guards:** ['len_cap']

**Function:** `fn exhume<'a,'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]>`

```rust
unsafe fn exhume<'a,'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]> {

        // extract memory from bytes to back our vector
        let binary_len = self.len() * mem::size_of::<T>();
        if binary_len > bytes.len() { None }
        else {
            let (mine, mut rest) = bytes.split_at_mut(binary_len);
            let slice = std::slice::from_raw_parts_mut(mine.as_mut_ptr() as *mut T, self.len());
            std::ptr::write(self, Vec::from_raw_parts(slice.as_mut_ptr(), self.len(), self.len()));
            for element in self.iter_mut() {
                let temp = rest;             // temp variable explains lifetimes (mysterious!)
                rest = element.exhume(temp)?;
            }
            Some(rest)
        }
    }
```

### 29. `ptr::write` — `TimelyDataflow_abomonation:src/lib.rs:527`

**Call:** `std::ptr::write(self, mem::transmute(mine.as_mut_ptr() as *mut T))` · **Args:** `self`, `mem::transmute(mine.as_mut_ptr() as *mut T)` · **Guards:** ['len_cap']

**Function:** `fn exhume<'a,'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]>`

```rust
unsafe fn exhume<'a,'b>(&'a mut self, bytes: &'b mut [u8]) -> Option<&'b mut [u8]> {
        let binary_len = mem::size_of::<T>();
        if binary_len > bytes.len() { None }
        else {
            let (mine, mut rest) = bytes.split_at_mut(binary_len);
            std::ptr::write(self, mem::transmute(mine.as_mut_ptr() as *mut T));
            let temp = rest; rest = (**self).exhume(temp)?;
            Some(rest)
        }
    }
```

### 30. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:113`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 31. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:248`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 32. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:364`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 33. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:479`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 34. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:574`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 35. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:661`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 36. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:796`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 37. `ptr::write_bytes` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:98`

**Call:** `::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1)` · **Args:** `s.as_mut_ptr()`, `0`, `1` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 38. `ptr::write_bytes` — `vorot93_tokio-tar:src/entry.rs:935`

**Call:** `std::ptr::write_bytes(buf.as_mut_ptr(), 0, buf.len())` · **Args:** `buf.as_mut_ptr()`, `0`, `buf.len()` · **Guards:** ['len_cap']

**Function:** `fn poll_read_all_internal<R: Read + ?Sized>(
    mut rd: Pin<&mut R>,
    cx: &mut Context<'_>,
    buf: &mut Vec<u8>,
) -> Poll<io::Result<usize>>`

```rust
unsafe {
                g.buf.reserve(32);
                let capacity = g.buf.capacity();
                g.buf.set_len(capacity);

                let buf = &mut g.buf[g.len..];
                std::ptr::write_bytes(buf.as_mut_ptr(), 0, buf.len());
            }
```

### 39. `set_len` — `Hexilee_BronzeDB:bronzedb-protocol/src/ext.rs:37`

**Call:** `key.set_len(key_len)` · **Args:** `key_len` · **Guards:** ['assert', 'with_capacity']

**Function:** `fn read_key(&mut self) -> io::Result<Vec<u8>>`

```rust
unsafe { key.set_len(key_len) }
```

### 40. `set_len` — `Hexilee_BronzeDB:bronzedb-protocol/src/ext.rs:46`

**Call:** `value.set_len(value_len)` · **Args:** `value_len` · **Guards:** ['assert', 'with_capacity']

**Function:** `fn read_value(&mut self) -> io::Result<Value>`

```rust
unsafe { value.set_len(value_len) }
```
