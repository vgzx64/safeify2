# Hazard test — batch 01 (30 sites)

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

### 1. `cratesio:RUSTSEC-2018-0009:crossbeam:0.4.0->0.4.1:src/ms_queue.rs:210:5`

```rust
                        Ok(Some(ptr::read(t)))
```

### 2. `cratesio:RUSTSEC-2018-0009:crossbeam:0.4.0->0.4.1:src/seg_queue.rs:37:2`

```rust
            data: unsafe { mem::uninitialized() },
```

### 3. `cratesio:RUSTSEC-2018-0013:safe-transmute:0.9.0->0.10.1:src/lib.rs:288:3`

```rust
    Vec::from_raw_parts(ptr as *mut T, capacity, len)
```

### 4. `cratesio:RUSTSEC-2018-0018:smallvec:0.6.12->1.0.0:lib.rs:127:2`

```rust
/// Hint to the optimizer that any code path which calls this function is
/// statically unreachable and can be removed.
///
/// Equivalent to `std::hint::unreachable_unchecked` but works in older versions of Rust.
#[inline]
pub unsafe fn unreachable() -> ! {
    enum Void {}
    let x: &Void = mem::transmute(1usize);
    match *x {}
}

    () => { debug_unreachable!("entered unreachable code") };
            unreachable();
    }
}

/// Common operations implemented by both `Vec` and `SmallVec`.
///
/// This can be used to write generic code that works with both `Vec` and `SmallVec`.
///
/// ## Example
///
/// ```rust
/// use smallvec::{VecLike, SmallVec};
///
/// fn initialize<V: VecLike<u8>>(v: &mut V) {
///     for i in 0..5 {
///         v.push(i);
///     }
/// }
///
/// let mut vec = Vec::new();
/// initialize(&mut vec);
///
/// let mut small_vec = SmallVec::<[u8; 8]>::new();
/// initialize(&mut small_vec);
/// ```
#[deprecated(note = "Use `Extend` and `Deref<[T]>` instead")]
pub trait VecLike<T>:
        ops::Index<usize, Output=T> +
        ops::IndexMut<usize> +
        ops::Index<ops::Range<usize>, Output=[T]> +
        ops::IndexMut<ops::Range<usize>> +
        ops::Index<ops::RangeFrom<usize>, Output=[T]> +
        ops::IndexMut<ops::RangeFrom<usize>> +
...
        ops::IndexMut<ops::Range<usize>> +
        ops::Index<ops::RangeFrom<usize>, Output=[T]> +
        ops::IndexMut<ops::RangeFrom<usize>> +
        ops::Index<ops::RangeTo<usize>, Output=[T]> +
        ops::IndexMut<ops::RangeTo<usize>> +
        ops::Index<ops::RangeFull, Output=[T]> +
        ops::IndexMut<ops::RangeFull> +
        ops::DerefMut<Target = [T]> +
        Extend<T> {

    /// Append an element to the vector.
    fn push(&mut self, value: T);
}

