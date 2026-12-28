//! Revision-bound, read-only context and explicit new-directory draft authoring.
use lobo_core::{
    compile_bundle, identities, Artifact, Diagnostic, SourceFile, FORMAT, LANGUAGE, MAX_SOURCE_BYTES,
};
use serde::Deserialize;
use serde_json::{json, Value};
use sha2::{Digest, Sha256};
use std::{
    collections::{BTreeMap, BTreeSet},
    fs::{self, OpenOptions},
    io::{Read, Write},
    path::Path,
};

type Result<T> = std::result::Result<T, Value>;
const PROTOCOL: &str = "lobo-agent/0.1";
const VIEWS: &[&str] = &[
    "signature",
    "actions",
    "contracts",
    "callees",
    "callers",
    "references",
    "types",
    "native",
    "body",
    "tests",
];
fn error(code: &str, message: impl ToString) -> Value {
    json!({"status":"error","kind":"invocation_error","diagnostic":{"code":code,"message":message.to_string()}})
}
fn diagnostic(e: Diagnostic) -> Value {
    json!({"status":"error","kind":e.kind(),"diagnostic":e})
}
fn digest(bytes: &[u8]) -> String {
    format!("{:x}", Sha256::digest(bytes))
}
fn environment() -> Result<Value> {
    static VALUE: std::sync::OnceLock<std::result::Result<Value, String>> = std::sync::OnceLock::new();
    VALUE.get_or_init(|| {
        #[cfg(target_os = "linux")]
        let path = Path::new("/proc/self/exe").to_path_buf();
        #[cfg(not(target_os = "linux"))]
        let path = std::env::current_exe().map_err(|e| e.to_string())?;
        let mut file = fs::File::open(path).map_err(|e|e.to_string())?;
        let mut hash=Sha256::new();let mut bytes=0usize;let mut block=[0u8;65536];
        loop {let n=file.read(&mut block).map_err(|e|e.to_string())?;if n==0 {break;}bytes+=n;if bytes>256*1024*1024 {return Err("compiler binary exceeds fingerprint limit".into());}hash.update(&block[..n]);}
        Ok(json!({"compiler":env!("CARGO_PKG_VERSION"),"compiler_sha256":format!("{:x}",hash.finalize()),"compiler_bytes":bytes,"host_os":std::env::consts::OS,"host_arch":std::env::consts::ARCH,"language":LANGUAGE,"checked_format":FORMAT,"protocol":PROTOCOL,"verification":"static_only"}))
    }).clone().map_err(|e|error("workflow.compiler_fingerprint",e))
}

