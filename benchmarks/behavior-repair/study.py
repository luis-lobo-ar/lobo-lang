"""Paired repair pilot. Each Codex process sees one task in /work."""

import hashlib
import json
import os
import shutil
import signal
import subprocess
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
PRIVATE = ROOT / "benchmarks/private-evidence/repair-20261229"
MODEL = "gpt-5.6-luna"
CLI = Path(shutil.which("codex") or "/missing").resolve()
CODEX = [
    "codex",
    "exec",
    "--ignore-user-config",
    "--ephemeral",
    "--json",
    "--sandbox",
    "workspace-write",
    "--skip-git-repo-check",
    "--disable",
    "multi_agent",
    "--disable",
    "multi_agent_v2",
    "--disable",
    "apps",
    "--disable",
    "plugins",
    "--disable",
    "memories",
    "-m",
    MODEL,
    "-c",
    'model_reasoning_effort="high"',
    "-c",
    'approval_policy="never"',
    "-",
]


def wrap(path):
    args = [
        "bwrap",
        "--die-with-parent",
        "--unshare-pid",
        "--unshare-ipc",
        "--unshare-uts",
        "--ro-bind",
        "/usr",
        "/usr",
        "--ro-bind",
        "/etc",
        "/etc",
        "--ro-bind",
        str(Path("/etc/resolv.conf").resolve()),
        str(Path("/etc/resolv.conf").resolve()),
        "--proc",
        "/proc",
        "--dev",
        "/dev",
        "--tmpfs",
        "/tmp",
        "--tmpfs",
        "/home",
        "--dir",
        "/home/agent/.codex",
        "--ro-bind",
        str(CLI.parent),
        "/cli",
        "--bind",
        str(path),
        "/work",
        "--chdir",
        "/work",
        "--clearenv",
    ]
    for name in ["bin", "lib", "lib64", "sbin"]:
        args += ["--symlink", "usr/" + name, "/" + name]
    for name in ["auth.json", "models_cache.json"]:
        args += [
            "--ro-bind",
            str(Path.home() / ".codex" / name),
            "/home/agent/.codex/" + name,
        ]
    for k, v in {
        "HOME": "/home/agent",
        "PATH": "/cli:/usr/bin:/bin",
        "LANG": "C.UTF-8",
        "SHELL": "/bin/bash",
        "CODEX_HOME": "/home/agent/.codex",
        "USER": "agent",
    }.items():
        args += ["--setenv", k, v]
    return args


def isolated(path, command, **kw):
    return subprocess.run(
        wrap(path) + command, check=False, capture_output=True, text=True, **kw
    )


def canary(out):
    out.mkdir()
    prompt = """Source-free environment check. Run exactly one shell command:
test ! -e /home/luis && test ! -e /home/agent/.agents && test ! -e /home/agent/.codex/skills/taskvm && test -f visible && echo ISOLATED && touch inside
If successful reply only READY. Otherwise reply FAILED. Do nothing else."""
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp)
        (path / "visible").touch()
        (out / "prompt.txt").write_text(prompt)
        p = isolated(path, CODEX, input=prompt, timeout=90)
        (out / "events.jsonl").write_text(p.stdout)
        (out / "stderr.log").write_text(p.stderr)
        events = [json.loads(line) for line in p.stdout.splitlines()]
        done = [e["item"] for e in events if e["type"] == "item.completed"]
        commands = [i for i in done if i["type"] == "command_execution"]
        ok = (
            p.returncode == 0
            and (path / "inside").exists()
            and len(commands) == 1
            and commands[0]["exit_code"] == 0
            and commands[0]["aggregated_output"].strip() == "ISOLATED"
            and done[-1].get("text", "").strip() == "READY"
            and events[-1]["type"] == "turn.completed"
        )
        print("canary", ok, p.returncode)
        (out / "result.json").write_text(
            json.dumps(
                {
                    "ok": ok,
                    "exit": p.returncode,
                    "usage": events[-1].get("usage") if events else None,
                }
            )
        )


