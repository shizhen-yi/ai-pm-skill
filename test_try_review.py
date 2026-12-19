"""Exercise the single-command review without modifying any existing project."""

import json
import subprocess
import sys
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SCRIPT = ROOT / "tools/try_review.py"
SAMPLE = ROOT / "examples/review-input.json"


class ReviewTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.directory = Path(temp.name)
        self.file = self.directory / "复核 data.json"
        self.data = json.loads(SAMPLE.read_text(encoding="utf-8"))

    def command(self, *args, code=0):
        before = {p.name: p.read_bytes() for p in self.directory.iterdir()}
        result = subprocess.run(
            [sys.executable, "-I", "-B", str(SCRIPT), *args],
            check=False,
            capture_output=True,
            encoding="utf-8",
            timeout=10,
            cwd=self.directory,
        )
        self.assertEqual(result.returncode, code, result.stderr)
        self.assertEqual(
            before, {p.name: p.read_bytes() for p in self.directory.iterdir()}
        )
        self.assertFalse(result.stdout if code else result.stderr)
        return result.stderr if code else result.stdout

    def using(self, **values):
        data = {**self.data, **values}
        self.file.write_text(json.dumps(data, ensure_ascii=False), encoding="utf-8")
        return json.loads(self.command("--json", "--input", str(self.file)))

    def test_cost_pass_does_not_clear_document_findings(self):
        for count, money, passes in ((159, "949.50", False), (158, "959.00", True)):
            output = json.loads(self.command("--reviews", str(count), "--json"))
            self.assertEqual(output["max_reviews"], 158)
            self.assertEqual(output["savings"], money)
            self.assertIs(output["meets_target"], passes)
            self.assertEqual(output["status"], "review")
            self.assertEqual(
                [issue["property"] for issue in output["issues"]],
                ["audience", "deadline"],
            )
            self.assertEqual(
                [v["evidence"] for v in output["issues"][1]["values"]],
                ["prd:2", "acceptance:2", "release:2"],
            )

    def test_exact_target_and_equivalent_units(self):
        result = self.using(release=self.data["acceptance"], target="949.50")
        self.assertTrue(result["meets_target"])
        self.assertEqual(result["issues"], [])
        self.assertEqual(result["status"], "checks_passed")
        self.assertEqual(result["max_reviews"], 159)
        self.assertEqual(Decimal(result["margin"]), 0)
        self.assertEqual(self.using(release=self.data["prd"])["status"], "review")

    def test_zero_unit_cost_and_unreachable_target(self):
        for target, passes in [("2460", True), ("2460.000000000001", False)]:
            result = self.using(per_unit="0", target=target, release=self.data["prd"])
            self.assertIsNone(result["max_reviews"])
            self.assertEqual(result["feasible"], passes)
            self.assertIs(result["meets_target"], passes)

    def test_no_rounding_before_comparison(self):
        result = self.using(
            baseline="1",
            fixed_cost="0",
            per_unit="0.000000000001",
            target="0.999999999999",
            reviews=2,
        )
        self.assertEqual(result["max_reviews"], 1)
        self.assertEqual(result["savings"], "0.999999999998")
        self.assertFalse(result["meets_target"])

    def test_omission_duplicate_and_unparsed_rows(self):
        incomplete = self.using(reviews=0, release="REQ-1 deadline: 120 s")
        self.assertEqual(incomplete["issues"][0]["kind"], "missing_property")
        for doc in [
            "# Heading only",
            "Unstructured text",
            self.data["prd"] + "\nREQ-1 deadline: 2 min",
        ]:
            result = self.using(release=doc, reviews=0)
            self.assertTrue(result["issues"])
            self.assertEqual(result["status"], "review")

    def test_reject_bad_input_without_echoing_values(self):
        for bad in [
            {"reviews": True},
            {"reviews": -1},
            {"target": "1e3"},
            {"per_unit": 9.5},
            {"extra": "SECRET"},
            {"release": " "},
            {"release": "REQ-1 x: \x1b[2JSECRET"},
        ]:
            self.file.write_text(json.dumps({**self.data, **bad}), encoding="utf-8")
            msg = self.command("--input", str(self.file), "--json", code=2)
            self.assertIn("error", json.loads(msg))
            self.assertNotIn("SECRET", msg)
        self.file.write_text(
            '{"target":"0",' + json.dumps(self.data)[1:], encoding="utf-8"
        )
        self.command("--input", str(self.file), code=2)
        self.command("--reviews", "1.5", code=2)

    def test_two_languages(self):
        self.assertIn("Shortfall: 0.50", self.command())
        self.assertIn("仍需复核", self.command("--lang", "zh", "--reviews", "158"))
        self.assertIn("release:2", self.command("--lang", "zh"))
