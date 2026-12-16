# Holdout v3 — batch 02 (40 sites)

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

### 1. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:270`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn init_for_window(window: &impl IsA<gtk::Window>)`

```rust
unsafe {
        ffi::gtk_layer_init_for_window(window.as_ref().to_glib_none().0);
    }
```

### 2. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:286`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn is_layer_window(window: &impl IsA<gtk::Window>) -> bool`

```rust
unsafe {
        from_glib(ffi::gtk_layer_is_layer_window(window.as_ref().to_glib_none().0))
    }
```

### 3. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:321`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_anchor(window: &impl IsA<gtk::Window>, edge: Edge, anchor_to_edge: bool)`

```rust
unsafe {
        ffi::gtk_layer_set_anchor(window.as_ref().to_glib_none().0, edge.into_glib(), anchor_to_edge.into_glib());
    }
```

### 4. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:339`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_exclusive_zone(window: &impl IsA<gtk::Window>, exclusive_zone: i32)`

```rust
unsafe {
        ffi::gtk_layer_set_exclusive_zone(window.as_ref().to_glib_none().0, exclusive_zone);
    }
```

### 5. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:360`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_keyboard_interactivity(window: &impl IsA<gtk::Window>, interactivity: bool)`

```rust
unsafe {
        ffi::gtk_layer_set_keyboard_interactivity(window.as_ref().to_glib_none().0, interactivity.into_glib());
    }
```

### 6. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:378`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_keyboard_mode(window: &impl IsA<gtk::Window>, mode: KeyboardMode)`

```rust
unsafe {
        ffi::gtk_layer_set_keyboard_mode(window.as_ref().to_glib_none().0, mode.into_glib());
    }
```

### 7. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:395`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_layer(window: &impl IsA<gtk::Window>, layer: Layer)`

```rust
unsafe {
        ffi::gtk_layer_set_layer(window.as_ref().to_glib_none().0, layer.into_glib());
    }
```

### 8. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:41`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn auto_exclusive_zone_is_enabled(window: &impl IsA<gtk::Window>) -> bool`

```rust
unsafe {
        from_glib(ffi::gtk_layer_auto_exclusive_zone_is_enabled(window.as_ref().to_glib_none().0))
    }
```

### 9. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:413`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_margin(window: &impl IsA<gtk::Window>, edge: Edge, margin_size: i32)`

```rust
unsafe {
        ffi::gtk_layer_set_margin(window.as_ref().to_glib_none().0, edge.into_glib(), margin_size);
    }
```

### 10. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:429`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_monitor(window: &impl IsA<gtk::Window>, monitor: &gdk::Monitor)`

```rust
unsafe {
        ffi::gtk_layer_set_monitor(window.as_ref().to_glib_none().0, monitor.to_glib_none().0);
    }
```

### 11. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:449`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn set_namespace(window: &impl IsA<gtk::Window>, name_space: &str)`

```rust
unsafe {
        ffi::gtk_layer_set_namespace(window.as_ref().to_glib_none().0, name_space.to_glib_none().0);
    }
```

### 12. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:58`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn is_anchor(window: &impl IsA<gtk::Window>, edge: Edge) -> bool`

```rust
unsafe {
        from_glib(ffi::gtk_layer_get_anchor(window.as_ref().to_glib_none().0, edge.into_glib()))
    }
```

### 13. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:75`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn exclusive_zone(window: &impl IsA<gtk::Window>) -> i32`

```rust
unsafe {
        ffi::gtk_layer_get_exclusive_zone(window.as_ref().to_glib_none().0)
    }
```

### 14. `as_ref` — `pentamassiv_gtk-layer-shell-gir:gtk-layer-shell/src/auto/functions.rs:98`

**Call:** `window.as_ref()` · **Guards:** none

**Function:** `fn is_keyboard_interactivity(window: &impl IsA<gtk::Window>) -> bool`

```rust
unsafe {
        from_glib(ffi::gtk_layer_get_keyboard_interactivity(window.as_ref().to_glib_none().0))
    }
```

### 15. `as_ref` — `rust-lang_hashbrown:src/external_trait_impls/rayon/raw.rs:123`

**Call:** `self.table.as_ref()` · **Guards:** none

**Function:** `fn par_iter(&self) -> RawParIter<T>`

```rust
unsafe { self.table.as_ref().par_iter() }
```

### 16. `as_ref` — `rust-lang_hashbrown:src/external_trait_impls/rayon/raw.rs:138`

**Call:** `self.table.as_ref()` · **Guards:** none

**Function:** `fn drive_unindexed<C>(self, consumer: C) -> C::Result
    where
        C: UnindexedConsumer<Self::Item>,`

