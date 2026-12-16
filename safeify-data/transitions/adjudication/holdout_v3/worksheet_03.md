# Holdout v3 — batch 03 (40 sites)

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

### 1. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:662`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 2. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:797`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 3. `assume_init` — `njaard_libavif-rs:libavif-sys/src/ffi.rs:99`

**Call:** `s.assume_init()` · **Guards:** none

**Function:** `fn default() -> Self`

```rust
unsafe {
            ::std::ptr::write_bytes(s.as_mut_ptr(), 0, 1);
            s.assume_init()
        }
```

### 4. `mem::transmute` — `KingPEPSALT_bitchomp:src/bytereader.rs:361`

**Call:** `std::mem::transmute::<&[u8], &[T]>(&self.cursor)` · **Args:** `&self.cursor` · **Guards:** ['len_cap']

**Function:** `fn peek_n<T: ByteReaderResource<'a> + Sized>(
        &self,
        n: usize,
    ) -> Result<Vec<Chomp<T>>, ByteReaderError>`

```rust
unsafe {
            std::mem::transmute::<&[u8], &[T]>(&self.cursor)
                .iter()
                .map(|t| Chomp::new(t))
                .take(n)
                .collect::<Vec<Chomp<T>>>()
        }
```

### 5. `mem::transmute` — `TimelyDataflow_abomonation:src/lib.rs:127`

**Call:** `mem::transmute(split1.get_unchecked_mut(0))` · **Args:** `split1.get_unchecked_mut(0)` · **Guards:** ['len_cap']

**Function:** `fn decode<T: Abomonation>(bytes: &mut [u8]) -> Option<(&T, &mut [u8])>`

```rust
unsafe fn decode<T: Abomonation>(bytes: &mut [u8]) -> Option<(&T, &mut [u8])> {
    if bytes.len() < mem::size_of::<T>() { None }
    else {
        let (split1, split2) = bytes.split_at_mut(mem::size_of::<T>());
        let result: &mut T = mem::transmute(split1.get_unchecked_mut(0));
        if let Some(remaining) = result.exhume(split2) {
            Some((result, remaining))
        }
        else {
            None
        }
    }
}
```

### 6. `mem::transmute` — `TimelyDataflow_abomonation:src/lib.rs:471`

**Call:** `mem::transmute(mine.as_ptr())` · **Args:** `mine.as_ptr()` · **Guards:** ['len_cap']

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

### 7. `mem::transmute` — `TimelyDataflow_abomonation:src/lib.rs:517`

**Call:** `mem::transmute(&**self)` · **Args:** `&**self` · **Guards:** none

**Function:** `fn entomb<W: Write>(&self, bytes: &mut W) -> IOResult<()>`

```rust
unsafe fn entomb<W: Write>(&self, bytes: &mut W) -> IOResult<()> {
        bytes.write_all(std::slice::from_raw_parts(mem::transmute(&**self), mem::size_of::<T>()))?;
        (**self).entomb(bytes)?;
        Ok(())
    }
```

### 8. `mem::transmute` — `TimelyDataflow_abomonation:src/lib.rs:527`

**Call:** `mem::transmute(mine.as_mut_ptr() as *mut T)` · **Args:** `mine.as_mut_ptr() as *mut T` · **Guards:** ['len_cap']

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

### 9. `mem::transmute` — `TimelyDataflow_abomonation:src/lib.rs:75`

**Call:** `mem::transmute(typed)` · **Args:** `typed` · **Guards:** none

**Function:** `fn encode<T: Abomonation, W: Write>(typed: &T, write: &mut W) -> IOResult<()>`

```rust
unsafe fn encode<T: Abomonation, W: Write>(typed: &T, write: &mut W) -> IOResult<()> {
    let slice = std::slice::from_raw_parts(mem::transmute(typed), mem::size_of::<T>());
    write.write_all(slice)?;
    typed.entomb(write)?;
    Ok(())
}
```

### 10. `mem::transmute` — `betrusted-io_xous-core:services/xous-log/src/platform/atsama5d2/console.rs:111`

**Call:** `core::mem::transmute(ptr)` · **Args:** `ptr` · **Guards:** none

**Function:** `fn new() -> Self`

