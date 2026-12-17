# Hazard test — batch 02 (30 sites)

Write the hazard class of each site's unsafe operation on its numbered line
in the Answers block (see `RUBRIC.md`).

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

## Sites

### 1. `cratesio:RUSTSEC-2020-0127:v9:0.1.42->0.1.43:src/util.rs:1:0`

```rust
impl<T> SyncRef<T> {
    pub fn new(val: T) -> Self {
    pub fn get_mut(&mut self) -> &mut T {
    pub fn as_cell(&mut self) -> &RefCell<T> {
    pub unsafe fn as_cell_unsafe(&self) -> &RefCell<T> {
unsafe impl<T: Send> Send for SyncRef<T> {}
unsafe impl<T> Sync for SyncRef<T> {}
```

### 2. `cratesio:RUSTSEC-2020-0129:kekbit:0.3.3->0.3.4:src/core.rs:72:0`

```rust
        .or_else(|err| {
            Err(CouldNotAccessStorage {
                file_name: err.to_string(),
            })
    let mmap =
        unsafe { MmapOptions::new().map_mut(&kek_file) }.or_else(|err| Err(MemoryMappingFailed { reason: err.to_string() }))?;
```

### 3. `cratesio:RUSTSEC-2020-0129:kekbit:0.3.3->0.3.4:src/core/writer.rs:79:0`

```rust
unsafe impl<H: Handler> Send for ShmWriter<H> {}
```

### 4. `cratesio:RUSTSEC-2020-0135:slock:0.1.2->0.2.0:src/lib.rs:126:4`

```rust
        match self.lock.write() {
            Ok(mut data) => {
                let ptr = &mut data.value as *mut T;
                unsafe {
                    let new = timeout(std::time::Duration::from_secs(1), async {
                        setter(ptr.read())
                    })
                    .await;
                    if let Ok(new) = new {
                        timeout(std::time::Duration::from_secs(1), async {
                            data.hook.as_mut().map(|hook| hook(&new));
                        })
                        .await
                        .ok();
                        ptr.write(new);
                    }
                }
                data.version += 1;
            }
            Err(_) => panic!("Slock could not write!"),
        }
```

### 5. `cratesio:RUSTSEC-2021-0028:toodee:0.2.4->0.3.0:src/toodee.rs:681:4`

```rust
            ptr::copy(p, p.add(self.num_cols), len - start);
            for e in iter {
                ptr::write(p, e);
                p = p.add(1);
```

### 6. `cvefixes-diff:1111:e64afc8c47:lib.rs:403-413`

```rust
        unsafe {
            SmallVec {
                capacity: 0,
                data: SmallVecData::from_inline(mem::uninitialized()),
            }
```

### 7. `cvefixes-diff:1264:4b174ce2c9:tokio/src/sync/broadcast.rs:1486-1492`

```rust
        self.slot.val.with(|ptr| unsafe { (*ptr).clone() })
```

### 8. `cvefixes-diff:1264:4b174ce2c9:tokio/src/sync/broadcast.rs:1494-1501`

```rust
            // Safety: Last receiver, drop the value
            self.slot.val.with_mut(|ptr| unsafe { *ptr = None });
```

### 9. `cvefixes-diff:160:aabf5562f8:src/greedy.rs:197-222`

```rust
        let buf = unsafe {
            // safe because it's within the buffer's limits
            // and we won't be reading uninitialized memory
            std::slice::from_raw_parts_mut(
                self.buf.as_mut_ptr().add(b),
                self.buf.capacity() - b)
        };
        match self.inner.read(buf) {
            Ok(o) => {
                unsafe {
                    // reset the size to include the written portion,
                    // safe because the extra data is initialized
                    self.buf.set_len(b + o);
                }
                Ok(&self.buf[self.consumed..])
            }
            Err(e) => Err(e),
```

### 10. `cvefixes-diff:307:f48c1c763a:crossbeam-epoch/src/sync/queue.rs:49-59`

```rust
        // TODO(taiki-e): when the minimum supported Rust version is bumped to 1.36+,
        // replace this with `mem::MaybeUninit`.
        #[allow(deprecated)]
            data: unsafe { mem::uninitialized() },
```

### 11. `cvefixes-diff:372:e4a29e145c:diesel/src/mysql/types/date_and_time/mod.rs:115-127`

```rust
            #[allow(unsafe_code)] // pointer cast
                let bytes = unsafe {
                    let bytes_ptr = self as *const MysqlTime as *const u8;
                    slice::from_raw_parts(bytes_ptr, mem::size_of::<MysqlTime>())
                };
                out.write_all(bytes)?;
```

### 12. `cvefixes-diff:372:e4a29e145c:diesel/src/pg/connection/result.rs:130-146`

```rust
            unsafe {
                let value_ptr =
                    PQgetvalue(self.internal_result.as_ptr(), row_idx, col_idx) as *const u8;
                let num_bytes = PQgetlength(self.internal_result.as_ptr(), row_idx, col_idx);
                Some(slice::from_raw_parts(
                    value_ptr,
                    num_bytes
                        .try_into()
                        .expect("Diesel expects at least a 32 bit operating system"),
```

### 13. `cvefixes-diff:372:e4a29e145c:diesel/src/pg/connection/result.rs:152-165`

```rust
        unsafe { 0 != PQgetisnull(self.internal_result.as_ptr(), row_idx, col_idx) }
        let type_oid = unsafe { PQftype(self.internal_result.as_ptr(), col_idx) };
```

### 14. `cvefixes-diff:372:e4a29e145c:diesel/src/pg/connection/result.rs:171-189`

