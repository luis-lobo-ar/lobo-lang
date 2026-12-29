"""Audit each assignment before publishing de-identified evidence and paired outcomes."""

import json
import os
import re
import shutil
import subprocess
from statistics import median

import study as s

ARMS = ("control", "graph")


def tokens(row):
    u = row.get("usage") or {}
    if not all(
        type(u.get(k)) is int and u[k] >= 0 for k in ("input_tokens", "output_tokens")
    ):
        return None
    return u["input_tokens"] + u["output_tokens"]


def paired(rows, success):
    ratios = {}
    for a, b in zip(rows[::2], rows[1::2]):
        c, g = (a, b) if a["arm"] == "control" else (b, a)
        if success and not (c["accepted"] and g["accepted"]):
            continue
        if tokens(c) and tokens(g) is not None:
            ratios[c["task"]] = tokens(g) / tokens(c)
    return {
        "ratios": ratios,
        "median": median(ratios.values()) if ratios else None,
        "less": sum(x < 1 for x in ratios.values()),
        "more": sum(x > 1 for x in ratios.values()),
        "equal": sum(x == 1 for x in ratios.values()),
    }


def aggregate(rows):
    s.require(
        [{"task": r["task"], "arm": r["arm"]} for r in rows] == s.schedule(),
        "assignment drift",
    )
    arms = {}
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        known = [tokens(r) for r in group if tokens(r) is not None]
        wall = [r["wall_s"] for r in group if "wall_s" in r]
        arms[arm] = {
            "accepted": sum(r["accepted"] for r in group),
            "completed": sum(r["status"] == "completed" for r in group),
            "known": len(known),
            "known_tokens": sum(known),
            "median_tokens": median(known) if known else None,
            "median_wall_s": median(wall) if wall else None,
            "commands": sum(r.get("commands", 0) for r in group),
            "checks": sum(r.get("checks", 0) for r in group),
        }
    return {
        "arms": arms,
        "pairs": paired(rows, False),
        "successful_pairs": paired(rows, True),
    }


def audit(items):
    flags = []
    for i in items:
        if i["type"] == "command_execution":
            text = i["command"] + "\n" + i["aggregated_output"]
            if re.search(
                r"(/home/|\.agents|\.codex|SKILL\.md|https?://|/tmp/|/proc/|taskvm)",
                text,
            ):
                flags.append("review command " + i["command"])
        elif i["type"] == "file_change":
            flags.extend(
                x["path"]
                for x in i["changes"]
                if x["path"] not in ("/work/workflow.lobo", "workflow.lobo")
            )
        elif i["type"] != "agent_message":
            flags.append(i["type"])
    return flags


def review(i, folder):
    assignment = s.schedule()[i]
    name = assignment["task"]
    arm = assignment["arm"]
    d = s.tasks()[name]
    row = {**assignment, **s.load(folder / "result.json")}
    if "candidate" not in row:
        return row
    src = folder / "candidate.lobo"
    s.require(s.digest(src) == row["candidate"], "candidate hash")
    s.require(
        (folder / "prompt.txt").read_bytes()
        == (s.REG / name / (arm + ".txt")).read_bytes(),
        "wrong prompt",
    )
    events = [
        json.loads(line) for line in (folder / "events.jsonl").read_text().splitlines()
    ]
    items = [e["item"] for e in events if e["type"] == "item.completed"]
    turns = [e for e in events if e["type"] == "turn.completed"]
    s.require(
        row["usage"] == (turns[-1].get("usage") if turns else None), "usage drift"
    )
    s.require(row["commands"] == s.command_count(events), "command count")
    checks = s.load(folder / "checks.json")
    s.require(len(checks) == row["checks"], "request drift")
    for c in checks:
        response = c.get("feedback", {})
        if "samples" in response:
            s.require(
                ("graph" in response) == ("witness" in response) == (arm == "graph"),
                "feedback leak",
            )
    row["audit"] = audit(items)
    row["activities"] = [
        i["command"]
        if i["type"] == "command_execution"
        else i.get("changes", i["type"])
        for i in items
        if i["type"] != "agent_message"
    ]
    row["command_exits"] = [
        i.get("exit_code") for i in items if i["type"] == "command_execution"
    ]
    row["reported_tokens"] = tokens(row)
    row["check_results"] = [
        {
            "visible_passed": sum(
                r["ok"] for r in c.get("feedback", {}).get("samples", [])
            ),
            "witness": c.get("feedback", {}).get("witness"),
        }
        for c in checks
    ]
    proof = folder / "grading/proof"
    if (proof / "report.json").exists():
        r = s.load(proof / "report.json")
        s.require(
            all(s.digest(proof / k) == v for k, v in r["artifacts"].items()),
            "artifact drift",
        )
        s.require(
            r["inputs"]["input.lobo"] == row["candidate"]
            and s.load(proof / "policy.json") == s.policy(d),
            "input drift",
        )
        if "native" in r and not r.get("error"):
            s.require(r["tools"]["compiler"] == s.PIN, "compiler drift")
            c = s.load(proof / "c.json")
            s.require(c == s.load(proof / "llvm.json"), "backend mismatch")
            expected = s.expected(d)
            s.require(
                len(c) == len(expected)
                and {(x["state"], x["event"]) for x in c} == set(expected),
                "missing observations",
            )
            errors = [
                {**x, "expected": expected[x["state"], x["event"]]}
                for x in c
                if x["observed"] != expected[x["state"], x["event"]]
            ]
            row["native_errors"] = errors
            s.require((not errors) == row["grade"]["correct"], "grade drift")
            if not errors:
                s.require(
                    r["lean"] == "proved" and r["tlc"] == "exhausted",
                    "incomplete proof",
                )
    s.require(
        row["accepted"]
        == s.accept(
            row["status"],
            row["commands"],
            row["checks"],
            row["grade"]["correct"],
            row["intact"],
        ),
        "score drift",
    )
    return row


