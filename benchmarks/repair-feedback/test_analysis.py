import unittest
from copy import deepcopy

import analysis as a
import trial as t


class Evidence(unittest.TestCase):
    def setUp(self):
        self.d = t.tasks()["locker"]
        self.table = [
            {"state": s, "event": e, "observed": target, "model": target}
            for (s, e), target in t.b.expected(self.d).items()
        ]
        self.witness = {
            "events": ["Allocate", "Revoke"],
            "expected": "Released",
            "target": "Allocated",
            "state": "Allocated",
            "event": "Revoke",
            "rule": "Allocated_Revoke",
        }
        self.response = {"samples": [{"ok": True}] * 5, "witness": self.witness}

    def test_complete_native_observations(self):
        self.assertEqual(a.native_errors(self.d, self.table, self.table), [])
        for broken in [
            self.table[:-1],
            self.table[1:] + self.table[1:2],
            self.table * 2,
        ]:
            with self.assertRaises(ValueError):
                a.native_errors(self.d, broken, broken)
        altered = deepcopy(self.table)
        altered[0]["observed"] = "bad"
        with self.assertRaises(ValueError):
            a.native_errors(self.d, self.table, altered)

    def test_withheld_and_missing_diagnoses(self):
        sample = {"samples": self.response["samples"]}
        self.assertFalse(a.disclosure("control", sample, self.witness))
        self.assertTrue(a.disclosure("trace", self.response, self.witness))
        self.assertFalse(a.disclosure("trace", sample, None))
        for arm, response, w in [
            ("control", self.response, self.witness),
            ("graph", self.response, self.witness),
            ("trace", {**self.response, "graph": {}}, self.witness),
            ("trace", sample, self.witness),
            ("trace", {**sample, "witness": None}, None),
        ]:
            with self.assertRaises(ValueError):
                a.disclosure(arm, response, w)

    def test_missing_check_is_not_a_correct_draft(self):
        result = a.draft_summary(
            [
                {"drafts": []},
                {"drafts": [{"errors": None}]},
                {"drafts": [{"errors": 1, "shown": True}, {"errors": 0}]},
                {"drafts": [{"errors": 0}]},
            ]
        )
        self.assertEqual(result["first_correct"], 1)
        self.assertEqual(result["no_submission"], 1)
        self.assertEqual(result["witnesses_shown"], 1)
        self.assertEqual(result["invalid_first"], 1)

    def test_replay_requires_all_events(self):
        rows = [
            {"state": None, "event": None, "observed": "Vacant", "model": "Vacant"},
            {
                "state": "Vacant",
                "event": "Allocate",
                "observed": "Allocated",
                "model": "Allocated",
            },
            {
                "state": "Allocated",
                "event": "Revoke",
                "observed": "Allocated",
                "model": "Allocated",
            },
        ]
        a.validate_trace(self.d, self.witness, rows)
        for broken in [rows[1:], rows[:-1], [rows[0], rows[1], rows[1]]]:
            with self.assertRaises(ValueError):
                a.validate_trace(self.d, self.witness, broken)


class AuditChecks(unittest.TestCase):
    def test_token_and_command_logs_are_checked(self):
        events = [
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "id": "01",
                    "command": "python3 check.py",
                    "exit_code": 0,
                    "aggregated_output": '{"samples":[]}\n',
                },
            },
            {
                "type": "turn.completed",
                "usage": {"input_tokens": 100, "output_tokens": 42},
            },
        ]
        result = {"usage": events[-1]["usage"], "commands": 1}
        self.assertEqual(
            a.activity(events, result, [{"feedback": {"samples": []}}])[
                "responses_seen"
            ],
            1,
        )
        for key in ["usage", "commands"]:
            with self.assertRaises(ValueError):
                a.activity(events, {**result, key: None}, [])

    def test_bad_sample_label_is_detected(self):
        d = t.tasks()["auction"]
        table = t.b.expected(d)
        samples = [
            {
                "state": s,
                "event": e,
                "got": table[s, e],
                "expected": table[s, e],
                "ok": True,
            }
            for s, e in t.b.sample_pairs(d)
        ]
        a.verify_samples(d, samples)
        samples[1]["ok"] = False
        with self.assertRaises(ValueError):
            a.verify_samples(d, samples)

    def test_no_silent_admission(self):
        d = t.tasks()["invoice"]
        candidate = t.b.source(d)
        row = {
            "status": "completed",
            "checks": 6,
            "commands": 16,
            "intact": True,
            "accepted": True,
        }
        a.verify_admission(row, d, candidate, True)
        for changes in [
            {"checks": 7},
            {"commands": 17},
            {"intact": False},
            {"status": "timeout"},
        ]:
            with self.assertRaises(ValueError):
                a.verify_admission({**row, **changes}, d, candidate, True)
        with self.assertRaises(ValueError):
            a.verify_admission(row, d, candidate.replace("pilot.step", "other"), True)

    def test_response_matching_ignores_key_order_but_preserves_multiplicity(self):
        response = {"samples": [{"got": "A", "expected": "B"}]}
        events = [
            {
                "type": "item.completed",
                "item": {
                    "type": "command_execution",
                    "id": "01",
                    "command": "python3 check.py && git diff",
                    "exit_code": 129,
                    "aggregated_output": '{"samples":[{"expected":"B","got":"A"}]}\nwarning: outside git\n',
                },
            }
        ]
        row = {"commands": 1, "usage": None}
        entries = [{"feedback": response}, {"feedback": response}]
        self.assertEqual(a.activity(events, row, entries)["responses_seen"], 1)
        self.assertEqual(
            a.activity(events, row, [{"feedback": {"samples": []}}])["responses_seen"],
            0,
        )