```rust
unsafe {
                let ptr: *const [u32; WIDTH * HEIGHT] = fb_addr as _;
                core::mem::transmute(ptr)
            }
```

### 11. `mem::transmute` — `danburkert_memmap-rs:src/lib.rs:929`

**Call:** `mem::transmute(mmap.as_ptr())` · **Args:** `mmap.as_ptr()` · **Guards:** ['assert']

**Function:** `fn jit_x86(mut mmap: MmapMut)`

```rust
unsafe { mem::transmute(mmap.as_ptr()) }
```

### 12. `mem::transmute` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:238`

**Call:** `::core::mem::transmute(val)` · **Args:** `val` · **Guards:** none

**Function:** `fn _lift(val: u8) -> DescriptorType`

```rust
unsafe fn _lift(val: u8) -> DescriptorType {
                    if !cfg!(debug_assertions) {
                        return ::core::mem::transmute(val);
                    }
                    match val {
                        0 => DescriptorType::Unknown,
                        1 => DescriptorType::BlockDevice,
                        2 => DescriptorType::CharacterDevice,
                        3 => DescriptorType::Directory,
                        4 => DescriptorType::Fifo,
                        5 => DescriptorType::SymbolicLink,
                        6 => DescriptorType::RegularFile,
                        7 => DescriptorType::Socket,
                        _ => panic!("invalid enum discriminant"),
                    }
                }
```

### 13. `mem::transmute` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:671`

**Call:** `::core::mem::transmute(val)` · **Args:** `val` · **Guards:** none

**Function:** `fn _lift(val: u8) -> ErrorCode`

```rust
unsafe fn _lift(val: u8) -> ErrorCode {
                    if !cfg!(debug_assertions) {
                        return ::core::mem::transmute(val);
                    }
                    match val {
                        0 => ErrorCode::Access,
                        1 => ErrorCode::WouldBlock,
                        2 => ErrorCode::Already,
                        3 => ErrorCode::BadDescriptor,
                        4 => ErrorCode::Busy,
                        5 => ErrorCode::Deadlock,
                        6 => ErrorCode::Quota,
                        7 => ErrorCode::Exist,
                        8 => ErrorCode::FileTooLarge,
                        9 => ErrorCode::IllegalByteSequence,
                        10 => ErrorCode::InProgress,
                        11 => ErrorCode::Interrupted,
                        12 => ErrorCode::Invalid,
                        13 => ErrorCode::Io,
                        14 => ErrorCode::IsDirectory,
                        15 => ErrorCode::Loop,
                        16 => ErrorCode::TooManyLinks,
                        17 => ErrorCode::MessageSize,
                        18 => ErrorCode::NameTooLong,
                        19 => ErrorCode::NoDevice,
                        20 => ErrorCode::NoEntry,
                        21 => ErrorCode::NoLock,
                        22 => ErrorCode::InsufficientMemory,
                        23 => ErrorCode::InsufficientSpace,
                        24 => ErrorCode::NotDirectory,
                        25 => ErrorCode::NotEmpty,
                        26 => ErrorCode::NotRecoverable,
                        27 => ErrorCode::Unsupported,
                        28 => ErrorCode::NoTty,
                        29 => ErrorCode::NoSuchDevice,
                        30 => ErrorCode::Overflow,
                        31 => ErrorCode::NotPermitted,
                        32 => ErrorCode::Pipe,
                        33 => ErrorCode::ReadOnly,
                        34 => ErrorCode::InvalidSeek,
                        35 => ErrorCode::TextFileBusy,
                        36 => ErrorCode::CrossDevice,
                        _ => panic!("invalid enum discriminant"),
                    }
                }
```

### 14. `mem::transmute` — `fermyon_spin:crates/compose/deny-all/src/bindings.rs:759`

**Call:** `::core::mem::transmute(val)` · **Args:** `val` · **Guards:** none

**Function:** `fn _lift(val: u8) -> Advice`

```rust
unsafe fn _lift(val: u8) -> Advice {
                    if !cfg!(debug_assertions) {
                        return ::core::mem::transmute(val);
                    }
                    match val {
                        0 => Advice::Normal,
                        1 => Advice::Sequential,
                        2 => Advice::Random,
                        3 => Advice::WillNeed,
                        4 => Advice::DontNeed,
                        5 => Advice::NoReuse,
                        _ => panic!("invalid enum discriminant"),
                    }
                }
```

