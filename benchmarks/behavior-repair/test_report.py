import unittest

import report
import study


class Report(unittest.TestCase):
    def setUp(self):
        self.rows = [
            {
                **r,
                "accepted": True,
                "status": "completed",
                "checks": 2,
                "commands": 4,
                "wall_s": 18,
                "usage": {
                    "input_tokens": 90,
                    "cached_input_tokens": 60,
                    "output_tokens": 10,
                    "reasoning_output_tokens": 5,
                },
            }
            for r in study.schedule()
        ]

    def test_count_once(self):
        summary = report.aggregate(self.rows)
        self.assertEqual(summary["arms"]["control"]["known_tokens"], 600)
        self.assertEqual(summary["pairs"]["equal"], 6)

    def test_exclude_unknown_not_failure(self):
        self.rows[1]["usage"] = None
        self.rows[2]["accepted"] = False
        self.rows[2]["usage"]["input_tokens"] = 190
        s = report.aggregate(self.rows)
        self.assertEqual(s["pairs"]["ratios"]["expense"], 2)
        self.assertNotIn("rental", s["pairs"]["ratios"])
        self.assertEqual(s["successful_pairs"]["equal"], 4)
        self.assertEqual(s["arms"]["graph"]["accepted"], 5)

    def test_missing_schedule_rejected(self):
        with self.assertRaises(ValueError):
            report.aggregate(self.rows[:-1] + self.rows[:1])

    def test_skill_and_file_violations(self):
        items = [
            {
                "type": "command_execution",
                "command": "cat /home/luis/.agents/skills/taskvm/SKILL.md",
                "aggregated_output": "x",
            },
            {"type": "file_change", "changes": [{"path": "/work/check.py"}]},
        ]
        self.assertEqual(len(report.audit(items)), 2)

    def test_clean_activity(self):
        self.assertEqual(
            report.audit(
                [
                    {
                        "type": "command_execution",
                        "command": "cat workflow.lobo",
                        "aggregated_output": "x",
                    },
                    {
                        "type": "file_change",
                        "changes": [{"path": "/work/workflow.lobo"}],
                    },
                ]
            ),
            [],
        )


class Drafts(unittest.TestCase):
    def test_replay_exact_revision(self):
        import tempfile
        from pathlib import Path

        with tempfile.TemporaryDirectory() as tmp:
            folder = Path(tmp)
            d = study.tasks()["rental"]
            src = study.source(d, True)
            study.inspect_machine(d, src, folder / "first", "explore")
            w = report.replay(folder / "first", folder / "replayed")
            self.assertEqual(w["observed"], ["Available", "Reserved", "Reserved"])
            self.assertEqual(w["expected"], "Out")
            (folder / "first/workflow.lobo").write_text(study.source(d))
            with self.assertRaises(ValueError):
                report.replay(folder / "first", folder / "bad")
