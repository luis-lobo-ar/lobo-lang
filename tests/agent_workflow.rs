use serde_json::{json, Value};
use std::{fs, path::PathBuf, process::Command};

struct Project(PathBuf);
impl Project {
    fn new() -> Self {
        let path = std::env::temp_dir().join(format!(
            "lobo-workflow-{}-{}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&path).unwrap();
        fs::write(path.join("app.lobo"), "module app; use helper { doubled };\nfn main(n:I64)->I64 requires {n>=0} ensures {result>=0} {doubled(n)}\n").unwrap();
        fs::write(path.join("app.lobo.ids.json"), json!({"format":"lobo-identities/0.1","identities":{"module":"app.module","main":"app.main","helper.doubled":"helper.double"}}).to_string()).unwrap();
        fs::write(path.join("helper.lobo"), "module helper; fn doubled(n:I64)->I64 {n+n} identities {module:\"helper.module\",doubled:\"helper.double\"}\n").unwrap();
        Self(path)
    }
    fn call(&self, args: &[&str]) -> (bool, Value, Vec<u8>) {
        let out = Command::new(env!("CARGO_BIN_EXE_lobo"))
            .current_dir(&self.0)
            .args(args)
            .output()
            .unwrap();
        let value = serde_json::from_slice(&out.stdout)
            .unwrap_or_else(|_| panic!("{}", String::from_utf8_lossy(&out.stderr)));
        (out.status.success(), value, out.stdout)
    }
    fn context(&self) -> Value {
        let (ok, value, _) = self.call(&[
            "context",
            "app.lobo",
            "--source",
            "helper.lobo",
            "--root",
            "app.main",
            "--include",
            "callees,callers,types",
            "--json",
        ]);
        assert!(ok, "{value}");
        value
    }
}
impl Drop for Project {
    fn drop(&mut self) {
        fs::remove_dir_all(&self.0).unwrap();
    }
}

#[test]
fn context_resolves_checked_relationships_contracts_and_ids_without_writes() {
    let p = Project::new();
    let before = fs::read(p.0.join("app.lobo.ids.json")).unwrap();
    let result = p.context();
    assert_eq!(result["status"], "ok");
    assert_eq!(result["root"]["id"], "app.main");
    assert_eq!(result["root"]["signature"]["output"], "I64");
    assert_eq!(result["root"]["actions"], json!([]));
    assert_eq!(
        result["root"]["contracts"]["requires"].as_array().unwrap().len(),
        1
    );
    assert_eq!(
        result["root"]["contracts"]["ensures"].as_array().unwrap().len(),
        1
    );
    assert_eq!(result["relations"]["callees"][0]["id"], "helper.double");
    assert_eq!(fs::read(p.0.join("app.lobo.ids.json")).unwrap(), before);
    assert!(!p.0.join("app.lobo.ids.json.lock").exists());
}

#[test]
fn context_rejects_stale_bytes_even_when_the_declaration_id_is_unchanged() {
    let p = Project::new();
    let revision = p.context()["base"].as_str().unwrap().to_owned();
    fs::write(p.0.join("helper.lobo"), "module helper; fn doubled(n:I64)->I64 {n+n+1} identities {module:\"helper.module\",doubled:\"helper.double\"}").unwrap();
    let (ok, value, _) = p.call(&[
        "context",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--root",
        "app.main",
        "--base",
        &revision,
    ]);
    assert!(!ok);
    assert_eq!(value["diagnostic"]["code"], "workflow.base_conflict");
}

#[test]
fn context_budget_reports_omissions_and_keeps_required_root_facts() {
    let p = Project::new();
    let (ok, value, bytes) = p.call(&[
        "context",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--root",
        "app.main",
        "--include",
        "body,callees,callers,types",
        "--max-bytes",
        "1024",
    ]);
    assert!(bytes.len() <= 1024, "{}", bytes.len());
    assert!(ok || value["status"] == "incomplete", "{value}");
    if !value["root"].is_null() {
        assert!(value["root"]["contracts"].is_object());
        assert!(value["root"]["actions"].is_array());
    }
    assert!(value["omitted"].is_object());
}

fn patch(p: &Project, text: &str, rename: Option<(&str, &str)>) {
    let mut value = json!({"format":"lobo-edit/0.1","text":text});
    if let Some((from, to)) = rename {
        value["rename"] = json!({"from":from,"to":to});
    }
    fs::write(p.0.join("edit.json"), value.to_string()).unwrap();
}

#[test]
fn author_edits_syncs_and_checks_a_new_compilable_draft_preserving_original_ids() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    let source = fs::read(p.0.join("app.lobo")).unwrap();
    let ids = fs::read(p.0.join("app.lobo.ids.json")).unwrap();
    patch(&p,"module app; use helper {doubled}; fn main(n:I64)->I64 {answer(n)} fn answer(n:I64)->I64 {doubled(n)+1}\n",None);
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "draft",
        "--json",
    ]);
    assert!(ok, "{value}");
    assert_eq!(value["status"], "ok");
    assert_eq!(value["checked"], true);
    let root = PathBuf::from(value["root"].as_str().unwrap());
    let mut args = vec!["check".to_owned(), root.to_string_lossy().into_owned()];
    for path in value["sources"].as_array().unwrap() {
        args.extend(["--source".into(), path.as_str().unwrap().into()]);
    }
    assert!(p.call(&args.iter().map(String::as_str).collect::<Vec<_>>()).0);
    let manifest: Value =
        serde_json::from_slice(&fs::read(p.0.join(&root).with_extension("lobo.ids.json")).unwrap()).unwrap();
    assert_eq!(manifest["identities"]["main"], "app.main");
    assert!(manifest["identities"]["answer"]
        .as_str()
        .unwrap()
        .starts_with("lobo."));
    assert_eq!(fs::read(p.0.join("app.lobo")).unwrap(), source);
    assert_eq!(fs::read(p.0.join("app.lobo.ids.json")).unwrap(), ids);
}

