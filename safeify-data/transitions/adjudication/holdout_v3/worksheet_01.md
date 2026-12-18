# Holdout v3 — batch 01 (40 sites)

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

1. N
2. N
3. N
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
33. U
34.
35.
36.
37.
38.
39.
40.

## Sites

### 1. `Box::from_raw` — `AbrarNitk_algorithmica:algorithmica/src/ll/dll.rs:79`

**Call:** `Box::from_raw(current_head.as_ptr())` · **Args:** `current_head.as_ptr()` · **Guards:** none

**Function:** `fn pop_front(&mut self) -> Option<Item>`

```rust
unsafe {
            // SAFETY: We are unboxing a valid pointer and only we are accessing it
            // So it is safe to drop this pointer
            let boxed_node = Box::from_raw(current_head.as_ptr());
            self.head = boxed_node.next;
            match self.head {
                Some(new_head) => {
                    (*new_head.as_ptr()).prev = None;
                }
                None => {
                    self.tail = None;
                }
            }
            self.len -= 1;
            boxed_node.value
        }
```

### 2. `Box::from_raw` — `AbrarNitk_algorithmica:algorithmica/src/ll/dll.rs:98`

**Call:** `Box::from_raw(current_tail.as_ptr())` · **Args:** `current_tail.as_ptr()` · **Guards:** none

**Function:** `fn pop_back(&mut self) -> Option<Item>`

```rust
unsafe {
            // SAFETY: We are unboxing a valid pointer and only we are accessing it
            // So it is safe to drop this pointer
            let boxed_node = Box::from_raw(current_tail.as_ptr());
            self.tail = boxed_node.prev;
            match self.tail {
                Some(new_tail) => {
                    (*new_tail.as_ptr()).next = None;
                }
                None => {
                    self.head = None;
                }
            }
            self.len -= 1;
            boxed_node.value
        }
```

### 3. `Box::from_raw` — `AbrarNitk_algorithmica:algorithmica/src/ll/singly_ll_pointers.rs:46`

**Call:** `Box::from_raw(self.head)` · **Args:** `self.head` · **Guards:** ['null_check']

**Function:** `fn pop_front(&mut self) -> Option<Item>`

```rust
unsafe {
                let box_node = Box::from_raw(self.head);
                self.head = box_node.next;
                Some(box_node.value)
            }
```

### 4. `Box::from_raw` — `AbrarNitk_algorithmica:algorithmica/src/lru/mod.rs:101`

**Call:** `Box::from_raw(node_ptr.as_ptr())` · **Args:** `node_ptr.as_ptr()` · **Guards:** none

**Function:** `fn remove(&mut self, node_ptr: std::ptr::NonNull<Node<Key, Value>>) -> (Key, Value)`

```rust
unsafe { Box::from_raw(node_ptr.as_ptr()) }
```

### 5. `Box::from_raw` — `AbrarNitk_algorithmica:algorithmica/src/lru/mod.rs:52`

**Call:** `Box::from_raw(old_tail.as_ptr())` · **Args:** `old_tail.as_ptr()` · **Guards:** none

**Function:** `fn pop_back(&mut self) -> Option<(Key, Value)>`

```rust
unsafe { Box::from_raw(old_tail.as_ptr()) }
```

### 6. `Box::from_raw` — `AbrarNitk_algorithmica:algorithmica/src/pointers/rc.rs:40`

**Call:** `Box::from_raw(self.inner.as_mut())` · **Args:** `self.inner.as_mut()` · **Guards:** none

**Function:** `fn drop(&mut self)`

```rust
unsafe { Box::from_raw(self.inner.as_mut()) }
```

### 7. `Box::from_raw` — `Nugine_wgp:src/inner.rs:76`

**Call:** `Box::from_raw(this)` · **Args:** `this` · **Guards:** none

**Function:** `fn drop_slow(this: *mut Inner, old_refcount: usize)`

```rust
unsafe fn drop_slow(this: *mut Inner, old_refcount: usize) {
            match old_refcount {
                2 => (*this).waker.wake(),
                1 => drop(Box::from_raw(this)),
                _ => {}
            }
        }
```

### 8. `Box::from_raw` — `always-further_nono:bindings/c/src/query.rs:109`

**Call:** `Box::from_raw(ctx)` · **Args:** `ctx` · **Guards:** ['null_check']

**Function:** `fn nono_query_context_free(ctx: *mut NonoQueryContext)`

```rust
unsafe {
            drop(Box::from_raw(ctx));
        }
```