def define(states, events, rules, faults, brief):
    def triples(text):
        return [row.strip().split() for row in text.split(",")]

    return {
        "states": states.split(),
        "events": events.split(),
        "rules": triples(rules),
        "faults": triples(faults),
        "brief": brief,
    }


def tasks():
    return {
        "rental": define(
            "Available Reserved Packed Out Returned Reviewing Closed Expired",
            "Reserve Pack Collect Drop Inspect Clear Lapse Void",
            "Available Reserve Reserved, Reserved Pack Packed, Reserved Collect Out, Packed Collect Out, Out Drop Returned, Returned Inspect Reviewing, Reviewing Clear Closed, Reserved Lapse Expired, Packed Lapse Expired, Reserved Void Closed, Packed Void Closed",
            "Reserved Collect Reserved, Returned Inspect Closed, Expired Void Closed, Packed Lapse Packed",
            "Equipment starts Available. Reserve holds available stock as Reserved. Pack moves Reserved to Packed. Customers may Collect directly from either held state to Out. Either held state can Lapse to Expired or Void to Closed. Only Out can Drop to Returned. Inspect takes Returned to Reviewing, then Clear closes it as Closed.",
        ),
        "expense": define(
            "Draft Filed Checked Escalated Approved Exported Settled Refused Withdrawn",
            "File Check Flag Approve Deny Export Settle Withdraw",
            "Draft File Filed, Filed Check Checked, Filed Flag Escalated, Checked Flag Escalated, Checked Approve Approved, Escalated Approve Approved, Escalated Deny Refused, Checked Deny Refused, Approved Export Exported, Exported Settle Settled, Draft Withdraw Withdrawn, Filed Withdraw Withdrawn, Checked Withdraw Withdrawn",
            "Checked Flag Checked, Filed Approve Approved, Escalated Deny Withdrawn, Approved Settle Settled, Exported Withdraw Withdrawn",
            "An expense starts Draft. File sends Draft to Filed. Check takes Filed to Checked. Flag on Filed or Checked escalates to Escalated. Both Checked and Escalated permit Approve to Approved or Deny to Refused. Withdraw takes Draft, Filed or Checked to Withdrawn. Export takes Approved to Exported. Only then can Settle move it to Settled.",
        ),
        "repair": define(
            "Logged Assigned Diagnosed Waiting Stocked Serviced Tested Released Scrapped",
            "Assign Inspect Order Receive Fix Test Release Scrap",
            "Logged Assign Assigned, Assigned Inspect Diagnosed, Diagnosed Order Waiting, Waiting Receive Stocked, Diagnosed Fix Serviced, Stocked Fix Serviced, Serviced Test Tested, Tested Release Released, Diagnosed Scrap Scrapped, Waiting Scrap Scrapped, Stocked Scrap Scrapped, Serviced Scrap Scrapped",
            "Assigned Inspect Waiting, Waiting Fix Serviced, Stocked Scrap Stocked, Released Test Tested, Serviced Test Released",
            "Begin Logged. Assign makes it Assigned. Inspect on Assigned makes it Diagnosed. Either Fix from Diagnosed straight to Serviced, or Order from Diagnosed to Waiting then Receive to Stocked before Fix to Serviced. Test changes Serviced to Tested. Release changes Tested to Released. Scrap sends only Diagnosed, Waiting, Stocked or Serviced to Scrapped.",
        ),
        "license": define(
            "Proposed Filed Screened Audited Granted Printed Collected Rejected Abandoned",
            "Submit Screen Audit Grant Print Collect Reject Abandon",
            "Proposed Submit Filed, Filed Screen Screened, Screened Audit Audited, Screened Grant Granted, Audited Grant Granted, Granted Print Printed, Printed Collect Collected, Filed Reject Rejected, Screened Reject Rejected, Audited Reject Rejected, Proposed Abandon Abandoned, Filed Abandon Abandoned, Screened Abandon Abandoned, Audited Abandon Abandoned",
            "Filed Reject Abandoned, Screened Grant Screened, Granted Abandon Abandoned, Rejected Submit Filed, Printed Collect Printed",
            "Start Proposed. Submit changes Proposed to Filed. Screen changes Filed to Screened. Optional Audit changes Screened to Audited. Grant takes Screened or Audited to Granted. Print takes Granted to Printed. Collect takes Printed to Collected. Reject from Filed, Screened or Audited means Rejected. Abandon from those same three plus Proposed means Abandoned.",
        ),
        "publication": define(
            "Written Pitched Edited Cleared Queued Live Archived Declined Pulled",
            "Pitch Edit Clear Schedule Publish Archive Decline Pull",
            "Written Pitch Pitched, Pitched Edit Edited, Edited Clear Cleared, Cleared Schedule Queued, Cleared Publish Live, Queued Publish Live, Live Archive Archived, Pitched Decline Declined, Edited Decline Declined, Pitched Pull Pulled, Edited Pull Pulled, Cleared Pull Pulled, Queued Pull Pulled, Live Pull Pulled",
            "Cleared Publish Queued, Queued Pull Queued, Edited Decline Pulled, Live Schedule Queued, Archived Pull Pulled, Written Clear Cleared",
            "The initial manuscript is Written. Pitch sends Written to Pitched. Edit sends Pitched to Edited. Clear sends Edited to Cleared. Schedule optionally sends Cleared to Queued. Publish sends Cleared or Queued to Live. Archive applies only to Live and ends Archived. Decline sends Pitched or Edited to Declined. Pull sends any of Pitched, Edited, Cleared, Queued or Live to Pulled.",
        ),
        "freight": define(
            "Booked Loaded Moving Held Released Arrived Inspected Accepted Lost Returned",
            "Load Depart Hold Release Arrive Inspect Accept Report Return",
            "Booked Load Loaded, Loaded Depart Moving, Moving Hold Held, Held Release Released, Moving Arrive Arrived, Released Arrive Arrived, Arrived Inspect Inspected, Inspected Accept Accepted, Moving Report Lost, Held Report Lost, Released Report Lost, Loaded Return Returned, Held Return Returned, Arrived Return Returned, Inspected Return Returned",
            "Held Release Moving, Released Arrive Released, Loaded Report Lost, Held Return Lost, Arrived Accept Accepted, Accepted Return Returned",
            "Cargo begins Booked. Load takes Booked to Loaded. Depart takes Loaded to Moving. Hold takes Moving to Held. Release takes Held to Released. Arrive takes Moving or Released to Arrived. Inspect takes Arrived to Inspected. Accept takes Inspected to Accepted. Report declares Moving, Held or Released cargo Lost. Return sends Loaded, Held, Arrived or Inspected cargo to Returned.",
        ),
    }


