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

    def reopen(self, texts):
        script = CORE.read_text(encoding="utf-8") + """
const inputs = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
const rows = inputs.map((text) => {
  const data = openReview(text);
  if (data === null) return null;
  return reviewInput(reviewBudget(data.costs, data.count), data.audience, data.seconds);
});
process.stdout.write(JSON.stringify(rows));
"""
        output = subprocess.run(
            ["node", "-e", script], check=True, input=json.dumps(texts),
            encoding="utf-8", capture_output=True,
        )
        return json.loads(output.stdout)

    def test_reopen_all_release_terms_and_preserve_counts(self):
        docs = []
        for n in (0, 159, 2**53 + 1, 10**20 - 1):
            for who in ("staff editors", "all registered authors"):
                for seconds in (120, 150):
                    draft = f"REQ-1 audience: {who}\nREQ-1 deadline: {seconds} s"
                    docs.append(dict(SAMPLE, reviews=n, release=draft))
        files = [json.dumps(d, sort_keys=True, indent=2) for d in docs]
        self.assertEqual([json.loads(raw) for raw in self.reopen(files)], docs)

    def test_reopen_unordered_json_with_escapes(self):
        text = json.dumps(dict(reversed(list(SAMPLE.items()))))
        escaped = "\ufeff " + text.replace("reviews", "re\\u0076iews").replace("editors", "\\u0065ditors")
        self.assertEqual(json.loads(self.reopen([escaped])[0]), SAMPLE)

    def test_reopen_rejects_unrecognized_or_ambiguous_files(self):
        raw = json.dumps(SAMPLE)
        invalid = [
            "", "[]", "[{}]", "null", raw + raw, raw[:-1] + ",}", raw[:-1],
            raw.replace("159", "1.59e2"), raw.replace("159", "0159"),
            raw.replace("159", "159.0"), raw.replace("159", "-0"),
            raw.replace("159", "159\n0"), raw.replace('"reviews"', '"target"'),
            raw[:-1] + ', "re\\u0076iews": 0}',
            raw.replace('"target": "950"', '"re\\u0076iews": 0'),
            raw.replace("159", "159,"), raw + " " * 8192,
            raw.replace('"950"', '"\\x39\\x35\\x30"'),
        ]
        invalid.extend(json.dumps(dict(SAMPLE, **change)) for change in [
            {"reviews": "159"}, {"reviews": False}, {"reviews": -1}, {"reviews": 10**20},
            {"baseline": 3690}, {"target": "1.001"}, {"fixed_cost": "0\n"},
            {"per_unit": "12345678901"}, {"release": SAMPLE["release"] + "\n"},
            {"prd": "different scope"}, {"acceptance": {"deadline": "2 min"}},
            {"id": "unexpected"}, {"__proto__": {}}, {"target": None},
        ])
        invalid.extend(json.dumps({k: v for k, v in SAMPLE.items() if k != drop}) for drop in SAMPLE)
        self.assertEqual(self.reopen(invalid), [None] * len(invalid))
