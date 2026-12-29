"""HTTP acceptance oracle. Never read the candidate graph to decide what is legal."""

import json
import os
import socket
import sqlite3
import subprocess
import tempfile
import time
import unittest
from contextlib import closing, contextmanager
from http.client import HTTPConnection
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
BINARY = Path(
    os.environ.get("FULFILLMENT", ROOT / "target/fulfillment/order-api")
).resolve()
LOG = os.environ.get("ORDER_LOG")
# Manually reviewed outside the application and policy renderer.
PATHS = {
    "Pending": (),
    "Paid": ("Pay",),
    "Cancelled": ("Cancel",),
    "Refunded": ("Pay", "Refund"),
    "Shipped": ("Pay", "Ship"),
    "Delivered": ("Pay", "Ship", "Deliver"),
}
EVENTS = ("Pay", "Ship", "Deliver", "Cancel", "Refund")
LEGAL = {
    ("Pending", "Pay"): "Paid",
    ("Pending", "Cancel"): "Cancelled",
    ("Paid", "Refund"): "Refunded",
    ("Paid", "Ship"): "Shipped",
    ("Shipped", "Deliver"): "Delivered",
}


def log(**row):
    if LOG:
        with open(LOG, "a") as f:
            print(json.dumps(row, sort_keys=True), file=f)


def command(db, entry, mode, *args):
    return [
        BINARY,
        "--entry",
        "fulfillment." + entry,
        *args,
        "--sqlite-file",
        db,
        "--sqlite-mode",
        mode,
        "--sqlite-calls",
        "65536",
        "--sqlite-steps",
        "1000000",
        "--native-calls",
        "65536",
        "--fuel",
        "100000000",
        "--heap-cells",
        "16000000",
    ]