### 15. `mem::transmute` — `fitzgen_mach:examples/dump_process_registers.rs:70`

**Call:** `mem::transmute(&task)` · **Args:** `&task` · **Guards:** none

**Function:** `fn main()`

```rust
unsafe {
        let kret = task_for_pid(
            mach_task_self() as mach_port_name_t,
            pid,
            mem::transmute(&task),
        );
        if kret != KERN_SUCCESS {
            println!("Did not succeed in getting task for pid {}", pid);
            println!("kern_return_t error {}", kret);
            println!("");
            println!("Did you forget to run with 'sudo'? This script will");
            println!("probably fail without it.");
            return;
        }
    }
```

### 16. `mem::transmute` — `fitzgen_mach:examples/dump_process_registers.rs:98`

**Call:** `mem::transmute(&thread_list)` · **Args:** `&thread_list` · **Guards:** none

**Function:** `fn main()`

```rust
unsafe {
        let kret = task_threads(
            task as task_t,
            mem::transmute(&thread_list),
            mem::transmute(&thread_count),
        );
        if kret != KERN_SUCCESS {
            println!("Did not succeed in getting task's threads");
            println!("kern_return_t error {}", kret);
            resume(task as task_t);
            return;
        }
    }
```

### 17. `mem::transmute` — `fitzgen_mach:examples/dump_process_registers.rs:99`

**Call:** `mem::transmute(&thread_count)` · **Args:** `&thread_count` · **Guards:** none

**Function:** `fn main()`

```rust
unsafe {
        let kret = task_threads(
            task as task_t,
            mem::transmute(&thread_list),
            mem::transmute(&thread_count),
        );
        if kret != KERN_SUCCESS {
            println!("Did not succeed in getting task's threads");
            println!("kern_return_t error {}", kret);
            resume(task as task_t);
            return;
        }
    }
```

### 18. `mem::transmute` — `koute_stdweb:src/webapi/node.rs:33`

**Call:** `mem::transmute( reference )` · **Args:** `reference` · **Guards:** none

**Function:** `fn as_node( &self ) -> &Node`

```rust
unsafe {
            mem::transmute( reference )
        }
```

### 19. `mem::transmute` — `rustsim_nphysics:src/algebra/force3.rs:116`

**Call:** `mem::transmute(self)` · **Args:** `self` · **Guards:** none

**Function:** `fn as_vector(&self) -> &Vector6<N>`

```rust
unsafe { mem::transmute(self) }
```

### 20. `mem::transmute` — `rustsim_nphysics:src/algebra/force3.rs:124`

**Call:** `mem::transmute(self)` · **Args:** `self` · **Guards:** none

**Function:** `fn as_vector_mut(&mut self) -> &mut Vector6<N>`

```rust
unsafe { mem::transmute(self) }
```

### 21. `mem::transmute` — `rustsim_nphysics:src/algebra/inertia2.rs:51`

**Call:** `mem::transmute(&self.angular)` · **Args:** `&self.angular` · **Guards:** none

**Function:** `fn angular_matrix(&self) -> &Matrix1<N>`

```rust
unsafe { mem::transmute(&self.angular) }
```

### 22. `mem::transmute` — `rustsim_nphysics:src/algebra/velocity3.rs:100`

**Call:** `mem::transmute(self)` · **Args:** `self` · **Guards:** none

**Function:** `fn as_vector_mut(&mut self) -> &mut Vector6<N>`

```rust
unsafe { mem::transmute(self) }
```

### 23. `mem::transmute` — `rustsim_nphysics:src/algebra/velocity3.rs:93`

**Call:** `mem::transmute(self)` · **Args:** `self` · **Guards:** none

**Function:** `fn as_vector(&self) -> &Vector6<N>`

```rust
unsafe { mem::transmute(self) }
```

### 24. `mem::zeroed` — `Forestryks_process-sync-rs:src/condvar.rs:133`

**Call:** `std::mem::zeroed()` · **Guards:** none

**Function:** `fn initialize_condvar(condvar: &mut pthread_cond_t) -> std::io::Result<()>`