#[test]
fn failed_author_retains_the_draft_diagnostic_and_original_identity_bindings() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {true}",
        None,
    );
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "failed",
    ]);
    assert!(!ok);
    assert_eq!(value["checked"], false);
    assert!(value["diagnostic"]["code"]
        .as_str()
        .unwrap()
        .starts_with("compile."));
    let receipt: Value = serde_json::from_slice(&fs::read(p.0.join("failed/receipt.json")).unwrap()).unwrap();
    assert_eq!(receipt, value);
    assert!(p.0.join("failed/root/app.lobo").exists());
    assert_eq!(
        fs::read(p.0.join("failed/root/app.lobo.ids.json")).unwrap(),
        fs::read(p.0.join("app.lobo.ids.json")).unwrap()
    );
}

#[test]
fn author_requires_a_current_base_and_never_overwrites_an_existing_draft() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {doubled(n)}",
        None,
    );
    fs::create_dir(p.0.join("occupied")).unwrap();
    fs::write(p.0.join("occupied/keep"), "user work").unwrap();
    assert!(
        !p.call(&[
            "author",
            "app.lobo",
            "--source",
            "helper.lobo",
            "--base",
            &base,
            "--patch",
            "edit.json",
            "--out",
            "occupied"
        ])
        .0
    );
    assert_eq!(
        fs::read_to_string(p.0.join("occupied/keep")).unwrap(),
        "user work"
    );
    fs::write(p.0.join("helper.lobo"), "changed").unwrap();
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "stale",
    ]);
    assert!(!ok);
    assert_eq!(value["diagnostic"]["code"], "workflow.base_conflict");
    assert!(!p.0.join("stale").exists());
}

#[test]
fn context_revision_includes_exact_identity_bytes_and_is_portable_between_locations() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    let q = Project::new();
    assert_eq!(q.context()["base"], base);
    let ids = p.0.join("app.lobo.ids.json");
    let mut text = fs::read_to_string(&ids).unwrap();
    text.push('\n');
    fs::write(&ids, text).unwrap();
    assert_ne!(p.context()["base"], base);
}

#[test]
fn author_explicit_rename_keeps_id_while_implicit_rename_fails() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    let text = "module app; use helper {doubled}; fn renamed(n:I64)->I64 {doubled(n)}";
    patch(&p, text, None);
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "implicit",
    ]);
    assert!(!ok, "{value}");
    assert_eq!(value["checked"], false);
    patch(&p, text, Some(("main", "renamed")));
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "explicit",
    ]);
    assert!(ok, "{value}");
    let ids: Value =
        serde_json::from_slice(&fs::read(p.0.join("explicit/root/app.lobo.ids.json")).unwrap()).unwrap();
    assert_eq!(ids["identities"]["renamed"], "app.main");
    assert!(ids["identities"].get("main").is_none());
}

