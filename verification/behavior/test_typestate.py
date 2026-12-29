"""Check the static boundary and expose its limitations with the unchanged compiler."""

import json
import os
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
LOBO = os.environ.get("LOBO_COMPILER", HERE.parents[1] / "dist/lobo-1.11.3/lobo")


class TypedOrder(unittest.TestCase):
    def invoke(self, *args):
        result = subprocess.run(
            [LOBO, *args], check=False, capture_output=True, timeout=40
        )
        return result.returncode, json.loads(result.stdout)

    def test_paid_shipping_runs(self):
        for backend in ["c", "llvm"]:
            code, answer = self.invoke(
                "run",
                HERE / "typed-order.lobo",
                "--backend",
                backend,
                "--source",
                HERE / "order.lobo",
                "--entry",
                "shop.typed.main",
            )
            self.assertEqual(code, 0, answer)
            self.assertEqual(
                answer["value"]["value"],
                {"id": "shop.order", "case": "Shipped", "payload": None},
            )

    def check_edit(self, replacement):
        source = (HERE / "typed-order.lobo").read_text()
        self.assertIn("ship(pay(create()))", source)
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "typed.lobo"
            candidate.write_text(source.replace("ship(pay(create()))", replacement))
            return self.invoke("check", candidate, "--source", HERE / "order.lobo")

    def test_shipping_unpaid_fails_at_compile_time(self):
        code, answer = self.check_edit("ship(create())")
        self.assertNotEqual(code, 0)
        self.assertEqual(answer["diagnostic"]["code"], "compile.type.mismatch", answer)

    def test_marker_alone_does_not_consume_the_order(self):
        code, answer = self.check_edit(
            "let paid = pay(create()); let first = ship(paid); ship(paid)"
        )
        self.assertEqual(code, 0, answer)

    def test_inconsistent_marker_fails_the_runtime_guard(self):
        source = (HERE / "typed-order.lobo").read_text()
        forged = (
            "ship(OrderAt {state: Order::Pending, phase: PaidPhase::PaymentReceived})"
        )
        with tempfile.TemporaryDirectory() as tmp:
            candidate = Path(tmp) / "inconsistent.lobo"
            candidate.write_text(source.replace("ship(pay(create()))", forged))
            for backend in ["c", "llvm"]:
                code, answer = self.invoke(
                    "run",
                    candidate,
                    "--backend",
                    backend,
                    "--source",
                    HERE / "order.lobo",
                    "--entry",
                    "shop.typed.main",
                )
                self.assertEqual(code, 1)
                self.assertEqual(answer["kind"], "runtime_fault")
                self.assertEqual(answer["diagnostic"]["subject"], "shop.typed.ship")
                self.assertEqual(
                    answer["diagnostic"]["code"], "runtime.contract.precondition"
                )
