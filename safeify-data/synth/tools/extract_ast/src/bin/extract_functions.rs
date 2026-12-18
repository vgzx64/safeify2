//! Extract unsafe functions (signature, body, module, owner and call names) from the
//! Rust standard-library source tree. One JSON object per function on stdout.
//!
//! Usage: extract_functions <library-root> <out.jsonl>

use quote::ToTokens;
use std::fs;
use std::io::{BufWriter, Write};
use std::path::{Path, PathBuf};
use syn::visit::{self, Visit};

struct CallCollector {
    calls: Vec<String>,
}

impl<'ast> Visit<'ast> for CallCollector {
    fn visit_expr_call(&mut self, node: &'ast syn::ExprCall) {
        if let syn::Expr::Path(p) = &*node.func {
            let path = p
                .path
                .segments
                .iter()
                .map(|s| s.ident.to_string())
                .collect::<Vec<_>>()
                .join("::");
            if !path.is_empty() {
                self.calls.push(path);
            }
        }
        visit::visit_expr_call(self, node);
    }

    fn visit_expr_method_call(&mut self, node: &'ast syn::ExprMethodCall) {
        self.calls.push(node.method.to_string());
        visit::visit_expr_method_call(self, node);
    }
}

fn call_names(block: &syn::Block) -> Vec<String> {
    let mut c = CallCollector { calls: Vec::new() };
    c.visit_block(block);
    c.calls.sort();
    c.calls.dedup();
    c.calls
}

fn path_last_segment(path: &syn::Path) -> String {
    path.segments
        .last()
        .map(|s| s.ident.to_string())
        .unwrap_or_default()
}

fn type_name(ty: &syn::Type) -> String {
    match ty {
        syn::Type::Path(tp) => path_last_segment(&tp.path),
        syn::Type::Reference(r) => type_name(&r.elem),
        syn::Type::Ptr(p) => type_name(&p.elem),
        syn::Type::Slice(s) => type_name(&s.elem),
        syn::Type::Array(a) => type_name(&a.elem),
        syn::Type::Paren(p) => type_name(&p.elem),
        syn::Type::Group(g) => type_name(&g.elem),
        _ => String::new(),
    }
}

fn json_escape(s: &str) -> String {
    let mut out = String::with_capacity(s.len() + 2);
    for ch in s.chars() {
        match ch {
            '"' => out.push_str("\\\""),
            '\\' => out.push_str("\\\\"),
            '\n' => out.push_str("\\n"),
            '\r' => out.push_str("\\r"),
            '\t' => out.push_str("\\t"),
            c if (c as u32) < 0x20 => out.push_str(&format!("\\u{:04x}", c as u32)),
            c => out.push(c),
        }
    }
    out
}

fn emit(
    w: &mut BufWriter<fs::File>,
    file: &Path,
    module: &str,
    fn_name: &str,
    owner_type: &str,
    owner_trait: &str,
    sig: &syn::Signature,
    block: &syn::Block,
    stats: &mut (usize, usize),
) {
    let calls = call_names(block);
    let sig_text = sig.to_token_stream().to_string();
    let body_text = block.to_token_stream().to_string();
    let calls_json = calls
        .iter()
        .map(|c| format!("\"{}\"", json_escape(c)))
        .collect::<Vec<_>>()
        .join(",");
    let line = format!(
        "{{\"file\":\"{}\",\"module\":\"{}\",\"fn\":\"{}\",\"type\":\"{}\",\"trait\":\"{}\",\"signature\":\"{}\",\"body\":\"{}\",\"calls\":[{}]}}\n",
        json_escape(&file.to_string_lossy()),
        json_escape(module),
        json_escape(fn_name),
        json_escape(owner_type),
        json_escape(owner_trait),
        json_escape(&sig_text),
        json_escape(&body_text),
        calls_json,
    );
    w.write_all(line.as_bytes()).expect("write");
    stats.0 += 1;
}

