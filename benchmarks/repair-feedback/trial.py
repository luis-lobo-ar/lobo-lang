"""Three-arm feedback experiment using the registered 0080 execution module read-only."""

import importlib.util
import itertools
import shutil
import sys
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
PREVIOUS = HERE.parent / "behavior-repair"
spec = importlib.util.spec_from_file_location("runner0080", PREVIOUS / "study.py")
b = importlib.util.module_from_spec(spec)
spec.loader.exec_module(b)
old_tasks = b.tasks
define = b.define
ARMS = ("control", "graph", "trace")
PRIVATE = b.ROOT / "benchmarks/private-evidence/feedback-20261229"
SNAP = b.ROOT / "research/snapshots/2026-12-29-repair-feedback"
REG = SNAP / "registration"


def tasks():
    return {
        "locker": define(
            "Vacant Allocated Deposited Notified Collected Overdue Removed Released",
            "Allocate Store Notify Collect Timeout Remove Release Revoke",
            "Vacant Allocate Allocated, Allocated Store Deposited, Deposited Notify Notified, Deposited Collect Collected, Notified Collect Collected, Notified Timeout Overdue, Overdue Remove Removed, Collected Release Released, Removed Release Released, Allocated Revoke Released",
            "Deposited Collect Deposited, Deposited Timeout Overdue, Overdue Collect Collected, Removed Release Removed, Collected Revoke Released, Released Allocate Allocated",
            "The locker begins Vacant. Allocate changes Vacant to Allocated. Only Allocated allows Store to Deposited or Revoke to Released. Notify sends Deposited to Notified. Collect takes either Deposited or Notified to Collected. Only Notified can Timeout to Overdue. Remove takes Overdue to Removed. Release takes Collected or Removed to Released.",
        ),
        "auction": define(
            "Planned Open Bidding Unsold Awarded Invoiced Paid HandedOver Cancelled",
            "Start Bid End Invoice Pay Handover Cancel Default",
            "Planned Start Open, Open Bid Bidding, Open End Unsold, Bidding End Awarded, Awarded Invoice Invoiced, Invoiced Pay Paid, Paid Handover HandedOver, Planned Cancel Cancelled, Open Cancel Cancelled, Awarded Default Unsold, Invoiced Default Unsold",
            "Open End Awarded, Awarded Pay Paid, Invoiced Default Cancelled, Bidding Cancel Cancelled, Unsold Start Open",
            "An auction begins Planned. Start takes Planned to Open. Bid takes Open to Bidding. End takes Open to Unsold but Bidding to Awarded. Invoice takes Awarded to Invoiced, Pay takes Invoiced to Paid and Handover takes Paid to HandedOver. Either Awarded or Invoiced may Default to Unsold. Cancel takes only Planned or Open to Cancelled.",
        ),
        "course": define(
            "Applied Waitlisted Offered Enrolled Attending Completed Dropped Denied Lapsed",
            "Queue Offer Accept Attend Finish Drop Reject Expire",
            "Applied Queue Waitlisted, Applied Offer Offered, Waitlisted Offer Offered, Offered Accept Enrolled, Enrolled Attend Attending, Attending Finish Completed, Applied Drop Dropped, Waitlisted Drop Dropped, Offered Drop Dropped, Enrolled Drop Dropped, Attending Drop Dropped, Applied Reject Denied, Waitlisted Reject Denied, Offered Expire Lapsed",
            "Waitlisted Offer Waitlisted, Applied Accept Enrolled, Offered Reject Denied, Attending Drop Attending, Completed Drop Dropped",
            "Start Applied. Queue places an Applied student on Waitlisted. Both Applied and Waitlisted allow Offer to Offered or Reject to Denied. Accept moves Offered to Enrolled and Expire moves Offered to Lapsed. Attend sends Enrolled to Attending. Finish sends Attending to Completed. Drop yields Dropped from Applied, Waitlisted, Offered, Enrolled and Attending only.",
        ),
        "invoice": define(
            "Prepared Issued Disputed Confirmed Partial Settled WrittenOff Voided Credited",
            "Issue Contest Confirm Deposit Settle WriteOff Void Credit",
            "Prepared Issue Issued, Issued Contest Disputed, Issued Confirm Confirmed, Disputed Confirm Confirmed, Confirmed Deposit Partial, Confirmed Settle Settled, Partial Settle Settled, Confirmed WriteOff WrittenOff, Partial WriteOff WrittenOff, Prepared Void Voided, Issued Void Voided, Disputed Void Voided, Settled Credit Credited",
            "Disputed Confirm Issued, Issued Deposit Partial, Partial Void Voided, Settled Credit Settled, Credited Contest Disputed, Disputed WriteOff WrittenOff",
            "Begin Prepared. Issue takes Prepared to Issued. Contest sends Issued to Disputed. Confirm takes Issued or Disputed to Confirmed. Deposit changes Confirmed to Partial. From either Confirmed or Partial, Settle means Settled and WriteOff means WrittenOff. Void sends Prepared, Issued or Disputed to Voided. Credit sends Settled to Credited.",
        ),
        "printing": define(
            "Received Proofing Revised Approved Queued Printing Bound Dispatched Destroyed Rejected",
            "Proof Revise Approve Queue Print Bind Dispatch Destroy Reject",
            "Received Proof Proofing, Proofing Revise Revised, Proofing Approve Approved, Revised Approve Approved, Approved Queue Queued, Queued Print Printing, Printing Bind Bound, Printing Dispatch Dispatched, Bound Dispatch Dispatched, Queued Destroy Destroyed, Printing Destroy Destroyed, Bound Destroy Destroyed, Received Reject Rejected, Proofing Reject Rejected, Revised Reject Rejected",
            "Proofing Approve Proofing, Revised Reject Destroyed, Received Queue Queued, Printing Dispatch Bound, Bound Destroy Bound, Dispatched Bind Bound, Approved Destroy Destroyed",
            "A print job starts Received. Proof sends Received to Proofing. Revise sends Proofing to Revised. Approve sends Proofing or Revised to Approved. Queue takes Approved to Queued. Print takes Queued to Printing. Bind takes Printing to Bound. Dispatch takes Printing or Bound to Dispatched. Destroy takes Queued, Printing or Bound to Destroyed. Reject moves Received, Proofing or Revised to Rejected.",
        ),
        "catering": define(
            "Inquiry Quoted Tasted Booked Finalized Cooking Served Cleared Declined Cancelled",
            "Quote Taste Book Finalize Cook Serve Clear Decline Cancel",
            "Inquiry Quote Quoted, Quoted Taste Tasted, Quoted Book Booked, Tasted Book Booked, Booked Finalize Finalized, Finalized Cook Cooking, Cooking Serve Served, Served Clear Cleared, Inquiry Decline Declined, Quoted Decline Declined, Tasted Decline Declined, Booked Cancel Cancelled, Finalized Cancel Cancelled, Cooking Cancel Cancelled",
            "Quoted Book Quoted, Inquiry Cancel Cancelled, Tasted Decline Cancelled, Finalized Cook Served, Cooking Cancel Cooking, Served Cancel Cancelled",
            "An event begins Inquiry. Quote sends Inquiry to Quoted. Taste sends Quoted to Tasted. Book changes Quoted or Tasted to Booked. Finalize takes Booked to Finalized. Cook takes Finalized to Cooking. Serve takes Cooking to Served. Clear takes Served to Cleared. Decline takes Inquiry, Quoted or Tasted to Declined. Cancel takes Booked, Finalized or Cooking to Cancelled.",
        ),
    }


