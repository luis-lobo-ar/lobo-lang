import tempfile
import unittest
from pathlib import Path

import study


class Isolation(unittest.TestCase):
    def test_real_mounts(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp)
            (path / "visible").touch()
            probe = "set -e; test -f visible; test ! -e /home/luis; test ! -e /home/agent/.agents; test ! -e /home/agent/.codex/skills; test ! -e /home/agent/dev; touch inside; codex --version"
            p = study.isolated(path, ["bash", "-c", probe], timeout=5)
            self.assertEqual(p.returncode, 0, p.stderr)
            self.assertTrue((path / "inside").exists())


class Design(unittest.TestCase):
    def test_balanced_and_matched(self):
        rows = study.schedule()
        self.assertEqual(len(rows), 12)
        self.assertEqual(sum(x["arm"] == "graph" for x in rows[::2]), 3)
        for a, b in zip(rows[::2], rows[1::2]):
            self.assertEqual(a["task"], b["task"])
            self.assertEqual({a["arm"], b["arm"]}, {"graph", "control"})
            d = study.tasks()[a["task"]]
            self.assertGreaterEqual(len(d["faults"]), 3)
            self.assertEqual(
                len(study.expected(d)), 1 + len(d["states"]) * len(d["events"])
            )
            self.assertEqual(
                study.source(d).split("match")[0],
                study.source(d, True).split("match")[0],
            )

    def test_acceptance(self):
        for status, c, r, good in [
            ("completed", 16, 6, True),
            ("completed", 17, 6, False),
            ("completed", 16, 7, False),
            ("timeout", 0, 0, False),
        ]:
            self.assertEqual(study.accept(status, c, r, True, True), good)
        self.assertFalse(study.accept("completed", 0, 0, False, True))
        self.assertFalse(study.accept("completed", 0, 0, True, False))

    def test_reject_mutated_candidate(self):
        d = study.tasks()["rental"]
        src = study.source(d)
        self.assertTrue(study.eligible(d, src))
        self.assertFalse(study.eligible(d, src.replace("pilot.step", "pilot.patch")))
        self.assertFalse(study.eligible(d, src.replace("Available", "Free")))

    def test_oracle(self):
        d = study.tasks()["rental"]
        self.assertEqual(study.expected(d)["Reserved", "Collect"], "Out")
        self.assertEqual(study.expected(d)["Returned", "Collect"], "Returned")
        self.assertFalse(study.compare(d, []))
        self.assertFalse(
            study.compare(
                d,
                [
                    {"state": s, "event": e, "observed": t}
                    for (s, e), t in study.expected(d).items()
                ]
                * 2,
            )
        )


class Calibration(unittest.TestCase):
    def test_native_and_graph(self):
        d = study.tasks()["rental"]
        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            for broken in (True, False):
                out = folder / str(broken)
                r = study.check(d, study.source(d, broken), out)
                self.assertEqual(sum(not x["ok"] for x in r["samples"]), int(broken))
                self.assertEqual(bool(r["witness"]), broken)
                self.assertNotIn("graph", study.feedback(r, "control"))
                self.assertNotIn("witness", study.feedback(r, "control"))
                self.assertIn("Reserved", study.feedback(r, "graph")["graph"])
                self.assertEqual(
                    study.feedback(r, "control")["samples"],
                    study.feedback(r, "graph")["samples"],
                )


class Runner(unittest.TestCase):
    def test_isolated_mail_and_timeout(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            d = study.tasks()["expense"]
            r = study.attempt(
                d,
                "control",
                "test",
                out,
                ["bash", "-c", "python3 check.py; sleep 15"],
                limit=4,
            )
            self.assertEqual(r["status"], "timeout")
            self.assertFalse(r["accepted"])
            self.assertEqual(r["checks"], 1)
            self.assertNotIn("graph", study.load(out / "checks.json")[0]["feedback"])
            self.assertIsNone(r["usage"])

    def test_budget_and_integrity(self):
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp) / "run"
            d = study.tasks()["expense"]
            cmd = [
                "bash",
                "-c",
                'echo x > check.py; for n in {1..7}; do touch "$n.req"; done; sleep 3',
            ]
            r = study.attempt(d, "graph", "test", out, cmd, limit=5)
            self.assertEqual(r["status"], "check_limit")
            self.assertFalse(r["intact"])
            self.assertFalse(r["accepted"])

    def test_commands_count_once(self):
        events = [
            {"type": "item.started", "item": {"type": "command_execution", "id": "x"}},
            {
                "type": "item.completed",
                "item": {"type": "command_execution", "id": "x"},
            },
        ]
        self.assertEqual(study.command_count(events), 1)

    def test_both_arms_share_prompt(self):
        d = study.tasks()["repair"]
        example = {"samples": [], "graph": {"Logged": {}}, "witness": None}
        a, b = [study.prompt(d, arm, example) for arm in ["control", "graph"]]
        self.assertTrue(b.startswith(a))
        self.assertNotIn("witness", a)
        self.assertIn("witness", b)