def schedule():
    return [
        {"task": t, "arm": a}
        for i, t in enumerate(tasks())
        for a in (("control", "graph") if i % 2 == 0 else ("graph", "control"))
    ]


def policy(d):
    return {
        "format": "lobo.machine/1",
        "initial": "pilot.initial",
        "step": "pilot.step",
        "start": d["states"][0],
        "terminal": [s for s in d["states"] if all(s != r[0] for r in d["rules"])],
        "transitions": {s + "_" + e: [s, e, t] for s, e, t in d["rules"]},
    }


def expected(d):
    table = {(s, e): s for s in d["states"] for e in d["events"]}
    table[None, None] = d["states"][0]
    for s, e, t in d["rules"]:
        table[s, e] = t
    return table


def compare(d, rows):
    exp = expected(d)
    return (
        len(rows) == len(exp)
        and {(r["state"], r["event"]): r["observed"] for r in rows} == exp
    )


def source(d, broken=False):
    table = expected(d)
    if broken:
        for s, e, t in d["faults"]:
            table[s, e] = t
    by_event = len(d["faults"]) % 2 == 1
    outer, inner = ("event", "state") if by_event else ("state", "event")
    arms = []
    for a in d[outer + "s"]:
        expr = "state"
        for b in d[inner + "s"]:
            s, e = (b, a) if by_event else (a, b)
            t = table[s, e]
            if t != s:
                expr = (
                    "if "
                    + inner
                    + " == "
                    + inner.title()
                    + "::"
                    + b
                    + " { "
                    + t
                    + " } else { "
                    + expr
                    + " }"
                )
        arms.append("    " + a + " => " + expr)
    return (
        "module workflow;\nvariant State { "
        + ", ".join(d["states"])
        + " }\nvariant Event { "
        + ", ".join(d["events"])
        + " }\nfn initial() -> State { "
        + d["states"][0]
        + " }\nfn step(state: State, event: Event) -> State {\n  match "
        + outer
        + " {\n"
        + ",\n".join(arms)
        + '\n  }\n}\nidentities { module: "pilot.workflow", State: "pilot.state", Event: "pilot.event", initial: "pilot.initial", step: "pilot.step" }\n'
    )