```rust
unsafe { std::mem::zeroed() }
```

### 25. `mem::zeroed` — `Forestryks_process-sync-rs:src/mutex.rs:132`

**Call:** `std::mem::zeroed()` · **Guards:** none

**Function:** `fn initialize_mutex(mutex: &mut pthread_mutex_t) -> std::io::Result<()>`

```rust
unsafe { std::mem::zeroed() }
```

### 26. `mem::zeroed` — `always-further_nono:bindings/c/src/query.rs:230`

**Call:** `std::mem::zeroed::<NonoQueryResult>()` · **Guards:** ['assert']

**Function:** `fn test_query_network_blocked()`

```rust
unsafe {
            nono_capability_set_set_network_blocked(caps, true);
            let ctx = nono_query_context_new(caps);

            let mut result = std::mem::zeroed::<NonoQueryResult>();
            let rc = nono_query_context_query_network(ctx, &mut result);
            assert_eq!(rc, NonoErrorCode::Ok);
            assert_eq!(result.status, NonoQueryStatus::Denied);
            assert_eq!(result.reason, NonoQueryReason::NetworkBlocked);

            nono_query_context_free(ctx);
            nono_capability_set_free(caps);
        }
```

### 27. `mem::zeroed` — `always-further_nono:bindings/c/src/query.rs:248`

**Call:** `std::mem::zeroed::<NonoQueryResult>()` · **Guards:** ['assert']

**Function:** `fn test_query_network_allowed()`

```rust
unsafe {
            let ctx = nono_query_context_new(caps);

            let mut result = std::mem::zeroed::<NonoQueryResult>();
            let rc = nono_query_context_query_network(ctx, &mut result);
            assert_eq!(rc, NonoErrorCode::Ok);
            assert_eq!(result.status, NonoQueryStatus::Allowed);
            assert_eq!(result.reason, NonoQueryReason::NetworkAllowed);

            nono_query_context_free(ctx);
            nono_capability_set_free(caps);
        }
```

### 28. `mem::zeroed` — `always-further_nono:bindings/c/src/query.rs:278`

**Call:** `std::mem::zeroed::<NonoQueryResult>()` · **Guards:** ['assert', 'null_check']

**Function:** `fn test_query_path_granted()`

```rust
unsafe {
            nono_capability_set_allow_path(
                caps,
                path.as_ptr(),
                crate::types::NONO_ACCESS_MODE_READ_WRITE,
            );
            let ctx = nono_query_context_new(caps);

            // On macOS /tmp canonicalizes to /private/tmp, so query with
            // the canonical path to match the resolved capability.
            let canonical_tmp =
                std::fs::canonicalize("/tmp").unwrap_or_else(|_| std::path::PathBuf::from("/tmp"));
            let query_str = format!("{}/test.txt", canonical_tmp.display());
            let query_path = CString::new(query_str).unwrap_or_default();
            let mut result = std::mem::zeroed::<NonoQueryResult>();
            let rc = nono_query_context_query_path(
                ctx,
                query_path.as_ptr(),
                crate::types::NONO_ACCESS_MODE_READ,
                &mut result,
            );
            assert_eq!(rc, NonoErrorCode::Ok);
            assert_eq!(result.status, NonoQueryStatus::Allowed);
            assert_eq!(result.reason, NonoQueryReason::GrantedPath);
            assert!(!result.granted_path.is_null());
            assert!(!result.access.is_null());

            crate::nono_string_free(result.granted_path);
            crate::nono_string_free(result.access);
            nono_query_context_free(ctx);
            nono_capability_set_free(caps);
        }
```

### 29. `mem::zeroed` — `always-further_nono:bindings/c/src/query.rs:306`

**Call:** `std::mem::zeroed::<NonoQueryResult>()` · **Guards:** ['assert']

**Function:** `fn test_query_path_denied()`

```rust
unsafe {
            let ctx = nono_query_context_new(caps);

            let query_path = CString::new("/secret/data").unwrap_or_default();
            let mut result = std::mem::zeroed::<NonoQueryResult>();
            let rc = nono_query_context_query_path(
                ctx,
                query_path.as_ptr(),
                crate::types::NONO_ACCESS_MODE_READ,
                &mut result,
            );
            assert_eq!(rc, NonoErrorCode::Ok);
            assert_eq!(result.status, NonoQueryStatus::Denied);
            assert_eq!(result.reason, NonoQueryReason::PathNotGranted);

            nono_query_context_free(ctx);
            nono_capability_set_free(caps);
        }
```

