//! Regression suite for `--inventory`, the semantic replacement of the masked
//! text scanner the frozen NIRM-3 evaluation used.
//!
//! The fixture is one detached file (the frozen split's convention), so this
//! runs the same loading mode as `detect/semantic_inventory.py`. Assertions are
//! on the designed behaviour the parity harness depends on: a raw-pointer deref
//! is kept, a reference deref is excluded, a guard found in a macro expansion
//! counts, and a call written in an unresolvable macro is still inventoried.

use std::path::PathBuf;
use std::process::Command;

fn inventory() -> (String, serde_json::Value) {
    inventory_of("inventory_snippet.rs")
}

fn inventory_of(name: &str) -> (String, serde_json::Value) {
    let file = PathBuf::from(env!("CARGO_MANIFEST_DIR"))
        .join("fixtures")
        .join(name);
    let output = Command::new(env!("CARGO_BIN_EXE_safeify-lint"))
        .arg("--inventory")
        .arg(&file)
        .output()
        .expect("engine runs");
    assert!(
        output.status.success(),
        "engine failed: {}",
        String::from_utf8_lossy(&output.stderr)
    );
    (
        std::fs::read_to_string(&file).unwrap(),
        serde_json::from_slice(&output.stdout).expect("inventory is JSON"),
    )
}

fn strings(values: impl Iterator<Item = serde_json::Value>) -> Vec<String> {
    values.map(|v| v.as_str().unwrap().to_string()).collect()
}

#[test]
fn unsafe_regions_calls_derefs_and_guards() {
    let (_source, inv) = inventory();
    let regions = inv["regions"].as_array().expect("regions");
    let kinds: Vec<String> = regions
        .iter()
        .map(|r| {
            let name = if r["name"].is_null() {
                String::new()
            } else {
                format!("/{}", r["name"].as_str().unwrap())
            };
            format!("{}{name}", r["kind"].as_str().unwrap())
        })
        .collect();
    // `unsafe fn load` and the nested `unsafe { *ptr }` block.
    assert_eq!(kinds, ["fn/load", "block"]);

    let function = &regions[0];
    let calls: Vec<String> = function["calls"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| c["callee"].as_str().unwrap().to_string())
        .collect();
    // `is_null` and `ptr::read` are not in the source tree as expressions:
    // the first lives in `assert!`'s expansion, the second in `warn!`'s token
    // list. Both have to be found anyway.
    assert_eq!(calls, ["is_null", "core::ptr::write", "ptr::read"]);

    let resolved: Vec<bool> = function["calls"]
        .as_array()
        .unwrap()
        .iter()
        .map(|c| !c["resolved"].is_null())
        .collect();
    // `ptr::read` has no `use` statement to resolve through.
    assert_eq!(resolved, [true, true, false]);

    let functions = inv["functions"].as_array().expect("functions");
    assert_eq!(functions.len(), 1);
    assert_eq!(functions[0]["name"], "load");
    let guards = strings(functions[0]["guards"].as_array().unwrap().iter().cloned());
    assert_eq!(guards, ["assert", "null_check"]);

    let derefs: Vec<(String, serde_json::Value)> = function["derefs"]
        .as_array()
        .unwrap()
        .iter()
        .map(|d| {
            (
                d["snippet"].as_str().unwrap().to_string(),
                d["raw_ptr"].clone(),
            )
        })
        .collect();
    // `*ptr` is a raw pointer; `*r` is a reference and must not become a
    // `ptr::deref` candidate (the text scanner could not tell them apart).
    assert_eq!(
        derefs,
        [
            ("*ptr".to_string(), serde_json::json!(true)),
            ("*r".to_string(), serde_json::json!(false))
        ]
    );

    let block = &regions[1];
    let block_derefs = strings(
        block["derefs"]
            .as_array()
            .unwrap()
            .iter()
            .map(|d| d["snippet"].clone()),
    );
    assert_eq!(block_derefs, ["*ptr"]);
    assert!(block["calls"].as_array().unwrap().is_empty());
}

