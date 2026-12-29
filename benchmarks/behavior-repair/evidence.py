"""Recheck public hashes and paired results offline without launching agents."""

import json

import report
import study as s

RESULT = s.ROOT / "benchmarks/results/2026-12-29-behavior-repair.json"


def errors(path, d):
    c = s.load(path / "c.json")
    s.require(c == s.load(path / "llvm.json"), "backends disagree")
    expected = s.expected(d)
    s.require(
        len(c) == len(expected)
        and {(x["state"], x["event"]) for x in c} == set(expected),
        "incomplete observation",
    )
    s.require(all(x["observed"] == x["model"] for x in c), "model and binary disagree")
    return [
        {**x, "expected": expected[x["state"], x["event"]]}
        for x in c
        if x["observed"] != expected[x["state"], x["event"]]
    ]


def validate(data):
    for pins in (s.load(s.REG / "manifest.json")["inputs"], data["evidence"]):
        for path, sha in pins.items():
            s.require(s.digest(s.ROOT / path) == sha, path)
    rows = data["assignments"]
    s.require(report.aggregate(rows) == data["summary"], "aggregate mismatch")
    for i, r in enumerate(rows):
        path = s.SNAP / "observations" / f"{i:02}"
        original = s.load(path / "result.json")
        s.require(all(r[k] == v for k, v in original.items()), "assignment drift")
        if "candidate" not in r:
            s.require(not r["accepted"], "no candidate")
            continue
        d = s.tasks()[r["task"]]
        file = path / "candidate.lobo"
        s.require(s.digest(file) == r["candidate"], "candidate drift")
        s.require(r["reported_tokens"] == report.tokens(r), "token drift")
        if "native_errors" in r:
            proof = s.load(path / "report.json")
            bad = errors(path, d)
            s.require(
                r["native_errors"] == bad
                and proof["inputs"]["input.lobo"] == r["candidate"],
                "wrong observations",
            )
            s.require(
                proof["inputs"]["policy.json"]
                == s.digest(s.REG / r["task"] / "policy.json"),
                "policy drift",
            )
            for f in ("lean.log", "tlc.log", "c.json", "llvm.json"):
                s.require(s.digest(path / f) == proof["artifacts"][f], f)
            ok = (
                not bad
                and proof["lean"] == "proved"
                and proof["tlc"] == "exhausted"
                and s.eligible(d, file.read_text())
            )
            s.require(ok == r["grade"]["correct"], "wrong grade")
        else:
            s.require(not r["accepted"], "missing observations")
        for n, item in enumerate(r["check_results"]):
            if "replay" in item:
                prefix = f"replay-{n}-"
                trace = item["replay"]
                proof = s.load(path / (prefix + "report.json"))
                s.require(
                    proof["inputs"]["input.lobo"] == s.digest(path / f"check-{n}.lobo")
                    and proof["base"] == trace["base"],
                    "revision mismatch",
                )
                a = s.load(path / (prefix + "c.json"))
                b = s.load(path / (prefix + "llvm.json"))
                s.require(
                    a == b
                    and [x["observed"] for x in a] == trace["observed"]
                    and [x["event"] for x in a] == [None] + trace["events"]
                    and a[-1]["observed"]
                    != trace["expected"]
                    == s.expected(d)[trace["state"], trace["event"]],
                    "replay mismatch",
                )
        s.require(
            r["accepted"]
            == s.accept(
                r["status"],
                r["commands"],
                r["checks"],
                r["grade"]["correct"],
                r["intact"],
            ),
            "admission mismatch",
        )
    return rows


def render(rows):
    keys = [
        "task",
        "arm",
        "reported_tokens",
        "accepted",
        "commands",
        "checks",
        "wall_s",
        "check_results",
        "native_errors",
        "status",
    ]
    items = [{k: r.get(k) for k in keys} for r in rows]
    template = (s.HERE / "view.html.in").read_text()
    return template.replace("@@DATA@@", json.dumps(items).replace("<", r"\u003c"))


if __name__ == "__main__":
    view = render(validate(s.load(RESULT)))
    path = s.SNAP / "repairs.html"
    if path.exists():
        s.require(path.read_text() == view, "view drift")
    else:
        path.write_text(view)
    print("Registration, observations, outcomes and offline view agree.")