### 30. `mem::zeroed` — `danburkert_memmap-rs:src/windows.rs:296`

**Call:** `mem::zeroed()` · **Guards:** none

**Function:** `fn allocation_granularity() -> usize`

```rust
unsafe {
        let mut info = mem::zeroed();
        GetSystemInfo(&mut info);
        return info.dwAllocationGranularity as usize;
    }
```

### 31. `mem::zeroed` — `fitzgen_mach:src/vm.rs:231`

**Call:** `mem::zeroed()` · **Guards:** ['assert']

**Function:** `fn mach_vm_region_sanity()`

```rust
unsafe {
            let mut size = 0x10;
            let mut object_name = 0;
            let mut address = mach_vm_region_sanity as mach_vm_address_t;
            let mut info: vm_region_basic_info_64 = mem::zeroed();
            let mut info_size = vm_region_basic_info_64::count();

            let result = mach_vm_region(
                mach_task_self(),
                &mut address,
                &mut size,
                VM_REGION_BASIC_INFO_64,
                (&mut info as *mut _) as vm_region_info_t,
                &mut info_size,
                &mut object_name,
            );
            assert_eq!(result, KERN_SUCCESS);
            assert_eq!(info.protection, VM_PROT_READ | VM_PROT_EXECUTE);
        }
```

### 32. `mem::zeroed` — `trifectatechfoundation_bzip2-rs:src/mem.rs:121`

**Call:** `mem::zeroed()` · **Guards:** ['assert']

**Function:** `fn new(lvl: Compression, work_factor: u32) -> Self`

```rust
unsafe {
            let mut raw = Box::new(mem::zeroed());
            assert_eq!(
                ffi::BZ2_bzCompressInit(&mut *raw, lvl.level() as c_int, 0, work_factor as c_int),
                0
            );
            Self {
                inner: Stream {
                    raw,
                    _marker: marker::PhantomData,
                },
            }
        }
```

### 33. `mem::zeroed` — `trifectatechfoundation_bzip2-rs:src/mem.rs:232`

**Call:** `mem::zeroed()` · **Guards:** ['assert']

**Function:** `fn new(small: bool) -> Self`

```rust
unsafe {
            let mut raw = Box::new(mem::zeroed());
            assert_eq!(ffi::BZ2_bzDecompressInit(&mut *raw, 0, small as c_int), 0);
            Self {
                inner: Stream {
                    raw,
                    _marker: marker::PhantomData,
                },
            }
        }
```

### 34. `mem::zeroed` — `vorot93_tokio-tar:src/header.rs:1323`

**Call:** `mem::zeroed()` · **Guards:** none

**Function:** `fn new() -> GnuExtSparseHeader`

```rust
unsafe { mem::zeroed() }
```

### 35. `offset_from` — `rust-lang_hashbrown:src/raw.rs:21`

**Call:** `to.offset_from(from)` · **Args:** `from` · **Guards:** none

**Function:** `fn offset_from<T>(to: *const T, from: *const T) -> usize`

```rust
unsafe { to.offset_from(from) as usize }
```

### 36. `ptr::copy` — `FractalFir_memory_pages:src/paged_vec.rs:193`

**Call:** `std::ptr::copy(ptr.add(1), ptr, self.len - index - 1)` · **Args:** `ptr.add(1)`, `ptr`, `self.len - index - 1` · **Guards:** none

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

### 37. `ptr::copy_nonoverlapping` — `njaard_libavif-rs:src/image.rs:51`

**Call:** `ptr::copy_nonoverlapping(y.as_ptr(), (*self.image).yuvPlanes[0], y.len())` · **Args:** `y.as_ptr()`, `(*self.image).yuvPlanes[0]`, `y.len()` · **Guards:** ['assert', 'len_cap', 'null_check']

**Function:** `fn set_y(&mut self, y: &[u8])`

