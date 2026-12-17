"""Check the published paired benchmark without launching an agent."""
import json
import unittest

from evals.checks.blind import runtime_id
from tools import paired as p


class PairedReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.rows = p.read_data()
        cls.totals = p.summarize(cls.plan, cls.rows)

    def test_same_skill_and_distinct_prompts(self):
        self.assertEqual(self.plan["runtime_sha256"], runtime_id("M4"))
        old = {prompt for f in (p.ROOT / "evals/inputs").glob("*.json")
               for prompt in json.loads(f.read_bytes())["turns"]}
        samples = p.ROOT / "examples/field-test"
        old.update(c["prompt"] for c in json.loads((samples / "runs.json").read_bytes())["cases"])
        old.update(c["input"].split("\n", 1)[-1]
                   for c in json.loads((samples / "discovery.json").read_bytes())["cases"])
        prompts = {q["prompt"] for q in self.plan["questions"]}
        self.assertEqual(len(prompts), 12)
        self.assertFalse(prompts & old)

    def test_complete_paired_scores(self):
        self.assertEqual(self.totals, p.load("results.json"))
        self.assertEqual(self.totals["answered"], 48)
        self.assertEqual(self.totals["total_marks"], 192)
        self.assertEqual(sum(self.totals[k] for k in ("wins", "losses", "ties")), 12)
        self.assertAlmostEqual(self.totals["gain"], self.totals["arms"]["skill"]["mean"]
                               - self.totals["arms"]["plain"]["mean"])
        for x in self.totals["arms"].values():
            self.assertEqual(sum(x["per_round"]), x["points"])
            self.assertEqual(sum(x["per_judge"].values()), 2*x["points"])

    def test_anonymous_packets_have_disjoint_codes(self):
        key = p.load("key.json")
        self.assertEqual(len({j[x] for j in key["jobs"] for x in ["job", "A", "B"]}), 144)
        index = {j["job"]: j["id"] for j in key["jobs"]}
        for i in range(0, 48, 4):
            self.assertEqual(len({index[k] for k in key["order"][i:i+4]}), 1)

    def test_no_external_tool_in_control(self):
        raw = p.load("records.json")
        self.assertTrue(all(raw[r["code"]]["commands"] == 0
                            for r in self.rows if r["arm"] == "plain"))

    def test_followup_remains_separate(self):
        plan, rows = p.read_data(extra=True)
        self.assertEqual(plan["runtime_sha256"], runtime_id("M4"))
        self.assertIn((p.ROOT / "SKILL.md").read_text(encoding="utf-8"), plan["prefix"]["skill"])
        self.assertEqual(len(rows), 24)
        self.assertEqual({q["id"] for q in plan["questions"]}, {str(n) for n in range(13, 19)})
        self.assertEqual(len({q["prompt"] for q in plan["questions"] + self.plan["questions"]}), 18)
        result = p.summarize(plan, rows)
        self.assertEqual(result, p.load("followup/results.json"))
        self.assertEqual(result["answered"], 24)
        self.assertEqual(result["total_marks"], 96)
        self.assertEqual(sum(result[k] for k in ("wins", "losses", "ties")), 6)
        raw = p.load("followup/records.json")
        self.assertTrue(all(raw[r["code"]]["commands"] == 0 for r in rows if r["arm"] == "plain"))

    def test_page_contains_originals(self):
        html = p.html().decode("utf-8")
        self.assertNotIn("__BLIND_DATA__", html)
        data = json.loads(html.split('id="data" type="application/json">')[1].split("</script>")[0])
        self.assertEqual(data[0]["stats"], self.totals)
        self.assertEqual(data[1]["stats"], p.load("followup/results.json"))
        self.assertEqual(data[0]["rows"], self.rows)
        self.assertEqual(data[1]["rows"], p.read_data(extra=True)[1])

    def test_whitespace_counts(self):
        self.assertEqual(p.width({"unit": "words"}, "one two\nthree "), 3)
        self.assertEqual(p.width({"unit": "characters"}, "**甲**\n 乙。"), 7)


if __name__ == "__main__":
    unittest.main()