### 9. `CStr::from_ptr` — `FractalFir_memory_pages:src/lib.rs:203`

**Call:** `std::ffi::CStr::from_ptr(strerror(erno()))` · **Args:** `strerror(erno())` · **Guards:** none

**Function:** `fn errno_msg() -> String`

```rust
unsafe { std::ffi::CStr::from_ptr(strerror(erno())) }
```

### 10. `CStr::from_ptr` — `njaard_libavif-rs:libdav1d-sys/src/lib.rs:32`

**Call:** `std::ffi::CStr::from_ptr(dav1d_version())` · **Args:** `dav1d_version()` · **Guards:** ['assert']

**Function:** `fn poke()`

```rust
unsafe {
        let ver = std::ffi::CStr::from_ptr(dav1d_version()).to_str().unwrap();
        assert!(!ver.is_empty());
    }
```

### 11. `CStr::from_ptr` — `tirr-c_jxl-oxide:crates/jxl-oxide-cli/src/output/video.rs:151`

**Call:** `CStr::from_ptr(item_name_fn(avcl as *mut _))` · **Args:** `item_name_fn(avcl as *mut _)` · **Guards:** ['null_check']

**Function:** `fn jxl_oxide_ffmpeg_log(
    avcl: *mut c_void,
    level: c_int,
    fmt: *const c_char,
    vl: va_list::VaList<'static>,
)`

```rust
unsafe {
            let item_name_fn = (*avc).item_name.unwrap_or(ffmpeg::av_default_item_name);
            let name = CStr::from_ptr(item_name_fn(avcl as *mut _));
            name.to_string_lossy()
        }
```

### 12. `CString::from_raw` — `BahNahNah_rust-arch:alpm-rs/src/macros.rs:88`

**Call:** `CString::from_raw(raw_str)` · **Args:** `raw_str` · **Guards:** none

**Function:** `fn strc_context1(s: &str, context: fn(raw_str: *mut std::os::raw::c_char))`

```rust
unsafe fn strc_context1(s: &str, context: fn(raw_str: *mut std::os::raw::c_char)){
    let raw_str = strc_noctx!(s);
    context(raw_str);
    let _ = CString::from_raw(raw_str);
}
```

### 13. `CString::from_raw` — `BahNahNah_rust-arch:alpm-rs/src/macros.rs:95`

**Call:** `CString::from_raw(raw_str1)` · **Args:** `raw_str1` · **Guards:** none

**Function:** `fn strc_context2(s1: &str, s2: &str, context: fn(raw_str1: *mut c_char, raw_str2: *mut c_char))`

```rust
unsafe fn strc_context2(s1: &str, s2: &str, context: fn(raw_str1: *mut c_char, raw_str2: *mut c_char)){
    let raw_str1 = strc_noctx!(s1);
    let raw_str2 = strc_noctx!(s2);
    context(raw_str1, raw_str2);
    let _ = CString::from_raw(raw_str1);
    let _ = CString::from_raw(raw_str2);
}
```

### 14. `CString::from_raw` — `BahNahNah_rust-arch:alpm-rs/src/macros.rs:96`

**Call:** `CString::from_raw(raw_str2)` · **Args:** `raw_str2` · **Guards:** none

**Function:** `fn strc_context2(s1: &str, s2: &str, context: fn(raw_str1: *mut c_char, raw_str2: *mut c_char))`

```rust
unsafe fn strc_context2(s1: &str, s2: &str, context: fn(raw_str1: *mut c_char, raw_str2: *mut c_char)){
    let raw_str1 = strc_noctx!(s1);
    let raw_str2 = strc_noctx!(s2);
    context(raw_str1, raw_str2);
    let _ = CString::from_raw(raw_str1);
    let _ = CString::from_raw(raw_str2);
}
```

### 15. `Vec::from_raw_parts` — `TimelyDataflow_abomonation:src/lib.rs:496`

**Call:** `Vec::from_raw_parts(slice.as_mut_ptr(), self.len(), self.len())` · **Args:** `slice.as_mut_ptr()`, `self.len()`, `self.len()` · **Guards:** ['len_cap']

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

### 16. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:1418`

**Call:** `_rt::Vec::from_raw_parts(l2.cast(), len4, len4)` · **Args:** `l2.cast()`, `len4`, `len4` · **Guards:** none

