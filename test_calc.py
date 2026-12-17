import json
import subprocess
import sys
import unittest
from pathlib import Path

SCRIPT = Path(__file__).parent / "scripts" / "calc.py"


def run(*args):
    p = subprocess.run(
        [sys.executable, "-I", "-B", str(SCRIPT), *args], text=True, capture_output=True
    )
    return p.returncode, json.loads(p.stdout)


class CalcTests(unittest.TestCase):
    def test_profit_exact_and_baseline(self):
        code, out = run(
            "profit",
            "--quantity",
            "3",
            "--price",
            "10.10",
            "--variable-cost",
            "2.10",
            "--fixed-cost",
            "4",
            "--baseline-revenue",
            "20",
            "--baseline-cost",
            "10",
        )
        self.assertEqual(code, 0)
        self.assertEqual(out["gross_profit"], "24.00")
        self.assertEqual(out["net_profit"], "20.00")
        self.assertEqual(out["net_change"], "10.00")

    def test_break_even_adjacent(self):
        code, out = run(
            "break-even", "--fixed-cost", "10", "--price", "4", "--variable-cost", "1.5"
        )
        self.assertEqual(code, 0)
        self.assertEqual(out["quantity"], 4)
        self.assertEqual(out["previous_quantity"], 3)

    def test_break_even_infeasible(self):
        _, out = run("breakeven", "--fixed-cost", "1", "--price", "2", "--variable-cost", "2")
        self.assertFalse(out["feasible"])

    def test_break_even_zero_does_not_show_negative(self):
        _, out = run("break-even", "--fixed-cost", "0", "--price", "2", "--variable-cost", "1")
        self.assertEqual(out["quantity"], 0)
        self.assertIsNone(out["previous_quantity"])

    def test_capacity(self):
        _, out = run(
            "capacity", "--capacity", "10", "--reserved", "2.5", "--load", "1", "--per-unit", "2"
        )
        self.assertEqual(out["max_units"], 3)
        self.assertEqual(out["next_units"], 4)
        self.assertEqual(out["load_at_max"], "9.5")
        self.assertEqual(out["load_at_next"], "11.5")

    def test_savings_bounds(self):
        _, out = run(
            "savings",
            "--baseline",
            "2000",
            "--fixed-cost",
            "1000",
            "--per-unit",
            "8",
            "--target",
            "500",
        )
        self.assertEqual(out["max_units"], 62)
        self.assertEqual(out["next_units"], 63)
        self.assertEqual(out["savings_at_max"], "504")
        self.assertEqual(out["savings_at_next"], "496")

    def test_baseline_pair_required_and_roi_uses_total_cost(self):
        code, out = run(
            "profit",
            "--quantity",
            "1",
            "--price",
            "10",
            "--variable-cost",
            "2",
            "--fixed-cost",
            "2",
            "--baseline-revenue",
            "10",
        )
        self.assertNotEqual(code, 0)
        self.assertIn("error", out)
        _, out = run(
            "profit",
            "--quantity",
            "1",
            "--price",
            "10",
            "--variable-cost",
            "2",
            "--fixed-cost",
            "2",
            "--baseline-revenue",
            "10",
            "--baseline-cost",
            "8",
        )
        self.assertEqual(out["roi"], "1.5")
        self.assertEqual(out["net_change"], "4")

    def test_invalid_negative(self):
        code, out = run("capacity", "--capacity", "-1", "--per-unit", "1")
        self.assertNotEqual(code, 0)
        self.assertIn("error", out)


if __name__ == "__main__":
    unittest.main()