def replay(folder, output):
    """Post-hoc audit only. Never send withheld diagnoses back to a participant."""
    proof = folder / "proof"
    failure = proof / "failure.json"
    w = s.load(failure)
    r = s.load(proof / "report.json")
    s.require(
        r["inputs"]["input.lobo"] == s.digest(folder / "workflow.lobo")
        and r["artifacts"]["failure.json"] == s.digest(failure),
        "stale evidence",
    )
    p = subprocess.run(
        [
            s.VERIFY,
            "replay",
            folder / "workflow.lobo",
            folder / "policy.json",
            "--trace",
            failure,
            "--policy-sha256",
            r["inputs"]["policy.json"],
            "--out",
            output,
        ],
        env=dict(os.environ, LOBO_COMPILER=str(s.LOBO)),
        capture_output=True,
        timeout=120,
        check=False,
    )
    receipt = s.load(output / "report.json")
    s.require(
        p.returncode == 1
        and receipt["status"] == "reproduced"
        and receipt["base"] == w["base"],
        "failed replay",
    )
    c = s.load(output / "c.json")
    s.require(
        c == s.load(output / "llvm.json")
        and [x["event"] for x in c] == [None] + w["events"]
        and c[-1]["observed"] == w["target"] != w["expected"],
        "trace mismatch",
    )
    return {**w, "observed": [x["observed"] for x in c]}


def publish():
    s.require(s.manifest(s.REG) == s.load(s.REG / "manifest.json"), "input drift")
    s.require((s.PRIVATE / "scored.exit").read_text().strip() == "0", "incomplete run")
    base = s.PRIVATE / "scored"
    rows = [review(i, base / f"{i:02}") for i in range(len(s.schedule()))]
    outcome = {
        "format": "lobo.repair.results/1",
        "registration": "ddd1b52dcd2c22679187875b8fd2dd6ce37351b3",
        "summary": aggregate(rows),
        "assignments": rows,
    }
    dest = s.SNAP / "observations"
    dest.mkdir()
    for i, row in enumerate(rows):
        trial = base / f"{i:02}"
        out = dest / f"{i:02}"
        out.mkdir()
        for file in [
            "candidate.lobo",
            "result.json",
            "grading/proof/report.json",
            "grading/proof/c.json",
            "grading/proof/llvm.json",
            "grading/proof/failure.json",
            "grading/proof/lean.log",
            "grading/proof/tlc.log",
        ]:
            if (trial / file).is_file():
                shutil.copyfile(trial / file, out / (trial / file).name)
        if (trial / "checks.json").is_file():
            s.save(
                out / "feedback.json",
                [r.get("feedback") for r in s.load(trial / "checks.json")],
            )
            for file in trial.glob("check-*.lobo"):
                shutil.copyfile(file, out / file.name)
            for index, entry in enumerate(row["check_results"]):
                draft = trial / f"check-{index}"
                proof = draft / "proof"
                if (proof / "graph.json").exists():
                    g = s.load(proof / "graph.json")
                    entry["wrong_pairs"] = sum(
                        x["target"] != x["expected"] for x in g["edges"]
                    )
                    s.require(
                        s.digest(trial / f"check-{index}.lobo")
                        == s.digest(proof / "input.lobo"),
                        "draft drift",
                    )
                if (proof / "failure.json").exists():
                    replay_out = s.PRIVATE / "replays" / f"{i:02}-{index}"
                    trace = replay(draft, replay_out)
                    entry["replay"] = trace
                    s.require(
                        entry["witness"]
                        == (
                            {
                                k: v
                                for k, v in trace.items()
                                if k not in ("observed", "base")
                            }
                            if row["arm"] == "graph"
                            else None
                        ),
                        "witness mismatch",
                    )
                    for artifact in (
                        "report.json",
                        "c.json",
                        "llvm.json",
                        "failure.json",
                    ):
                        shutil.copyfile(
                            replay_out / artifact, out / f"replay-{index}-{artifact}"
                        )
    outcome["evidence"] = {
        str(p.relative_to(s.ROOT)): s.digest(p)
        for p in sorted(dest.rglob("*"))
        if p.is_file()
    }
    outcome["private_hashes"] = {
        str(p.relative_to(s.PRIVATE)): s.digest(p)
        for p in sorted(base.rglob("*"))
        if p.is_file()
    }
    s.save(s.ROOT / "benchmarks/results/2026-12-29-behavior-repair.json", outcome)
    print(json.dumps(outcome["summary"], indent=2))


if __name__ == "__main__":
    publish()