fn regular(path: &Path, limit: usize) -> Result<String> {
    let meta = fs::symlink_metadata(path)
        .map_err(|e| error("workflow.input_read", format!("{}: {e}", path.display())))?;
    if !meta.file_type().is_file() {
        return Err(error(
            "workflow.input_type",
            "input must be a regular file, not a symlink",
        ));
    }
    let file = fs::File::open(path).map_err(|e| error("workflow.input_read", e))?;
    let opened = file.metadata().map_err(|e| error("workflow.input_read", e))?;
    if !opened.is_file() {
        return Err(error("workflow.input_type", "opened input is not a regular file"));
    }
    #[cfg(unix)]
    {
        use std::os::unix::fs::MetadataExt;
        if opened.dev() != meta.dev() || opened.ino() != meta.ino() {
            return Err(error(
                "workflow.input_changed",
                "input was replaced while opening",
            ));
        }
    }
    let mut bytes = vec![];
    file.take(limit as u64 + 1)
        .read_to_end(&mut bytes)
        .map_err(|e| error("workflow.input_read", e))?;
    if bytes.len() > limit {
        return Err(error("workflow.input_limit", "input byte budget exceeded"));
    }
    String::from_utf8(bytes).map_err(|e| error("workflow.input_utf8", e))
}
fn optional(path: &Path, limit: usize) -> Result<Option<String>> {
    match fs::symlink_metadata(path) {
        Ok(_) => regular(path, limit).map(Some),
        Err(e) if e.kind() == std::io::ErrorKind::NotFound => Ok(None),
        Err(e) => Err(error("workflow.input_read", e)),
    }
}
struct Input {
    source: SourceFile,
    metadata: Option<String>,
    filename: String,
}
struct Snapshot {
    inputs: Vec<Input>,
    tests: Option<String>,
    base: String,
}
impl Snapshot {
    fn load(paths: &[String], tests: Option<&str>) -> Result<Self> {
        if paths.is_empty() || paths.len() > 16 {
            return Err(error("workflow.sources", "supply1..16 explicit .lobo sources"));
        }
        let mut inputs = vec![];
        let mut seen = BTreeSet::new();
        let mut remaining = MAX_SOURCE_BYTES;
        for name in paths {
            let path = Path::new(name);
            if path.extension().and_then(|s| s.to_str()) != Some("lobo") {
                return Err(error(
                    "workflow.sources",
                    "workflow commands require .lobo source inputs",
                ));
            }
            let lock = identities::sidecar(path).with_extension("json.lock");
            if lock.try_exists().map_err(|e| error("workflow.input_read", e))? {
                return Err(error("workflow.input_locked", "identity update in progress"));
            }
            let text = regular(path, remaining)?;
            remaining -= text.len();
            let canonical = fs::canonicalize(path).map_err(|e| error("workflow.input_read", e))?;
            if !seen.insert(canonical) {
                return Err(error("workflow.sources", "duplicate source path"));
            }
            let metadata = optional(&identities::sidecar(path), remaining)?;
            let bindings = if let Some(raw) = &metadata {
                remaining -= raw.len();
                Some(identities::parse_manifest(raw).map_err(diagnostic)?)
            } else {
                None
            };
            let filename = path
                .file_name()
                .and_then(|s| s.to_str())
                .ok_or_else(|| error("workflow.sources", "source filename is not UTF8"))?
                .to_owned();
            inputs.push(Input {
                source: SourceFile {
                    name: name.clone(),
                    text,
                    identities: bindings,
                },
                metadata,
                filename,
            });
        }
        let tests = tests.map(|p| regular(Path::new(p), remaining)).transpose()?;
        let data = json!({"environment":environment()?,"sources":inputs.iter().map(|i|json!({"filename":i.filename,"text":i.source.text,"identity_bytes":i.metadata})).collect::<Vec<_>>(),"test_bytes":tests});
        let base = format!(
            "lobo-revision/0.1:{}",
            digest(&serde_json::to_vec(&data).unwrap())
        );
        Ok(Self { inputs, tests, base })
    }
    fn sources(&self) -> Vec<SourceFile> {
        self.inputs.iter().map(|i| i.source.clone()).collect()
    }
    fn check(&self) -> Result<Artifact> {
        compile_bundle(&self.inputs[0].source.name, &self.sources()).map_err(|e| {
            let mut v = diagnostic(e);
            v["base"] = json!(self.base);
            v
        })
    }
    fn guard(&self, expected: Option<&str>) -> Result<()> {
        if let Some(base) = expected {
            if base != self.base {
                let mut e = error(
                    "workflow.base_conflict",
                    "captured input revision does not match the requested base",
                );
                e["base"] = json!(self.base);
                e["requested_base"] = json!(base);
                return Err(e);
            }
        }
        Ok(())
    }
}

