//! Ownership origin of a call argument, for the binary remediation target.
//!
//! The classes describe *where the memory behind an argument comes from*, which
//! is the information the verdict rules do not have and the binary `Y` target
//! needs: "a safe API does the same job here" depends on whether the argument
//! is a Rust-owned buffer, a borrowed view, or memory owned outside this code.
//!
//! | class | meaning |
//! |---|---|
//! | `owned` | a Rust allocation: `Vec`/`String`/`Box`/`MaybeUninit`/array local, or a pointer derived from one (`as_mut_ptr`, `Box::into_raw`) |
//! | `borrowed` | a reference/slice view whose owner is outside the expression (`&[T]`/`&mut [T]` parameter or field) |
//! | `ffi` | a pointer from an `extern` function call or an `extern` function parameter |
//! | `alloc` | a raw allocator call (`alloc::alloc*`, `malloc`, `calloc`, `realloc`) |
//! | `scalar` | an integer/float/bool/char value (transmute inputs, lengths) |
//! | `null` | `ptr::null()` / `ptr::null_mut()` |
//! | `unknown` | the local analysis cannot see the origin; never guessed |
//!
//! The analysis is deliberately shallow: one level of initializer, one level of
//! method receiver, at most [`MAX_DEPTH`] recursive steps. Anything deeper is
//! `unknown`. It answers a single question ("is this argument backed by memory
//! this code owns?") and is not a points-to analysis.

use hir::{CallableKind, Local, PathResolution, Semantics};
use ide_db::RootDatabase;
use syntax::ast::{self, AstNode};

pub const OWNED: &str = "owned";
pub const BORROWED: &str = "borrowed";
pub const FFI: &str = "ffi";
pub const ALLOC: &str = "alloc";
pub const SCALAR: &str = "scalar";
pub const NULL: &str = "null";
pub const UNKNOWN: &str = "unknown";

/// Recursion budget. More than this is a guess the feature cannot defend.
const MAX_DEPTH: usize = 3;

/// `Vec`/`String`/`Box`/... — a value whose allocation this code owns.
const OWNED_ADTS: &[&str] = &[
    "Vec",
    "String",
    "Box",
    "MaybeUninit",
    "CString",
    "Cow",
    "Rc",
    "Arc",
    "ManuallyDrop",
    "VecDeque",
];

/// Classify one call argument. The result is one of the module constants.
pub fn of_arg(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    arg: &ast::Expr,
) -> &'static str {
    classify(sema, db, arg, 0)
}

fn classify(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    expr: &ast::Expr,
    depth: usize,
) -> &'static str {
    if depth > MAX_DEPTH {
        return UNKNOWN;
    }
    if let Some(class) = syntactic(sema, db, expr, depth) {
        return class;
    }
    type_class(sema, db, expr)
}

/// Forms whose origin is decided before types are needed.
fn syntactic(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    expr: &ast::Expr,
    depth: usize,
) -> Option<&'static str> {
    match expr {
        ast::Expr::Literal(_) => Some(SCALAR),
        ast::Expr::ArrayExpr(_) => Some(OWNED),
        ast::Expr::ParenExpr(p) => {
            p.expr().map(|inner| classify(sema, db, &inner, depth + 1))
        }
        ast::Expr::TryExpr(t) => t.expr().map(|inner| classify(sema, db, &inner, depth + 1)),
        ast::Expr::CastExpr(c) => c.expr().map(|inner| classify(sema, db, &inner, depth + 1)),
        ast::Expr::PrefixExpr(p) => Some(match p.op_kind() {
            // `*ptr` reads memory the pointer owns; that is not an origin this
            // shallow analysis can see.
            Some(ast::UnaryOp::Deref) => UNKNOWN,
            None => UNKNOWN,
            Some(_) => p
                .expr()
                .map(|inner| classify(sema, db, &inner, depth + 1))
                .unwrap_or(UNKNOWN),
        }),
        ast::Expr::RefExpr(r) => r
            .expr()
            .map(|inner| reference_class(sema, db, &inner, depth + 1)),
        ast::Expr::PathExpr(p) => path_class(sema, db, p, depth),
        ast::Expr::MethodCallExpr(m) => method_class(sema, db, m, depth),
        ast::Expr::CallExpr(c) => call_class(sema, db, c, depth),
        _ => None,
    }
}

/// `&x`: a pointer into memory the expression itself owns or borrows.
fn reference_class(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    inner: &ast::Expr,
    depth: usize,
) -> &'static str {
    match type_class(sema, db, inner) {
        // `&mut local_vec`, `&mut stack_array`, `&mut scalar`: a slot this
        // function owns.
        OWNED | SCALAR => OWNED,
        BORROWED => BORROWED,
        // `&mut *ptr`: dereference of a pointer, origin not visible here.
        _ => classify(sema, db, inner, depth),
    }
}

/// A bare path: a local, a parameter, a `const`/`static`.
fn path_class(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    path_expr: &ast::PathExpr,
    depth: usize,
) -> Option<&'static str> {
    let path = path_expr.path()?;
    let Some(PathResolution::Local(local)) = sema.resolve_path(&path) else {
        // `const`/`static`/unresolved names: types decide below.
        return None;
    };
    if param_is_extern(sema, db, local) {
        return Some(FFI);
    }
    // One level of `let` initializer, so `let p = malloc(..); read(p)` keeps
    // the allocator origin.
    let init = local_initializer(db, local)?;
    Some(classify(sema, db, &init, depth + 1))
}