#[test]
fn request_shape_is_strict_and_invalid_patches_leave_no_output() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    fs::write(
        p.0.join("bad.json"),
        r#"{"format":"lobo-edit/0.1","text":"module app;","extra":1}"#,
    )
    .unwrap();
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "bad.json",
        "--out",
        "bad",
    ]);
    assert!(!ok);
    assert_eq!(value["diagnostic"]["code"], "workflow.edit_invalid");
    assert!(!p.0.join("bad").exists());
    assert!(
        !p.call(&["context", "app.lobo", "--root", "app.main", "--root", "app.main"])
            .0
    );
    assert!(
        !p.call(&[
            "author",
            "app.lobo",
            "--patch",
            "bad.json",
            "--out",
            "missing-base"
        ])
        .0
    );
}

#[test]
fn checked_record_types_contract_calls_and_inverse_callers_are_visible() {
    let p = Project::new();
    fs::write(p.0.join("app.lobo"),"module app; use helper {doubled}; record Box {n:I64} fn valid(n:I64)->Bool {n>=0} fn main(value:Box)->Box requires {valid(value.n)} {Box {n:doubled(value.n)}}").unwrap();
    fs::write(p.0.join("app.lobo.ids.json"),json!({"format":"lobo-identities/0.1","identities":{"module":"app.module","Box":"app.box","valid":"app.valid","main":"app.main","helper.doubled":"helper.double"}}).to_string()).unwrap();
    let value = p.context();
    let calls = value["relations"]["callees"].as_array().unwrap();
    assert!(calls.iter().any(|n| n["id"] == "app.valid"));
    assert!(calls.iter().any(|n| n["id"] == "helper.double"));
    assert_eq!(value["relations"]["types"][0]["id"], "app.box");
    let (ok, callers, _) = p.call(&[
        "context",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--root",
        "helper.double",
    ]);
    assert!(ok, "{callers}");
    assert_eq!(callers["relations"]["callers"][0]["id"], "app.main");
}

#[test]
fn function_references_are_not_misreported_as_direct_calls_and_dynamic_targets_stay_unknown() {
    let p = Project::new();
    fs::write(p.0.join("app.lobo"),"module app; use helper {doubled}; fn apply(n:I64,f:Fn(I64)->I64)->I64 {f(n)} fn main(n:I64)->I64 {apply(n,doubled)}").unwrap();
    fs::write(p.0.join("app.lobo.ids.json"),json!({"format":"lobo-identities/0.1","identities":{"module":"app.module","apply":"app.apply","main":"app.main","helper.doubled":"helper.double"}}).to_string()).unwrap();
    let value = p.context();
    assert_eq!(value["relations"]["callees"][0]["id"], "app.apply");
    assert_eq!(value["relations"]["references"][0]["id"], "helper.double");
    let (ok, value, _) = p.call(&[
        "context",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--root",
        "app.apply",
    ]);
    assert!(ok, "{value}");
    assert_eq!(value["root"]["indirect_calls"], 1);
    assert_eq!(value["root"]["call_targets_complete"], false);
}

#[test]
fn native_actions_and_operations_are_described_without_execution() {
    let p = Project::new();
    fs::write(p.0.join("app.lobo"),"module app; fn main()->Native::I64Result actions {native.authorize,clock.read} {let cap=Native::capability(); Native::monotonic_ms(cap)}").unwrap();
    fs::write(
        p.0.join("app.lobo.ids.json"),
        json!({"format":"lobo-identities/0.1","identities":{"module":"app.module","main":"app.main"}})
            .to_string(),
    )
    .unwrap();
    let value = p.context();
    assert_eq!(
        value["root"]["actions"],
        json!(["clock.read", "native.authorize"])
    );
    assert!(!value["root"]["native_calls"].as_array().unwrap().is_empty());
    assert_eq!(value["environment"]["verification"], "static_only");
}

