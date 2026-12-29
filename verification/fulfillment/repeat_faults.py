"""Repeat each named failure with the optimized C and LLVM compiler routes."""

import json
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from campaign import (
    COMPILER_PIN,
    FAULTS,
    LOBO,
    SOURCES,
    bundle,
    call,
    check_http,
    digest,
    inputs,
    killed,
    require,
    rows,
    write,
)


def compare(reference, observed):
    require(reference and observed == reference, "different native failure trace")


def repeat(root, out, name, backend):
    file, old, new, test, reason = FAULTS[name]
    prior = root / name
    changed = prior / file
    files = []
    for src in SOURCES:
        if src.name != file:
            files.append(src)
            continue
        require(
            src.read_text().count(old) == 1
            and changed.read_text() == src.read_text().replace(old, new),
            "unexpected fault input",
        )
        ids = src.with_suffix(".lobo.ids.json")
        if ids.exists():
            require(digest(ids) == digest(prior / ids.name), "sidecar drift")
        files.append(changed)
    require(changed in files, "mutation absent")
    folder = out / (name + "-" + backend)
    folder.mkdir()
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "app"
        call(
            [LOBO, "compile", *bundle(files), "--backend", backend, "-o", binary],
            folder / "build.log",
        )
        code, log = check_http(binary, folder, test)
        require(
            killed(code, log, "test_" + test, reason),
            f"{name}/{backend} failed to reproduce",
        )
        compare(rows(prior), rows(folder))
        result = {
            "case": name,
            "backend": backend,
            "binary": digest(binary),
            "candidate": digest(changed),
            "trace": digest(folder / "http.jsonl"),
            "reason": reason,
            "exit": code,
        }
        write(folder / "result.json", result)
        print(name, backend, reason, flush=True)
        return result


def main(root, out):
    source = json.loads((root / "results.json").read_text())
    require(
        source["status"] == "passed"
        and inputs() == source["inputs"]
        and digest(LOBO) == COMPILER_PIN,
        "missing baseline or stale inputs",
    )
    out.mkdir(parents=True)
    with ThreadPoolExecutor(max_workers=4) as pool:
        jobs = [
            pool.submit(repeat, root, out, n, b) for n in FAULTS for b in ("c", "llvm")
        ]
        results = [j.result() for j in jobs]
    require(
        inputs() == source["inputs"] and digest(LOBO) == COMPILER_PIN, "input drift"
    )
    write(out / "results.json", results)


if __name__ == "__main__":
    main(Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve())
