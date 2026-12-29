"""Render only validated identifiers. All backends share the same finite table."""

from json import dumps


def lean(m):
    def variant(name, cases):
        return f"inductive {name} where\n" + "".join(f"  | v{x}\n" for x in cases)

    def function(name, pairs):
        lines = [f"def {name} : State → Event → State"]
        lines.extend(f"  | .v{s}, .v{e} => .v{t}" for (s, e), t in pairs)
        return "\n".join(lines)

    # The second function comes only from the independent policy.
    return "\n".join(
        [
            "import Init\nnamespace Machine",
            variant("State", m.states),
            variant("Event", m.events),
            function("step", m.table.items()),
            function("expected", ((k, m.expected(*k)[1]) for k in m.table)),
            f"def initial : State := .v{m.start}",
            f"def required : State := .v{m.policy['start']}",
            """
theorem start_ok : initial = required := by rfl
theorem step_ok (s : State) (e : Event) : step s e = expected s e := by
  cases s <;> cases e <;> rfl

def run (f : State → Event → State) (s : State) (es : List Event) : State :=
  es.foldl f s

theorem all_traces (es : List Event) :
    run step initial es = run expected required es := by
  suffices h : ∀ (s : State), run step s es = run expected s es by
    rw [start_ok, h]
  induction es with
  | nil => intro s; rfl
  | cons e es ih =>
    intro s
    change run step (step s e) es = run expected (expected s e) es
    rw [step_ok, ih]

#print axioms start_ok
#print axioms step_ok
#print axioms all_traces
end Machine
""",
        ]
    )


def tla(m):
    def cases(pairs):
        return "\n    [] ".join(
            f's = "{s}" /\\ e = "{e}" -> "{t}"' for (s, e), t in pairs
        )

    def domain(names):
        return "{" + ", ".join(map(dumps, names)) + "}"

    return rf'''--------------------------- MODULE Machine ---------------------------
VARIABLES previous, event, current
vars == <<previous, event, current>>
Events == {domain(m.events)}
Terminal == {domain(m.policy["terminal"])}
Step(s,e) == CASE {cases(m.table.items())}
Expected(s,e) == CASE {cases((k, m.expected(*k)[1]) for k in m.table)}
Init == /\ current = "{m.start}" /\ previous = current /\ event = ""
Next == \E e \in Events : /\ previous' = current /\ event' = e
                           /\ current' = Step(current,e)
Advance == Next /\ current' # current
Spec == Init /\ [][Next]_vars /\ WF_vars(Advance)
Conforms == IF event = "" THEN current = "{m.policy["start"]}"
            ELSE current = Expected(previous,event)
TerminalStable == previous \in Terminal => current = previous
Completion == <>[](current \in Terminal)
=======================================================================
'''


def diagrams(m, out):
    states = ["stateDiagram-v2", f"    [*] --> {m.start}"]
    dot = [
        "digraph Machine {",
        'rankdir=LR; bgcolor="#f8fafc"; pad=0.35; nodesep=0.5;',
        'node [shape=box, style="rounded,filled", color="#235569", fillcolor="#e1f4fa", fontname="sans-serif"];',
        'edge [fontname="sans-serif", color="#235569", fontcolor="#235569"];',
        '"__init" [shape=point];',
        f'"__init" -> "{m.start}";',
    ]
    requirements = ["flowchart LR"]
    for i, row in enumerate(m.edges()):
        s, e, t = row["state"], row["event"], row["target"]
        bad = t != row["expected"]
        if s != t or bad:
            states.append(f"    {s} --> {t}: {e}")
            color = "#b42318" if bad else "#235569"
            dot.append(f'"{s}" -> "{t}" [label=" {e} ", color="{color}"];')
        if s != row["expected"] or bad:
            requirements.append(
                f'    R{i}["{row["rule"]}"] --> E{i}["{s} + {e} → {t}"]'
            )
    for s in m.policy["terminal"]:
        states.append(f"    {s} --> [*]")
        dot.append(f'"{s}" [peripheries=2, fillcolor="#daf5e3"];')
    dot.append("}")
    sequence = ["sequenceDiagram", "    participant Client", "    participant Machine"]
    path = max(m.paths().values(), key=len)
    s = m.start
    for e in path:
        sequence.extend(
            [
                f"    Client->>Machine: {e} ({s})",
                f"    Machine-->>Client: {m.table[s, e]}",
            ]
        )
        s = m.table[s, e]
    types = [
        "flowchart LR",
        "    initial --> State",
        "    State --> step",
        "    Event --> step",
        "    step --> State",
        '    State["State · ' + ", ".join(m.states) + '"]',
        '    Event["Event · ' + ", ".join(m.events) + '"]',
    ]
    for name, lines in [
        ("states.mmd", states),
        ("states.dot", dot),
        ("requirements.mmd", requirements),
        ("sequence.mmd", sequence),
        ("types.mmd", types),
    ]:
        (out / name).write_text("\n".join(lines) + "\n")


def emit(m, out):
    (out / "Machine.lean").write_text(lean(m))
    (out / "Machine.tla").write_text(tla(m))
    (out / "Machine.cfg").write_text(
        "SPECIFICATION Spec\nINVARIANT Conforms TerminalStable\nPROPERTY Completion\n"
    )
    diagrams(m, out)