**Function:** `fn read(
                    &self,
                    length: Filesize,
                    offset: Filesize,
                ) -> Result<(_rt::Vec<u8>, bool), ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 16]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 16],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.read"]
                            fn wit_import(_: i32, _: i64, _: i64, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: i64, _: i64, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import(
                            (self).handle() as i32,
                            _rt::as_i64(length),
                            _rt::as_i64(offset),
                            ptr0,
                        );
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<*mut u8>();
                                    let l3 = *ptr0.add(8).cast::<usize>();
                                    let len4 = l3;
                                    let l5 = i32::from(*ptr0.add(12).cast::<u8>());
                                    (
                                        _rt::Vec::from_raw_parts(l2.cast(), len4, len4),
                                        _rt::bool_lift(l5 as u8),
                                    )
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l6 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l6 as u8)
                                };
                                Err(e)
                            }
...
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l6 = i32::from(*ptr0.add(4).cast::<u8>());
                                    ErrorCode::_lift(l6 as u8)
```

### 17. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:2203`

**Call:** `_rt::Vec::from_raw_parts(
                                        l3.cast(),
                                        len5,
                                        len5,
                                    )` · **Args:** `l3.cast()`, `len5`, `len5` · **Guards:** ['len_cap']

**Function:** `fn readlink_at(&self, path: &str) -> Result<_rt::String, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 12]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 12],
                        );
                        let vec0 = path;
                        let ptr0 = vec0.as_ptr().cast::<u8>();
                        let len0 = vec0.len();
                        let ptr1 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]descriptor.readlink-at"]
                            fn wit_import(_: i32, _: *mut u8, _: usize, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8, _: usize, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0.cast_mut(), len0, ptr1);
                        let l2 = i32::from(*ptr1.add(0).cast::<u8>());
                        match l2 {
                            0 => {
                                let e = {
                                    let l3 = *ptr1.add(4).cast::<*mut u8>();
                                    let l4 = *ptr1.add(8).cast::<usize>();
                                    let len5 = l4;
                                    let bytes5 = _rt::Vec::from_raw_parts(
                                        l3.cast(),
                                        len5,
                                        len5,
                                    );
                                    _rt::string_lift(bytes5)
                                };
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l6 = i32::from(*ptr1.add(4).cast::<u8>());
                                    ErrorCode::_lift(l6 as u8)
                                };
                                Err(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
...
                                Ok(e)
                            }
                            1 => {
                                let e = {
                                    let l6 = i32::from(*ptr1.add(4).cast::<u8>());
```

### 18. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:2670`

**Call:** `_rt::Vec::from_raw_parts(
                                                    l4.cast(),
                                                    len6,
                                                    len6,
                                                )` · **Args:** `l4.cast()`, `len6`, `len6` · **Guards:** none

**Function:** `fn read_directory_entry(
                    &self,
                ) -> Result<Option<DirectoryEntry>, ErrorCode>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 20]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 20],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:filesystem/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]directory-entry-stream.read-directory-entry"]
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
                                    let l2 = i32::from(*ptr0.add(4).cast::<u8>());
                                    match l2 {
                                        0 => None,
                                        1 => {
                                            let e = {
                                                let l3 = i32::from(*ptr0.add(8).cast::<u8>());
                                                let l4 = *ptr0.add(12).cast::<*mut u8>();
                                                let l5 = *ptr0.add(16).cast::<usize>();
                                                let len6 = l5;
                                                let bytes6 = _rt::Vec::from_raw_parts(
                                                    l4.cast(),
                                                    len6,
                                                    len6,
                                                );
                                                DirectoryEntry {
                                                    type_: DescriptorType::_lift(l3 as u8),
                                                    name: _rt::string_lift(bytes6),
                                                }
                                            };
                                            Some(e)
                                        }
                                        _ => _rt::invalid_enum_discriminant(),
```

### 19. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:3754`

**Call:** `_rt::Vec::from_raw_parts(l4.cast(), len6, len6)` · **Args:** `l4.cast()`, `len6`, `len6` · **Guards:** ['len_cap', 'with_capacity']

**Function:** `fn get(&self, name: &FieldKey) -> _rt::Vec<FieldValue>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let vec0 = name;
                        let ptr0 = vec0.as_ptr().cast::<u8>();
                        let len0 = vec0.len();
                        let ptr1 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:http/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]fields.get"]
                            fn wit_import(_: i32, _: *mut u8, _: usize, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8, _: usize, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0.cast_mut(), len0, ptr1);
                        let l2 = *ptr1.add(0).cast::<*mut u8>();
                        let l3 = *ptr1.add(4).cast::<usize>();
                        let base7 = l2;
                        let len7 = l3;
                        let mut result7 = _rt::Vec::with_capacity(len7);
                        for i in 0..len7 {
                            let base = base7.add(i * 8);
                            let e7 = {
                                let l4 = *base.add(0).cast::<*mut u8>();
                                let l5 = *base.add(4).cast::<usize>();
                                let len6 = l5;
                                _rt::Vec::from_raw_parts(l4.cast(), len6, len6)
                            };
                            result7.push(e7);
                        }
                        _rt::cabi_dealloc(base7, len7 * 8, 4);
                        result7
                    }
```

