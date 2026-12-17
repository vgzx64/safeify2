# Hazard test — batch 03 (27 sites)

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

## Sites

### 1. `hunk:1264:4b174ce2c9:tokio/src/sync/broadcast.rs:394:4`

```rust
    waiter: UnsafeCell<Waiter>,
unsafe impl<'a, T: Send> Send for Recv<'a, T> {}
unsafe impl<'a, T: Send> Sync for Recv<'a, T> {}
```

### 2. `hunk:1273:e6e16d5a97:src/toodee.rs:1073:0`

```rust
                    ptr::copy(src, dest, orig_cols - col);
```

### 3. `hunk:1351:18847c50e5:src/util.rs:1:0`

```rust
impl<T> SyncRef<T> {
    pub fn new(val: T) -> Self {
    pub fn get_mut(&mut self) -> &mut T {
    pub fn as_cell(&mut self) -> &RefCell<T> {
    pub unsafe fn as_cell_unsafe(&self) -> &RefCell<T> {
unsafe impl<T: Send> Send for SyncRef<T> {}
unsafe impl<T> Sync for SyncRef<T> {}
```

### 4. `hunk:160:aabf5562f8:src/greedy.rs:197:1`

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
        }
```

### 5. `hunk:245:1e462c32e7:src/lib.rs:76:0`

```rust
unsafe impl<T> Sync for QueueSender<T> {}
unsafe impl<T> Send for QueueSender<T> {}
```

### 6. `hunk:307:38d308785f:crossbeam-channel/src/flavors/list.rs:72:2`

```rust
        unsafe { mem::zeroed() }
```

### 7. `hunk:307:68e8708c2d:crossbeam-deque/src/lib.rs:1170:2`

```rust
        unsafe { mem::zeroed() }
```

### 8. `hunk:307:6f3a3c17ea:crossbeam-queue/src/array_queue.rs:266:3`

```rust
                        let msg = unsafe { slot.value.get().read() };
```

### 9. `hunk:307:7b35a3d17f:crossbeam-queue/src/seg_queue.rs:60:2`

```rust
        unsafe { mem::zeroed() }
```

### 10. `hunk:307:e0fd465b9b:crossbeam-epoch/src/deferred.rs:36:1`

```rust
                // TODO(taiki-e): when the minimum supported Rust version is bumped to 1.36+,
                // replace this with `mem::MaybeUninit`.
                #[allow(deprecated)]
                let mut data: Data = mem::uninitialized();
                ptr::write(&mut data as *mut Data as *mut F, f);