/// Is this local the parameter of an `extern` function (a foreign contract)?
fn param_is_extern(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    local: Local<'_>,
) -> bool {
    let _ = sema;
    let source = local.primary_source(db);
    let Some(ident) = source.as_ident_pat() else {
        return false;
    };
    let Some(param) = ident.syntax().ancestors().find_map(ast::Param::cast) else {
        return false;
    };
    let Some(fn_ast) = param.syntax().ancestors().find_map(ast::Fn::cast) else {
        return false;
    };
    fn_ast_is_extern(&fn_ast)
}

fn fn_ast_is_extern(fn_ast: &ast::Fn) -> bool {
    fn_ast.abi().is_some()
        || fn_ast
            .syntax()
            .ancestors()
            .any(|node| ast::ExternBlock::can_cast(node.kind()))
}

/// The initializer of a plain `let` that binds this local.
fn local_initializer(db: &RootDatabase, local: Local<'_>) -> Option<ast::Expr> {
    let source = local.primary_source(db);
    let ident = source.as_ident_pat()?;
    let let_stmt = ident.syntax().ancestors().find_map(ast::LetStmt::cast)?;
    let_stmt.initializer()
}

/// A method call: `.as_ptr()`/`.as_mut_ptr()` inherit the receiver's origin;
/// `into_raw` transfers an owned allocation out.
fn method_class(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    method: &ast::MethodCallExpr,
    depth: usize,
) -> Option<&'static str> {
    let name = method.name_ref()?.text().to_string();
    match name.as_str() {
        "as_ptr" | "as_mut_ptr" | "as_ref" | "as_mut" => {
            let recv = method.receiver()?;
            Some(receiver_class(sema, db, &recv, depth + 1))
        }
        "into_raw" | "into_raw_parts" => Some(OWNED),
        _ => None,
    }
}

/// The origin of a receiver whose pointer the method returns.
fn receiver_class(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    recv: &ast::Expr,
    depth: usize,
) -> &'static str {
    if depth > MAX_DEPTH {
        return UNKNOWN;
    }
    let Some(info) = sema.type_of_expr(recv) else {
        return UNKNOWN;
    };
    let ty = info.original.strip_references();
    if ty.is_raw_ptr() {
        // `(*const T).as_ref()` etc.: trace the pointer expression itself.
        return classify(sema, db, recv, depth);
    }
    if let Some(class) = container_class(db, &ty) {
        return class;
    }
    if info.original.as_reference().is_some() {
        return BORROWED;
    }
    UNKNOWN
}

/// A path/associated call: allocators, `null`, `into_raw`, extern functions.
fn call_class(
    sema: &Semantics<'_, RootDatabase>,
    _db: &RootDatabase,
    call: &ast::CallExpr,
    _depth: usize,
) -> Option<&'static str> {
    let callee = call.expr()?;
    let name = match &callee {
        ast::Expr::PathExpr(path_expr) => last_segment(path_expr)?,
        _ => String::new(),
    };
    if matches!(name.as_str(), "null" | "null_mut") {
        return Some(NULL);
    }
    if is_allocator(&name) {
        return Some(ALLOC);
    }
    if matches!(name.as_str(), "into_raw" | "into_raw_parts") {
        return Some(OWNED);
    }
    if let Some(callable) = sema.resolve_expr_as_callable(&callee) {
        if let CallableKind::Function(function) = callable.kind() {
            if let Some(source) = sema.source(function) {
                if fn_ast_is_extern(&source.value) {
                    return Some(FFI);
                }
            }
        }
    }
    None
}

fn is_allocator(name: &str) -> bool {
    matches!(
        name,
        "alloc"
            | "alloc_zeroed"
            | "realloc"
            | "dealloc"
            | "malloc"
            | "calloc"
            | "aligned_alloc"
            | "posix_memalign"
            | "memalign"
    )
}

fn last_segment(path_expr: &ast::PathExpr) -> Option<String> {
    let path = path_expr.path()?;
    let segment = path.segment()?;
    segment.name_ref().map(|name| name.text().to_string())
}

/// Type-driven fallback: owned container, borrowed view, scalar, or unknown.
fn type_class(
    sema: &Semantics<'_, RootDatabase>,
    db: &RootDatabase,
    expr: &ast::Expr,
) -> &'static str {
    let Some(info) = sema.type_of_expr(expr) else {
        return UNKNOWN;
    };
    let is_ref = info.original.as_reference().is_some();
    let ty = info.original.strip_references();
    if ty.is_raw_ptr() {
        return UNKNOWN;
    }
    if let Some(class) = container_class(db, &ty) {
        return class;
    }
    if is_ref {
        // A reference to something this list does not own: a borrowed view.
        return BORROWED;
    }
    if ty.is_scalar() {
        return SCALAR;
    }
    UNKNOWN
}

/// `owned` for a Rust allocation type, `borrowed` for a slice view.
fn container_class(db: &RootDatabase, ty: &hir::Type<'_>) -> Option<&'static str> {
    if ty.is_array() {
        return Some(OWNED);
    }
    if ty.as_slice().is_some() {
        return Some(BORROWED);
    }
    let adt = ty.as_adt()?;
    let name = adt.name(db).as_str().to_string();
    OWNED_ADTS.contains(&name.as_str()).then_some(OWNED)
}