### 20. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:4081`

**Call:** `_rt::Vec::from_raw_parts(
                                    l3.cast(),
                                    len5,
                                    len5,
                                )` · **Args:** `l3.cast()`, `len5`, `len5` · **Guards:** ['with_capacity']

**Function:** `fn entries(&self) -> _rt::Vec<(FieldKey, FieldValue)>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:http/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]fields.entries"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = *ptr0.add(0).cast::<*mut u8>();
                        let l2 = *ptr0.add(4).cast::<usize>();
                        let base9 = l1;
                        let len9 = l2;
                        let mut result9 = _rt::Vec::with_capacity(len9);
                        for i in 0..len9 {
                            let base = base9.add(i * 16);
                            let e9 = {
                                let l3 = *base.add(0).cast::<*mut u8>();
                                let l4 = *base.add(4).cast::<usize>();
                                let len5 = l4;
                                let bytes5 = _rt::Vec::from_raw_parts(
                                    l3.cast(),
                                    len5,
                                    len5,
                                );
                                let l6 = *base.add(8).cast::<*mut u8>();
                                let l7 = *base.add(12).cast::<usize>();
                                let len8 = l7;
                                (
                                    _rt::string_lift(bytes5),
                                    _rt::Vec::from_raw_parts(l6.cast(), len8, len8),
                                )
                            };
                            result9.push(e9);
                        }
                        _rt::cabi_dealloc(base9, len9 * 16, 4);
...
                                let l7 = *base.add(12).cast::<usize>();
                                let len8 = l7;
                                (
                                    _rt::string_lift(bytes5),
```

### 21. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:4091`

**Call:** `_rt::Vec::from_raw_parts(l6.cast(), len8, len8)` · **Args:** `l6.cast()`, `len8`, `len8` · **Guards:** ['with_capacity']

**Function:** `fn entries(&self) -> _rt::Vec<(FieldKey, FieldValue)>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 8]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 8],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:http/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]fields.entries"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = *ptr0.add(0).cast::<*mut u8>();
                        let l2 = *ptr0.add(4).cast::<usize>();
                        let base9 = l1;
                        let len9 = l2;
                        let mut result9 = _rt::Vec::with_capacity(len9);
                        for i in 0..len9 {
                            let base = base9.add(i * 16);
                            let e9 = {
                                let l3 = *base.add(0).cast::<*mut u8>();
                                let l4 = *base.add(4).cast::<usize>();
                                let len5 = l4;
                                let bytes5 = _rt::Vec::from_raw_parts(
                                    l3.cast(),
                                    len5,
                                    len5,
                                );
                                let l6 = *base.add(8).cast::<*mut u8>();
                                let l7 = *base.add(12).cast::<usize>();
                                let len8 = l7;
                                (
                                    _rt::string_lift(bytes5),
                                    _rt::Vec::from_raw_parts(l6.cast(), len8, len8),
                                )
                            };
                            result9.push(e9);
                        }
                        _rt::cabi_dealloc(base9, len9 * 16, 4);
...
                                let l7 = *base.add(12).cast::<usize>();
                                let len8 = l7;
                                (
                                    _rt::string_lift(bytes5),
```

### 22. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:4162`

**Call:** `_rt::Vec::from_raw_parts(
                                        l2.cast(),
                                        len4,
                                        len4,
                                    )` · **Args:** `l2.cast()`, `len4`, `len4` · **Guards:** ['assert']

**Function:** `fn method(&self) -> Method`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 12]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 12],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:http/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]incoming-request.method"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        let v5 = match l1 {
                            0 => Method::Get,
                            1 => Method::Head,
                            2 => Method::Post,
                            3 => Method::Put,
                            4 => Method::Delete,
                            5 => Method::Connect,
                            6 => Method::Options,
                            7 => Method::Trace,
                            8 => Method::Patch,
                            n => {
                                debug_assert_eq!(n, 9, "invalid enum discriminant");
                                let e5 = {
                                    let l2 = *ptr0.add(4).cast::<*mut u8>();
                                    let l3 = *ptr0.add(8).cast::<usize>();
                                    let len4 = l3;
                                    let bytes4 = _rt::Vec::from_raw_parts(
                                        l2.cast(),
                                        len4,
                                        len4,
                                    );
                                    _rt::string_lift(bytes4)
                                };
                                Method::Other(e5)
                            }
                        };