```

### 11. `hunk:307:f48c1c763a:crossbeam-epoch/src/sync/queue.rs:145:5`

```rust
        match unsafe { next.as_ref() } {
            Some(n) if condition(&n.data) => unsafe {
                self.head
                    .compare_and_set(head, next, Release, guard)
                    .map(|_| {
                        let tail = self.tail.load(Relaxed, guard);
                        // Advance the tail so that we don't retire a pointer to a reachable node.
                        if head == tail {
                            let _ = self.tail.compare_and_set(tail, next, Release, guard);
                        }
                        guard.defer_destroy(head);
                        Some(ManuallyDrop::into_inner(ptr::read(&n.data)))
                    })
                    .map_err(|_| ())
            },
            None | Some(_) => Ok(None),
```

### 12. `hunk:315:f7c378b26e:crossbeam-utils/src/atomic/atomic_cell.rs:503:2`

```rust
                let a = unsafe { &*(self.value.get() as *const $atomic) };
                a.fetch_and(val, Ordering::AcqRel)
```

### 13. `hunk:372:e4a29e145c:diesel/src/mysql/connection/bind.rs:187:2`

```rust
                core::slice::from_raw_parts(
                    ptr.as_ptr(),
                    self.length.try_into().expect("usize is at least 32bit"),
                )
```

### 14. `hunk:372:e4a29e145c:diesel/src/pg/connection/result.rs:205:7`

```rust
struct PgErrorInformation(RawResult);
        get_result_field(self.0.as_ptr(), ResultField::MessagePrimary)
            .unwrap_or_else(|| self.0.error_message())
        get_result_field(self.0.as_ptr(), ResultField::MessageDetail)
        get_result_field(self.0.as_ptr(), ResultField::MessageHint)
        get_result_field(self.0.as_ptr(), ResultField::TableName)
        get_result_field(self.0.as_ptr(), ResultField::ColumnName)
        get_result_field(self.0.as_ptr(), ResultField::ConstraintName)
        let str_pos = get_result_field(self.0.as_ptr(), ResultField::StatementPosition)?;
/// Represents valid options to
/// [`PQresultErrorField`](https://www.postgresql.org/docs/current/static/libpq-exec.html#LIBPQ-PQRESULTERRORFIELD)
/// Their values are defined as C preprocessor macros, and therefore are not exported by libpq-sys.
/// Their values can be found in `postgres_ext.h`
#[repr(i32)]
enum ResultField {
    SqlState = 'C' as i32,
    MessagePrimary = 'M' as i32,
    MessageDetail = 'D' as i32,
    MessageHint = 'H' as i32,
    TableName = 't' as i32,
    ColumnName = 'c' as i32,
    ConstraintName = 'n' as i32,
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

### 15. `hunk:372:e4a29e145c:diesel/src/sqlite/connection/functions.rs:156:3`

```rust
            Vec::from_raw_parts(
```

### 16. `hunk:372:e4a29e145c:diesel/src/sqlite/connection/raw.rs:543:5`

```rust
    static NO_AGGREGATOR_FOUND: &str = "We've written to the aggregator in the xStep callback. If xStep was never called, then ffi::sqlite_aggregate_context() would have returned a NULL pointer.";
    let aggregate_context = unsafe {
        // Within the xFinal callback, it is customary to set nBytes to 0 so no pointless memory
        // allocations occur, a null pointer is returned in this case
        // See: https://www.sqlite.org/c3ref/aggregate_context.html
        //
        // For the reasoning about the safety of the OptionalAggregator handling
        // see the comment in run_aggregator_step_function.
        ffi::sqlite3_aggregate_context(ctx, 0)
    };

        let mut aggregate_context = NonNull::new(aggregate_context as *mut OptionalAggregator<A>);

        let aggregator = if let Some(a) = aggregate_context.as_mut() {
            let a = unsafe { a.as_mut() };
            match core::mem::replace(a, OptionalAggregator::None) {
                OptionalAggregator::None => {
                    return Err(SqliteCallbackError::Abort(NO_AGGREGATOR_FOUND));
                }
                OptionalAggregator::Some(a) => Some(a),
            }
        } else {
            None
        };
```

### 17. `hunk:372:e4a29e145c:diesel/src/sqlite/connection/sqlite_value.rs:91:3`

```rust
    pub(crate) fn parse_string<'value, R>(&'value mut self, f: impl FnOnce(&'value str) -> R) -> R {
        let s = unsafe {
            let ptr = ffi::sqlite3_value_text(self.value.as_ptr());
            let bytes = slice::from_raw_parts(
            );
            // The string is guaranteed to be utf8 according to
            // https://www.sqlite.org/c3ref/value_blob.html
            str::from_utf8_unchecked(bytes)
```

### 18. `hunk:533:0b3a7b228b:src/vector/focus.rs:278:0`

```rust
unsafe impl<A> Send for TreeFocus<A> {}
unsafe impl<A> Sync for TreeFocus<A> {}
```

### 19. `hunk:675:cee7cf03a9:src/unix.rs:452:8`

```rust
        unsafe {
            let new_ptr = libc::mremap(old_ptr, old_len, map_len, options.into_flags());
            if new_ptr == libc::MAP_FAILED {
                Err(io::Error::last_os_error())
            } else {
                // We explicitly don't drop self since the pointer within is no longer valid.
                ptr::write(self, Self::from_raw_parts(new_ptr, new_len, offset));
                Ok(())
            }
```

### 20. `hunk:675:cee7cf03a9:src/windows.rs:411:3`

```rust
        let result = unsafe { FlushViewOfFile(self.ptr.add(offset), len as SIZE_T) };
```

### 21. `hunk:73:dfeb84bfce:src/access.rs:205:1`

```rust
pub struct MapGuard<G, T> {
    _guard: G,
    value: *const T,
}

// Why these are safe:
// * The *const T is actually used just as a &const T with 'self lifetime (which can't be done in
//   Rust). So if the reference is Send/Sync, so is the raw pointer.
unsafe impl<G, T> Send for MapGuard<G, T>
where
    G: Send,
    for<'a> &'a T: Send,
{
unsafe impl<G, T> Sync for MapGuard<G, T>
    G: Sync,
    for<'a> &'a T: Sync,
}

impl<G, T> Deref for MapGuard<G, T> {
    type Target = T;
    fn deref(&self) -> &T {
        // Why this is safe:
        // * The pointer is originally converted from a reference. It's not null, it's aligned,
        //   it's the right type, etc.
        // * The pointee couldn't have gone away ‒ the guard keeps the original reference alive, so
        //   must the new one still be alive too. Moving the guard is fine, we assume the RefCnt is
        //   Pin (because it's Arc or Rc or something like that ‒ when that one moves, the data it
        //   points to stay at the same place).
        unsafe { &*self.value }
```

### 22. `hunk:963:3f00e1fa01:risc0/zkos/v1compat/src/main.rs:86:3`

```rust
        assert_user_ptr(result as usize);
        assert_user_ptr(x as usize);
        assert_user_ptr(y as usize);
        assert_user_ptr(modulus as usize);
        let mod_zero = (*modulus).iter().all(|e| *e == 0);
        let blob_ptr = if mod_zero {
            MUL_256.as_ptr()
        } else {
            MODMUL_256.as_ptr()
        };
        let header = blob_ptr as *const BigIntBlobHeader;
        let nondet_program_ptr = (header.add(1)) as *const u32;
        let verify_program_ptr = nondet_program_ptr.add((*header).nondet_program_size as usize);
        let consts_ptr = verify_program_ptr.add((*header).verify_program_size as usize);
        let temp_space = ((*header).temp_size as usize) << 2;

        if mod_zero {
            let mut temp_result = MaybeUninit::<[[u32; BIGINT_WIDTH_WORDS]; 2]>::uninit();

            asm!("sub sp, sp, {temp_space}", temp_space = in(reg) temp_space);
            host_ecall_bigint_3(
                nondet_program_ptr,
                verify_program_ptr,
                consts_ptr,
                blob_ptr,
                x as *const u32,
                y as *const u32,
                temp_result.as_mut_ptr() as *const u32,
            );
            asm!("add sp, sp, {temp_space}", temp_space = in(reg) temp_space);

            let temp_result = temp_result.assume_init();

            // Check for overflow of the result
            if temp_result[1].iter().any(|e| *e != 0) {
                illegal_instruction();
            }
            (*result).copy_from_slice(&temp_result[0]);
        } else {
            asm!("sub sp, sp, {temp_space}", temp_space = in(reg) temp_space);
            host_ecall_bigint_4(
                nondet_program_ptr,
                verify_program_ptr,
                consts_ptr,
                blob_ptr,
...
            if temp_result[1].iter().any(|e| *e != 0) {
                illegal_instruction();
            }
            (*result).copy_from_slice(&temp_result[0]);
        } else {
            asm!("sub sp, sp, {temp_space}", temp_space = in(reg) temp_space);
            host_ecall_bigint_4(
                nondet_program_ptr,
                verify_program_ptr,
                consts_ptr,
                blob_ptr,
                x as *const u32,
                y as *const u32,
                modulus as *const u32,
                result as *const u32,
            );
            asm!("add sp, sp, {temp_space}", temp_space = in(reg) temp_space);
    unsafe fn illegal_instruction() -> ! {
        asm!("fence", options(noreturn));
    unsafe fn host_ecall_bigint_3(
```

### 23. `hunk:963:3f00e1fa01:risc0/zkvm/platform/src/syscall.rs:949:15`

```rust
    let Return(a0, _) = unsafe { syscall_0(nr::SYS_FORK, null_mut(), 0) };
```

### 24. `rustsec:RUSTSEC-2026-0286:cryptoki/src/object.rs:1256:1`

```rust
                if attribute.ulValueLen == 0 {
                    /* For zero-length attributes we are getting pointer to static
                     * buffer of length zero, which can not be used to create slices.
                     * Short-circuit here to avoid crash (#324) */
                    Ok(Attribute::AllowedMechanisms(Vec::new()))
                } else {
                    let val = unsafe {
                        std::slice::from_raw_parts(
                            attribute.pValue as *const CK_MECHANISM_TYPE,
                            attribute.ulValueLen.try_into()?,
                        )
                    };
                    let types = val
                        .iter()
                        .copied()
                        .map(|t| t.try_into())
                        .collect::<Result<Vec<_>>>()?;
                    Ok(Attribute::AllowedMechanisms(types))
```

### 25. `rustsec:RUSTSEC-2026-0384:tokio/src/runtime/mod.rs:475:1`

```rust
        pub(crate) fn init(self: Pin<&mut Self>, handle: &scheduler::Handle, deadline: u64) {
                    Pin::new_unchecked(entry).init(handle, deadline);
```

### 26. `rustsec:RUSTSEC-2026-0384:tokio/src/runtime/time/entry.rs:505:4`

```rust
        unsafe { handle.driver().time().clear_entry((&self.inner).into()) };
    pub(crate) fn reset(self: Pin<&mut Self>, handle: &scheduler::Handle, deadline: u64) {
            handle
                .driver()
                .time()
                .reregister(&handle.driver().io, deadline, (&self.inner).into());
        handle: &scheduler::Handle,
            !handle.driver().time().is_shutdown(),
```

### 27. `rustsec:RUSTSEC-2026-0384:tokio/src/time/interval.rs:477:1`

```rust
        // Do not register the internal timer yet. It should be registered with
        // SAFETY: the internal timer is elapsed.
        unsafe { self.delay.as_mut().reset_without_timer(next) }
```
