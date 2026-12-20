"""Check that numbers entered in the reader reach the offline runner unchanged."""

import json
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from tools import try_review

ROOT = Path(__file__).resolve().parent
CORE = ROOT / "tools" / "review_budget.js"
SAMPLE = json.loads((ROOT / "examples" / "review-input.json").read_bytes())


@unittest.skipUnless(shutil.which("node"), "Node.js required for browser math")
class ReviewBudgetTests(unittest.TestCase):
    def compute(self, cases):
        script = CORE.read_text(encoding="utf-8") + """
const cases = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const rows = cases.map(([costs, count]) => {
  const b = reviewBudget(costs, count);
  if (b.error) return b;
  return {
    text: reviewInput(b), amount: b.saving.toString(), margin: b.margin.toString(),
    limit: b.limit === null ? null : b.limit.toString(),
    feasible: b.feasible,
  };
});
process.stdout.write(JSON.stringify(rows));
"""
        proc = subprocess.run(
            ["node", "-e", script], check=True, input=json.dumps(cases),
            encoding="utf-8", capture_output=True,
        )
        return json.loads(proc.stdout)

    def test_local_file_matches_runner(self):
        from decimal import Decimal, localcontext

        initial = ["3690", "1230", "9.50", "950"]
        cases = [
            (initial, "159"), (initial, "0158"),
            (["3690", "1230", "12.50", "950"], "121"),
            (["3690", "1230", "9.50", "949.50"], "159"),
            (["1", "2", "3", "0"], "4"),
            (["1", "2", "0", "1"], "0"),
            (["1", "1", "0", "0"], "3"),
            (["1", "1", "0.01", "0"], "1"),
            (["0", "9999999999.99", "9999999999.99", "0"], "99999999999999999999"),
        ]
        with tempfile.TemporaryDirectory() as folder, localcontext() as ctx:
            ctx.prec = 48
            path = Path(folder) / "review-input.json"
            results = self.compute(cases)
            self.assertEqual(len(results), len(cases))
            for (costs, count), row in zip(cases, results):
                with self.subTest(count=count, costs=costs):
                    path.write_text(row["text"], encoding="utf-8")
                    doc = try_review.read(path, None)
                    expected = dict(SAMPLE, **dict(zip(try_review.MONEY, costs)), reviews=int(count))
                    self.assertEqual(doc, expected)
                    report = try_review.review(doc)
                    self.assertEqual(int(row["amount"]), Decimal(report["savings"]) * 100)
                    self.assertEqual(int(row["margin"]), Decimal(report["margin"]) * 100)
                    self.assertEqual(row["feasible"], report["feasible"])
                    limit = None if row["limit"] is None else int(row["limit"])
                    self.assertEqual(limit, report["max_reviews"])
                    self.assertEqual(report["status"], "review")
                    self.assertEqual(len(report["issues"]), 2)

    def test_invalid_values_cannot_be_exported(self):
        cases = [
            (["1", "1", price, "0"], "1")
            for price in ("", "-1", "1.000", ".5", "1e2", "11111111111", "1,000")
        ] + [
            (["1", "1", "1", "0"], count)
            for count in ("", "2.0", "-1", "+2", "1e6", "4" * 21, "2,3")
        ]
        rows = self.compute(cases)
        self.assertEqual(len(cases), len(rows))
        self.assertTrue(all(set(x) == {"error"} for x in rows))