class Orders(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.db = Path(temp.name) / "orders.sqlite"
        self.history = {}
        self.init()

    def init(self):
        r = subprocess.run(
            command(self.db, "setup", "schema"),
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        value = json.loads(r.stdout)["value"]["value"]
        self.assertEqual(value["case"], "Ok", value)
        self.assertTrue(value["payload"]["value"])
        self.storage()

    def storage(self):
        with closing(sqlite3.connect(self.db.as_uri() + "?mode=ro", uri=True)) as sql:
            heads = sql.execute(
                "select id,version,state from orders order by id"
            ).fetchall()
            history = sql.execute(
                "select order_id,version,state from history order by order_id,version"
            ).fetchall()
        expected = [
            (k, i, s)
            for k in sorted(self.history)
            for i, s in enumerate(self.history[k])
        ]
        log(
            test=self._testMethodName,
            rows=len(heads),
            entries=len(history),
            actual_head=heads[-1] if heads else None,
        )
        self.assertEqual(
            heads,
            [(k, len(v) - 1, v[-1]) for k, v in sorted(self.history.items())],
            "persisted order mismatch",
        )
        self.assertEqual(history, expected, "audit history mismatch")
        self.observed = {k: (version, state) for k, version, state in heads}

    @contextmanager
    def serve(self, count):
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            self.port = probe.getsockname()[1]
        args = command(
            self.db,
            "serve",
            "write",
            "--arg",
            f"I64:{self.port}",
            "--arg",
            f"I64:{count}",
            "--native-clock",
            "true",
            "--native-listen",
            f"127.0.0.1:{self.port}",
        )
        self.proc = subprocess.Popen(
            args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True
        )
        try:
            yield
            out, err = self.proc.communicate(timeout=8)
            self.assertEqual(self.proc.returncode, 0, out + err)
            result = json.loads(out)["value"]["value"]
            self.assertEqual(result["case"], "Ok", result)
            self.assertEqual(result["payload"]["value"], str(count))
            self.storage()
            log(test=self._testMethodName, completed=count)
        finally:
            if self.proc.poll() is None:
                self.proc.kill()
            self.proc.communicate()

    def request(self, method, path, status, expected=None, body=None):
        deadline = time.monotonic() + 4
        with closing(HTTPConnection("127.0.0.1", self.port, timeout=6)) as client:
            while True:
                try:
                    client.connect()
                    break
                except ConnectionRefusedError:
                    if self.proc.poll() is not None:
                        self.fail("server startup: " + str(self.proc.communicate()))
                    if time.monotonic() > deadline:
                        raise
                    time.sleep(0.02)
            client.request(method, path, body=body)
            response = client.getresponse()
            data = response.read()
            log(
                test=self._testMethodName,
                method=method,
                path=path,
                expected=status,
                status=response.status,
                body=data.decode(),
            )
            self.assertEqual(
                response.status,
                status,
                f"HTTP status mismatch for {method} {path}: {data!r}",
            )
            self.assertEqual(response.getheader("Content-Type"), "application/json")
            length = int(response.getheader("Content-Length"))
            if method == "HEAD":
                self.assertEqual(data, b"")
                self.assertGreater(length, 0)
            else:
                self.assertEqual(length, len(data))
                if expected is not None:
                    self.assertEqual(
                        json.loads(data), expected, "response projection mismatch"
                    )
                else:
                    self.assertIn("error", json.loads(data))
            if status == 405:
                self.assertEqual(
                    response.getheader("Allow"),
                    "POST" if path.count("/") == 3 else "GET, HEAD, POST",
                )
        self.storage()
        return length

    def view(self, key):
        states = self.history[key]
        return {"id": str(key), "version": str(len(states) - 1), "state": states[-1]}

    def create(self, key):
        self.history[key] = ["Pending"]
        self.request("POST", f"/orders/{key}", 201, self.view(key))

    def apply(self, key, event):
        states = self.history[key]
        before = states[-1]
        target = LEGAL.get((before, event))
        if target:
            states.append(target)
        self.request(
            "POST",
            f"/orders/{key}/{event.lower()}",
            200 if target else 409,
            self.view(key) if target else None,
        )
        log(test=self._testMethodName, before=before, event=event, after=states[-1])

    def test_paid_shipping(self):
        with self.serve(3):
            self.create(3)
            self.apply(3, "Pay")
            self.apply(3, "Ship")

    def test_retry_after_unread_reply(self):
        with self.serve(4):
            self.create(41)
            with closing(HTTPConnection("127.0.0.1", self.port, timeout=6)) as client:
                client.request("POST", "/orders/41/pay")
                # The client cannot rely on receiving a response. Retry on a new connection.
            self.history[41].append("Paid")
            self.apply(41, "Pay")
            self.request("GET", "/orders/41", 200, self.view(41))
            log(test=self._testMethodName, unread_reply="POST /orders/41/pay")

    def test_commit_blocked_by_reader(self):
        with self.serve(4):
            self.create(8)
            with closing(sqlite3.connect(self.db)) as reader:
                reader.execute("BEGIN")
                self.assertEqual(
                    reader.execute("SELECT state FROM orders").fetchone(), ("Pending",)
                )
                self.request("POST", "/orders/8/pay", 500)
            self.request("GET", "/orders/8", 200, self.view(8))
            self.apply(8, "Pay")

    def test_read_grant_does_not_authorize_server(self):
        r = subprocess.run(
            command(
                self.db,
                "serve",
                "read",
                "--arg",
                "I64:8888",
                "--arg",
                "I64:1",
                "--native-clock",
                "true",
                "--native-listen",
                "127.0.0.1:8888",
            ),
            text=True,
            capture_output=True,
            check=False,
            timeout=8,
        )
        self.assertEqual(r.returncode, 0, r.stdout + r.stderr)
        outcome = json.loads(r.stdout)["value"]["value"]
        self.assertEqual(outcome["case"], "Err")
        self.assertEqual(outcome["payload"]["value"], "1")
        self.storage()

    def test_all_pairs(self):
        # One fresh order per pair. Even successful transitions cannot perturb later starting states.
        with self.serve(
            sum((2 + len(prefix)) * len(EVENTS) for prefix in PATHS.values())
        ):
            key = 100
            for start, prefix in PATHS.items():
                for event in EVENTS:
                    self.create(key)
                    for earlier in prefix:
                        self.apply(key, earlier)
                    self.assertEqual(self.history[key][-1], start)
                    self.apply(key, event)
                    log(
                        test=self._testMethodName,
                        pair=[start, event],
                        observed=self.observed[key][1],
                        version=self.observed[key][0],
                    )
                    key += 1

    def test_restart_and_retry(self):
        with self.serve(4):
            self.create(42)
            self.apply(42, "Pay")
            self.apply(42, "Pay")
            self.request("POST", "/orders/42", 409)
        self.init()
        with self.serve(5):
            self.request("GET", "/orders/42", 200, self.view(42))
            self.apply(42, "Ship")
            self.apply(42, "Deliver")
            self.apply(42, "Refund")
            self.request("GET", "/orders/42", 200, self.view(42))

    def test_isolation(self):
        with self.serve(5):
            self.create(1)
            self.create(2)
            self.apply(2, "Pay")
            self.apply(1, "Cancel")
            self.apply(2, "Refund")

    def test_audit_write_failure_rolls_back(self):
        with self.serve(5):
            self.create(7)
            # The next history insert must fail after the order update.
            with closing(sqlite3.connect(self.db)) as sql:
                sql.execute("create unique index force_error on history(order_id)")
            self.request("POST", "/orders/7/pay", 500)
            self.request("GET", "/orders/7", 200, self.view(7))
            with closing(sqlite3.connect(self.db)) as sql:
                sql.execute("drop index force_error")
            self.apply(7, "Pay")
            self.apply(7, "Ship")

    def test_http_boundaries(self):
        with self.serve(14):
            self.request("GET", "/orders/9", 404)
            self.request("POST", "/orders/9/ship", 404)
            for bad in ["", "0", "01", "-1", "9a", "1000000000"]:
                self.request("POST", "/orders/" + bad, 404)
            self.create(999999999)
            path = "/orders/999999999"
            self.request("PUT", path, 405)
            self.request("HEAD", path + "/ship", 405)
            self.request("POST", path + "/pay", 413, body=b"x")
            self.assertEqual(
                self.request("GET", path, 200, self.view(999999999)),
                self.request("HEAD", path, 200),
            )

    def test_unknown_or_read_never_mutates(self):
        with self.serve(5):
            self.create(1)
            self.request("GET", "/orders/1/pay", 405)
            self.request("POST", "/orders/1/sell", 404)
            self.request("POST", "/orders/1/pay/extra", 404)
            self.request("POST", "/orders/1/", 404)

    def test_corrupt_state(self):
        with self.serve(3):
            self.create(7)
            with closing(sqlite3.connect(self.db)) as sql:
                sql.execute("update orders set state='Unknown' where id=7")
                sql.commit()
            # Separate oracle for the intentionally inconsistent file.
            with closing(sqlite3.connect(self.db)) as sql:
                sql.execute("update history set state='Unknown' where order_id=7")
                sql.commit()
            self.history[7] = ["Unknown"]
            self.request("GET", "/orders/7", 500)
            self.request("POST", "/orders/7/pay", 500)


if __name__ == "__main__":
    unittest.main(verbosity=2)
