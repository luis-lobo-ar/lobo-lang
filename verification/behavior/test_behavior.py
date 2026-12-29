"""Black-box tests. External tools run for both correct and broken implementations."""

import json
import subprocess
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
SOURCE = (HERE / "order.lobo").read_text()
POLICY = (HERE / "order.policy.json").read_text()


class Behavior(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base = Path(tmp.name)
        self.source = self.base / "case.lobo"
        self.policy = self.base / "expected.json"
        self.source.write_text(SOURCE)
        self.policy.write_text(POLICY)
        self.out = self.base / "run"

    def invoke(self, cmd="emit", *args, code=0):
        result = subprocess.run(
            [
                str(HERE / "lobo-verify"),
                cmd,
                self.source,
                self.policy,
                "--out",
                self.out,
                *args,
            ],
            check=False,
            capture_output=True,
            text=True,
            timeout=120,
        )
        self.assertEqual(result.returncode, code, result.stderr + result.stdout)
        return json.loads(result.stdout)

    def test_artifacts(self):
        receipt = self.invoke()
        self.assertEqual(receipt["status"], "emitted")
        self.assertNotIn("proved", str(receipt))
        graph = json.loads((self.out / "graph.json").read_text())
        self.assertEqual(graph["step"], "shop.step")
        self.assertEqual(len(graph["edges"]), 30)
        self.assertIn("Paid --> Shipped: Ship", (self.out / "states.mmd").read_text())
        for name in [
            "Machine.lean",
            "Machine.tla",
            "Machine.cfg",
            "states.dot",
            "states.svg",
            "requirements.mmd",
            "types.mmd",
            "sequence.mmd",
        ]:
            self.assertTrue((self.out / name).stat().st_size)
        self.assertIn("exists", self.invoke(code=2)["error"].lower())

    def test_proofs_and_native(self):
        report = self.invoke("verify")
        self.assertEqual(report["status"], "passed")
        self.assertEqual(report["lean"], "proved")
        self.assertEqual(report["tlc"], "exhausted")
        self.assertEqual(report["native"], {"llvm": 31, "c": 31})
        self.assertEqual(report["reachable"], 6)
        self.assertEqual(report["violations"], [])

    def test_wrong_target_and_shortest_replay(self):
        self.source.write_text(SOURCE.replace("{ Shipped }", "{ Delivered }"))
        r = self.invoke("verify", code=1)
        self.assertEqual(r["lean"], "unproven")
        self.assertEqual(r["tlc"], "violated")
        self.assertIn(
            "Invariant Conforms is violated", (self.out / "tlc.log").read_text()
        )
        self.assertEqual(r["violations"][0]["events"], ["Pay", "Ship"])
        self.assertEqual(r["violations"][0]["rule"], "paid_shipping")
        trace = self.out / "failure.json"
        self.out = self.base / "replay"
        replay = self.invoke("replay", "--trace", trace, code=1)
        self.assertEqual(replay["observed"], ["Pending", "Paid", "Delivered"])
        self.source.write_text(SOURCE)
        self.out = self.base / "stale"
        self.assertIn("stale", self.invoke("replay", "--trace", trace, code=2)["error"])

    def test_illegal_shortcut(self):
        self.source.write_text(
            SOURCE.replace("Order::Paid { Shipped", "Order::Pending { Shipped")
        )
        r = self.invoke("explore", code=1)
        self.assertEqual(r["violations"][0]["events"], ["Ship"])
        self.assertEqual(r["violations"][0]["expected"], "Pending")

    def test_terminal_and_progress(self):
        self.source.write_text(
            SOURCE.replace("Order::Paid { Refunded", "Order::Delivered { Refunded")
        )
        r = self.invoke("explore", code=1)
        self.assertTrue(any(v["rule"] == "terminal" for v in r["violations"]))

    def test_never_advances(self):
        self.source.write_text(SOURCE.replace("{ Paid }", "{ order }"))
        r = self.invoke("explore", code=1)
        self.assertTrue(any(v["rule"] == "payment" for v in r["violations"]))
        self.assertLess(r["reachable"], 6)

    def test_unsupported_ast_rejected_even_on_unreachable_arm(self):
        self.source.write_text(SOURCE.replace("{ Paid }", "{ let x = 1; Paid }"))
        self.assertIn("bindings", self.invoke(code=2)["error"])

    def test_unknown_obligation_fails_closed(self):
        self.policy.write_text(POLICY.replace('"start"', '"timeout": 3, "start"'))
        self.assertIn("policy", self.invoke(code=2)["error"])

    def test_ambiguous_rule_rejected(self):
        self.policy.write_text(
            POLICY.replace(
                '"payment":', '"another": ["Pending","Pay","Shipped"], "payment":'
            )
        )
        self.assertIn("duplicate", self.invoke(code=2)["error"])

    def test_cycle_passes_safety_but_fails_progress(self):
        self.source.write_text(
            SOURCE.replace("{ Refunded }", "{ Pending }").replace(
                "Cancelled, Refunded", "Cancelled"
            )
        )
        self.policy.write_text(
            POLICY.replace(
                '"Paid", "Refund", "Refunded"', '"Paid", "Refund", "Pending"'
            ).replace('"Cancelled", "Refunded"', '"Cancelled"')
        )
        report = self.invoke("verify", code=1)
        self.assertEqual(report["lean"], "proved")
        self.assertEqual(report["violations"], [])
        self.assertEqual(report["tlc"], "violated")
        self.assertIn(
            "Temporal properties were violated", (self.out / "tlc.log").read_text()
        )

    def test_weakened_requirement_pin(self):
        import hashlib

        pin = hashlib.sha256(POLICY.encode()).hexdigest()
        self.policy.write_text(POLICY.replace('"Shipped"]', '"Delivered"]'))
        self.assertIn(
            "policy hash",
            self.invoke("verify", "--policy-sha256", pin, code=2)["error"],
        )

    def test_shortest_replay_with_wrong_initial(self):
        self.source.write_text(SOURCE.replace("Order { Pending }", "Order { Paid }"))
        r = self.invoke("explore", code=1)
        self.assertEqual(r["violations"][0]["events"], [])
        self.assertEqual(r["violations"][0]["rule"], "initial")

    def account(self):
        self.source.write_text((HERE / "account.lobo").read_text())
        self.policy.write_text((HERE / "account.policy.json").read_text())

    def test_prove_contracts(self):
        self.account()
        r = self.invoke("prove")
        self.assertEqual(r["lean"], "proved")
        self.assertEqual(r["obligations"]["bank.deposit"]["postcondition"], "proved")
        self.assertEqual(r["obligations"]["bank.withdraw"]["body_range"], "proved")
        self.assertEqual(r["native"], {"c": 2, "llvm": 2})

    def test_arithmetic_overflow_even_if_final_value_fits(self):
        self.account()
        self.source.write_text(
            self.source.read_text().replace(
                "balance + amount", "(balance + amount + 1) - 1"
            )
        )
        r = self.invoke("prove", code=1)
        self.assertEqual(r["obligations"]["bank.deposit"]["body_range"], "unproven")
        self.assertEqual(r["status"], "unproven")

    def test_precondition_underflow(self):
        self.account()
        self.source.write_text(self.source.read_text().replace("amount > 0 && ", ""))
        r = self.invoke("prove", code=1)
        self.assertEqual(r["obligations"]["bank.deposit"]["pre_range"], "unproven")

    def test_fee_breaks_postcondition(self):
        self.account()
        self.source.write_text(
            self.source.read_text().replace(
                "balance - amount\n", "balance - amount - 1\n"
            )
        )
        r = self.invoke("prove", code=1)
        self.assertEqual(r["obligations"]["bank.withdraw"]["postcondition"], "unproven")

    def test_inconsistent_precondition(self):
        self.account()
        self.source.write_text(
            self.source.read_text().replace("amount > 0", "amount > 0 && amount < 0")
        )
        r = self.invoke("prove", code=1)
        self.assertEqual(r["obligations"]["bank.deposit"]["witness"], "unproven")

    def test_unsupported_arithmetic(self):
        self.account()
        self.source.write_text(
            self.source.read_text().replace("balance + amount", "balance * amount")
        )
        self.assertIn("unsupported", self.invoke("prove", code=2)["error"])

    def test_standalone_explorer(self):
        self.invoke()
        page = (self.out / "explorer.html").read_text()
        self.assertIn("paid_shipping", page)
        self.assertIn("shop.step", page)
        self.assertNotIn('src="http', page)
        self.assertNotIn("fetch(", page)

    def test_declared_actions_and_dependencies(self):
        self.source.write_text((HERE.parents[1] / "examples/actions.lobo").read_text())
        result = subprocess.run(
            [HERE / "lobo-verify", "inspect", self.source, "--out", self.out],
            text=True,
            check=False,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(json.loads(result.stdout)["status"], "inspected")
        info = json.loads((self.out / "context.json").read_text())
        self.assertEqual(
            info["example.actions.pipeline"]["calls"], ["example.actions.increment"]
        )
        self.assertEqual(info["example.actions.increment"]["actions"], ["demo.observe"])
        self.assertIn("demo.observe", (self.out / "actions.mmd").read_text())
        self.assertIn("increment", (self.out / "dependencies.mmd").read_text())

    def test_bundle_permissions_are_mentions(self):
        root = HERE.parents[1]
        result = subprocess.run(
            [
                HERE / "lobo-verify",
                "inspect",
                root / "examples/native/snapshot.lobo",
                "--source",
                root / "libraries/native/native.lobo",
                "--source",
                root / "libraries/native/permissions.lobo",
                "--out",
                self.out,
            ],
            text=True,
            check=False,
            capture_output=True,
        )
        self.assertEqual(result.returncode, 0, result.stderr + result.stdout)
        context = json.loads((self.out / "context.json").read_text())
        main = next(row for row in context.values() if row["name"] == "main")
        self.assertEqual(main["permission_mentions"], ["ClockRead", "RandomRead"])
        self.assertIn("lobo.native.capability", main["native"])
        self.assertIn("ClockRead", (self.out / "permissions.mmd").read_text())

    def test_pin_contracts_but_allow_body_edits(self):
        self.account()
        pin = self.invoke("prove")["contracts_sha256"]
        self.out = self.base / "equivalent"
        self.source.write_text(
            self.source.read_text().replace("balance + amount", "amount + balance")
        )
        self.invoke("prove", "--contracts-sha256", pin)
        self.out = self.base / "weakened"
        self.source.write_text(
            self.source.read_text().replace("result > balance", "result >= balance")
        )
        self.assertIn(
            "contract hash",
            self.invoke("prove", "--contracts-sha256", pin, code=2)["error"],
        )

    def test_wrong_jar_is_inconclusive(self):
        import os
        from unittest.mock import patch

        with patch.dict(os.environ, {"LOBO_TLA2TOOLS": str(self.policy)}):
            r = self.invoke("verify", code=2)
        self.assertEqual(r["status"], "inconclusive")
        self.assertIn("pin mismatch", r["error"])

    def test_evidence_projection(self):
        self.invoke("verify")
        diagram = (self.out / "verification.mmd").read_text()
        for fact in ("Lean", "TLC", "exhausted", "proved", "31"):
            self.assertIn(fact, diagram)