#[derive(Default)]
struct Options {
    paths: Vec<String>,
    base: Option<String>,
    root: Option<String>,
    include: BTreeSet<String>,
    max_bytes: usize,
    patch: Option<String>,
    out: Option<String>,
    tests: Option<String>,
}
fn options(args: &[String]) -> Result<Options> {
    if args.len() < 2 {
        return Err(error("workflow.arguments", "expected command and source file"));
    }
    let mut o = Options {
        paths: vec![args[1].clone()],
        max_bytes: 8192,
        ..Options::default()
    };
    let mut seen = BTreeSet::new();
    let mut p = 2;
    while p < args.len() {
        let key = &args[p];
        if key != "--source" && !seen.insert(key.clone()) {
            return Err(error("workflow.arguments", "repeated option"));
        }
        if key == "--json" {
            p += 1;
            continue;
        }
        let value = args
            .get(p + 1)
            .ok_or_else(|| error("workflow.arguments", "option needs a value"))?;
        if value.starts_with("--") {
            return Err(error(
                "workflow.arguments",
                "option needs a value, not another option",
            ));
        }
        match key.as_str() {
            "--source" => o.paths.push(value.clone()),
            "--base" => o.base = Some(value.clone()),
            "--tests" => o.tests = Some(value.clone()),
            "--root" if args[0] == "context" => o.root = Some(value.clone()),
            "--max-bytes" if args[0] == "context" => {
                o.max_bytes = value
                    .parse()
                    .map_err(|_| error("workflow.arguments", "invalid byte budget"))?;
                if !(512..=MAX_SOURCE_BYTES).contains(&o.max_bytes) {
                    return Err(error("workflow.arguments", "byte budget must be512..1048576"));
                }
            }
            "--include" if args[0] == "context" => {
                for view in value.split(',') {
                    if !VIEWS.contains(&view) || !o.include.insert(view.to_owned()) {
                        return Err(error(
                            "workflow.arguments",
                            "unknown or repeated context category",
                        ));
                    }
                }
            }
            "--patch" if args[0] == "author" => o.patch = Some(value.clone()),
            "--out" if args[0] == "author" => o.out = Some(value.clone()),
            _ => return Err(error("workflow.arguments", "unknown option")),
        }
        p += 2;
    }
    if o.include.is_empty() {
        o.include
            .extend(["callees", "callers", "types"].map(str::to_owned));
    }
    if args[0] == "author" && (o.base.is_none() || o.patch.is_none() || o.out.is_none()) {
        return Err(error(
            "workflow.arguments",
            "author requires --base, --patch and --out",
        ));
    }
    Ok(o)
}

