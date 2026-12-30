"""Regression cases for budgets."""

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from decimal import localcontext
from pathlib import Path
from tempfile import TemporaryDirectory

import tokencostledgerlab as tool

EXAMPLES = Path(__file__).resolve().parents[1] / "examples"


def load(name="budgets"):
    return json.loads((EXAMPLES / (name + ".json")).read_text(encoding="utf8"))


def check(**changes):
    return tool.analyze({**load(), **changes}, EXAMPLES)


class BudgetsTest(unittest.TestCase):
    def test_example_and_cli(self):
        payload = load()
        expected = load("budgets.report")
        self.assertEqual(tool.analyze(payload, EXAMPLES), expected)
        self.assertEqual(payload, load())
        output = io.StringIO()
        with redirect_stdout(output):
            self.assertEqual(tool.main([str(EXAMPLES / "budgets.json"), "--json"]), 1)
        self.assertEqual(json.loads(output.getvalue()), expected)

    def test_unrepresentable_input(self):
        with TemporaryDirectory() as directory:
            path = Path(directory) / "input.json"
            for invalid in ("1e999", "[" * 10000 + "0" + "]" * 10000):
                path.write_text(
                    json.dumps(load())[:-1] + ', "extra":' + invalid + "}", encoding="utf8"
                )
                stderr, stdout = io.StringIO(), io.StringIO()
                with redirect_stdout(stdout), redirect_stderr(stderr):
                    self.assertEqual(tool.main([str(path), "--json"]), 2)
                self.assertFalse(stdout.getvalue())
                self.assertIn("input error:", stderr.getvalue())

    def test_independent_limits_and_equality(self):
        result = check()
        self.assertFalse(result["details"]["budget_exceeded"])
        self.assertEqual(result["details"]["model_budgets"][0]["remaining_usd"], "-0.05")
        self.assertTrue(check(model_budgets_usd={"local": "1.65"})["ok"])
        combined = check(
            records=load()["records"] * 2, budget_usd="4", model_budgets_usd={"local": "3.3"}
        )
        self.assertTrue(combined["ok"])

    def test_unknown_and_idle_models(self):
        report = check(**load("flagged"), model_budgets_usd={"unpriced": "2", "idle": "5"})
        idle, unknown = report["details"]["model_budgets"]
        self.assertEqual(idle["remaining_usd"], "5")
        self.assertIsNone(unknown["remaining_usd"])
        self.assertIsNone(unknown["exceeded"])
        self.assertFalse(report["ok"])

    def test_isolated_precision_and_tiny_boundary(self):
        with localcontext() as ctx:
            ctx.prec = 2
            result = check(model_budgets_usd={"local": "1.6499999999999999999999999999999999999"})
            self.assertFalse(result["ok"])
            self.assertEqual(result["summary"]["known_cost_usd"], "1.65")
            self.assertEqual(ctx.prec, 2)

    def test_invalid_or_unrepresentable_limits(self):
        for bad in ({}, None, {"x": True}, {"x": "NaN"}, {"x": "-1"}, {"local": "1e200"}):
            with self.assertRaises(ValueError):
                check(model_budgets_usd=bad)
