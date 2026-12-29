"""Reduce private first-attempt logs and replay defective checks after scoring."""

import json
import shutil
import sys

import analysis as a
import trial as t
from trial import b

sys.path.insert(0, str(t.PREVIOUS))
import report as previous

sys.path.pop(0)


def copy_checked(src, dest, files):
    dest.mkdir(exist_ok=True, parents=True)
    for name in files:
        if (src / name).is_file():
            shutil.copyfile(src / name, dest / name)
            b.require(b.digest(dest / name) == b.digest(src / name), "copy drift")


def signed_report(proof):
    r = b.load(proof / "report.json")
    for name, sha in r["artifacts"].items():
        b.require(b.digest(proof / name) == sha, str(proof / name))
    return r


def check_draft(d, arm, draft, feedback, dest, replays):
    proof = draft / "proof"
    result = {"feedback": feedback, "shown": False, "errors": None}
    if not (proof / "graph.json").is_file():
        b.require("samples" not in feedback, "samples without a checked draft")
        return result
    r = signed_report(proof)
    b.require(
        r["inputs"]["input.lobo"] == b.digest(draft.with_suffix(".lobo"))
        and b.load(proof / "policy.json") == b.policy(d),
        "stale draft",
    )
    graph = b.load(proof / "graph.json")
    expected = b.expected(d)
    actual = {(e["state"], e["event"]): e["target"] for e in graph["edges"]}
    b.require(
        set(actual) == set(expected) - {(None, None)}
        and len(actual) == len(graph["edges"]),
        "incomplete graph",
    )
    result["errors"] = sum(actual[k] != expected[k] for k in actual)
    result["wrong_pairs"] = [
        {"state": s, "event": e, "got": v, "expected": expected[s, e]}
        for (s, e), v in actual.items()
        if v != expected[s, e]
    ]
    result["draft"] = b.digest(proof / "input.lobo")
    result["base"] = r["base"]
    witness = None
    if (proof / "failure.json").is_file():
        if not replays.exists():
            previous.replay(draft, replays)
        receipt = signed_report(replays)
        b.require(
            receipt["base"] == r["base"] and receipt["status"] == "reproduced",
            "stale replay",
        )
        c = b.load(replays / "c.json")
        b.require(c == b.load(replays / "llvm.json"), "backend disagreement")
        witness = b.load(proof / "failure.json")
        b.require(witness.pop("base") == r["base"], "stale witness")
        a.validate_trace(d, witness, c)
        result["replay"] = {"witness": witness, "observed": [x["observed"] for x in c]}
        copy_checked(
            replays, dest, ["c.json", "llvm.json", "report.json", "failure.json"]
        )
    if "samples" in feedback:
        a.verify_samples(d, feedback["samples"])
        b.require(
            all(
                x["got"] == actual[x["state"], x["event"]] for x in feedback["samples"]
            ),
            "wrong sample",
        )
        result["sample_passes"] = sum(x["ok"] for x in feedback["samples"])
        result["shown"] = a.disclosure(arm, feedback, witness)
        if arm == "graph":
            edges = {s: {} for s in d["states"]}
            for (s, e), v in actual.items():
                if s != v:
                    edges[s][e] = v
            b.require(feedback["graph"] == edges, "wrong graph delivered")
    return result


def review(index, dest):
    assigned = t.schedule()[index]
    folder = t.PRIVATE / "scored" / f"{index:02}"
    row = {**assigned, **b.load(folder / "result.json")}
    row["index"] = index
    copy_checked(folder, dest, ["candidate.lobo", "result.json"])
    if "candidate" not in row:
        b.require(not row["accepted"], "missing candidate")
        return row
    src = folder / "candidate.lobo"
    b.require(b.digest(src) == row["candidate"], "candidate drift")
    reg = t.REG / row["task"]
    b.require(
        (folder / "prompt.txt").read_bytes()
        == (reg / (row["arm"] + ".txt")).read_bytes(),
        "wrong prompt",
    )
    events = [
        json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()
    ]
    requests = b.load(folder / "checks.json")
    b.require(len(requests) == row["checks"], "count mismatch")
    row.update(a.activity(events, row, requests))
    row["audit"] = previous.audit(
        [x["item"] for x in events if x["type"] == "item.completed"]
    )
    row["tokens"] = t.tokens(row)
    row["drafts"] = []
    d = t.tasks()[row["task"]]
    for i, req in enumerate(requests):
        copy_checked(folder, dest, [f"check-{i}.lobo"])
        prefix = f"check-{i}"
        result = check_draft(
            d,
            row["arm"],
            folder / prefix,
            req.get("feedback", {}),
            dest / f"replay-{i}",
            t.PRIVATE / "replay" / f"{index:02}-{i}",
        )
        result["elapsed"] = req["elapsed"]
        row["drafts"].append(result)
    proof = folder / "grading/proof"
    correct = False
    if (proof / "report.json").is_file():
        receipt = signed_report(proof)
        b.require(
            receipt["inputs"]["input.lobo"] == row["candidate"]
            and receipt["inputs"]["policy.json"] == b.digest(reg / "policy.json"),
            "wrong grade inputs",
        )
        copy_checked(
            proof,
            dest,
            [
                "report.json",
                "c.json",
                "llvm.json",
                "failure.json",
                "lean.log",
                "tlc.log",
            ],
        )
        if "native" in receipt and not receipt.get("error"):
            errors = a.native_errors(
                d, b.load(proof / "c.json"), b.load(proof / "llvm.json")
            )
            row["errors"] = errors
            correct = (
                not errors
                and receipt["lean"] == "proved"
                and receipt["tlc"] == "exhausted"
                and receipt["status"] == "passed"
            )
            b.require(
                receipt["tools"]["compiler"] == b.PIN
                and receipt["native"] == row["grade"]["native"],
                "tool or count drift",
            )
            for backend in ["c", "llvm"]:
                b.require(
                    row["grade"]["passed"][backend] == len(b.expected(d)) - len(errors),
                    "native count drift",
                )
    b.require(row["grade"]["correct"] == correct, "grade drift")
    a.verify_admission(row, d, src.read_text(), correct)
    return row


def inventory(path):
    return {
        str(p.relative_to(path)): b.digest(p)
        for p in sorted(path.rglob("*"))
        if p.is_file()
    }


def publish():
    b.require((t.PRIVATE / "run.exit").read_text().strip() == "0", "incomplete study")
    b.require(
        t.manifest(t.REG) == b.load(t.REG / "manifest.json"), "registration drift"
    )
    b.require(not a.RESULT.exists() and not a.OUT.exists(), "already archived")
    stage = t.PRIVATE / "audited"
    stage.mkdir(exist_ok=True)
    rows = [review(i, stage / f"{i:02}") for i in range(len(t.schedule()))]
    data = {
        "format": "lobo.repair.feedback.results/1",
        "registration": a.REGISTRATION,
        "assignments": rows,
        "summary": a.summary(rows),
        "artifacts": inventory(stage),
        "private_files": inventory(t.PRIVATE / "scored"),
    }
    stage.rename(a.OUT)
    b.save(a.RESULT, data)
    print(json.dumps(data["summary"], indent=2))


if __name__ == "__main__":
    publish()
