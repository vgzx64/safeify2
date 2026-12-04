// Origin fixture: one unsafe region per case, each on its own line so the test
// can assert the argument-origin classes the engine computes.
//
// `owned`   - Rust-owned buffer (Vec local, stack array, Box, `&mut local`)
// `borrowed`- `&mut [u8]` parameter (owner outside this code)
// `ffi`     - extern fn parameter / extern fn return
// `alloc`   - a raw allocator result (unresolved `malloc` here)
// `scalar`  - an integer value (transmute input)
// `null`    - `ptr::null_mut()`

extern "C" {
    fn foreign_ptr() -> *mut u8;
}

unsafe extern "C" fn callback(p: *mut u8) {
    core::ptr::write_bytes(p, 0, 1);
}

fn owned_vec() {
    let mut v: Vec<u8> = Vec::new();
    let mut a = [0u8; 4];
    unsafe {
        core::ptr::write_bytes(v.as_mut_ptr(), 0, 1);
        core::ptr::write_bytes(a.as_mut_ptr(), 0, 1);
        core::ptr::write_bytes(core::ptr::null_mut(), 0, 0);
    }
}

fn borrowed(slice: &mut [u8]) {
    unsafe {
        core::ptr::write_bytes(slice.as_mut_ptr(), 0, 1);
    }
}

fn from_ffi() {
    unsafe {
        core::ptr::write_bytes(foreign_ptr(), 0, 1);
    }
}

fn boxed() {
    let b: Box<u8> = Box::new(0);
    unsafe {
        core::ptr::write_bytes(Box::into_raw(b), 0, 1);
    }
}

fn local_ref() {
    let mut x = 0u8;
    unsafe {
        core::ptr::write_bytes(&mut x, 0, 1);
    }
}

fn allocator() {
    let p = malloc(8);
    unsafe {
        core::ptr::write_bytes(p as *mut u8, 0, 8);
    }
}

fn receiver_only() {
    let mut m: core::mem::MaybeUninit<u8> = core::mem::MaybeUninit::uninit();
    unsafe {
        core::ptr::write_bytes(m.as_mut_ptr(), 0, 1);
        let _v = m.assume_init();
    }
}

fn scalar() {
    let x: u32 = 1;
    unsafe {
        core::mem::transmute(x)
    }
}
