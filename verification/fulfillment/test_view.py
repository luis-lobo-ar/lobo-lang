import unittest

from view import observations


class Views(unittest.TestCase):
    def setUp(self):
        self.trace = [
            {"method": "POST", "path": "/orders/103/ship", "status": 200, "body": "{}"},
            {"actual_head": [103, 2, "Shipped"]},
            {"before": "Paid", "event": "Ship", "after": "Shipped"},
            {"pair": ["Paid", "Ship"], "observed": "Shipped", "version": 2},
        ]

    def test_pair_links_http_to_actual_sqlite_readback(self):
        record = observations(self.trace)[0]
        self.assertEqual(record["path"], "/orders/103/ship")
        self.assertEqual(record["version"], 2)
        self.assertEqual(record["observed"], "Shipped")
        self.assertEqual(record["status"], 200)

    def test_wrong_order_or_missing_http_is_rejected(self):
        for rows in (
            self.trace[1:],
            [self.trace[0], {"actual_head": [104, 2, "Shipped"]}, *self.trace[2:]],
        ):
            with self.assertRaises(ValueError):
                observations(rows)