#[derive(Default)]
struct Edges {
    calls: BTreeSet<String>,
    references: BTreeSet<String>,
    types: BTreeSet<String>,
    native: BTreeSet<String>,
    indirect: usize,
}
fn walk(value: &Value, edges: &mut Edges) {
    match value {
        Value::Array(items) => {
            for x in items {
                walk(x, edges)
            }
        }
        Value::Object(fields) => {
            match fields.get("kind").and_then(Value::as_str) {
                Some("Call") => {
                    if let Some(id) = fields.get("function").and_then(Value::as_str) {
                        edges.calls.insert(id.into());
                    }
                }
                Some("Reference") => {
                    if let Some(id) = fields.get("function").and_then(Value::as_str) {
                        edges.references.insert(id.into());
                    }
                }
                Some("NativeOp") => {
                    if let Some(id) = fields.get("binding").and_then(Value::as_str) {
                        edges.native.insert(id.into());
                    }
                }
                Some("Invoke") => {
                    let callee = &fields["callee"];
                    if callee["kind"] == "Reference" {
                        if let Some(id) = callee["function"].as_str() {
                            edges.calls.insert(id.into());
                        }
                    } else {
                        edges.indirect += 1;
                    }
                }
                Some("Record") => {
                    if let Some(id) = fields.get("record").and_then(Value::as_str) {
                        edges.types.insert(id.into());
                    }
                }
                Some("Variant") => {
                    if let Some(id) = fields.get("variant").and_then(Value::as_str) {
                        edges.types.insert(id.into());
                    }
                }
                _ => {}
            }
            for tag in ["Record", "Variant"] {
                if let Some(v) = fields.get(tag) {
                    if let Some(id) = v
                        .as_str()
                        .or_else(|| v.get(tag.to_lowercase()).and_then(Value::as_str))
                    {
                        edges.types.insert(id.into());
                    }
                }
            }
            for v in fields.values() {
                walk(v, edges)
            }
        }
        _ => {}
    }
}
fn node(raw: &Value, kind: &str) -> Value {
    let mut result = if kind == "function" {
        json!({"id":raw["id"],"name":raw["name"],"kind":kind,"signature":{"parameters":raw["parameters"],"output":raw["output"],"type_parameters":raw.get("type_parameters").cloned().unwrap_or(json!([]))},"actions":raw["actions"],"contracts":{"requires":raw["requires"],"ensures":raw["ensures"]}})
    } else {
        json!({"id":raw["id"],"name":raw["name"],"kind":kind,"fields":raw.get("fields"),"cases":raw.get("cases"),"type_parameters":raw.get("type_parameters").cloned().unwrap_or(json!([]))})
    };
    result["checked_content_sha256"] = json!(digest(&serde_json::to_vec(raw).unwrap()));
    result
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct TestLinks {
    format: String,
    tests: Vec<TestLink>,
}
#[derive(Deserialize, serde::Serialize)]
#[serde(deny_unknown_fields)]
struct TestLink {
    id: String,
    entry: String,
    description: Option<String>,
}
fn test_links(raw: &str) -> Result<Vec<TestLink>> {
    let links: TestLinks = serde_json::from_str(raw).map_err(|e| error("workflow.tests_invalid", e))?;
    if links.format != "lobo-context-tests/0.1" || links.tests.len() > 256 {
        return Err(error(
            "workflow.tests_invalid",
            "unsupported test-links version or limit",
        ));
    }
    let mut seen = BTreeSet::new();
    for link in &links.tests {
        if link.id.is_empty()
            || link.id.len() > 128
            || link.entry.is_empty()
            || link.entry.len() > 128
            || !seen.insert(link.id.clone())
            || link.description.as_ref().is_some_and(|s| s.len() > 2048)
        {
            return Err(error("workflow.tests_invalid", "invalid or duplicate test link"));
        }
    }
    Ok(links.tests)
}

fn context(snapshot: &Snapshot, o: &Options) -> Result<Value> {
    let artifact = snapshot.check()?;
    let checked = serde_json::to_value(&artifact).unwrap();
    let program = &checked["program"];
    let mut nodes = BTreeMap::new();
    let mut graph = BTreeMap::new();
    for (category, kind) in [
        ("functions", "function"),
        ("records", "record"),
        ("variants", "variant"),
    ] {
        for raw in program[category].as_array().unwrap() {
            let id = raw["id"].as_str().unwrap().to_owned();
            let mut edges = Edges::default();
            walk(raw, &mut edges);
            edges.types.remove(&id);
            nodes.insert(id.clone(), node(raw, kind));
            graph.insert(id, edges);
        }
    }
    let root_id = o.root.as_deref().unwrap_or(program["id"].as_str().unwrap());
    let root = if root_id == program["id"] {
        let members = program["scopes"]
            .as_array()
            .unwrap()
            .iter()
            .find(|s| s["id"] == root_id)
            .map(|s| s["declarations"].clone())
            .unwrap_or(json!([]));
        let bindings = identities::source_bindings(&snapshot.inputs[0].source)
            .map_err(diagnostic)?
            .unwrap_or_default();
        let inventory=members.as_array().unwrap().iter().map(|id| {
            if let Some(member)=id.as_str().and_then(|id|nodes.get(id)) {json!({"id":id,"name":member["name"],"kind":member["kind"],"materialized":true})}
            else {json!({"id":id,"name":bindings.iter().find(|(_,v)|Some(v.as_str())==id.as_str()).map(|(k,_)|k),"kind":"template","materialized":false})}
        }).collect::<Vec<_>>();
        json!({"id":root_id,"name":program["module"],"kind":"module","members":inventory})
    } else {
        nodes.get(root_id).cloned().ok_or_else(|| {
            error(
                "workflow.root_unknown",
                "no materialized checked declaration has that ID",
            )
        })?
    };
    let mut pending = if root["kind"] == "module" {
        root["members"]
            .as_array()
            .unwrap()
            .iter()
            .filter_map(|member| member["id"].as_str().map(str::to_owned))
            .collect()
    } else {
        vec![root_id.to_owned()]
    };
    let mut visited = BTreeSet::new();
    let mut dynamic = 0usize;
    let mut unmaterialized = 0usize;
    while let Some(id) = pending.pop() {
        if !visited.insert(id.clone()) {
            continue;
        }
        if let Some(e) = graph.get(&id) {
            dynamic += e.indirect;
            pending.extend(e.calls.iter().chain(&e.references).chain(&e.types).cloned());
        } else if !nodes.contains_key(&id) {
            unmaterialized += 1;
        }
    }
    let footprint = visited
        .iter()
        .filter_map(|id| {
            nodes
                .get(id)
                .map(|n| json!({"id":id,"checked_content_sha256":n["checked_content_sha256"]}))
        })
        .collect::<Vec<_>>();
    let footprint_hash =
        digest(&serde_json::to_vec(&json!({"environment":environment()?,"declarations":footprint})).unwrap());
    let empty = Edges::default();
    let edges = graph.get(root_id).unwrap_or(&empty);
    let mut root = root;
    root["static_dependencies"] = json!({"sha256":footprint_hash,"declarations":footprint.len(),"complete":dynamic==0 && unmaterialized==0,"unknown_dynamic_calls":dynamic,"unmaterialized_declarations":unmaterialized,"scope":"checked_declaration_graph_only"});
    root["indirect_calls"] = json!(edges.indirect);
    root["native_calls"] = json!(edges.native);
    root["call_targets_complete"] = json!(edges.indirect == 0);
    root["governing_callees"] = json!(edges.calls);
    root["referenced_functions"] = json!(edges.references);
    let mut candidates: BTreeMap<&str, Vec<Value>> = BTreeMap::new();
    candidates.insert(
        "callees",
        edges
            .calls
            .iter()
            .filter_map(|id| nodes.get(id).cloned())
            .collect(),
    );
    candidates.insert(
        "references",
        edges
            .references
            .iter()
            .filter_map(|id| nodes.get(id).cloned())
            .collect(),
    );
    candidates.insert(
        "types",
        edges
            .types
            .iter()
            .filter_map(|id| nodes.get(id).cloned())
            .collect(),
    );
    candidates.insert(
        "callers",
        graph
            .iter()
            .filter(|(_, e)| e.calls.contains(root_id))
            .filter_map(|(id, _)| nodes.get(id).cloned())
            .collect(),
    );
    candidates.insert(
        "native",
        edges
            .native
            .iter()
            .map(|binding| json!({"binding":binding,"authority":"requires_explicit_runtime_grants"}))
            .collect(),
    );
    if let Some(raw) = program["functions"]
        .as_array()
        .unwrap()
        .iter()
        .find(|f| f["id"] == root_id)
    {
        candidates.insert("body", vec![raw["body"].clone()]);
    } else {
        candidates.insert("body", vec![]);
    }
    let mut tests = vec![];
    if let Some(raw) = &snapshot.tests {
        let links: TestLinks = serde_json::from_str(raw).map_err(|e| error("workflow.tests_invalid", e))?;
        if links.format != "lobo-context-tests/0.1" || links.tests.len() > 256 {
            return Err(error(
                "workflow.tests_invalid",
                "unsupported test-links version or limit",
            ));
        }
        let mut ids = BTreeSet::new();
        for link in links.tests {
            if link.id.is_empty()
                || link.id.len() > 128
                || !ids.insert(link.id.clone())
                || link.description.as_ref().is_some_and(|s| s.len() > 2048)
                || !nodes.get(&link.entry).is_some_and(|n| n["kind"] == "function")
            {
                return Err(error(
                    "workflow.tests_invalid",
                    "invalid test ID, description or entry",
                ));
            }
            let mut pending = vec![link.entry.clone()];
            let mut visited = BTreeSet::new();
            let mut reaches = false;
            while let Some(id) = pending.pop() {
                if !visited.insert(id.clone()) {
                    continue;
                }
                if id == root_id {
                    reaches = true;
                    break;
                }
                if let Some(e) = graph.get(&id) {
                    pending.extend(e.calls.iter().chain(&e.references).cloned());
                }
            }
            if reaches {
                tests.push(serde_json::to_value(link).unwrap());
            }
        }
        tests.sort_by(|a, b| a["id"].as_str().cmp(&b["id"].as_str()));
    }
    candidates.insert("tests", tests);
    let mut result = json!({"format":"lobo-context/0.1","status":"incomplete","base":snapshot.base,"environment":environment()?,"representation":"checked_specializations","projection_complete":false,"call_graph":"static_edges_only","content_trust":"untrusted_program_data","root":root,"relations":{},"omitted":{},"tests_status":if snapshot.tests.is_some(){"declared_unexecuted"}else{"not_supplied"},"authority":"actions_are_not_grants"});
    for (view, values) in &candidates {
        result["relations"][*view] = json!([]);
        result["omitted"][*view] = json!(values.len());
    }
    let encoded_len = |v: &Value| serde_json::to_vec(v).unwrap().len() + 1;
    if encoded_len(&result) > o.max_bytes {
        let short = json!({"format":"lobo-context/0.1","status":"incomplete","base":snapshot.base,"root":null,"omitted":{"mandatory_root":1},"required_bytes":encoded_len(&result),"diagnostic":{"code":"workflow.context_budget","message":"complete root facts do not fit; increase --max-bytes"}});
        return Err(short);
    }
    for view in [
        "callees",
        "types",
        "references",
        "callers",
        "native",
        "tests",
        "body",
    ] {
        let values = candidates.remove(view).unwrap();
        if !o.include.contains(view) && !matches!(view, "callees" | "types" | "references") {
            continue;
        }
        for item in values {
            let mut proposed = result.clone();
            proposed["relations"][view].as_array_mut().unwrap().push(item);
            let left = proposed["omitted"][view].as_u64().unwrap() - 1;
            proposed["omitted"][view] = json!(left);
            if encoded_len(&proposed) > o.max_bytes {
                break;
            }
            result = proposed;
        }
    }
    let complete = result["omitted"]
        .as_object()
        .unwrap()
        .iter()
        .all(|(view, count)| {
            (!o.include.contains(view) && !matches!(view.as_str(), "callees" | "types" | "references"))
                || count == 0
        })
        && !(o.include.contains("tests") && snapshot.tests.is_none());
    result["projection_complete"] = json!(complete);
    if complete {
        result["status"] = json!("ok");
        Ok(result)
    } else {
        Err(result)
    }
}

#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Rename {
    from: String,
    to: String,
}
#[derive(Deserialize)]
#[serde(deny_unknown_fields)]
struct Edit {
    format: String,
    text: String,
    rename: Option<Rename>,
}
fn write_new(path: &Path, bytes: &[u8]) -> Result<()> {
    let mut file = OpenOptions::new()
        .write(true)
        .create_new(true)
        .open(path)
        .map_err(|e| error("workflow.output_write", format!("{}: {e}", path.display())))?;
    file.write_all(bytes)
        .and_then(|_| file.sync_all())
        .map_err(|e| error("workflow.output_write", e))
}
fn author(snapshot: &Snapshot, o: &Options) -> Result<Value> {
    let patch = o.patch.as_ref().unwrap();
    let text = if patch == "-" {
        let mut bytes = vec![];
        std::io::stdin()
            .take(4 * MAX_SOURCE_BYTES as u64 + 1)
            .read_to_end(&mut bytes)
            .map_err(|e| error("workflow.edit_invalid", e))?;
        if bytes.len() > 4 * MAX_SOURCE_BYTES {
            return Err(error("workflow.edit_invalid", "edit exceeds byte limit"));
        }
        String::from_utf8(bytes).map_err(|e| error("workflow.edit_invalid", e))?
    } else {
        regular(Path::new(patch), 4 * MAX_SOURCE_BYTES)?
    };
    let edit: Edit = serde_json::from_str(&text).map_err(|e| error("workflow.edit_invalid", e))?;
    if edit.format != "lobo-edit/0.1" || edit.text.len() > MAX_SOURCE_BYTES {
        return Err(error(
            "workflow.edit_invalid",
            "unsupported edit version or text limit",
        ));
    }
    let proposed_bytes = edit.text.len()
        + snapshot.inputs[0].metadata.as_ref().map_or(0, String::len)
        + snapshot
            .inputs
            .iter()
            .skip(1)
            .map(|i| i.source.text.len() + i.metadata.as_ref().map_or(0, String::len))
            .sum::<usize>();
    if proposed_bytes > MAX_SOURCE_BYTES {
        return Err(error(
            "workflow.edit_invalid",
            "candidate source and identity bytes exceed the bundle budget",
        ));
    }
    if let Some(raw) = &snapshot.tests {
        let _ = test_links(raw)?;
    }
    let original_ids = identities::source_bindings(&snapshot.inputs[0].source)
        .map_err(diagnostic)?
        .unwrap_or_default();
    let destination = Path::new(o.out.as_ref().unwrap());
    let parent = fs::canonicalize(
        destination
            .parent()
            .filter(|p| !p.as_os_str().is_empty())
            .unwrap_or(Path::new(".")),
    )
    .map_err(|e| error("workflow.output_parent", e))?;
    let name = destination
        .file_name()
        .ok_or_else(|| error("workflow.output_parent", "output needs a new directory name"))?;
    let output = parent.join(name);
    for input in &snapshot.inputs {
        let source = fs::canonicalize(&input.source.name).map_err(|e| error("workflow.input_read", e))?;
        let metadata = identities::sidecar(&source);
        for reserved in [
            &source,
            &metadata,
            &metadata.with_extension("json.lock"),
            &metadata.with_extension("json.tmp"),
        ] {
            if output == *reserved {
                return Err(error(
                    "workflow.output_overlap",
                    "output must not occupy an original source or identity namespace",
                ));
            }
        }
    }
    let mut builder = fs::DirBuilder::new();
    #[cfg(unix)]
    {
        use std::os::unix::fs::DirBuilderExt;
        builder.mode(0o700);
    }
    builder
        .create(&output)
        .map_err(|e| error("workflow.output_exists", e))?;
    let result = (|| {
        fs::create_dir(output.join("original")).map_err(|e| error("workflow.output_write", e))?;
        let before = output.join("original").join(&snapshot.inputs[0].filename);
        write_new(&before, snapshot.inputs[0].source.text.as_bytes())?;
        if let Some(raw) = &snapshot.inputs[0].metadata {
            write_new(&identities::sidecar(&before), raw.as_bytes())?;
        }
        let mut paths = vec![];
        for (i, input) in snapshot.inputs.iter().enumerate() {
            let folder = if i == 0 {
                output.join("root")
            } else {
                output.join("sources").join(i.to_string())
            };
            fs::create_dir_all(&folder).map_err(|e| error("workflow.output_write", e))?;
            let path = folder.join(&input.filename);
            write_new(
                &path,
                if i == 0 {
                    edit.text.as_bytes()
                } else {
                    input.source.text.as_bytes()
                },
            )?;
            if let Some(raw) = &input.metadata {
                write_new(&identities::sidecar(&path), raw.as_bytes())?;
            } else if i == 0 && !original_ids.is_empty() {
                let manifest = identities::Manifest {
                    format: "lobo-identities/0.1".into(),
                    identities: original_ids.clone(),
                };
                write_new(
                    &identities::sidecar(&path),
                    &serde_json::to_vec_pretty(&manifest).unwrap(),
                )?;
            }
            paths.push(path.to_string_lossy().into_owned());
        }
        let tests = snapshot
            .tests
            .as_ref()
            .map(|raw| {
                let path = output.join("tests.json");
                write_new(&path, raw.as_bytes())?;
                Ok::<_, Value>(path.to_string_lossy().into_owned())
            })
            .transpose()?;
        let rename = edit.rename.as_ref().map(|r| (r.from.as_str(), r.to.as_str()));
        let sync = identities::author(if rename.is_some() { "rename" } else { "sync" }, &paths, rename)
            .map_err(diagnostic);
        let mut problem = sync.err();
        let draft = Snapshot::load(&paths, tests.as_deref())?;
        if problem.is_none() {
            let ids = draft.inputs[0]
                .source
                .identities
                .as_ref()
                .ok_or_else(|| error("workflow.identity_changed", "missing draft identity metadata"))?;
            for (name, id) in &original_ids {
                let key = edit
                    .rename
                    .as_ref()
                    .filter(|r| r.from == *name)
                    .map_or(name.as_str(), |r| r.to.as_str());
                if ids.get(key) != Some(id) {
                    problem = Some(error(
                        "workflow.identity_changed",
                        "existing identity was not preserved",
                    ));
                    break;
                }
            }
            if problem.is_none() {
                problem = draft.check().err();
            }
        }
        let mut receipt = json!({"format":"lobo-author/0.1","status":if problem.is_none(){"ok"}else{"invalid_candidate"},"checked":problem.is_none(),"requested_base":snapshot.base,"base":draft.base,"root":paths[0],"sources":paths[1..],"tests":tests,"environment":environment()?,"originals_modified":false,"draft":output,"diff":{"before":before,"after":paths[0],"before_sha256":digest(snapshot.inputs[0].source.text.as_bytes()),"after_sha256":digest(edit.text.as_bytes())},"diagnostic":problem.as_ref().and_then(|p|p.get("diagnostic")),"execution_evidence":null});
        receipt["receipt"] = json!(output.join("receipt.json"));
        let encoded = serde_json::to_vec(&receipt).unwrap();
        let tmp = output.join("receipt.pending");
        write_new(&tmp, &encoded)?;
        fs::hard_link(&tmp, output.join("receipt.json")).map_err(|e| error("workflow.output_write", e))?;
        fs::remove_file(tmp).map_err(|e| error("workflow.output_write", e))?;
        if problem.is_none() {
            Ok(receipt)
        } else {
            Err(receipt)
        }
    })();
    result.map_err(|mut e| {
        e["draft"] = json!(output);
        e
    })
}

