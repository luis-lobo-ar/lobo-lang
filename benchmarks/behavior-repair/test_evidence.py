import tempfile
import unittest
from pathlib import Path

import evidence
import study


class Evidence(unittest.TestCase):
    def test_native_observations_checked_without_toolchain(self):
        task = study.tasks()["expense"]
        rows = [
            {"state": s, "event": e, "observed": t, "model": t}
            for (s, e), t in study.expected(task).items()
        ]
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for name in ["c.json", "llvm.json"]:
                study.save(p / name, rows)
            self.assertEqual(evidence.errors(p, task), [])
            rows[1]["observed"] = "bad"
            study.save(p / "llvm.json", rows)
            with self.assertRaises(ValueError):
                evidence.errors(p, task)

    def test_missing_edge_is_inconclusive(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp)
            for name in ["c.json", "llvm.json"]:
                study.save(p / name, [])
            with self.assertRaises(ValueError):
                evidence.errors(p, study.tasks()["repair"])

    def test_interactive_summary(self):
        rows = [
            {
                "task": "rental",
                "arm": arm,
                "reported_tokens": 400,
                "accepted": False,
                "commands": 2,
                "checks": 1,
                "wall_s": 17.5,
                "check_results": [{"visible_passed": 5, "wrong_pairs": 1}],
                "native_errors": [],
                "status": "completed",
            }
            for arm in ["control", "graph"]
        ]
        page = evidence.render(rows)
        self.assertIn("rental", page)
        self.assertIn("application/json", page)
        self.assertNotIn("https://", page)
