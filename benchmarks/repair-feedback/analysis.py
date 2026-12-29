"""Check recorded transitions, treatment delivery and complete matched assignments."""

import trial as t
from trial import b

RESULT = b.ROOT / "benchmarks/results/2026-12-29-repair-feedback.json"
OUT = t.SNAP / "outcomes"
REGISTRATION = "77229b35d36014e13918b50b2d8e5d9fdd0b0f8d"


def native_errors(task, c, llvm):
    expected = b.expected(task)
    b.require(c == llvm, "backend disagreement")
    b.require(
        len(c) == len(expected)
        and {(x["state"], x["event"]) for x in c} == set(expected),
        "partial or repeated table",
    )
    b.require(
        all(x["observed"] == x["model"] for x in c), "model and native disagreement"
    )
    return [
        {**x, "expected": expected[x["state"], x["event"]]}
        for x in c
        if x["observed"] != expected[x["state"], x["event"]]
    ]


def disclosure(arm, response, witness):
    keys = {"samples"}
    if arm == "graph":
        keys.update(("graph", "witness"))
    if arm == "trace" and witness is not None:
        keys.add("witness")
    b.require(arm in t.ARMS and set(response) == keys, "wrong feedback fields")
    b.require(
        response.get("witness") == (None if arm == "control" else witness),
        "incorrect or leaked witness",
    )
    return response.get("witness") is not None


def validate_trace(d, witness, rows):
    b.require(len(rows) == len(witness["events"]) + 1, "incomplete trace")
    b.require([x["event"] for x in rows] == [None] + witness["events"], "wrong events")
    expected = b.expected(d)
    state = None
    for i, r in enumerate(rows):
        b.require(
            r["state"] == state and r["observed"] == r["model"], "trace continuity"
        )
        target = expected[state, r["event"]]
        if i + 1 < len(rows):
            b.require(target == r["observed"], "earlier mismatch")
        else:
            b.require(
                state == witness["state"]
                and r["event"] == witness["event"]
                and target == witness["expected"] != witness["target"] == r["observed"],
                "wrong failure",
            )
        state = r["observed"]


def draft_summary(group):
    checked = [r["drafts"][0] for r in group if r.get("drafts")]
    all_drafts = [x for r in group for x in r.get("drafts", [])]
    return {
        "no_submission": len(group) - len(checked),
        "first_correct": sum(x["errors"] == 0 for x in checked),
        "invalid_first": sum(x["errors"] is None for x in checked),
        "witnesses_shown": sum(bool(x.get("shown")) for x in all_drafts),
        "failing_drafts": sum(bool(x["errors"]) for x in all_drafts),
        "sample_passes": sum(x.get("sample_passes", 0) for x in all_drafts),
        "samples": sum(
            len(x.get("feedback", {}).get("samples", [])) for x in all_drafts
        ),
    }


def summary(rows):
    data = t.summarize(rows)
    for arm, stats in data["arms"].items():
        group = [r for r in rows if r["arm"] == arm]
        stats.update(draft_summary(group))
        stats["reported_cached_input"] = sum(
            (r.get("usage") or {}).get("cached_input_tokens", 0) for r in group
        )
        stats["completed"] = sum(r["status"] == "completed" for r in group)
        stats["native_per_backend"] = {
            backend: {
                key: sum(r.get("grade", {}).get(key, {}).get(backend, 0) for r in group)
                for key in ["native", "passed"]
            }
            for backend in ["c", "llvm"]
        }
    return data


def activity(events, result, requests):
    import json

    items = [e["item"] for e in events if e.get("type") == "item.completed"]
    turns = [e["usage"] for e in events if e.get("type") == "turn.completed"]
    b.require(result["usage"] == (turns[-1] if turns else None), "usage drift")
    b.require(result["commands"] == b.command_count(events), "command count drift")
    commands = [i for i in items if i["type"] == "command_execution"]
    # check.py preserves insertion order while the host log sorts object keys.
    # Parse whole output lines, consuming a distinct response for every request.
    replies = []
    for cmd in commands:
        for line in cmd["aggregated_output"].splitlines():
            try:
                replies.append(json.dumps(json.loads(line), sort_keys=True))
            except ValueError:
                continue
    seen = 0
    for req in requests:
        if "feedback" in req:
            key = json.dumps(req["feedback"], sort_keys=True)
            if key in replies:
                seen += 1
                replies.remove(key)
    return {
        "activities": [
            {"command": i["command"], "exit": i["exit_code"]}
            if i["type"] == "command_execution"
            else i.get("changes", i["type"])
            for i in items
            if i["type"] != "agent_message"
        ],
        "responses_seen": seen,
    }


def verify_samples(d, samples):
    expected = b.expected(d)
    b.require(
        [(x["state"], x["event"]) for x in samples] == b.sample_pairs(d),
        "samples drift",
    )
    for x in samples:
        target = expected[x["state"], x["event"]]
        b.require(
            x["expected"] == target and x["ok"] is (x["got"] == target), "sample label"
        )


def verify_admission(row, d, candidate, correct):
    allowed = (
        row["status"] == "completed"
        and row["commands"] <= 16
        and row["checks"] <= 6
        and row["intact"]
        and b.eligible(d, candidate)
        and correct
    )
    b.require(row["accepted"] is allowed, "admission drift")
