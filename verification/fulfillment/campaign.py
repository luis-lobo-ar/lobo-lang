"""Run the frozen verifier and compare its graph with a native HTTP/SQLite implementation."""

import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PREVIEW = HERE.parent / "behavior"
LOBO = Path(os.environ.get("LOBO_COMPILER", ROOT / "dist/lobo-1.11.3/lobo")).resolve()
COMPILER_PIN = "38605748ea28691e28c9e696d30569c0575c0c4b51d543fb98d715b42ea1d7f8"
POLICY_PIN = "06e98e62c298c17431720e57c6791e2c44afe56e9b3dfee514fc04a900b6d7a9"
SOURCES = [ROOT / s for s in json.loads((HERE / "sources.json").read_text())]
# One source edit, one specific black-box rejection. No test or policy edits.
FAULTS = {
    "skip_shipment": (
        "order.lobo",
        "{ Shipped }",
        "{ Delivered }",
        "paid_shipping",
        "response projection mismatch",
    ),
    "wrong_event": (
        "controller.lobo",
        "Apply(Pay)",
        "Apply(Cancel)",
        "paid_shipping",
        "response projection mismatch",
    ),
    "wrong_version": (
        "storage.lobo",
        "current.version + 1",
        "current.version",
        "paid_shipping",
        "response projection mismatch",
    ),
    "cross_order": (
        "storage.lobo",
        "version=version+1 WHERE id=?1",
        "version=version+1 WHERE id>=?1",
        "isolation",
        "persisted order mismatch",
    ),
    "no_history": (
        "storage.lobo",
        "SELECT id,version,state FROM orders WHERE id=?1",
        "SELECT id,version,state FROM orders WHERE id=?1 AND version=0",
        "paid_shipping",
        "audit history mismatch",
    ),
    "commit_on_error": (
        "storage.lobo",
        "try rollback(db); Err(error)",
        "try commit(db); Err(error)",
        "audit_write_failure_rolls_back",
        "persisted order mismatch",
    ),
    "duplicate_write": (
        "storage.lobo",
        "if next == current.state",
        "if false",
        "restart_and_retry",
        "HTTP status mismatch",
    ),
    "destructive_setup": (
        "storage.lobo",
        "commit(db)\n}",
        'try execute(db, "DELETE FROM orders", no_params());\n  commit(db)\n}',
        "restart_and_retry",
        "persisted order mismatch",
    ),
}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(f):
    return hashlib.sha256(f.read_bytes()).hexdigest()


def write(path, data):
    path.write_text(json.dumps(data, indent=2, sort_keys=True) + "\n")


def killed(code, log, test, reason):
    return (
        code == 1
        and f"FAIL: {test} " in log
        and "FAILED (failures=1)" in log
        and "ERROR:" not in log
        and "AssertionError:" in log
        and reason in log.split("AssertionError:", 1)[1]
    )


def compare_pairs(graph, rows):
    actual = [r for r in rows if "pair" in r]
    observed = {tuple(r["pair"]): r["observed"] for r in actual}
    expected = {(r["state"], r["event"]): r["target"] for r in graph["edges"]}
    require(
        len(actual) == len(observed) == len(graph["edges"]) > 0
        and observed == expected
        and all(r["target"] == r["expected"] for r in graph["edges"]),
        "missing, duplicate or divergent SQLite observations",
    )
    return len(actual)


def call(cmd, log, env=None, expected=0):
    result = subprocess.run(
        cmd, cwd=ROOT, env=env, check=False, capture_output=True, text=True, timeout=240
    )
    text = result.stdout + result.stderr
    log.write_text(text)
    if expected is not None:
        require(
            result.returncode == expected,
            f"unexpected exit {result.returncode}, see {log}",
        )
    return result.returncode, text


def proof(source, folder, broken=False):
    call(
        [
            PREVIEW / "lobo-verify",
            "verify",
            source,
            PREVIEW / "order.policy.json",
            "--policy-sha256",
            POLICY_PIN,
            "--out",
            folder / "proof",
        ],
        folder / "verify.log",
        env=dict(os.environ, LOBO_COMPILER=str(LOBO)),
        expected=int(broken),
    )
    report = json.loads((folder / "proof/report.json").read_text())
    expected = (
        ("violated", "unproven", "violated")
        if broken
        else ("passed", "proved", "exhausted")
    )
    require(
        (report["status"], report["lean"], report["tlc"]) == expected,
        "formal verdict mismatch",
    )
    if broken:
        trace = report["violations"][0]
        require(
            trace["rule"] == "paid_shipping" and trace["events"] == ["Pay", "Ship"],
            "wrong formal failure",
        )
        call(
            [
                PREVIEW / "lobo-verify",
                "replay",
                source,
                PREVIEW / "order.policy.json",
                "--trace",
                folder / "proof/failure.json",
                "--out",
                folder / "replay",
            ],
            folder / "replay.log",
            env=dict(os.environ, LOBO_COMPILER=str(LOBO)),
            expected=1,
        )
        replay = json.loads((folder / "replay/report.json").read_text())
        require(
            replay.get("observed") == ["Pending", "Paid", "Delivered"],
            "native replay failed",
        )
    return folder / "proof"


def bundle(files):
    return [files[0], *[x for f in files[1:] for x in ("--source", f)]]


