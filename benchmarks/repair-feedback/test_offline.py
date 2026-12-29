import tempfile
import unittest
from copy import deepcopy
from pathlib import Path

import offline
import trial as t


class Readback(unittest.TestCase):
    def test_missing_and_changed_results_rejected(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            (p / "one").write_text("a")
            pins = {"one": t.b.digest(p / "one")}
            offline.pins(p, pins)
            (p / "one").write_text("b")
            with self.assertRaises(ValueError):
                offline.pins(p, pins)
            (p / "one").unlink()
            with self.assertRaises(ValueError):
                offline.pins(p, pins)

    def test_recompute_submission_summary(self):
        d = t.tasks()["locker"]
        r = {
            "errors": 0,
            "sample_passes": 5,
            "shown": False,
            "wrong_pairs": [],
            "feedback": {
                "samples": [
                    {
                        "state": s,
                        "event": e,
                        "expected": t.b.expected(d)[s, e],
                        "got": t.b.expected(d)[s, e],
                        "ok": True,
                    }
                    for s, e in t.b.sample_pairs(d)
                ]
            },
        }
        offline.verify_feedback("trace", d, r)
        for key, val in [("errors", 3), ("shown", True), ("sample_passes", 3)]:
            with self.assertRaises(ValueError):
                offline.verify_feedback("trace", d, {**r, key: val})
        altered = deepcopy(r)
        altered["feedback"]["graph"] = {}
        with self.assertRaises(ValueError):
            offline.verify_feedback("trace", d, altered)

    def test_established_failure_must_be_present(self):
        d = t.tasks()["locker"]
        with self.assertRaises(ValueError):
            offline.verify_feedback(
                "control",
                d,
                {
                    "errors": 1,
                    "shown": False,
                    "feedback": {"samples": []},
                    "wrong_pairs": [],
                },
            )