#[allow(deprecated)]
impl<T> VecLike<T> for Vec<T> {
    #[inline]
    fn push(&mut self, value: T) {
        Vec::push(self, value);
    }
```

### 5. `cratesio:RUSTSEC-2018-0018:smallvec:0.6.12->1.0.0:lib.rs:403:5`

```rust
        unsafe {
            SmallVec {
                capacity: 0,
                data: SmallVecData::from_inline(mem::uninitialized()),
            }
```

### 6. `cratesio:RUSTSEC-2019-0011:memoffset:0.2.1->0.5.0:src/offset_of.rs:38:1`

```rust
///     assert_eq!(offset_of!(Foo, c[2]), 14);
/// }
/// ```
///
/// ## Examples - Advanced
/// ```
/// #[macro_use]
/// extern crate memoffset;
///
/// #[repr(C, packed)]
/// struct UnnecessarilyComplicatedStruct {
///     member: [UnnecessarilyComplexStruct; 12]
/// }
///
/// #[repr(C, packed)]
/// struct UnnecessarilyComplexStruct {
///     a: u32,
///     b: u64,
///     c: [u8; 5]
/// }
///
///
/// fn main() {
///     assert_eq!(offset_of!(UnnecessarilyComplicatedStruct, member[3].c[3]), 66);
    ($father:ty, $($field:tt)+) => ({
        #[allow(unused_unsafe)]
        let root: $father = unsafe { $crate::mem::uninitialized() };
        let base = &root as *const _ as usize;

        // Future error: borrow of packed field requires unsafe function or block (error E0133)
        #[allow(unused_unsafe)]
        let member =  unsafe { &root.$($field)* as *const _ as usize };

        $crate::mem::forget(root);

        member - base
    });
    #[repr(C, packed)]
    struct Foo {
        a: u32,
        b: [u8; 4],
        c: i64,
    }

    fn offset_index() {
        assert_eq!(offset_of!(Foo, b[2]), 6);
    }
    #[test]
    #[should_panic]
    fn offset_index_out_of_bounds() {
        offset_of!(Foo, b[4]);
        #[repr(C, packed)]
```

### 7. `cratesio:RUSTSEC-2019-0011:memoffset:0.2.1->0.5.0:src/span_of.rs:43:1`

```rust
/// *Note*: 
/// This macro uses recursion in order to resolve the range expressions, so there is a limit to the complexity of the expression.
///
/// *Note*: 
/// This macro may not make much sense when used on structs that are not `#[repr(C, packed)]`
/// #[repr(C, packed)]
/// #[repr(C, packed)]
///     x: u64,
///     assert_eq!(64..68, span_of!(Blarg, z.a));
///     assert_eq!(79..80, span_of!(Blarg, egg[2][3]));
///
///     assert_eq!(8..64,  span_of!(Blarg, y[0]  ..  z));
///     assert_eq!(0..42,  span_of!(Blarg, x     ..  y[34]));
///     assert_eq!(0..64,  span_of!(Blarg, x     ..= y));
///     assert_eq!(58..68, span_of!(Blarg, y[50] ..= z));
    (@helper $root:ident, [] ..=) => {
    (@helper $root:ident, [] ..= $($field:tt)+) => {
        (&$root as *const _ as usize,
         &$root.$($field)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($field)*))
    };
    (@helper $root:ident, [] .. $($field:tt)+) => {
        (&$root as *const _ as usize, &$root.$($field)* as *const _ as usize)
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..= $($end:tt)+) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root.$($end)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($end)*))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] .. $($end:tt)+) => {
        (&$root.$($begin)* as *const _ as usize, &$root.$($end)* as *const _ as usize)
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root as *const _ as usize + $crate::mem::size_of_val(&$root))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..=) => {
    };
    (@helper $root:ident, $(# $begin:tt)+ []) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root.$($begin)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($begin)*))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, $(#$begin)* #$tt [] $($rest)*)
    };
    (@helper $root:ident, [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, #$tt [] $($rest)*)
...
         &$root as *const _ as usize + $crate::mem::size_of_val(&$root))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] ..=) => {
    };
    (@helper $root:ident, $(# $begin:tt)+ []) => {
        (&$root.$($begin)* as *const _ as usize,
         &$root.$($begin)* as *const _ as usize + $crate::mem::size_of_val(&$root.$($begin)*))
    };
    (@helper $root:ident, $(# $begin:tt)+ [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, $(#$begin)* #$tt [] $($rest)*)
    };
    (@helper $root:ident, [] $tt:tt $($rest:tt)*) => {
        span_of!(@helper $root, #$tt [] $($rest)*)
    };

    ($sty:ty, $($exp:tt)+) => ({
        unsafe { 
            let root: $sty = $crate::mem::uninitialized();
            let base = &root as *const _ as usize;
            let (begin, end) = span_of!(@helper root, [] $($exp)*);
```

### 8. `cratesio:RUSTSEC-2019-0017:once_cell:1.0.0-pre.2->1.0.1:src/imp_pl.rs:43:2`

```rust
    pub(crate) fn get(&self) -> Option<&T> {
        if self.is_initialized.load(Ordering::Acquire) {
            // This is safe: if we've read `true` with `Acquire`, that means
            // we've are paired with `Release` store, which sets the value.
            // Additionally, no one invalidates value after `is_initialized` is
            // set to `true`
            let value: &Option<T> = unsafe { &*self.value.get() };
            value.as_ref()
        } else {
            None
        }
    pub(crate) fn get_or_try_init<F: FnOnce() -> Result<T, E>, E>(&self, f: F) -> Result<&T, E> {
        // Standard double-checked locking pattern.

        // Optimistically check if value is initialized, without locking a
        // mutex.
        if !self.is_initialized.load(Ordering::Acquire) {
            let _guard = self.mutex.lock();
            // Relaxed is OK, because mutex unlock/lock establishes "happens
            // before".
            if !self.is_initialized.load(Ordering::Relaxed) {
                // We are calling user-supplied function and need to be careful.
                // - if it returns Err, we unlock mutex and return without touching anything
                // - if it panics, we unlock mutex and propagate panic without touching anything
                // - if it calls `set` or `get_or_try_init` re-entrantly, we get a deadlock on
                //   mutex, which is important for safety. We *could* detect this and panic,
                //   but that is more complicated
                // - finally, if it returns Ok, we store the value and store the flag with
                //   `Release`, which synchronizes with `Acquire`s.
                let value = f()?;
                let slot: &mut Option<T> = unsafe { &mut *self.value.get() };
                debug_assert!(slot.is_none());
                *slot = Some(value);
                self.is_initialized.store(true, Ordering::Release);
            }

        // Value is initialized here, because we've read `true` from
        // `is_initialized`, and have a "happens before" due to either
        // Acquire/Release pair (fast path) or mutex unlock (slow path).
        // While we could have just called `get`, that would be twice
        // as slow!
        let value: &Option<T> = unsafe { &*self.value.get() };
        return match value.as_ref() {
            Some(it) => Ok(it),
            None => {
...

        // Value is initialized here, because we've read `true` from
        // `is_initialized`, and have a "happens before" due to either
        // Acquire/Release pair (fast path) or mutex unlock (slow path).
        // While we could have just called `get`, that would be twice
        // as slow!
        let value: &Option<T> = unsafe { &*self.value.get() };
        return match value.as_ref() {
            Some(it) => Ok(it),
            None => {
                debug_assert!(false);
                unsafe { unreachable_unchecked() }
            }
        };
    }

    pub(crate) fn into_inner(self) -> Option<T> {
        // Because `into_inner` takes `self` by value, the compiler statically verifies
        // that it is not currently borrowed. So it is safe to move out `Option<T>`.
        self.value.into_inner()
```

### 9. `cratesio:RUSTSEC-2019-0017:once_cell:1.0.0-pre.2->1.0.1:src/lib.rs:760:11`

```rust
    // so it also does not contribute to this impl
    //
    // We do create a `&T` from `&Lazy<T, F>`, so `T` needs `Sync + Send`.
    // `+ Send` is needed for the same reason as in `OnceCell<T>`.
    unsafe impl<T: Sync + Send, F: Send> Sync for Lazy<T, F> {}
    unsafe impl<T: Send, F: Send> Send for Lazy<T, F> {}
            Lazy { cell: OnceCell::new(), init: UnsafeCell::new(Some(f)) }
```

### 10. `cratesio:RUSTSEC-2019-0018:renderdoc:0.4.0->0.5.0:src/api.rs:201:4`

```rust
    fn launch_replay_ui<C>(&self, cmd_line: C) -> Result<u32, ()>
    where
        C: Into<Option<&'static str>>,
    {
        unsafe {
            let with_cmd = cmd_line.into();
            let (enabled, text) = if let Some(ref cmd) = with_cmd {
                let bytes = cmd.as_bytes();
                (1, CStr::from_bytes_with_nul_unchecked(bytes))
            } else {
                (0, CStr::from_ptr(ptr::null()))
            };

            match (self.entry_v100().LaunchReplayUI.unwrap())(enabled, text.as_ptr()) {
```

### 11. `cratesio:RUSTSEC-2019-0018:renderdoc:0.4.0->0.5.0:src/entry.rs:72:3`

```rust
    /// This function is not thread-safe and should not be called on multiple
    /// threads at once.
        let api = unsafe {
            let get_api: Symbol<GetApiFn<Self::Entry>> =
                1 => ptr::read(obj),
                _ => Err("Compatible API version not available.")?,
        };

        Ok(api)
```

### 12. `cratesio:RUSTSEC-2020-0004:lucet-runtime-internals:0.4.3->0.5.1:src/instance.rs:976:5`

```rust
                    self.c_fatal_handler
                        .map(|h| unsafe { h(self as *mut Instance) });
```

### 13. `cratesio:RUSTSEC-2020-0004:lucet-runtime-internals:0.4.3->0.5.1:src/region/mmap.rs:292:5`

```rust
        let mem = unsafe {
            mmap(
                ptr::null_mut(),
                region.limits.total_memory_size(),
                ProtFlags::PROT_NONE,
                MapFlags::MAP_ANON | MapFlags::MAP_PRIVATE,
                0,
                0,
            )?
```

### 14. `cratesio:RUSTSEC-2020-0039:simple-slab:0.3.2->0.3.3:src/lib.rs:41:1`

```rust
        let maybe_ptr = unsafe {
            libc::malloc((mem::size_of::<T>() * capacity)) as *mut T
        };
```

### 15. `cratesio:RUSTSEC-2020-0041:sized-chunks:0.6.2->0.6.3:src/inline_array/mod.rs:156:3`

```rust
        debug_assert!(Self::HOST_SIZE > Self::HEADER_SIZE);
            phantom: PhantomData,
        unsafe { *self_.len_mut() = 0 }
```

### 16. `cratesio:RUSTSEC-2020-0059:futures-util:0.2.1->0.3.31:src/io/read_to_end.rs:1:0`

```rust
use std::mem;
use {Async, Poll, Future, task};

use io::AsyncRead;

/// A future which can be used to easily read the entire contents of a stream
/// into a vector.
///
/// Created by the [`read_to_end`] function.
///
/// [`read_to_end`]: fn.read_to_end.html
pub struct ReadToEnd<A> {
    state: State<A>,
#[derive(Debug)]
enum State<A> {
    Reading {
        a: A,
        buf: Vec<u8>,
    },
    Empty,
}
pub fn read_to_end<A>(a: A, buf: Vec<u8>) -> ReadToEnd<A>
    where A: AsyncRead,
{
    ReadToEnd {
        state: State::Reading {
            a,
            buf,
        }
struct Guard<'a> { buf: &'a mut Vec<u8>, len: usize }
impl<'a> Drop for Guard<'a> {
        unsafe { self.buf.set_len(self.len); }
```

### 17. `cratesio:RUSTSEC-2020-0061:futures-task:0.3.4->0.3.5:src/noop_waker.rs:47:1`

```rust
    thread_local! {
        static NOOP_WAKER_INSTANCE: UnsafeCell<Waker> =
            UnsafeCell::new(noop_waker());
    NOOP_WAKER_INSTANCE.with(|l| unsafe { &*l.get() })
```

### 18. `cratesio:RUSTSEC-2020-0080:miow:0.1.5->0.3.6:src/handle.rs:28:2`

```rust
        try!(::cvt(unsafe {
            WriteFile(self.0, buf.as_ptr() as *const _, len, &mut bytes,
                      0 as *mut _)
        }));
        try!(::cvt(unsafe {
            ReadFile(self.0, buf.as_mut_ptr() as *mut _, len, &mut bytes,
                     0 as *mut _)
        }));
    pub unsafe fn read_overlapped(&self, buf: &mut [u8],
                                  overlapped: *mut OVERLAPPED)
                                  -> io::Result<bool> {
        let len = cmp::min(buf.len(), <DWORD>::max_value() as usize) as DWORD;
        let res = ::cvt({
            ReadFile(self.0, buf.as_mut_ptr() as *mut _, len, 0 as *mut _,
                     overlapped)
        });
        match res {
            Ok(_) => Ok(true),
            Err(ref e) if e.raw_os_error() == Some(ERROR_IO_PENDING as i32)
                => Ok(false),
    pub unsafe fn write_overlapped(&self, buf: &[u8],
                                   overlapped: *mut OVERLAPPED)
                                   -> io::Result<bool> {
        let res = ::cvt({
            WriteFile(self.0, buf.as_ptr() as *const _, len, 0 as *mut _,
                      overlapped)
            Ok(_) => Ok(true),
            Err(ref e) if e.raw_os_error() == Some(ERROR_IO_PENDING as i32)
                => Ok(false),
```

### 19. `cratesio:RUSTSEC-2020-0080:miow:0.1.5->0.3.6:src/iocp.rs:34:2`

```rust
        let ret = unsafe {
            CreateIoCompletionPort(INVALID_HANDLE_VALUE, 0 as *mut _,
                                   0, threads)
        };
            Ok(CompletionPort { handle: Handle::new(ret) })
```

### 20. `cratesio:RUSTSEC-2020-0080:miow:0.1.5->0.3.6:src/pipe.rs:45:1`

```rust
    try!(::cvt(unsafe {
        CreatePipe(&mut read, &mut write, 0 as *mut _, buffer_size)
    }));
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> { self.0.read(buf) }
    fn read(&mut self, buf: &mut [u8]) -> io::Result<usize> { self.0.read(buf) }
    fn as_raw_handle(&self) -> HANDLE { self.0.raw() }
```

### 21. `cratesio:RUSTSEC-2020-0089:nanorand:0.4.4->0.5.1:src/entropy/windows.rs:6:0`

```rust
pub fn entropy_from_system(amt: usize) -> Vec<u8> {
	let mut entropy: Vec<u8> = vec![42; amt];
	let status: u32 = unsafe { RtlGenRandom(entropy.as_mut_ptr(), amt) };
	if status == 0 {
		entropy
	} else {
		backup_entropy(amt)
	}
```

### 22. `cratesio:RUSTSEC-2020-0089:nanorand:0.4.4->0.5.1:src/entropy/windows_uwp.rs:15:1`

```rust
pub fn entropy_from_system(amt: usize) -> Vec<u8> {
	let mut entropy: Vec<u8> = vec![42; amt];
	let status: u32 = unsafe {
			entropy.as_mut_ptr(),
			amt,
		)
	};
	if status == 0 {
		entropy
	} else {
		backup_entropy(amt)
```

### 23. `cratesio:RUSTSEC-2020-0096:im:15.0.0->15.1.0:src/vector/focus.rs:279:2`

```rust
unsafe impl<A> Send for TreeFocus<A> {}
unsafe impl<A> Sync for TreeFocus<A> {}
```

### 24. `cratesio:RUSTSEC-2020-0105:abi_stable:0.9.0->0.9.1:src/std_types/vec/iters.rs:287:1`

```rust
}

    where F: FnMut(&mut T) -> bool,
            while self.idx != self.old_len {
                let v = slice::from_raw_parts_mut(self.vec.as_mut_ptr(), self.old_len);
                if (self.pred)(&mut v[i]) {
```

### 25. `cratesio:RUSTSEC-2020-0106:multiqueue2:0.1.6->0.1.7:src/multiqueue.rs:238:2`

```rust
            d1: unsafe { mem::uninitialized() },
            d2: unsafe { mem::uninitialized() },
```

### 26. `cratesio:RUSTSEC-2020-0117:conqueue:0.3.0->0.4.0:src/lib.rs:76:0`

```rust
unsafe impl<T> Sync for QueueSender<T> {}

unsafe impl<T> Send for QueueSender<T> {}
```

### 27. `cratesio:RUSTSEC-2020-0118:tiny_future:0.3.2->0.4.0:src/lib.rs:162:6`

```rust
unsafe impl<T, U> Send for Future<T, U> {}

pub fn time_remaining(timeout_point: std::time::Instant) -> std::time::Duration {
	let now = std::time::Instant::now();
	if now > timeout_point { std::time::Duration::default() } else { timeout_point - now }
}

pub fn async_with_state<T: 'static, U: 'static, F: FnOnce(Future<T, U>) + Send + 'static>(job: F, shared_state: U) -> Future<T, U> {
	use std::clone::Clone;
	
	std::thread::spawn(move || job(_future));
```

### 28. `cratesio:RUSTSEC-2020-0119:ticketed_lock:0.2.0->0.3.0:src/lib.rs:50:2`

```rust
unsafe impl<T> Send for ReadTicket<T> {}
#[cfg(not(feature = "futuring"))]
    pub fn wait(self) -> ReadLockGuard<T> {
        ReadLockGuard {
            _inner: self.inner.wait(),
            data: self.data,
        }
    }
}

#[cfg(feature = "futuring")]
impl<T> Future for ReadTicket<T> {
    type Item = ReadLockGuard<T>;
    type Error = ();

    fn poll(&mut self) -> Poll<Self::Item, Self::Error> {
        match self.inner.check() {
            Some(guard) => Ok(Async::Ready(ReadLockGuard {
                _inner: guard,
                data: self.data.clone(),
            })),
            None => Ok(Async::NotReady),
        }
    }

    fn wait(self) -> Result<Self::Item, Self::Error> {
```

### 29. `cratesio:RUSTSEC-2020-0121:abox:0.4.0->0.4.1:src/lib.rs:89:0`

```rust
unsafe impl<T: Sized> Sync for AtomicBox<T> {}
unsafe impl<T: Sized> Send for AtomicBox<T> {}
```

### 30. `cratesio:RUSTSEC-2020-0123:libp2p-deflate:0.27.0->0.27.1:src/lib.rs:133:0`

```rust
                unsafe {
                    this.read_interm.reserve(256);
                    this.read_interm.set_len(this.read_interm.capacity());
                }
```
