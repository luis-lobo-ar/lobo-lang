"""Acceptance criteria for engine receipts and negative controls."""

import unittest

from campaign import compare_pairs, killed


class Evidence(unittest.TestCase):
    def test_only_targeted_assertion_counts(self):
        failure = "FAIL: test_order (__main__.Orders.test_order)\nAssertionError: 200 != 409 : HTTP status mismatch\nFAILED (failures=1)"
        self.assertTrue(killed(1, failure, "test_order", "HTTP status mismatch"))
        for code, msg in [
            (0, failure),
            (1, "build failed"),
            (1, "timeout"),
            (2, failure),
            (1, failure.replace("test_order", "test_other")),
            (1, failure.replace("HTTP status mismatch", "wrong error")),
            (1, failure + "\nERROR: unexpected"),
        ]:
            self.assertFalse(killed(code, msg, "test_order", "HTTP status mismatch"))

    def test_mismatch_missing_duplicate_all_fail(self):
        graph = {
            "edges": [
                {
                    "state": "Pending",
                    "event": "Pay",
                    "target": "Paid",
                    "expected": "Paid",
                }
            ]
        }
        row = {"pair": ["Pending", "Pay"], "observed": "Paid"}
        self.assertEqual(compare_pairs(graph, [row]), 1)
        for run in [
            [],
            [row, row],
            [dict(row, observed="Pending")],
            [dict(row, pair=["other", "Pay"])],
        ]:
            with self.assertRaises(ValueError):
                compare_pairs(graph, run)
        graph["edges"][0]["expected"] = "Delivered"
        with self.assertRaises(ValueError):
            compare_pairs(graph, [row])

    def test_optimized_repetitions_must_match_native_witness(self):
        from repeat_faults import compare

        witness = [
            {"path": "/orders/8/pay", "status": 500},
            {"actual_head": [8, 1, "Paid"]},
        ]
        compare(witness, witness)
        for candidate in [
            [],
            witness[:1],
            [witness[0], {"actual_head": [8, 0, "Pending"]}],
        ]:
            with self.assertRaises(ValueError):
                compare(witness, candidate)