#[test]
fn declared_test_links_are_revision_bound_and_never_claim_execution() {
    let p = Project::new();
    let plain = p.context()["base"].clone();
    fs::write(p.0.join("tests.json"),json!({"format":"lobo-context-tests/0.1","tests":[{"id":"unit.main","entry":"app.main","description":"caller check"}]}).to_string()).unwrap();
    let args = [
        "context",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--root",
        "helper.double",
        "--tests",
        "tests.json",
        "--include",
        "tests",
    ];
    let (ok, value, _) = p.call(&args);
    assert!(ok, "{value}");
    assert_eq!(value["tests_status"], "declared_unexecuted");
    assert_eq!(value["relations"]["tests"][0]["id"], "unit.main");
    assert_ne!(value["base"], plain);
    fs::write(
        p.0.join("tests.json"),
        r#"{"format":"lobo-context-tests/0.1","tests":[{"id":"x","entry":"unknown"}]}"#,
    )
    .unwrap();
    assert!(!p.call(&args).0);
}

#[test]
fn a_failed_draft_can_be_repaired_using_its_own_revision() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {true}",
        None,
    );
    let (_, failed, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "failed",
    ]);
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {doubled(n)+2}",
        None,
    );
    let (ok, repaired, _) = p.call(&[
        "author",
        failed["root"].as_str().unwrap(),
        "--source",
        failed["sources"][0].as_str().unwrap(),
        "--base",
        failed["base"].as_str().unwrap(),
        "--patch",
        "edit.json",
        "--out",
        "repaired",
    ]);
    assert!(ok, "{repaired}");
    assert_eq!(repaired["checked"], true);
}

#[test]
fn competing_authors_have_one_winner_and_preserve_the_completed_receipt() {
    use std::process::Stdio;
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {doubled(n)}",
        None,
    );
    let spawn = || {
        Command::new(env!("CARGO_BIN_EXE_lobo"))
            .current_dir(&p.0)
            .args([
                "author",
                "app.lobo",
                "--source",
                "helper.lobo",
                "--base",
                &base,
                "--patch",
                "edit.json",
                "--out",
                "shared",
            ])
            .stdout(Stdio::piped())
            .stderr(Stdio::piped())
            .spawn()
            .unwrap()
    };
    let a = spawn();
    let b = spawn();
    let a = a.wait_with_output().unwrap();
    let b = b.wait_with_output().unwrap();
    assert_eq!(
        usize::from(a.status.success()) + usize::from(b.status.success()),
        1
    );
    let receipt: Value = serde_json::from_slice(&fs::read(p.0.join("shared/receipt.json")).unwrap()).unwrap();
    assert_eq!(receipt["checked"], true);
}

#[cfg(unix)]
#[test]
fn symlink_inputs_and_outputs_are_rejected_without_touching_the_target() {
    use std::os::unix::fs::symlink;
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {doubled(n)}",
        None,
    );
    symlink("helper.lobo", p.0.join("link.lobo")).unwrap();
    assert!(!p.call(&["context", "link.lobo"]).0);
    symlink("helper.lobo", p.0.join("out")).unwrap();
    let before = fs::read(p.0.join("helper.lobo")).unwrap();
    assert!(
        !p.call(&[
            "author",
            "app.lobo",
            "--source",
            "helper.lobo",
            "--base",
            &base,
            "--patch",
            "edit.json",
            "--out",
            "out"
        ])
        .0
    );
    assert_eq!(fs::read(p.0.join("helper.lobo")).unwrap(), before);
}

#[test]
fn context_binds_the_running_compiler_and_bounds_diagnostics_too() {
    let p = Project::new();
    let value = p.context();
    assert_eq!(
        value["environment"]["compiler_sha256"].as_str().unwrap().len(),
        64
    );
    let mut folder = p.0.clone();
    for i in 0..7 {
        folder = folder.join(format!("{i}{}", "long".repeat(25)));
        fs::create_dir(&folder).unwrap();
    }
    let path = folder.join("app.lobo");
    fs::write(
        &path,
        "module app; fn main()->I64 {true} identities {module:\"app.module\",main:\"app.main\"}",
    )
    .unwrap();
    let (ok, value, bytes) = p.call(&[
        "context",
        path.to_str().unwrap(),
        "--root",
        "app.main",
        "--max-bytes",
        "512",
    ]);
    assert!(!ok);
    assert!(bytes.len() <= 512);
    assert_eq!(value["status"], "incomplete");
}