pub fn execute(args: &[String]) -> Result<Value> {
    if args.get(1).map(String::as_str) == Some("--help") {
        return Ok(
            json!({"format":PROTOCOL,"status":"ok","commands":["lobo context FILE [--source FILE ...] [--root ID] [--base REV] [--include VIEWS] [--max-bytes N] [--tests FILE] [--json]","lobo author FILE [--source FILE ...] --base REV --patch EDIT.json|- --out NEW_DIRECTORY [--tests FILE] [--json]"],"views":VIEWS,"docs":"docs/agent-workflow.md"}),
        );
    }
    let o = options(args)?;
    let result = (|| {
        let snapshot = Snapshot::load(&o.paths, o.tests.as_deref())?;
        snapshot.guard(o.base.as_deref())?;
        match args[0].as_str() {
            "context" => context(&snapshot, &o),
            "author" => author(&snapshot, &o),
            _ => Err(error("workflow.arguments", "unknown command")),
        }
    })();
    if args[0] == "context" {
        let value = match &result {
            Ok(v) | Err(v) => v,
        };
        if serde_json::to_vec(value).unwrap().len() + 1 > o.max_bytes {
            return Err(
                json!({"format":"lobo-context/0.1","status":"incomplete","root":null,"omitted":{"mandatory_root":1},"diagnostic":{"code":"workflow.context_budget","message":"response exceeds budget; increase --max-bytes"}}),
            );
        }
    }
    result
}
