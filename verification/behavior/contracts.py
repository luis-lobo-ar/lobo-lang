"""Generate linear Int obligations with explicit bounds on each evaluated I64 operation."""

import json
import re
import tempfile
from pathlib import Path

from machine import fields, require

MIN, MAX = -(2**63), 2**63 - 1
OPS = {
    "==": "=",
    "!=": "≠",
    "<=": "≤",
    ">=": "≥",
    "<": "<",
    ">": ">",
    "&&": "∧",
    "||": "∨",
    "+": "+",
    "-": "-",
}


def bounded(x):
    return f"(({MIN} : Int) ≤ {x} ∧ {x} ≤ {MAX})"


def both(items):
    return " ∧ ".join(items) or "True"


def term(node, env):
    """Return value and sufficient+necessary arithmetic safety on the evaluated path."""
    kind = node["kind"]
    if kind == "Name":
        return env[node["name"]], []
    if kind == "Literal" and node["value"]["type"] == "I64":
        x = int(node["value"]["value"])
        return f"({x} : Int)", []
    require(kind == "Binary" and node["op"] in OPS, "unsupported contract expression")
    op = node["op"]
    x, first = term(node["left"], env)
    y, second = term(node["right"], env)
    value = f"({x} {OPS[op]} {y})"
    if op in ("&&", "||") and second:
        guard = x if op == "&&" else "¬ " + x
        second = [f"({guard} → ({both(second)}))"]
    checks = first + second
    if op in ("+", "-"):
        checks.append(bounded(value))
    return value, checks


def generate(program, policy):
    fields(policy, "format witnesses")
    witnesses = policy["witnesses"]
    require(
        policy["format"] == "lobo.contracts/1"
        and isinstance(witnesses, dict)
        and witnesses
        and set(witnesses) == {f["id"] for f in program["functions"]},
        "expected one nonvacuity witness per checked function ID",
    )
    lines = ["import Std", "namespace Contracts"]
    index = {}
    for i, f in enumerate(program["functions"]):
        args = f["parameters"]
        require(
            args
            and all(a["ty"] == "I64" for a in args)
            and f["output"] == "I64"
            and not f["actions"]
            and not f["body"]["bindings"]
            and len(f["requires"]) == len(f["ensures"]) == 1,
            "expected pure I64 functions with one precondition, expression and postcondition",
        )
        sample = witnesses[f["id"]]
        require(
            isinstance(sample, list)
            and len(sample) == len(args)
            and all(type(x) == int and MIN <= x <= MAX for x in sample),
            "invalid witness",
        )
        env = {a["name"]: f"x{k}" for k, a in enumerate(args)}
        binder = "(" + " ".join(env.values()) + " : Int)"
        bounds = both(map(bounded, env.values()))
        pre, pre_checks = term(f["requires"][0], env)
        body, body_checks = term(f["body"]["value"], env)
        post, post_checks = term(f["ensures"][0], dict(env, result=body))
        constants = {a["name"]: f"({x} : Int)" for a, x in zip(args, sample)}
        witness, _ = term(f["requires"][0], constants)
        for name, goal in [
            ("witness", witness),
            ("pre_range", both(pre_checks)),
            ("body_range", both(body_checks)),
            ("post_range", both(post_checks)),
            ("postcondition", post),
        ]:
            signature = "" if name == "witness" else f"{binder} (bounds : {bounds})"
            if name not in ("pre_range", "witness"):
                signature += f" (pre : {pre})"
            proof = (
                "decide"
                if name == "witness"
                else ("trivial" if goal == "True" else "omega")
            )
            token = f"f{i}_{name}"
            lines.append(f"theorem {token} {signature} : {goal} := by {proof}")
            index[token] = (f["id"], name, len(lines))
            lines.append(f"#print axioms {token}")
    return "\n".join(lines + ["end Contracts", ""]), index


def prove(program, policy, out, report, lean, run, write, lobo, digest):
    source, index = generate(program, policy)
    (out / "Contracts.lean").write_text(source)
    code, text = run([lean, "Contracts.lean"], out, "lean.log")
    obligations = report["obligations"] = {}
    errors = {}
    for match in re.finditer(r"Contracts\.lean:(\d+):\d+: error: (.*)", text):
        errors[int(match[1])] = match[2]
    for token, (ident, name, line) in index.items():
        if line in errors:
            require(
                "omega" in errors[line] or "decide" in errors[line],
                "unexpected Lean diagnostic, see lean.log",
            )
            status = "unproven"
        else:
            audit = re.search(rf"^'Contracts\.{token}' (.*)$", text, re.MULTILINE)
            require(
                audit
                and (
                    audit[1] == "does not depend on any axioms"
                    or re.fullmatch(
                        r"depends on axioms: \[(propext|Classical.choice|Quot.sound)(, (propext|Classical.choice|Quot.sound))*\]",
                        audit[1],
                    )
                ),
                "failed axiom audit for " + token,
            )
            status = "proved"
        obligations.setdefault(ident, {})[name] = status
    require(
        bool(errors) == bool(code) and set(errors) <= {v[2] for v in index.values()},
        "unexpected Lean failure, see lean.log",
    )
    if errors:
        report["lean"] = "unproven"
        return "unproven"
    report["lean"] = "proved"
    report["native"] = {}
    observations = {}
    for backend in ("c", "llvm"):
        with tempfile.TemporaryDirectory() as scratch:
            binary = Path(scratch) / "contracts"
            run(
                [lobo, "compile", "input.lobo", "--backend", backend, "-o", binary], out
            )
            report["tools"][backend + "_binary"] = digest(binary)
            rows = {}
            for ident, inputs in policy["witnesses"].items():
                args = [binary, "--entry", ident]
                for n in inputs:
                    args.extend(["--arg", f"I64:{n}"])
                r = json.loads(run(args, out)[1])
                require(
                    r["status"] == "ok"
                    and r["kind"] == "value"
                    and r["value"]["type"] == "I64",
                    "witness failed at runtime",
                )
                rows[ident] = r["value"]
            write(out / (backend + ".json"), rows)
            observations[backend] = rows
            report["native"][backend] = len(rows)
    require(observations["c"] == observations["llvm"], "backend disagreement")
    return "passed"