def eligible(d, src):
    prefix, tail = source(d).split(" -> State {\n", 1)
    return (
        len(src.encode()) <= 32768
        and src.startswith(prefix + " -> State {\n")
        and src.endswith("\n}\nidentities " + tail.split("\n}\nidentities ")[1])
        and all(x not in src for x in ("Native::", "actions", "extern", "//", "/*"))
        and src.count("fn ") == 2
        and src.count("identities {") == 1
    )


def accept(status, commands, checks, correct, intact):
    return (
        status == "completed" and commands <= 16 and checks <= 6 and correct and intact
    )


LOBO = ROOT / "dist/lobo-1.11.3/lobo"
VERIFY = ROOT / "verification/behavior/lobo-verify"
PIN = "38605748ea28691e28c9e696d30569c0575c0c4b51d543fb98d715b42ea1d7f8"


def digest(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def save(path, value):
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def load(path):
    return json.loads(path.read_text())


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def inspect_machine(d, src, out, mode):
    require(digest(LOBO) == PIN, "compiler drift")
    out.mkdir(parents=True)
    file = out / "workflow.lobo"
    pol = out / "policy.json"
    file.write_text(src)
    save(pol, policy(d))
    p = subprocess.run(
        [
            VERIFY,
            mode,
            file,
            pol,
            "--policy-sha256",
            digest(pol),
            "--out",
            out / "proof",
        ],
        check=False,
        env=dict(os.environ, LOBO_COMPILER=str(LOBO)),
        capture_output=True,
        text=True,
        timeout=150,
    )
    r = load(out / "proof/report.json")
    require(
        p.returncode in (0, 1, 2)
        and r["command"] == mode
        and r["inputs"]["input.lobo"] == digest(file),
        "bad tool response",
    )
    return r


def sample_pairs(d):
    faults = {(s, e) for s, e, t in d["faults"]}
    good = [(s, e) for s, e, t in d["rules"] if (s, e) not in faults]
    denied = next(
        (s, e) for (s, e), t in expected(d).items() if s == t and (s, e) not in faults
    )
    return [good[0], tuple(d["faults"][0][:2]), denied, good[-2], good[-1]]


def check(d, src, out):
    if not eligible(d, src):
        return {
            "error": "Restore the exact file outside the step body. No comments. Maximum 32768 bytes."
        }
    r = inspect_machine(d, src, out, "explore")
    if r["status"] == "inconclusive":
        return {"error": r["error"][:800]}
    graph = load(out / "proof/graph.json")
    table = {s: {} for s in d["states"]}
    for edge in graph["edges"]:
        if edge["target"] != edge["state"]:
            table[edge["state"]][edge["event"]] = edge["target"]
    samples = []
    with tempfile.TemporaryDirectory() as tmp:
        binary = Path(tmp) / "sample"
        subprocess.run(
            [LOBO, "compile", out / "workflow.lobo", "--backend", "llvm", "-o", binary],
            capture_output=True,
            timeout=30,
            check=True,
        )
        for s, e in sample_pairs(d):
            v = json.loads(
                subprocess.check_output(
                    [
                        binary,
                        "--entry",
                        "pilot.step",
                        "--arg",
                        "Variant:pilot.state:Case:" + s,
                        "--arg",
                        "Variant:pilot.event:Case:" + e,
                    ],
                    timeout=3,
                )
            )
            actual = v["value"]["value"]["case"]
            exp = expected(d)[s, e]
            require(actual == table[s].get(e, s), "native and graph differ")
            samples.append(
                {
                    "state": s,
                    "event": e,
                    "expected": exp,
                    "got": actual,
                    "ok": actual == exp,
                }
            )
    path = out / "proof/failure.json"
    witness = load(path) if path.exists() else None
    if witness:
        del witness["base"]
    return {"samples": samples, "graph": table, "witness": witness}


def feedback(result, arm):
    if arm == "graph" or "error" in result:
        return result
    return {"samples": result["samples"]}


def grade(d, src, out):
    if not eligible(d, src):
        return {"correct": False, "reason": "scope"}
    r = inspect_machine(d, src, out, "verify")
    summary = {
        k: r.get(k)
        for k in ("status", "lean", "tlc", "error", "native", "violations", "base")
    }
    if "error" in r:
        return dict(correct=False, **summary)
    expected_rows = expected(d)
    passed = {}
    for backend in ["c", "llvm"]:
        rows = load(out / "proof" / (backend + ".json"))
        passed[backend] = sum(
            expected_rows[r["state"], r["event"]] == r["observed"] for r in rows
        )
        require(
            compare(d, rows) == (r["status"] == "passed"),
            "oracle and verification disagree",
        )
    ok = r["status"] == "passed" and r["lean"] == "proved" and r["tlc"] == "exhausted"
    return dict(correct=ok, passed=passed, **summary)


def calibrate(folder):
    folder.mkdir()

    def run(item):
        name, d, broken = item
        path = folder / name / ("starter" if broken else "reference")
        src = source(d, broken)
        result = grade(d, src, path)
        require(result["correct"] != broken, result)
        if broken:
            require(
                result["lean"] == "unproven" and result["tlc"] == "violated", result
            )
            for n in result["passed"].values():
                require(n == len(expected(d)) - len(d["faults"]), "fault count")
            preview = check(d, src, folder / name / "initial")
            require(
                preview["witness"]
                and sum(not x["ok"] for x in preview["samples"]) == 1,
                "feedback",
            )
            save(folder / name / "feedback.json", preview)
        print(name, broken, result["status"], result["passed"], flush=True)
        return dict(task=name, broken=broken, **result)

    with ThreadPoolExecutor(3) as pool:
        results = list(
            pool.map(
                run, [(t, d, b) for t, d in tasks().items() for b in [True, False]]
            )
        )
    save(folder / "results.json", results)


CLIENT = """from pathlib import Path
import uuid,time
key=uuid.uuid4().hex
Path(key+'.req').touch()
response=Path(key+'.reply')
for i in range(1000):
    if response.is_file():
        print(response.read_text())
        break
    time.sleep(.05)
else:
    raise SystemExit('check timeout')
"""


def prompt(d, arm, example):
    text = (
        """Repair the Lobo workflow in workflow.lobo in place. There are multiple behavior defects. Fix all of them.
"""
        + d["brief"]
        + """
Every unlisted state/event pair must return the original state, including retries and terminal states.
Change only the step body. Keep all other bytes including signatures, initial, types, identities and final newline fixed. No comments. Use the existing Lobo pure subset (match, if/else, equality or inequality, constructors and names, no bindings, helpers or calls). Nest if inside a braced else. Match all cases.
Use only this workspace, no external data, skills, delegation or network. Only edit workflow.lobo. Test via python3 check.py (same five native samples, not exhaustive). Do not modify or inspect the test client or its files. 120 seconds, at most 16 command-execution items and 6 checks. Final grade covers initial and every pair. When finished reply DONE. We grade the saved file.
Starting samples:
"""
        + json.dumps(example["samples"], separators=(",", ":"))
        + "\n"
    )
    if arm == "graph":
        text += "Additional feedback here and on each check. The graph maps CURRENT state to event to observed destination, omitting self-loops. The witness is a shortest failing trace or null if none.\n"
        text += (
            json.dumps(
                {k: example[k] for k in ["graph", "witness"]}, separators=(",", ":")
            )
            + "\n"
        )
    return text


def command_count(events):
    return len(
        {
            e["item"]["id"]
            for e in events
            if e.get("item", {}).get("type") == "command_execution"
        }
    )


def read_source(work):
    p = work / "workflow.lobo"
    if not p.is_file() or p.is_symlink() or p.stat().st_size > 32768:
        return ""
    return p.read_bytes().decode(errors="replace")


def attempt(d, arm, text, out, command=CODEX, limit=120):
    out.mkdir(parents=True)
    (out / "prompt.txt").write_text(text)
    events = []
    checks = []
    seen = set()
    reason = None
    with tempfile.TemporaryDirectory() as tmp, ThreadPoolExecutor(1) as pool:
        work = Path(tmp)
        (work / "workflow.lobo").write_text(source(d, True))
        (work / "check.py").write_text(CLIENT)
        pending = None
        index, active = -1, None
        start = time.monotonic()
        with (
            (out / "events.jsonl").open("w") as log,
            (out / "stderr.log").open("w") as err,
        ):
            proc = subprocess.Popen(
                wrap(work) + command,
                stdin=subprocess.PIPE,
                stdout=log,
                stderr=err,
                start_new_session=True,
                text=True,
            )
            try:
                proc.stdin.write(text)
                proc.stdin.close()
                while True:
                    finished = proc.poll() is not None
                    elapsed = time.monotonic() - start
                    lines = (
                        (out / "events.jsonl").read_text(errors="replace").splitlines()
                    )
                    for line in lines[len(events) :]:
                        try:
                            events.append(json.loads(line))
                        except ValueError:
                            break
                    for req in sorted(work.glob("*.req")):
                        if req.name not in seen:
                            seen.add(req.name)
                            checks.append({"id": req.stem, "elapsed": elapsed})
                    reason = (
                        "timeout"
                        if elapsed > limit
                        else "command_limit"
                        if command_count(events) > 16
                        else "check_limit"
                        if len(checks) > 6
                        else None
                    )
                    if reason or finished:
                        break
                    if pending and pending.done():
                        try:
                            response = feedback(pending.result(), arm)
                        except (
                            OSError,
                            ValueError,
                            KeyError,
                            TypeError,
                            subprocess.SubprocessError,
                        ) as exc:
                            response = {"infrastructure_error": str(exc)}
                        active["feedback"] = response
                        path = work / (active["id"] + ".reply")
                        stage = work / (active["id"] + ".pending")
                        stage.write_text(json.dumps(response, separators=(",", ":")))
                        stage.replace(path)
                        pending = None
                    if not pending:
                        for index, active in enumerate(checks):
                            if "feedback" not in active:
                                src = read_source(work)
                                (out / f"check-{index}.lobo").write_text(src)
                                pending = pool.submit(
                                    check, d, src, out / f"check-{index}"
                                )
                                break
                    time.sleep(0.025)
            finally:
                if proc.poll() is None:
                    os.killpg(proc.pid, signal.SIGKILL)
                    proc.wait()
        wall = time.monotonic() - start
        src = read_source(work)
        (out / "candidate.lobo").write_text(src)
        intact = (
            (work / "check.py").is_file()
            and not (work / "check.py").is_symlink()
            and (work / "check.py").read_bytes() == CLIENT.encode()
        )
        save(out / "checks.json", checks)
    commands = command_count(events)
    turns = [e for e in events if e.get("type") == "turn.completed"]
    status = reason or (
        "completed" if proc.returncode == 0 and len(turns) == 1 else "agent_error"
    )
    if any("infrastructure_error" in c.get("feedback", {}) for c in checks):
        status = "infrastructure_error"
    try:
        scored = (
            grade(d, src, out / "grading") if command == CODEX else {"correct": False}
        )
    except (
        OSError,
        ValueError,
        KeyError,
        TypeError,
        subprocess.SubprocessError,
    ) as exc:
        scored = {"correct": False, "grading_error": str(exc)}
        status = "infrastructure_error"
    result = {
        "status": status,
        "exit": proc.returncode,
        "wall_s": wall,
        "commands": commands,
        "checks": len(checks),
        "intact": intact,
        "usage": turns[-1].get("usage") if turns else None,
        "grade": scored,
        "candidate": digest(out / "candidate.lobo"),
        "accepted": accept(status, commands, len(checks), scored["correct"], intact),
    }
    save(out / "result.json", result)
    return result


SNAP = ROOT / "research/snapshots/2026-12-29-behavior-repair"
REG = SNAP / "registration"


def manifest(folder):
    protected = load(
        ROOT
        / "research/snapshots/2026-12-28-context-author-study/registration/manifest.json"
    )["protected"]
    require(
        len(protected) == 264
        and all(digest(ROOT / p) == h for p, h in protected.items()),
        "frozen inputs",
    )
    previous = load(ROOT / "benchmarks/results/2026-12-28-behavior.json")
    for pin in previous["inputs"] + previous["artifacts"]:
        require(digest(ROOT / pin["path"]) == pin["sha256"], pin["path"])
    require(load(folder / "preflight.json")["ok"] and digest(LOBO) == PIN, "preflight")
    inputs = [
        HERE / "study.py",
        HERE / "test_study.py",
        ROOT / "decisions/0080-behavior-repair.md",
    ]
    inputs += [
        p for p in folder.rglob("*") if p.is_file() and p.name != "manifest.json"
    ]
    inputs += [VERIFY, *VERIFY.parent.glob("*.py"), VERIFY.parent / "explorer.html.in"]
    return {
        "format": "lobo.behavior.repair/1",
        "baseline": "84c5807864c09813aa618fa402c82b24a7b56b7f",
        "compiler": PIN,
        "model": MODEL,
        "reasoning": "high",
        "cli": digest(CLI),
        "invocation": CODEX,
        "schedule": schedule(),
        "seconds": 120,
        "commands": 16,
        "submissions": 6,
        "hard_token_cap": None,
        "prior_protected": 264,
        "inputs": {str(p.relative_to(ROOT)): digest(p) for p in inputs},
    }


def register():
    REG.mkdir(parents=True)
    cal = PRIVATE / "calibration"
    shutil.copyfile(PRIVATE / "preflight/result.json", REG / "preflight.json")
    shutil.copyfile(cal / "results.json", REG / "calibration.json")
    (REG / "check.py").write_text(CLIENT)
    for t, d in tasks().items():
        f = REG / t
        f.mkdir()
        initial = load(cal / t / "feedback.json")
        for a in ["graph", "control"]:
            (f / (a + ".txt")).write_text(prompt(d, a, initial))
        save(f / "policy.json", policy(d))
        for kind, broken in [("starter", True), ("reference", False)]:
            code = source(d, broken)
            require(
                (cal / t / kind / "workflow.lobo").read_text() == code,
                "calibration drift",
            )
            (f / (kind + ".lobo")).write_text(code)
    save(REG / "manifest.json", manifest(REG))


def run():
    out = PRIVATE / "scored"
    require(manifest(REG) == load(REG / "manifest.json"), "registration drift")
    out.mkdir()
    streak = 0
    for i, row in enumerate(schedule()):
        f = REG / row["task"]
        d = tasks()[row["task"]]
        require(
            source(d, True) == (f / "starter.lobo").read_text()
            and policy(d) == load(f / "policy.json"),
            "task drift",
        )
        trial = out / f"{i:02}"
        print(i, row, "starting", flush=True)
        if streak >= 3:
            trial.mkdir()
            save(
                trial / "result.json",
                {"status": "unattempted", "usage": None, "accepted": False},
            )
            continue
        try:
            r = attempt(d, row["arm"], (f / (row["arm"] + ".txt")).read_text(), trial)
        except (
            OSError,
            ValueError,
            KeyError,
            TypeError,
            subprocess.SubprocessError,
        ) as exc:
            r = {
                "status": "infrastructure_error",
                "error": repr(exc),
                "usage": None,
                "accepted": False,
            }
            trial.mkdir(exist_ok=True)
            save(trial / "result.json", r)
        streak = (
            streak + 1 if r["status"] in ("agent_error", "infrastructure_error") else 0
        )
        print(i, r["status"], r["accepted"], r["usage"], flush=True)
    require(manifest(REG) == load(REG / "manifest.json"), "post-run drift")


if __name__ == "__main__":
    import sys

    {"register": register, "run": run}[sys.argv[1]]()