```rust
unsafe { self.table.as_ref().iter().iter }
```

### 17. `as_ref` — `rust-lang_hashbrown:src/external_trait_impls/rayon/table.rs:33`

**Call:** `x.as_ref()` · **Guards:** none

**Function:** `fn drive_unindexed<C>(self, consumer: C) -> C::Result
    where
        C: UnindexedConsumer<Self::Item>,`

```rust
unsafe { x.as_ref() }
```

### 18. `as_ref` — `rust-lang_hashbrown:src/external_trait_impls/rayon/table.rs:50`

**Call:** `x.as_ref()` · **Guards:** none

**Function:** `fn fmt(&self, f: &mut fmt::Formatter<'_>) -> fmt::Result`

```rust
unsafe { x.as_ref() }
```

### 19. `as_ref` — `rust-lang_hashbrown:src/map.rs:3154`

**Call:** `x.as_ref()` · **Guards:** none

**Function:** `fn next(&mut self) -> Option<(&'a K, &'a V)>`

```rust
unsafe {
                let r = x.as_ref();
                Some((&r.0, &r.1))
            }
```

### 20. `as_ref` — `rust-lang_hashbrown:src/map.rs:3171`

**Call:** `x.as_ref()` · **Guards:** none

**Function:** `fn fold<B, F>(self, init: B, mut f: F) -> B
    where
        Self: Sized,
        F: FnMut(B, Self::Item) -> B,`

```rust
unsafe {
            let (k, v) = x.as_ref();
            f(acc, (k, v))
        }
```

### 21. `as_ref` — `rust-lang_hashbrown:src/map.rs:3789`

**Call:** `self.elem.as_ref()` · **Guards:** none

**Function:** `fn key(&self) -> &K`

```rust
unsafe { &self.elem.as_ref().0 }
```

### 22. `as_ref` — `rust-lang_hashbrown:src/map.rs:3930`

**Call:** `self.elem.as_ref()` · **Guards:** none

**Function:** `fn get(&self) -> &V`

```rust
unsafe { &self.elem.as_ref().1 }
```

### 23. `as_ref` — `rust-lang_hashbrown:src/raw.rs:1013`

**Call:** `index).as_ref()` · **Guards:** none

**Function:** `fn resize(
        &mut self,
        capacity: usize,
        hasher: impl Fn(&T) -> u64,
        fallibility: Fallibility,
    ) -> Result<(), TryReserveError>`

```rust
unsafe {
            self.table.resize_inner(
                &self.alloc,
                capacity,
                &|table, index| hasher(table.bucket::<T>(index).as_ref()),
                fallibility,
                Self::TABLE_LAYOUT,
            )
        }
```

### 24. `as_ref` — `rust-lang_hashbrown:src/raw.rs:1138`

**Call:** `index).as_ref()` · **Guards:** none

**Function:** `fn find_or_find_insert_index(
        &mut self,
        hash: u64,
        mut eq: impl FnMut(&T) -> bool,
        hasher: impl Fn(&T) -> u64,
    ) -> Result<Bucket<T>, usize>`

```rust
unsafe {
            // SAFETY:
            // 1. We know for sure that there is at least one empty `bucket` in the table.
            // 2. The [`RawTableInner`] must already have properly initialized control bytes since we will
            //    never expose `RawTable::new_uninitialized` in a public API.
            // 3. The `find_or_find_insert_index_inner` function returns the `index` of only the full bucket,
            //    which is in the range `0..self.num_buckets()` (since there is at least one empty `bucket` in
            //    the table), so calling `self.bucket(index)` and `Bucket::as_ref` is safe.
            match self
                .table
                .find_or_find_insert_index_inner(hash, &mut |index| eq(self.bucket(index).as_ref()))
            {
                // SAFETY: See explanation above.
                Ok(index) => Ok(self.bucket(index)),
                Err(index) => Err(index),
            }
        }
```

### 25. `as_ref` — `rust-lang_hashbrown:src/raw.rs:1202`

**Call:** `index).as_ref()` · **Guards:** none

**Function:** `fn find(&self, hash: u64, mut eq: impl FnMut(&T) -> bool) -> Option<Bucket<T>>`

```rust
unsafe {
            // SAFETY:
            // 1. The [`RawTableInner`] must already have properly initialized control bytes since we
            //    will never expose `RawTable::new_uninitialized` in a public API.
            // 1. The `find_inner` function returns the `index` of only the full bucket, which is in
            //    the range `0..self.num_buckets()`, so calling `self.bucket(index)` and `Bucket::as_ref`
            //    is safe.
            let result = self
                .table
                .find_inner(hash, &mut |index| eq(self.bucket(index).as_ref()));

            // Avoid `Option::map` because it bloats LLVM IR.
            match result {
                // SAFETY: See explanation above.
                Some(index) => Some(self.bucket(index)),
                None => None,
            }
        }
```