#[test]
fn new_managed_source_can_be_initialized_by_author_and_frozen_sources_stay_read_only() {
    let p = Project::new();
    fs::remove_file(p.0.join("app.lobo.ids.json")).unwrap();
    fs::write(p.0.join("app.lobo"), "module app; fn main()->I64 {3}").unwrap();
    let (_, discovery, _) = p.call(&["context", "app.lobo"]);
    let base = discovery["base"].as_str().unwrap();
    patch(&p, "module app; fn main()->I64 {4}", None);
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--base",
        base,
        "--patch",
        "edit.json",
        "--out",
        "initialized",
    ]);
    assert!(ok, "{value}");
    assert_eq!(value["checked"], true);
    assert!(!p.0.join("app.lobo.ids.json").exists());
}

#[test]
fn an_inline_id_retarget_is_not_accepted_as_a_valid_edit() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(&p,"module app; use helper {doubled}; fn main(n:I64)->I64 {doubled(n)} identities {module:\"app.module\",main:\"changed.id\",helper.doubled:\"helper.double\"}",None);
    let (ok, value, _) = p.call(&[
        "author",
        "app.lobo",
        "--source",
        "helper.lobo",
        "--base",
        &base,
        "--patch",
        "edit.json",
        "--out",
        "retarget",
    ]);
    assert!(!ok);
    assert_eq!(value["checked"], false);
}

#[test]
fn module_inventory_names_the_entrypoints_and_source_binding_lookup_is_pure() {
    let p = Project::new();
    let (ok, value, _) = p.call(&["context", "app.lobo", "--source", "helper.lobo"]);
    assert!(ok, "{value}");
    let members = value["root"]["members"].as_array().unwrap();
    assert_eq!(value["root"]["static_dependencies"]["declarations"], 2);
    assert!(members
        .iter()
        .any(|m| m["name"] == "main" && m["id"] == "app.main" && m["materialized"] == true));
    let source = lobo_core::SourceFile {
        name: "not-a-file.lobo".into(),
        text: "unparsed".into(),
        identities: Some(std::collections::BTreeMap::from([(
            "module".into(),
            "valid.module".into(),
        )])),
    };
    assert_eq!(
        lobo_core::identities::source_bindings(&source).unwrap().unwrap()["module"],
        "valid.module"
    );
    let mut invalid = source;
    invalid
        .identities
        .as_mut()
        .unwrap()
        .insert("main".into(), "bad id".into());
    assert!(lobo_core::identities::source_bindings(&invalid).is_err());
}

#[test]
fn output_cannot_occupy_an_originals_absent_identity_sidecar_or_lock_slot() {
    let p = Project::new();
    let base = p.context()["base"].as_str().unwrap().to_owned();
    patch(
        &p,
        "module app; use helper {doubled}; fn main(n:I64)->I64 {doubled(n)}",
        None,
    );
    for name in [
        "helper.lobo.ids.json",
        "helper.lobo.ids.json.lock",
        "helper.lobo.ids.json.tmp",
    ] {
        assert!(!p.0.join(name).exists());
        let (ok, value, _) = p.call(&[
            "author",
            "app.lobo",
            "--source",
            "helper.lobo",
            "--base",
            &base,
            "--patch",
            "edit.json",
            "--out",
            name,
        ]);
        assert!(
            !ok,
            "reserved input metadata path must not become an output directory: {value}"
        );
        assert_eq!(value["diagnostic"]["code"], "workflow.output_overlap");
        assert!(!p.0.join(name).exists());
    }
}

#[test]
fn declaration_and_dependency_digests_distinguish_implementation_from_unrelated_changes() {
    let p = Project::new();
    let first = p.context();
    fs::write(p.0.join("helper.lobo"),"module helper; fn doubled(n:I64)->I64 {n+n+1} identities {module:\"helper.module\",doubled:\"helper.double\"}").unwrap();
    let second = p.context();
    assert_eq!(
        first["root"]["checked_content_sha256"],
        second["root"]["checked_content_sha256"]
    );
    assert_ne!(
        first["root"]["static_dependencies"]["sha256"],
        second["root"]["static_dependencies"]["sha256"]
    );
    fs::write(p.0.join("helper.lobo"),"module helper; fn doubled(n:I64)->I64 {n+n+1} fn unrelated()->I64 {7} identities {module:\"helper.module\",doubled:\"helper.double\",unrelated:\"helper.unrelated\"}").unwrap();
    let third = p.context();
    assert_ne!(second["base"], third["base"]);
    assert_eq!(
        second["root"]["static_dependencies"]["sha256"],
        third["root"]["static_dependencies"]["sha256"]
    );
}