```rust
unsafe fn set_y(&mut self, y: &[u8]) {
        debug_assert!(!(*self.image).yuvPlanes[0].is_null());

        ptr::copy_nonoverlapping(y.as_ptr(), (*self.image).yuvPlanes[0], y.len());
    }
```

### 38. `ptr::copy_nonoverlapping` — `redox-os_orbtk:orbtk_tinyskia/src/tinyskia/mod.rs:381`

**Call:** `ptr::copy_nonoverlapping(
                image.data().as_ptr() as *const u8,
                pixmap.data_mut().as_mut_ptr(),
                image.data().len() * 4,
            )` · **Args:** `image.data().as_ptr() as *const u8`, `pixmap.data_mut().as_mut_ptr()`, `image.data().len() * 4` · **Guards:** ['len_cap']

**Function:** `fn draw_image(&mut self, image: &Image, x: f64, y: f64)`

```rust
unsafe {
            ptr::copy_nonoverlapping(
                image.data().as_ptr() as *const u8,
                pixmap.data_mut().as_mut_ptr(),
                image.data().len() * 4,
            )
        }
```

### 39. `ptr::copy_nonoverlapping` — `redox-os_orbtk:orbtk_tinyskia/src/tinyskia/mod.rs:416`

**Call:** `ptr::copy_nonoverlapping(
                render_target.data().as_ptr() as *const u8,
                pixmap.data_mut().as_mut_ptr(),
                render_target.data().len() * 4,
            )` · **Args:** `render_target.data().as_ptr() as *const u8`, `pixmap.data_mut().as_mut_ptr()`, `render_target.data().len() * 4` · **Guards:** ['len_cap']

**Function:** `fn draw_render_target(&mut self, render_target: &RenderTarget, x: f64, y: f64)`

```rust
unsafe {
            ptr::copy_nonoverlapping(
                render_target.data().as_ptr() as *const u8,
                pixmap.data_mut().as_mut_ptr(),
                render_target.data().len() * 4,
            )
        }
```

### 40. `ptr::copy_nonoverlapping` — `rust-lang_hashbrown:src/raw.rs:2936`

**Call:** `ptr::copy_nonoverlapping(
                    self.bucket_ptr(full_byte_index, layout.size),
                    new_table.bucket_ptr(new_index, layout.size),
                    layout.size,
                )` · **Args:** `self.bucket_ptr(full_byte_index, layout.size)`, `new_table.bucket_ptr(new_index, layout.size)`, `layout.size` · **Guards:** none

**Function:** `fn resize_inner<A>(
        &mut self,
        alloc: &A,
        capacity: usize,
        hasher: &dyn Fn(&mut Self, usize) -> u64,
        fallibility: Fallibility,
        layout: TableLayout,
    ) -> Result<(), TryReserveError>
    where
        A: Allocator,`

```rust
unsafe {
            for full_byte_index in self.full_buckets_indices() {
                // This may panic.
                let hash = hasher(self, full_byte_index);

                // SAFETY:
                // We can use a simpler version of insert() here since:
                // 1. There are no DELETED entries.
                // 2. We know there is enough space in the table.
                // 3. All elements are unique.
                // 4. The caller of this function guarantees that `capacity > 0`
                //    so `new_table` must already have some allocated memory.
                // 5. We set `growth_left` and `items` fields of the new table
                //    after the loop.
                // 6. We insert into the table, at the returned index, the data
                //    matching the given hash immediately after calling this function.
                let (new_index, _) = new_table.prepare_insert_index(hash);

                // SAFETY:
                //
                // * `src` is valid for reads of `layout.size` bytes, since the
                //   table is alive and the `full_byte_index` is guaranteed to be
                //   within bounds (see `FullBucketsIndices::next_impl`);
                //
                // * `dst` is valid for writes of `layout.size` bytes, since the
                //   caller ensures that `table_layout` matches the [`TableLayout`]
                //   that was used to allocate old table and we have the `new_index`
                //   returned by `prepare_insert_index`.
                //
                // * Both `src` and `dst` are properly aligned.
                //
                // * Both `src` and `dst` point to different region of memory.
                ptr::copy_nonoverlapping(
                    self.bucket_ptr(full_byte_index, layout.size),
                    new_table.bucket_ptr(new_index, layout.size),
                    layout.size,
                );
            }
        }
```