...
                                    let bytes4 = _rt::Vec::from_raw_parts(
                                        l2.cast(),
                                        len4,
                                        len4,
                                    );
```

### 23. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:4206`

**Call:** `_rt::Vec::from_raw_parts(
                                        l2.cast(),
                                        len4,
                                        len4,
                                    )` · **Args:** `l2.cast()`, `len4`, `len4` · **Guards:** none

**Function:** `fn path_with_query(&self) -> Option<_rt::String>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 12]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 12],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:http/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]incoming-request.path-with-query"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => None,
                            1 => {
                                let e = {
                                    let l2 = *ptr0.add(4).cast::<*mut u8>();
                                    let l3 = *ptr0.add(8).cast::<usize>();
                                    let len4 = l3;
                                    let bytes4 = _rt::Vec::from_raw_parts(
                                        l2.cast(),
                                        len4,
                                        len4,
                                    );
                                    _rt::string_lift(bytes4)
                                };
                                Some(e)
                            }
                            _ => _rt::invalid_enum_discriminant(),
                        }
                    }
```

### 24. `Vec::from_raw_parts` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:4257`

**Call:** `_rt::Vec::from_raw_parts(
                                                    l3.cast(),
                                                    len5,
                                                    len5,
                                                )` · **Args:** `l3.cast()`, `len5`, `len5` · **Guards:** ['assert']

**Function:** `fn scheme(&self) -> Option<Scheme>`

```rust
unsafe {
                        #[repr(align(4))]
                        struct RetArea([::core::mem::MaybeUninit<u8>; 16]);
                        let mut ret_area = RetArea(
                            [::core::mem::MaybeUninit::uninit(); 16],
                        );
                        let ptr0 = ret_area.0.as_mut_ptr().cast::<u8>();
                        #[cfg(target_arch = "wasm32")]
                        #[link(wasm_import_module = "wasi:http/types@0.2.0")]
                        extern "C" {
                            #[link_name = "[method]incoming-request.scheme"]
                            fn wit_import(_: i32, _: *mut u8);
                        }
                        #[cfg(not(target_arch = "wasm32"))]
                        fn wit_import(_: i32, _: *mut u8) {
                            unreachable!()
                        }
                        wit_import((self).handle() as i32, ptr0);
                        let l1 = i32::from(*ptr0.add(0).cast::<u8>());
                        match l1 {
                            0 => None,
                            1 => {
                                let e = {
                                    let l2 = i32::from(*ptr0.add(4).cast::<u8>());
                                    let v6 = match l2 {
                                        0 => Scheme::Http,
                                        1 => Scheme::Https,
                                        n => {
                                            debug_assert_eq!(n, 2, "invalid enum discriminant");
                                            let e6 = {
                                                let l3 = *ptr0.add(8).cast::<*mut u8>();
                                                let l4 = *ptr0.add(12).cast::<usize>();
                                                let len5 = l4;
                                                let bytes5 = _rt::Vec::from_raw_parts(
                                                    l3.cast(),
                                                    len5,
                                                    len5,
                                                );
                                                _rt::string_lift(bytes5)
                                            };
                                            Scheme::Other(e6)
                                        }
                                    };
                                    v6
                                };
...
                                                _rt::string_lift(bytes5)
```

### 25. `Vec::from_raw_parts` — `fitzgen_mach:examples/dump_process_registers.rs:113`

**Call:** `Vec::from_raw_parts(thread_list, thread_count as usize, thread_count as usize)` · **Args:** `thread_list`, `thread_count as usize`, `thread_count as usize` · **Guards:** none

**Function:** `fn main()`

```rust
unsafe {
        let threads =
            Vec::from_raw_parts(thread_list, thread_count as usize, thread_count as usize);
        let state = x86_thread_state64_t::new();
        let state_count = x86_thread_state64_t::count();
        for (idx, &thread) in threads.iter().enumerate() {
            println!("Thread {}:", idx);
            let kret = thread_get_state(
                thread,
                x86_THREAD_STATE64,
                mem::transmute(&state),
                mem::transmute(&state_count),
            );
            if kret != KERN_SUCCESS {
                println!("Did not succeed in getting task's thread state");
                println!("kern_return_t error {}", kret);
                continue;
            }

            println!("{:?}", state);
        }
    }
```

