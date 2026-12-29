import itertools
import tempfile
import unittest
from pathlib import Path

import trial as t


class Protocol(unittest.TestCase):
    def test_all_six_orders_and_fresh_inputs(self):
        rows = t.schedule()
        orders = set()
        self.assertEqual(18, len(rows))
        self.assertFalse(set(t.tasks()) & set(t.old_tasks()))
        for start in range(0, 18, 3):
            group = rows[start : start + 3]
            self.assertEqual(len({r["task"] for r in group}), 1)
            orders.add(tuple(r["arm"] for r in group))
        self.assertEqual(orders, set(itertools.permutations(t.ARMS)))
        self.assertEqual(len({r["task"] for r in rows}), 6)

    def test_same_start_and_failure_only(self):
        d = next(iter(t.tasks().values()))
        failure = {
            "samples": [{"ok": True}],
            "graph": {"B": {}},
            "witness": {"events": ["X"], "target": "B", "expected": "A"},
        }
        good = {**failure, "witness": None}
        for case in [failure, good]:
            base = t.b.prompt(d, "control", case)
            self.assertEqual(t.b.prompt(d, "trace", case), base)
            self.assertTrue(t.b.prompt(d, "graph", case).startswith(base))
            self.assertNotIn("witness", base)
            self.assertEqual(t.feedback(case, "graph"), case)
            self.assertEqual(t.feedback(case, "control"), {"samples": case["samples"]})
        self.assertEqual(t.feedback(good, "trace"), t.feedback(good, "control"))
        self.assertEqual(
            t.feedback(failure, "trace"),
            {"samples": failure["samples"], "witness": failure["witness"]},
        )
        for arm in t.ARMS:
            self.assertEqual(
                t.feedback({"error": "invalid"}, arm), {"error": "invalid"}
            )
        with self.assertRaises(ValueError):
            t.feedback(failure, "invalid")

    def test_matching_native_samples_can_hide_a_failure(self):
        d = next(iter(t.tasks().values()))
        partial = {**d, "faults": d["faults"][1:]}
        with tempfile.TemporaryDirectory() as tmp:
            out = Path(tmp)
            bad = t.b.check(d, t.b.source(partial, True), out / "bad")
            self.assertTrue(all(x["ok"] for x in bad["samples"]))
            self.assertTrue(t.feedback(bad, "trace")["witness"]["events"])
            self.assertNotIn("witness", t.feedback(bad, "control"))
            good = t.b.check(d, t.b.source(d), out / "good")
            self.assertEqual(t.feedback(good, "trace"), t.feedback(good, "control"))

    def test_seeds_and_limits(self):
        for d in t.tasks().values():
            self.assertEqual(len(set(t.b.sample_pairs(d))), 5)
            for s, e, v in d["faults"]:
                self.assertNotEqual(t.b.expected(d)[s, e], v)
        for commands, checks, accepted in [
            (16, 6, True),
            (17, 6, False),
            (16, 7, False),
        ]:
            self.assertEqual(
                t.b.accept("completed", commands, checks, True, True), accepted
            )
        self.assertFalse(t.b.accept("timeout", 0, 0, True, True))
        self.assertFalse(t.b.accept("completed", 0, 0, True, False))


class Metrics(unittest.TestCase):
    def test_usage_missing_in_disjoint_arms(self):
        rows = [
            {
                **r,
                "accepted": True,
                "usage": {
                    "input_tokens": 90,
                    "output_tokens": 10,
                    "cached_input_tokens": 70,
                    "reasoning_output_tokens": 5,
                },
            }
            for r in t.schedule()
        ]
        rows[0]["usage"] = None
        rows[1]["accepted"] = False
        rows[2]["usage"]["output_tokens"] = 60
        result = t.summarize(rows)
        self.assertEqual(result["trace/control"]["n"], 5)
        self.assertEqual(result["trace/graph"]["ratios"]["locker"], 1.5)
        self.assertEqual(result["trace/graph"]["successful"]["n"], 5)
        self.assertEqual(result["arms"]["trace"]["known_tokens"], 650)
        with self.assertRaises(ValueError):
            t.summarize(rows[1:])

    def test_real_client_sees_failure_only(self):
        with tempfile.TemporaryDirectory() as tmp:
            d = next(iter(t.tasks().values()))
            p = Path(tmp) / "trial"
            r = t.b.attempt(
                d, "trace", "probe", p, ["bash", "-c", "python3 check.py"], limit=10
            )
            response = t.b.load(p / "checks.json")[0]["feedback"]
            self.assertEqual(r["checks"], 1)
            self.assertEqual(set(response), {"samples", "witness"})
            self.assertTrue(response["witness"]["events"])