def check_link(files, folder, model):
    """Require exact equality of the checked functions and nominal variants used by the proof."""
    call(
        [
            PREVIEW / "lobo-verify",
            "inspect",
            *bundle(files),
            "--out",
            folder / "inspect",
        ],
        folder / "inspect.log",
        env=dict(os.environ, LOBO_COMPILER=str(LOBO)),
    )
    checked = json.loads((folder / "inspect/input.loboc").read_text())["program"]
    standalone = json.loads((model / "input.loboc").read_text())["program"]
    for kind in ("functions", "variants"):
        by_id = {node["id"]: node for node in checked[kind]}
        for node in standalone[kind]:
            require(node == by_id[node["id"]], "model differs in bundle: " + node["id"])
    ctx = json.loads((folder / "inspect/context.json").read_text())
    require(
        {"shop.initial", "shop.step"} <= set(ctx["fulfillment.change"]["calls"]),
        "storage must call the model",
    )
    return digest(folder / "inspect/input.loboc")


def check_http(binary, folder, test=None):
    logfile = folder / "http.jsonl"
    cmd = [sys.executable, "-B", HERE / "test_service.py"]
    if test:
        cmd.append("Orders.test_" + test)
    return call(
        cmd,
        folder / "tests.log",
        dict(os.environ, FULFILLMENT=str(binary), ORDER_LOG=str(logfile)),
        expected=None if test else 0,
    )


def rows(folder):
    return [
        json.loads(line) for line in (folder / "http.jsonl").read_text().splitlines()
    ]


def baseline(folder, model, backend):
    folder.mkdir()
    binary = folder / "order-api"
    call(
        [LOBO, "compile", *bundle(SOURCES), "--backend", backend, "-o", binary],
        folder / "build.log",
    )
    _, log = check_http(binary, folder)
    require("Ran 11 tests" in log and log.strip().endswith("OK"), "incomplete baseline")
    data = rows(folder)
    pairs = compare_pairs(json.loads((model / "graph.json").read_text()), data)
    counts = {
        "pairs": pairs,
        "requests": sum(r.get("completed", 0) for r in data),
        "replies": sum("status" in r for r in data),
        "storage_checks": sum("rows" in r for r in data),
    }
    require(
        counts == {"pairs": 30, "requests": 157, "replies": 156, "storage_checks": 180},
        f"wrong acceptance coverage {counts}",
    )
    return dict(**counts, sha256=digest(binary), bytes=binary.stat().st_size)


def mutant(name, folder, original):
    filename, old, new, test, reason = FAULTS[name]
    folder.mkdir()
    files = SOURCES.copy()
    index = next(i for i, f in enumerate(files) if f.name == filename)
    src = files[index]
    text = src.read_text()
    require(text.count(old) == 1, "ambiguous mutation " + name)
    changed = folder / filename
    changed.write_text(text.replace(old, new))
    ids = src.with_suffix(".lobo.ids.json")
    if ids.exists():
        shutil.copyfile(ids, folder / ids.name)
    files[index] = changed
    model = proof(changed, folder, True) if filename == "order.lobo" else original
    checked = check_link(files, folder, model)
    with tempfile.TemporaryDirectory() as tmp:
        c = Path(tmp) / "program.c"
        binary = Path(tmp) / "order-api"
        call(
            [LOBO, "compile", *bundle(files), "--emit", "c", "-o", c],
            folder / "emit.log",
        )
        call(["clang", "-std=c11", "-O0", c, "-o", binary], folder / "build.log")
        code, log = check_http(binary, folder, test)
        result = {
            "target": filename,
            "old": old,
            "new": new,
            "test": test,
            "reason": reason,
            "checked": checked,
            "candidate": digest(changed),
            "binary": digest(binary),
            "exit": code,
            "domain": "rejected" if model != original else "unchanged",
            "rejected": killed(code, log, "test_" + test, reason),
        }
        write(folder / "result.json", result)
        require(result["rejected"], f"{name} survived or failed for another reason")
        return result


def inputs():
    files = [
        *SOURCES,
        HERE / "test_service.py",
        HERE / "sources.json",
        HERE / "campaign.py",
        PREVIEW / "order.policy.json",
        PREVIEW / "lobo-verify",
        PREVIEW / "explorer.html.in",
        *PREVIEW.glob("*.py"),
    ]
    files.extend(
        f.with_suffix(".lobo.ids.json")
        for f in SOURCES
        if f.with_suffix(".lobo.ids.json").exists()
    )
    return {str(f.relative_to(ROOT)): digest(f) for f in files}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    out = parser.parse_args().output.resolve()
    out.mkdir(parents=True)
    require(digest(LOBO) == COMPILER_PIN, "wrong frozen compiler")
    require(
        json.loads((HERE / "Fulfillment.code-workspace").read_text())["settings"][
            "lobo.sourceFiles"
        ]
        == [str(f.relative_to(ROOT)) for f in SOURCES],
        "editor source mismatch",
    )
    report = {
        "format": "lobo.fulfillment/1",
        "compiler": digest(LOBO),
        "inputs": inputs(),
        "baselines": {},
        "mutants": {},
        "status": "incomplete",
    }
    write(out / "results.json", report)
    model = proof(PREVIEW / "order.lobo", out)
    report["bundle"] = check_link(SOURCES, out, model)
    for backend in ("c", "llvm"):
        report["baselines"][backend] = baseline(out / backend, model, backend)
        write(out / "results.json", report)
        print(backend, report["baselines"][backend], flush=True)
    require(rows(out / "c") == rows(out / "llvm"), "native backend traces diverged")
    for name in FAULTS:
        report["mutants"][name] = mutant(name, out / name, model)
        print(name, "rejected", flush=True)
        write(out / "results.json", report)
    require(
        inputs() == report["inputs"] and digest(LOBO) == COMPILER_PIN,
        "inputs changed during campaign",
    )
    report["status"] = "passed"
    write(out / "results.json", report)


if __name__ == "__main__":
    main()