### 26. `as_ref` — `AbrarNitk_algorithmica:algorithmica/src/ll/singly_ll_pointers.rs:54`

**Call:** `self.head.as_ref()` · **Guards:** none

**Function:** `fn peek(&self) -> Option<&Item>`

```rust
unsafe { self.head.as_ref().map(|x| &x.value) }
```

### 27. `as_ref` — `AbrarNitk_algorithmica:algorithmica/src/ll/singly_ll_pointers.rs:63`

**Call:** `self.head.as_ref()` · **Guards:** none

**Function:** `fn iter<'a>(&self) -> Iter<'a, Item>`

```rust
unsafe { self.head.as_ref() }
```

### 28. `as_ref` — `AbrarNitk_algorithmica:algorithmica/src/ll/singly_ll_pointers.rs:92`

**Call:** `x.next.as_ref()` · **Guards:** none

**Function:** `fn next(&mut self) -> Option<Self::Item>`

```rust
unsafe { x.next.as_ref() }
```

### 29. `as_ref` — `AbrarNitk_algorithmica:algorithmica/src/pointers/rc.rs:26`

**Call:** `self.inner.as_ref()` · **Guards:** none

**Function:** `fn clone(&self) -> Self`

```rust
unsafe { self.inner.as_ref() }
```

### 30. `as_ref` — `AbrarNitk_algorithmica:algorithmica/src/pointers/rc.rs:35`

**Call:** `self.inner.as_ref()` · **Guards:** none

**Function:** `fn drop(&mut self)`

```rust
unsafe { self.inner.as_ref() }
```

### 31. `as_ref` — `AbrarNitk_algorithmica:algorithmica/src/pointers/rc.rs:50`

**Call:** `self.inner.as_ref()` · **Guards:** none

**Function:** `fn deref(&self) -> &Self::Target`

```rust
unsafe { self.inner.as_ref() }
```

### 32. `as_ref` — `Nugine_wgp:src/inner.rs:29`

**Call:** `self.0.as_ref()` · **Guards:** none

**Function:** `fn deref(&self) -> &Inner`

```rust
unsafe { self.0.as_ref() }
```

### 33. `as_ref` — `betrusted-io_xous-core:loader/src/platform/bao1x/bao1x.rs:63`

**Call:** `StaticsInRom).as_ref()` · **Guards:** ['assert']

**Function:** `fn early_init() -> u32`

```rust
unsafe { (STATICS_LOC as *const bao1x_api::StaticsInRom).as_ref().unwrap() }
```

### 34. `as_ref` — `guoyucode_sync-data.git:src/map_btree.rs:340`

**Call:** `v.as_ref()` · **Guards:** none

**Function:** `fn next(&mut self) -> Option<Self::Item>`

```rust
unsafe { v.as_ref().unwrap() }
```

### 35. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:115`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn keyboard_mode(window: &impl IsA<gtk::Window>) -> KeyboardMode`

```rust
unsafe {
        from_glib(ffi::gtk_layer_get_keyboard_mode(window.as_ref().to_glib_none().0))
    }
```

### 36. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:132`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn layer(window: &impl IsA<gtk::Window>) -> Layer`

```rust
unsafe {
        from_glib(ffi::gtk_layer_get_layer(window.as_ref().to_glib_none().0))
    }
```

### 37. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:164`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn margin(window: &impl IsA<gtk::Window>, edge: Edge) -> i32`

```rust
unsafe {
        ffi::gtk_layer_get_margin(window.as_ref().to_glib_none().0, edge.into_glib())
    }
```

### 38. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:213`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn monitor(window: &impl IsA<gtk::Window>) -> Option<gdk::Monitor>`

```rust
unsafe {
        from_glib_none(ffi::gtk_layer_get_monitor(window.as_ref().to_glib_none().0))
    }
```

### 39. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:233`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn namespace(window: &impl IsA<gtk::Window>) -> Option<glib::GString>`

```rust
unsafe {
        from_glib_none(ffi::gtk_layer_get_namespace(window.as_ref().to_glib_none().0))
    }
```

### 40. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:25`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn auto_exclusive_zone_enable(window: &impl IsA<gtk::Window>)`

```rust
unsafe {
        ffi::gtk_layer_auto_exclusive_zone_enable(window.as_ref().to_glib_none().0);
    }
```
