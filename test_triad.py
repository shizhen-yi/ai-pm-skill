"""Local regression checks. No invocation of Codex or writes to live projects."""
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from evals.checks.blind import CURRENT, runtime, runtime_id, prepare, score
from evals.checks.core import ROOT, FILES, check
from tools import triad as t


class Versions(unittest.TestCase):
    def setUp(self):
        temp = TemporaryDirectory(dir=ROOT.parent)
        self.addCleanup(temp.cleanup)
        self.folder = Path(temp.name)

    def call(self, *args, expected=0):
        process = subprocess.run([sys.executable, "-B", "tools/install.py", *args],
                                 capture_output=True, text=True, cwd=ROOT)
        self.assertEqual(process.returncode, expected, process.stderr)
        return process.stdout

    def test_two_fixed_packages(self):
        check()
        self.assertEqual(CURRENT, "M4")
        for version in ("M4", "M5", "M5.1"):
            self.assertEqual(runtime_id(version), dict(t.FROZEN, **t.BRIEF_HASH)[version])
            self.assertEqual(set(runtime(version)), set(FILES))
            if version != "M4":
                self.assertEqual([k for k in FILES if runtime(version)[k] != runtime("M4")[k]], ["SKILL.md"])

    def test_switch_requires_verified_uninstall(self):
        p = self.folder / "demo project"
        p.mkdir()
        dest = p / ".agents/skills/ai-pm"
        for arm, other in [("M4", "M5"), ("M5", "M4"), ("M5.1", "M4")]:
            self.call("install", p, "--group", arm)
            self.assertIn(arm, self.call("status", p))
            self.call("install", p, "--group", other, expected=1)
            self.assertEqual((dest / "SKILL.md").read_bytes(), runtime(arm)["SKILL.md"])
            self.call("uninstall", p)
            self.assertFalse(dest.exists())

    def test_swapped_manifest_cannot_authorize_removal(self):
        self.call("install", self.folder, "--group", "M4")
        path = self.folder / ".agents/skills/ai-pm/.ai-pm-install.json"
        rec = json.loads(path.read_bytes())
        rec["current"] = "M5"
        path.write_bytes(t.encode(rec))
        self.call("uninstall", self.folder, expected=1)
        self.call("status", self.folder, expected=1)
        self.assertTrue((path.parent / "SKILL.md").exists())

    def test_preparation_does_not_expose_answers(self):
        for arm in ("M4", "M5", "M5.1"):
            d = self.folder / arm
            prepare(d, arm, "pilot", "natural")
            self.assertEqual(set(score(d / "operator.json").values()), {"NOT_RUN"})
            for task in (d / "participant").iterdir():
                self.assertEqual((task / "ai-pm/SKILL.md").read_bytes(), runtime(arm)["SKILL.md"])
                self.assertFalse(list(task.rglob("*.json")))


class Trial(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.rows, cls.extra = t.study()
        cls.result = t.summarize(cls.plan, cls.rows)

    def test_new_tasks_and_repeated_probes(self):
        archive = ROOT / "evals/paired"
        previous = [json.loads((archive / folder / "protocol.json").read_bytes())
                    for folder in ("", "followup")]
        old = {q["prompt"] for plan in previous for q in plan["questions"]}
        old.update(q["prompt"] for q in json.loads(
            (ROOT / "examples/field-test/runs.json").read_bytes())["cases"])
        old.update(turn for f in (ROOT / "evals/inputs").glob("*.json")
                   for turn in json.loads(f.read_bytes())["turns"])
        current = {q["prompt"] for q in self.plan["questions"]}
        self.assertEqual(len(current), 12)
        self.assertFalse(current & old)
        self.assertTrue(all(q in previous[1]["questions"] for q in self.plan["checks"]))
        self.assertEqual(len(self.extra), 6)
        self.assertTrue(all(r["arm"] == "M5" and "scores" not in r for r in self.extra))

    def test_totals_and_judges(self):
        result = self.result
        self.assertEqual(result, t.read("results.json"))
        self.assertEqual(result["answers"], 72)
        self.assertEqual(result["checks"], 360)
        for a, score in result["arms"].items():
            self.assertEqual(score["maximum"], 120)
            self.assertEqual(score["points"], sum(score["per_round"]))
            self.assertEqual(2 * score["points"], sum(score["per_judge"].values()))
            self.assertEqual(score["points"], 2 * sum(q[a] for q in result["questions"].values()))
        for name, c in result["versus"].items():
            self.assertEqual(c["wins"] + c["ties"] + c["losses"], 12)
            self.assertAlmostEqual(c["change"], (result["arms"]["M5"]["points"] -
                                                   result["arms"][name]["points"]) / 24)

    def test_unguided_control(self):
        self.assertFalse(any(r["commands"] for r in self.rows if r["arm"] == "plain"))

    def test_brief_keeps_new_prompts_and_scores_separate(self):
        plan, rows, extra = t.study(brief=True)
        self.assertEqual(extra, [])
        self.assertEqual(len(rows), 24)
        self.assertEqual(set(row["arm"] for row in rows), {"plain", "M5.1"})
        self.assertFalse(any(r["commands"] for r in rows if r["arm"] == "plain"))
        current = {q["prompt"] for q in plan["questions"]}
        self.assertEqual(len(current), 6)
        self.assertFalse(current & {q["prompt"] for q in self.plan["questions"] + self.plan["checks"]})
        result = t.summarize(plan, rows, brief=True)
        self.assertEqual(result, t.read("results.json", brief=True))
        for arm in result["arms"].values():
            self.assertEqual(arm["maximum"], 60)
            self.assertEqual(arm["points"], sum(arm["per_round"]))
        self.assertEqual(result["checks"], 120)

    def test_mapping_tamper(self):
        data = {k: t.read(k + ".json") for k in t.read("manifest.json")}
        first = data["key"]["jobs"][0]
        first["arm"] = "M5" if first["arm"] == "plain" else "plain"
        with self.assertRaises(ValueError):
            t.validate(data)

    def test_retests_are_separate(self):
        diagnostics = t.diagnostic(self.plan)
        self.assertEqual(len(diagnostics), 30)
        self.assertFalse(any("scores" in r for r in diagnostics))
        self.assertFalse(any(r["arm"] == "M5.1" for r in self.rows + self.extra))
        self.assertTrue(all(r["text"] for r in diagnostics))

    def test_no_script_breakout(self):
        tasks = dict(self.plan, questions=[dict(q, title="</script><input>") for q in self.plan["questions"]])
        page = t.html(tasks, [], [], {}).decode()
        self.assertNotIn("</script><input>", page)
        self.assertIn(r"\u003c/script\u003e", page)

    def test_reader_carries_all_answers(self):
        page = t.html(self.plan, self.rows, self.extra, self.result).decode()
        payload = json.loads(page.split('id="payload" type="application/json">')[1].split("</script>")[0])
        self.assertEqual(payload["rows"], self.rows)
        self.assertEqual(payload["extra"], self.extra)
        self.assertEqual(payload["totals"], self.result)


if __name__ == "__main__":
    unittest.main()
