# Holdout v3 — batch 05 (9 sites)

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

## Sites

### 1. `set_len` — `alexcrichton_brotli2-rs:src/read.rs:161`

**Call:** `data.set_len(m.len())` · **Args:** `m.len()` · **Guards:** ['assert', 'len_cap', 'with_capacity']

**Function:** `fn self_terminating()`

```rust
unsafe {
            data.set_len(m.len());
        }
```

### 2. `set_len` — `djsweet_galois_2p8:src/field.rs:684`

**Call:** `div_table.set_len(table_dim)` · **Args:** `table_dim` · **Guards:** ['with_capacity']

**Function:** `fn construct_mult_div_tables(
    poly: IrreducablePolynomial
) -> (Vec<u8>, Vec<u8>)`

```rust
unsafe {
        // We're fine with pushing to mult table, but div_table
        // needs random access.
        div_table.set_len(table_dim);
    }
```

### 3. `set_len` — `djsweet_galois_2p8:src/field_multiword_tests.rs:332`

**Call:** `ctl_dst.set_len(src.len())` · **Args:** `src.len()` · **Guards:** ['assert', 'len_cap', 'with_capacity']

**Function:** `fn test_mult_ptr_len_params(
    field: &impl Field,
    src: &[u8],
    scale: u8
)`

```rust
unsafe {
        ctl_dst.set_len(src.len());
        let test_dst_ptr = test_dst.as_mut_ptr();
        field.mult_ptr_len(test_dst_ptr, scale, src.len());
    }
```

### 4. `set_len` — `djsweet_galois_2p8:src/field_multiword_tests.rs:392`

**Call:** `ctl_dst.set_len(src.len())` · **Args:** `src.len()` · **Guards:** ['assert', 'len_cap', 'with_capacity']

**Function:** `fn test_div_ptr_len_params(
    field: &impl Field,
    src: &[u8],
    scale: u8
)`

```rust
unsafe {
        ctl_dst.set_len(src.len());
        let test_dst_ptr = test_dst.as_mut_ptr();
        field.div_ptr_len(test_dst_ptr, scale, src.len());
    }
```

### 5. `set_len` — `quincy-rs_quincy:quincy/src/network/interface/quincy_tun.rs:539`

**Call:** `buf.set_len(capacity)` · **Args:** `capacity` · **Guards:** ['with_capacity']

**Function:** `fn uninitialized_bytes_mut(capacity: usize) -> BytesMut`

```rust
unsafe { buf.set_len(capacity) }
```

### 6. `set_len` — `trifectatechfoundation_bzip2-rs:src/mem.rs:206`

**Call:** `output.set_len((self.total_out() - before) as usize + len)` · **Args:** `(self.total_out() - before) as usize + len` · **Guards:** ['len_cap']

**Function:** `fn compress_vec(
        &mut self,
        input: &[u8],
        output: &mut Vec<u8>,
        action: Action,
    ) -> Result<Status, Error>`

```rust
unsafe {
            let before = self.total_out();
            let ret = self.compress_uninit(input, output.spare_capacity_mut(), action);
            output.set_len((self.total_out() - before) as usize + len);

            ret
        }
```

### 7. `set_len` — `trifectatechfoundation_bzip2-rs:src/mem.rs:292`

**Call:** `output.set_len((self.total_out() - before) as usize + len)` · **Args:** `(self.total_out() - before) as usize + len` · **Guards:** ['len_cap']

**Function:** `fn decompress_vec(&mut self, input: &[u8], output: &mut Vec<u8>) -> Result<Status, Error>`

```rust
unsafe {
            let before = self.total_out();
            let ret = self.decompress_uninit(input, output.spare_capacity_mut());
            output.set_len((self.total_out() - before) as usize + len);

            ret
        }
```

### 8. `set_len` — `vorot93_tokio-tar:src/entry.rs:912`

**Call:** `self.buf.set_len(self.len)` · **Args:** `self.len` · **Guards:** none

**Function:** `fn drop(&mut self)`

```rust
unsafe {
            self.buf.set_len(self.len);
        }
```

### 9. `set_len` — `vorot93_tokio-tar:src/entry.rs:932`

**Call:** `g.buf.set_len(capacity)` · **Args:** `capacity` · **Guards:** ['len_cap']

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
