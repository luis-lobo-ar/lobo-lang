"""Recompute public grades and paired statistics with Python only. Never runs Codex."""

import analysis as a
import trial as t
from trial import b


def pins(root, entries):
    for name, sha in entries.items():
        path = root / name
        b.require(path.is_file() and b.digest(path) == sha, "pin mismatch " + name)


def verify_feedback(arm, d, draft):
    response = draft["feedback"]
    if draft["errors"] is None:
        b.require(not draft["shown"] and "samples" not in response, "no checked draft")
        return
    table = b.expected(d)
    wrong = draft["wrong_pairs"]
    b.require(
        len(wrong) == draft["errors"] == len({(x["state"], x["event"]) for x in wrong}),
        "draft errors",
    )
    for x in wrong:
        key = x["state"], x["event"]
        b.require(x["got"] != x["expected"] == table[key], "bad mismatch")
        table[key] = x["got"]
    witness = draft.get("replay", {}).get("witness")
    b.require(bool(witness) == bool(wrong), "missing replay")
    if not response:
        b.require(not draft["shown"], "undelivered")
        return
    b.require(
        draft["shown"] == a.disclosure(arm, response, witness), "exposure changed"
    )
    samples = response["samples"]
    a.verify_samples(d, samples)
    b.require(
        draft["sample_passes"] == sum(x["ok"] for x in samples)
        and all(x["got"] == table[x["state"], x["event"]] for x in samples),
        "sample mismatch",
    )
    if arm == "graph":
        edges = {s: {} for s in d["states"]}
        for (s, e), v in table.items():
            if s is not None and s != v:
                edges[s][e] = v
        b.require(response["graph"] == edges, "wrong displayed edges")


def verify_attempt(row, folder):
    d = t.tasks()[row["task"]]
    original = b.load(folder / "result.json")
    b.require(all(row[k] == v for k, v in original.items()), "score mismatch")
    if "candidate" not in row:
        b.require(not row["accepted"], "no candidate")
        return
    file = folder / "candidate.lobo"
    b.require(
        b.digest(file) == row["candidate"] and row["tokens"] == t.tokens(row),
        "source or cost drift",
    )
    b.require(len(row["drafts"]) == row["checks"], "submission drift")
    for j, draft in enumerate(row["drafts"]):
        verify_feedback(row["arm"], d, draft)
        if "draft" in draft:
            b.require(
                draft["draft"] == b.digest(folder / f"check-{j}.lobo"), "draft drift"
            )
        if "replay" not in draft:
            continue
        replay = folder / f"replay-{j}"
        proof = b.load(replay / "report.json")
        pins(
            replay,
            {f: proof["artifacts"][f] for f in ("failure.json", "c.json", "llvm.json")},
        )
        b.require(
            proof["inputs"]["input.lobo"] == draft["draft"]
            and proof["base"] == draft["base"]
            and proof["status"] == "reproduced",
            "wrong replay",
        )
        witness = b.load(replay / "failure.json")
        b.require(
            witness.pop("base") == draft["base"]
            and witness == draft["replay"]["witness"],
            "witness drift",
        )
        c = b.load(replay / "c.json")
        b.require(
            c == b.load(replay / "llvm.json")
            and draft["replay"]["observed"] == [x["observed"] for x in c],
            "replay drift",
        )
        a.validate_trace(d, witness, c)
    correct = False
    if "errors" in row:
        proof = b.load(folder / "report.json")
        pins(
            folder,
            {
                f: proof["artifacts"][f]
                for f in ("c.json", "llvm.json", "lean.log", "tlc.log")
            },
        )
        b.require(
            proof["inputs"]["input.lobo"] == row["candidate"]
            and proof["tools"]["compiler"] == b.PIN
            and proof["inputs"]["policy.json"]
            == b.digest(t.REG / row["task"] / "policy.json"),
            "grade input mismatch",
        )
        errors = a.native_errors(
            d, b.load(folder / "c.json"), b.load(folder / "llvm.json")
        )
        b.require(row["errors"] == errors, "wrong submitted errors")
        for k in ["c", "llvm"]:
            b.require(
                row["grade"]["native"][k] == len(b.expected(d))
                and row["grade"]["passed"][k] == len(b.expected(d)) - len(errors),
                "count drift",
            )
        correct = (
            not errors
            and proof["lean"] == "proved"
            and proof["tlc"] == "exhausted"
            and proof["status"] == "passed"
        )
    b.require(row["grade"]["correct"] == correct, "candidate grade drift")
    a.verify_admission(row, d, file.read_text(), correct)


def validate():
    manifest = b.load(t.REG / "manifest.json")
    pins(b.ROOT, manifest["inputs"])
    data = b.load(a.RESULT)
    pins(a.OUT, data["artifacts"])
    b.require(
        data["registration"] == a.REGISTRATION and manifest["schedule"] == t.schedule(),
        "registration mismatch",
    )
    for name, d in t.tasks().items():
        folder = t.REG / name
        b.require(
            (folder / "control.txt").read_bytes()
            == (folder / "trace.txt").read_bytes(),
            "unequal prompts",
        )
        b.require(
            (folder / "starter.lobo").read_text() == b.source(d, True)
            and b.load(folder / "policy.json") == b.policy(d),
            "task drift",
        )
    rows = data["assignments"]
    b.require(a.summary(rows) == data["summary"], "aggregate mismatch")
    for index, row in enumerate(rows):
        b.require(row["index"] == index, "assignment drift")
        verify_attempt(row, a.OUT / f"{index:02}")
    return data


if __name__ == "__main__":
    results = validate()
    print(
        len(results["assignments"]), "assignments and paired summaries verified offline"
    )