def schedule():
    return [
        {"task": task, "arm": arm}
        for task, order in zip(tasks(), itertools.permutations(ARMS), strict=True)
        for arm in order
    ]


def feedback(result, arm):
    b.require(arm in ARMS, "unregistered arm")
    if arm == "graph" or "error" in result:
        return result
    response = {"samples": result["samples"]}
    if arm == "trace" and result["witness"] is not None:
        response["witness"] = result["witness"]
    return response


# Bind the frozen driver's existing callbacks in this process only.
b.tasks = tasks
b.schedule = schedule
b.feedback = feedback
b.PRIVATE = PRIVATE
b.REG = REG


def tokens(row):
    usage = row.get("usage") or {}
    if all(
        type(usage.get(k)) is int and usage[k] >= 0
        for k in ("input_tokens", "output_tokens")
    ):
        return usage["input_tokens"] + usage["output_tokens"]
    return None


def stats(ratios):
    values = list(ratios.values())
    return {
        "n": len(values),
        "median": median(values) if values else None,
        "less": sum(v < 1 for v in values),
        "equal": sum(v == 1 for v in values),
        "more": sum(v > 1 for v in values),
        "ratios": ratios,
    }


def summarize(rows):
    b.require(
        [{"task": r["task"], "arm": r["arm"]} for r in rows] == schedule(),
        "assignment mismatch",
    )
    arms = {}
    for arm in ARMS:
        group = [r for r in rows if r["arm"] == arm]
        known = [tokens(r) for r in group if tokens(r) is not None]
        times = [r["wall_s"] for r in group if "wall_s" in r]
        arms[arm] = {
            "accepted": sum(r["accepted"] for r in group),
            "known_tokens": sum(known),
            "known_usage": len(known),
            "median_wall_s": median(times) if times else None,
            "commands": sum(r.get("commands", 0) for r in group),
            "checks": sum(r.get("checks", 0) for r in group),
        }
    result = {"arms": arms}
    for num, den in [("trace", "control"), ("trace", "graph"), ("graph", "control")]:
        ratios = {}
        successes = {}
        for task in tasks():
            pair = {r["arm"]: r for r in rows if r["task"] == task}
            a, c = pair[num], pair[den]
            if tokens(a) is not None and tokens(c):
                ratios[task] = tokens(a) / tokens(c)
                if a["accepted"] and c["accepted"]:
                    successes[task] = ratios[task]
        result[num + "/" + den] = {**stats(ratios), "successful": stats(successes)}
    return result


