"""Render the recorded run, without doing a new simulation or issuing network requests."""

import json
import sys
from pathlib import Path

from campaign import compare_pairs, digest, require, rows


def observations(trace):
    result = []
    for i, row in enumerate(trace):
        if "pair" not in row:
            continue
        require(i >= 3, "incomplete observation")
        request, stored, decision = trace[i - 3 : i]
        state, event = row["pair"]
        head = stored.get("actual_head")
        require(
            head and head[1:] == [row["version"], row["observed"]],
            "wrong persisted value",
        )
        require(
            request.get("method") == "POST"
            and request.get("path") == f"/orders/{head[0]}/{event.lower()}",
            "wrong request",
        )
        require(
            [decision.get("before"), decision.get("event"), decision.get("after")]
            == [state, event, row["observed"]],
            "mismatched decision",
        )
        result.append({**row, **request})
    return result


def render(folder, output):
    summary = json.loads((folder / "results.json").read_text())
    require(summary["status"] == "passed", "run incomplete")
    proof = folder / "proof"
    receipt = json.loads((proof / "report.json").read_text())
    for name in ("graph.json", "states.svg", "portrait.svg"):
        require(
            digest(proof / name) == receipt["artifacts"][name], "graph artifact drift"
        )
    graph = json.loads((proof / "graph.json").read_text())
    cases = observations(rows(folder / "c"))
    require(cases == observations(rows(folder / "llvm")), "backend disagreement")
    compare_pairs(graph, cases)
    html = Path(__file__).with_name("view.html.in").read_text()
    for name in ["states", "portrait"]:
        svg = (proof / (name + ".svg")).read_text()
        fragment = svg[svg.index("<svg") :].replace('id="', f'id="{name}-')
        html = html.replace("<!--" + name + "-->", fragment)
    data = {
        "cases": cases,
        "graph": graph,
        "proof": receipt["base"],
        "builds": summary["baselines"],
        "faults": summary["mutants"],
    }
    with output.open("x") as f:
        f.write(html.replace("/*DATA*/", json.dumps(data).replace("<", r"\u003c")))


if __name__ == "__main__":
    render(Path(sys.argv[1]), Path(sys.argv[2]))