/// Argument ownership origins: the feature the binary remediation target needs
/// beyond the verdict rules. One case per class, in source order.
#[test]
fn argument_origins() {
    let (_source, inv) = inventory_of("origin_snippet.rs");
    let mut got: Vec<(String, Vec<String>)> = Vec::new();
    for region in inv["regions"].as_array().unwrap() {
        for call in region["calls"].as_array().unwrap() {
            let callee = call["callee"].as_str().unwrap_or("").to_string();
            if !(callee.ends_with("write_bytes") || callee.ends_with("transmute")) {
                continue;
            }
            let args = call["args"].as_array().unwrap().len();
            let origins = strings(call["arg_origins"].as_array().unwrap().iter().cloned());
            assert_eq!(args, origins.len(), "one origin per argument: {callee}");
            got.push((callee.rsplit("::").next().unwrap_or("").to_string(), origins));
        }
    }
    let expected: &[(&str, &[&str])] = &[
        ("write_bytes", &["ffi", "scalar", "scalar"]),
        ("write_bytes", &["owned", "scalar", "scalar"]),
        ("write_bytes", &["owned", "scalar", "scalar"]),
        ("write_bytes", &["null", "scalar", "scalar"]),
        ("write_bytes", &["borrowed", "scalar", "scalar"]),
        ("write_bytes", &["ffi", "scalar", "scalar"]),
        ("write_bytes", &["owned", "scalar", "scalar"]),
        ("write_bytes", &["owned", "scalar", "scalar"]),
        ("write_bytes", &["alloc", "scalar", "scalar"]),
        ("write_bytes", &["owned", "scalar", "scalar"]),
        ("transmute", &["scalar"]),
    ];
    let expected: Vec<(String, Vec<String>)> = expected
        .iter()
        .map(|(callee, origins)| {
            (
                callee.to_string(),
                origins.iter().map(|s| s.to_string()).collect(),
            )
        })
        .collect();
    assert_eq!(got, expected);
}

/// The receiver is the value a method acts on: for `assume_init()`/`as_ptr()`
/// it is the only origin the site has.
#[test]
fn receiver_origins() {
    let (_source, inv) = inventory_of("origin_snippet.rs");
    let mut got: Vec<(String, String)> = Vec::new();
    for region in inv["regions"].as_array().unwrap() {
        for call in region["calls"].as_array().unwrap() {
            if let Some(recv) = call["recv_origin"].as_str() {
                got.push((
                    call["callee"].as_str().unwrap().to_string(),
                    recv.to_string(),
                ));
            }
        }
    }
    let expected: &[(&str, &str)] = &[
        ("as_mut_ptr", "owned"),
        ("as_mut_ptr", "owned"),
        ("as_mut_ptr", "borrowed"),
        ("as_mut_ptr", "owned"),
        ("assume_init", "owned"),
    ];
    let expected: Vec<(String, String)> = expected
        .iter()
        .map(|(a, b)| (a.to_string(), b.to_string()))
        .collect();
    assert_eq!(got, expected);
}

/// Guard dominance: a check elsewhere in the function is not enough; it has to
/// cover the site. Negated and `&&`/`||` conditions are not guessed.
#[test]
fn dominating_guards() {
    let (_source, inv) = inventory_of("guard_snippet.rs");
    let mut got: Vec<(Vec<String>, u32)> = Vec::new();
    for region in inv["regions"].as_array().unwrap() {
        for call in region["calls"].as_array().unwrap() {
            if !call["callee"].as_str().unwrap_or("").ends_with("write_bytes") {
                continue;
            }
            got.push((
                strings(call["guards_dominating"].as_array().unwrap().iter().cloned()),
                call["guard_depth"].as_u64().unwrap() as u32,
            ));
        }
    }
    let expected: Vec<(Vec<String>, u32)> = vec![
        (vec!["null_check".to_string()], 1),
        (vec!["null_check".to_string()], 2),
        (vec!["assert".to_string()], 1),
        (vec!["len_cap".to_string()], 1),
        (vec![], 0), // check after the site
        (vec![], 0), // negated condition
        (vec![], 0), // `&&`/`||` chain
        (vec![], 0), // unguarded
    ];
    assert_eq!(got, expected);
}