```rust
                    .map(|idx| unsafe {
                        // https://www.postgresql.org/docs/13/libpq-exec.html#LIBPQ-PQFNAME
                        // states that the returned ptr is valid till the underlying result is freed
                        // That means we can couple the lifetime to self
                        let ptr = PQfname(self.internal_result.as_ptr(), idx as libc::c_int);
                        if ptr.is_null() {
                            None
                        } else {
                            Some(CStr::from_ptr(ptr).to_str().expect(
                                "Expect postgres field names to be UTF-8, because we \
                     requested UTF-8 encoding on connection setup",
                            ) as *const str)
                        }
```

### 15. `cvefixes-diff:372:e4a29e145c:diesel/src/pg/connection/result.rs:205-270`

```rust
    StatementPosition = 'P' as i32,
}

fn get_result_field<'a>(res: *mut PGresult, field: ResultField) -> Option<&'a str> {
    let ptr = unsafe { PQresultErrorField(res, field as libc::c_int) };
    if ptr.is_null() {
        return None;
    }

    let c_str = unsafe { CStr::from_ptr(ptr) };
    c_str.to_str().ok()
}
```

### 16. `cvefixes-diff:372:e4a29e145c:diesel/src/pg/connection/result.rs:27-41`

```rust
        let result_status = unsafe { PQresultStatus(internal_result.as_ptr()) };
        match result_status {
                let column_count = unsafe { PQnfields(internal_result.as_ptr()) };
                let row_count = unsafe { PQntuples(internal_result.as_ptr()) };
```

### 17. `cvefixes-diff:372:e4a29e145c:diesel/src/pg/connection/result.rs:97-115`

```rust
    pub(super) fn rows_affected(&self) -> usize {
        unsafe {
            let count_char_ptr = PQcmdTuples(self.internal_result.as_ptr());
            let count_bytes = CStr::from_ptr(count_char_ptr).to_bytes();
            // Using from_utf8_unchecked is ok here because, we've set the
            // client encoding to utf8
            let count_str = str::from_utf8_unchecked(count_bytes);
            match count_str {
```

### 18. `cvefixes-diff:372:e4a29e145c:diesel/src/type_impls/primitives.rs:130-143`

```rust
    *const str: FromSql<ST, DB>,
    #[allow(unsafe_code)] // ptr dereferencing
        let str_ptr = <*const str as FromSql<ST, DB>>::from_sql(bytes)?;
        // We know that the pointer impl will never return null
        let string = unsafe { &*str_ptr };
        Ok(string.to_owned())
```

### 19. `cvefixes-diff:372:e4a29e145c:diesel/src/type_impls/primitives.rs:169-182`

```rust
    *const [u8]: FromSql<ST, DB>,
    #[allow(unsafe_code)] // ptr dereferencing
        let slice_ptr = <*const [u8] as FromSql<ST, DB>>::from_sql(bytes)?;
        // We know that the pointer impl will never return null
        let bytes = unsafe { &*slice_ptr };
        Ok(bytes.to_owned())
```

### 20. `cvefixes-diff:963:3f00e1fa01:risc0/zkos/v1compat/src/main.rs:72-80`

```rust
    fn assert_user_ptr(ptr: usize) {
        if ptr >= USER_END_ADDR {
            unsafe { illegal_instruction() };
```

### 21. `hunk:1052:a134e06d74:src/lib.rs:314:0`

```rust
    Vec::from_raw_parts(ptr as *mut T, capacity, len)
```

### 22. `hunk:1052:a134e06d74:src/to_bytes.rs:231:0`

```rust
    Vec::from_raw_parts(ptr as *mut u8, capacity, len)
```

### 23. `hunk:1093:5e0524c1db:src/lib.rs:41:1`

```rust
        let maybe_ptr = unsafe {
            libc::malloc((mem::size_of::<T>() * capacity)) as *mut T
        };
```

### 24. `hunk:1095:9a2e7891f0:src/inline_array/mod.rs:164:5`

```rust
        debug_assert!(Self::HOST_SIZE > Self::HEADER_SIZE);
            phantom: PhantomData,
        unsafe { *self_.len_mut() = 0 }
```

### 25. `hunk:10:bfdbd146a9:abi_stable/src/std_types/string.rs:656:2`

```rust
                        ch_len
        if del_bytes > 0 {
            unsafe { self.inner.set_len(len - del_bytes); }
```

### 26. `hunk:10:bfdbd146a9:abi_stable/src/std_types/vec/iters.rs:319:2`

```rust
    where F: FnMut(&mut T) -> bool,
        self.for_each(drop);
        unsafe {
            self.vec.set_len(self.old_len - self.del);
```

### 27. `hunk:1106:719df35f55:src/lib.rs:256:10`

```rust
        match self.lock.read() {
            Ok(v) => v.value,
            Err(_) => panic!("Slock could not read for clone!"),
        }
unsafe impl<T> Send for Slock<T> {}
unsafe impl<T> Sync for Slock<T> {}
```

### 28. `hunk:1111:e64afc8c47:lib.rs:311:2`

```rust
    Inline(ManuallyDrop<A>),
    unsafe fn inline(&self) -> &A {
            SmallVecData::Inline(ref a) => a,
    unsafe fn inline_mut(&mut self) -> &mut A {
            SmallVecData::Inline(ref mut a) => a,
    fn from_inline(inline: A) -> SmallVecData<A> {
        SmallVecData::Inline(ManuallyDrop::new(inline))
    unsafe fn into_inline(self) -> A {
            SmallVecData::Inline(a) => ManuallyDrop::into_inner(a),
```

### 29. `hunk:1256:a986a9335d:src/lib.rs:112:1`

```rust
unsafe impl<T> Send for WriteTicket<T> {}
```

### 30. `hunk:1259:c7919199a0:src/lib.rs:162:0`

```rust
unsafe impl<T, U> Send for Future<T, U> {}
```