original_manifest = b.manifest


def manifest(folder):
    m = original_manifest(folder)
    m.update(
        format="lobo.repair.feedback/1",
        baseline="763056a242475901884bb15cfe044a2f223a7b41",
    )
    previous = b.load(
        b.ROOT
        / "research/snapshots/2026-12-29-behavior-repair/registration/manifest.json"
    )
    for k in (
        "cli",
        "compiler",
        "model",
        "reasoning",
        "invocation",
        "commands",
        "seconds",
        "submissions",
        "hard_token_cap",
    ):
        b.require(m[k] == previous[k], k + " changed")
    for path in [
        HERE / "trial.py",
        HERE / "test_trial.py",
        b.ROOT / "decisions/0081-repair-feedback.md",
        PREVIOUS / "report.py",
    ]:
        m["inputs"][str(path.relative_to(b.ROOT))] = b.digest(path)
    return m


b.manifest = manifest


def register():
    REG.mkdir(parents=True)
    cal = PRIVATE / "calibration"
    shutil.copyfile(PRIVATE / "preflight/result.json", REG / "preflight.json")
    shutil.copyfile(cal / "results.json", REG / "calibration.json")
    (REG / "check.py").write_text(b.CLIENT)
    for t, d in tasks().items():
        f = REG / t
        f.mkdir()
        initial = b.load(cal / t / "feedback.json")
        for arm in ARMS:
            (f / (arm + ".txt")).write_text(b.prompt(d, arm, initial))
        b.save(f / "policy.json", b.policy(d))
        for kind, broken in [("starter", True), ("reference", False)]:
            code = b.source(d, broken)
            b.require(
                (cal / t / kind / "workflow.lobo").read_text() == code
                and b.load(cal / t / kind / "policy.json") == b.policy(d),
                "calibration drift",
            )
            (f / (kind + ".lobo")).write_text(code)
    b.save(REG / "manifest.json", manifest(REG))


if __name__ == "__main__":
    {"register": register, "run": b.run}[sys.argv[1]]()
