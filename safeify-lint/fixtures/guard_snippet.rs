// Guard-dominance fixture: one `write_bytes` site per case, so the test can
// assert which checks actually cover the call (a check elsewhere in the same
// function does not dominate it).
//
// `if <guard> { return }` dominates the rest of the block; `if <guard> { site }`
// dominates its branch; `assert!` dominates what follows; a check *after* the
// site, a negated condition (`if !p.is_null()`), and a `&&`/`||` condition are
// not counted.

fn null_guard(p: *mut u8) {
    if p.is_null() {
        return;
    }
    unsafe {
        core::ptr::write_bytes(p, 0, 1);
    }
}

fn nested_guards(p: *mut u8, q: *mut u8) {
    if p.is_null() {
        return;
    }
    if q.is_null() {
        return;
    }
    unsafe {
        core::ptr::write_bytes(p, 0, 1);
    }
}

fn assert_guard(i: usize, v: &[u8]) {
    assert!(i < v.len());
    unsafe {
        core::ptr::write_bytes(v.as_ptr() as *mut u8, 0, i);
    }
}

fn branch_guard(i: usize, v: &[u8]) {
    if i < v.len() {
        unsafe {
            core::ptr::write_bytes(v.as_ptr() as *mut u8, 0, i);
        }
    }
}

fn after_guard(p: *mut u8) {
    unsafe {
        core::ptr::write_bytes(p, 0, 1);
    }
    if p.is_null() {
        return;
    }
}

fn inverted_guard(p: *mut u8) {
    if !p.is_null() {
        return;
    }
    unsafe {
        core::ptr::write_bytes(p, 0, 1);
    }
}

fn chained_guard(p: *mut u8, q: *mut u8) {
    if p.is_null() || q.is_null() {
        return;
    }
    unsafe {
        core::ptr::write_bytes(p, 0, 1);
    }
}

fn unguarded(p: *mut u8) {
    unsafe {
        core::ptr::write_bytes(p, 0, 1);
    }
}