### 26. `as_ref` — `rust-lang_hashbrown:src/raw.rs:1218`

**Call:** `bucket.as_ref()` · **Guards:** none

**Function:** `fn get(&self, hash: u64, eq: impl FnMut(&T) -> bool) -> Option<&T>`

```rust
unsafe { bucket.as_ref() }
```

### 27. `as_ref` — `rust-lang_hashbrown:src/raw.rs:1238`

**Call:** `index).as_ref()` · **Guards:** none

**Function:** `fn get_bucket(&self, index: usize) -> Option<&T>`

```rust
unsafe {
            if index < self.num_buckets() && self.is_bucket_full(index) {
                Some(self.bucket(index).as_ref())
            } else {
                None
            }
        }
```

### 28. `as_ref` — `rust-lang_hashbrown:src/raw.rs:3462`

**Call:** `from.as_ref()` · **Guards:** none

**Function:** `fn clone_from_impl(&mut self, source: &Self)`

```rust
unsafe {
            for from in source.iter() {
                let index = source.bucket_index(&from);
                let to = guard.1.bucket(index);
                to.write(from.as_ref().clone());

                // Update the index in case we need to unwind.
                guard.0 = index + 1;
            }
        }
```

### 29. `as_ref` — `rust-lang_hashbrown:src/raw.rs:4386`

**Call:** `index).as_ref()` · **Guards:** none

**Function:** `fn rehash_in_place<T>(table: &mut RawTable<T>, hasher: impl Fn(&T) -> u64)`

```rust
unsafe {
            table.table.rehash_in_place(
                &|table, index| hasher(table.bucket::<T>(index).as_ref()),
                mem::size_of::<T>(),
                if mem::needs_drop::<T>() {
                    Some(|ptr| ptr::drop_in_place(ptr.cast::<T>()))
                } else {
                    None
                },
            );
        }
```

### 30. `as_ref` — `rust-lang_hashbrown:src/raw.rs:965`

**Call:** `index).as_ref()` · **Guards:** none

**Function:** `fn reserve_rehash(
        &mut self,
        additional: usize,
        hasher: impl Fn(&T) -> u64,
        fallibility: Fallibility,
    ) -> Result<(), TryReserveError>`

```rust
unsafe {
            // SAFETY:
            // 1. We know for sure that `alloc` and `layout` matches the [`Allocator`] and
            //    [`TableLayout`] that were used to allocate this table.
            // 2. The `drop` function is the actual drop function of the elements stored in
            //    the table.
            // 3. The caller ensures that the control bytes of the `RawTableInner`
            //    are already initialized.
            self.table.reserve_rehash_inner(
                &self.alloc,
                additional,
                &|table, index| hasher(table.bucket::<T>(index).as_ref()),
                fallibility,
                Self::TABLE_LAYOUT,
                if T::NEEDS_DROP {
                    Some(|ptr| ptr::drop_in_place(ptr.cast::<T>()))
                } else {
                    None
                },
            )
        }
```

### 31. `as_ref` — `rust-lang_hashbrown:src/rustc_entry.rs:370`

**Call:** `self.elem.as_ref()` · **Guards:** none

**Function:** `fn key(&self) -> &K`

```rust
unsafe { &self.elem.as_ref().0 }
```

### 32. `as_ref` — `rust-lang_hashbrown:src/rustc_entry.rs:413`

**Call:** `self.elem.as_ref()` · **Guards:** none

**Function:** `fn get(&self) -> &V`

```rust
unsafe { &self.elem.as_ref().1 }
```

### 33. `assume_init` — `FractalFir_memory_pages:src/paged_vec.rs:264`

**Call:** `).assume_init()` · **Guards:** none

**Function:** `fn pop(&mut self) -> Option<T>`

```rust
unsafe { MaybeUninit::uninit().assume_init() }
```

### 34. `assume_init` — `FractalFir_memory_pages:src/paged_vec.rs:298`

**Call:** `).assume_init()` · **Guards:** ['len_cap']

**Function:** `fn drop_all(&mut self)`

```rust
unsafe { MaybeUninit::uninit().assume_init() }
```

### 35. `assume_init` — `XAMPPRocky_remove_dir_all:src/_impl/win.rs:41`

**Call:** `new_handle.assume_init()` · **Guards:** none

**Function:** `fn duplicate_fd(f: &mut File) -> io::Result<File>`

```rust
unsafe { new_handle.assume_init() }
```

### 36. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:114`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 37. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:249`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 38. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:365`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 39. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:480`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 40. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:575`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```
