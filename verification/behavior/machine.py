"""Finite, total, single-step machines lowered from Lobo checked/1.0."""

import re
from collections import deque
from dataclasses import dataclass


def require(condition, message):
    if not condition:
        raise ValueError(message)


def fields(obj, keys):
    require(
        isinstance(obj, dict) and set(obj) == set(keys.split()), "invalid policy fields"
    )


def distinct(items):
    return len(items) == len(set(items))


def identifier(name):
    return isinstance(name, str) and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]{0,63}", name)


def lower(block):
    """Visit all branches before evaluation. Never skip an unsupported dead arm."""
    require(not block["bindings"], "unsupported bindings in machine")
    return expression(block["value"])


def expression(node):
    kind = node["kind"]
    if kind == "Name":
        return lambda env: env[node["name"]]
    if kind == "Variant" and node["payload"] is None:
        return lambda env: node["case"]
    if kind == "Binary" and node["op"] in ("==", "!="):
        left, right = expression(node["left"]), expression(node["right"])
        return lambda env: (left(env) == right(env)) == (node["op"] == "==")
    if kind == "If":
        test = expression(node["condition"])
        yes, no = lower(node["then_block"]), lower(node["else_block"])
        return lambda env: (yes if test(env) else no)(env)
    if kind == "Match":
        subject = expression(node["subject"])
        arms = {a["case"]: lower(a["body"]) for a in node["arms"]}
        return lambda env: arms[subject(env)](env)
    raise ValueError("unsupported machine expression: " + kind)


@dataclass
class Machine:
    policy: dict
    state_id: str
    event_id: str
    states: list
    events: list
    start: str
    table: dict
    rules: dict

    @classmethod
    def build(cls, program, p):
        fields(p, "format initial step start terminal transitions")
        require(p["format"] == "lobo.machine/1", "unsupported policy version")
        fns = {f["id"]: f for f in program["functions"]}
        require(
            len(fns) == 2 and set(fns) == {p["initial"], p["step"]},
            "expected just initial and step functions matching the policy IDs",
        )
        initial, step = fns[p["initial"]], fns[p["step"]]
        for f in fns.values():
            require(
                not (f["actions"] or f["requires"] or f["ensures"]),
                "machine functions must be pure and free of runtime contracts",
            )
        args = step["parameters"]
        require(
            not initial["parameters"]
            and len(args) == 2
            and initial["output"] == step["output"] == args[0]["ty"],
            "expected initial() -> S and step(S, E) -> S",
        )
        variants = {v["id"]: v for v in program["variants"]}

        def domain(arg):
            ty = arg["ty"]
            require(
                isinstance(ty, dict) and "Variant" in ty, "expected a finite variant"
            )
            cases = variants[ty["Variant"]]["cases"]
            require(
                1 <= len(cases) <= 16
                and all(c["payload"] is None and identifier(c["name"]) for c in cases),
                "expected 1..16 plain cases",
            )
            return ty["Variant"], [c["name"] for c in cases]

        sid, states = domain(args[0])
        eid, events = domain(args[1])
        require(sid != eid, "state and event need distinct nominal types")
        terminals = p["terminal"]
        require(
            p["start"] in states
            and isinstance(terminals, list)
            and terminals
            and distinct(terminals)
            and set(terminals) <= set(states),
            "invalid initial or terminal states",
        )
        rules = {}
        require(
            isinstance(p["transitions"], dict) and p["transitions"],
            "missing policy transitions",
        )
        for name, row in p["transitions"].items():
            require(
                identifier(name)
                and name not in ("terminal", "unchanged", "initial", "reachability"),
                "invalid or reserved rule name",
            )
            require(isinstance(row, list) and len(row) == 3, "expected [from,event,to]")
            s, e, t = row
            require(
                s in states
                and e in events
                and t in states
                and t != s
                and s not in terminals,
                "invalid transition " + name,
            )
            require((s, e) not in rules, "duplicate transition " + name)
            rules[s, e] = name, t
        require(
            {s for s, _ in rules} == set(states) - set(terminals),
            "each nonterminal needs an outgoing rule",
        )
        evaluate = lower(step["body"])
        table = {
            (s, e): evaluate({args[0]["name"]: s, args[1]["name"]: e})
            for s in states
            for e in events
        }
        return cls(
            p, sid, eid, states, events, lower(initial["body"])({}), table, rules
        )

    def expected(self, s, e):
        default = "terminal" if s in self.policy["terminal"] else "unchanged"
        return self.rules.get((s, e), (default, s))

    def edges(self):
        for (s, e), t in self.table.items():
            name, expected = self.expected(s, e)
            yield {
                "state": s,
                "event": e,
                "target": t,
                "rule": name,
                "expected": expected,
            }

    def paths(self):
        paths = {self.start: []}
        queue = deque([self.start])
        while queue:
            s = queue.popleft()
            for e in self.events:
                t = self.table[s, e]
                if t not in paths:
                    paths[t] = paths[s] + [e]
                    queue.append(t)
        return paths

    def violations(self):
        paths = self.paths()
        if self.start != self.policy["start"]:
            yield {
                "rule": "initial",
                "expected": self.policy["start"],
                "target": self.start,
                "events": [],
            }
        for row in self.edges():
            if row["target"] != row["expected"]:
                path = paths.get(row["state"])
                yield dict(
                    **row, events=None if path is None else path + [row["event"]]
                )
        for s in self.states:
            if s not in paths:
                yield {"rule": "reachability", "state": s, "events": None}

    def graph(self):
        return {
            "format": "lobo.behavior.graph/1",
            "step": self.policy["step"],
            "initial": self.policy["initial"],
            "start": self.start,
            "state_type": self.state_id,
            "event_type": self.event_id,
            "states": self.states,
            "events": self.events,
            "terminal": self.policy["terminal"],
            "actions": [],
            "permissions": [],
            "edges": list(self.edges()),
            "paths": self.paths(),
        }