fn walk_items(
    w: &mut BufWriter<fs::File>,
    items: &[syn::Item],
    file: &Path,
    module: &str,
    stats: &mut (usize, usize),
) {
    for item in items {
        match item {
            syn::Item::Fn(f) => {
                stats.1 += 1;
                if matches!(f.sig.safety, syn::Safety::Unsafe(_)) {
                    emit(
                        w,
                        file,
                        module,
                        &f.sig.ident.to_string(),
                        "",
                        "",
                        &f.sig,
                        &f.block,
                        stats,
                    );
                }
            }
            syn::Item::Mod(m) => {
                if let Some((_, inner)) = &m.content {
                    let child = format!("{}::{}", module, m.ident);
                    walk_items(w, inner, file, &child, stats);
                }
            }
            syn::Item::Impl(im) => {
                let ty = type_name(&im.self_ty);
                let tr = im
                    .trait_
                    .as_ref()
                    .map(|(p, _)| path_last_segment(p))
                    .unwrap_or_default();
                for ii in &im.items {
                    if let syn::ImplItem::Fn(f) = ii {
                        stats.1 += 1;
                        if matches!(f.sig.safety, syn::Safety::Unsafe(_)) {
                            emit(
                                w,
                                file,
                                module,
                                &f.sig.ident.to_string(),
                                &ty,
                                &tr,
                                &f.sig,
                                &f.block,
                                stats,
                            );
                        }
                    }
                }
            }
            syn::Item::Trait(t) => {
                for ti in &t.items {
                    if let syn::TraitItem::Fn(f) = ti {
                        if let Some(block) = &f.default {
                            stats.1 += 1;
                            if matches!(f.sig.safety, syn::Safety::Unsafe(_)) {
                                emit(
                                    w,
                                    file,
                                    module,
                                    &f.sig.ident.to_string(),
                                    "",
                                    &t.ident.to_string(),
                                    &f.sig,
                                    block,
                                    stats,
                                );
                            }
                        }
                    }
                }
            }
            _ => {}
        }
    }
}

fn walk_files(
    w: &mut BufWriter<fs::File>,
    dir: &Path,
    crate_name: &str,
    src_root: &Path,
    stats: &mut (usize, usize),
) {
    let Ok(rd) = fs::read_dir(dir) else { return };
    for entry in rd.flatten() {
        let path = entry.path();
        if path.is_dir() {
            walk_files(w, &path, crate_name, src_root, stats);
            continue;
        }
        if path.extension().and_then(|s| s.to_str()) != Some("rs") {
            continue;
        }
        let content = match fs::read_to_string(&path) {
            Ok(c) => c,
            Err(_) => continue,
        };
        let ast = match syn::parse_file(&content) {
            Ok(a) => a,
            Err(err) => {
                eprintln!("parse {}: {}", path.display(), err);
                continue;
            }
        };
        let rel = path.strip_prefix(src_root).unwrap_or(&path);
        let mut parts: Vec<String> = rel
            .with_extension("")
            .components()
            .map(|c| c.as_os_str().to_string_lossy().to_string())
            .collect();
        if parts.last().map(|s| s.as_str()) == Some("lib") {
            parts.pop();
        }
        if parts.last().map(|s| s.as_str()) == Some("mod") {
            parts.pop();
        }
        let module = if parts.is_empty() {
            crate_name.to_string()
        } else {
            format!("{}::{}", crate_name, parts.join("::"))
        };
        walk_items(w, &ast.items, &path, &module, stats);
    }
}

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() != 3 {
        eprintln!("usage: extract_functions <library-root> <out.jsonl>");
        std::process::exit(2);
    }
    let library = PathBuf::from(&args[1]);
    let out = fs::File::create(&args[2]).expect("create output");
    let mut w = BufWriter::new(out);
    // (emitted unsafe functions, total functions seen)
    let mut stats = (0usize, 0usize);
    for crate_name in ["core", "alloc", "std"] {
        let src_root = library.join(crate_name).join("src");
        if src_root.is_dir() {
            walk_files(&mut w, &src_root, crate_name, &src_root, &mut stats);
        }
    }
    w.flush().expect("flush");
    eprintln!(
        "unsafe_functions={} all_functions={}",
        stats.0, stats.1
    );
}
