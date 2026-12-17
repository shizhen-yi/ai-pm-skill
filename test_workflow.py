"""Integration tests run against the exported M6 in disposable local projects."""

import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evals.checks.blind import runtime, score, prepare
from evals.checks.core import ROOT, FILES
from scripts import audit


def call(cwd, script, *args, data=None, ok=True):
    text = data if isinstance(data, str) else json.dumps(data, ensure_ascii=False)
    p = subprocess.run(
        [sys.executable, "-I", "-B", str(script), *args],
        cwd=cwd,
        capture_output=True,
        text=True,
        input=text,
        timeout=12,
    )
    if ok != (p.returncode == 0):
        raise AssertionError((p.returncode, p.stdout, p.stderr))
    return p.stdout


class Workflow(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(dir=ROOT.parent)
        self.addCleanup(temp.cleanup)
        self.project = Path(temp.name) / "Example Project"
        self.project.mkdir()
        self.install = ROOT / "tools/install.py"
        call(ROOT, self.install, "install", str(self.project), "--group", "M6")
        self.folder = self.project / ".agents/skills/ai-pm"
        self.scripts = self.folder / "scripts"
        self.state = dict(
            decision="Draft only",
            source="Kickoff",
            revisit="Sponsor review",
            facts=["12 seats"],
            pending=["Expand to partners?"],
        )

    def journal(self, *args, data=None, ok=True, cwd=None):
        raw = call(cwd or self.project, self.scripts / "journal.py", *args, data=data, ok=ok)
        return json.loads(raw) if ok else None

    def test_install_and_protect_changes(self):
        self.assertEqual(len(runtime("M6")), 14)
        self.assertEqual(set(runtime("M4")), set(FILES))
        for path, content in runtime("M6").items():
            self.assertEqual(content, (self.folder / path).read_bytes())
        self.assertIn("M6", call(ROOT, self.install, "status", str(self.project)))
        call(ROOT, self.install, "install", str(self.project), ok=False)
        (self.scripts / "calc.py").write_text("local edit")
        call(ROOT, self.install, "uninstall", str(self.project), ok=False)
        self.assertEqual((self.scripts / "calc.py").read_text(), "local edit")

    def test_multiturn_filter_does_not_write(self):
        first = dict(ask="Send automatically?", yes="Check grants", no="Preview")
        second = dict(ask="Personal data?", yes="Redact", no="Proceed")
        self.assertEqual(self.journal("ask", data=[first, second])["next"], [first])
        first["answer"] = "No"
        self.assertEqual(self.journal("ask", data=[first, second])["next"], [second])
        second["answer"] = "No"
        self.assertEqual(self.journal("ask", data=[first, second])["next"], [])
        self.journal("ask", data=[first, first], ok=False)
        self.journal("ask", data=[dict(first, no=first["yes"])], ok=False)
        self.assertEqual(self.journal("list"), [])
        self.assertFalse((self.project / ".ai-pm").exists())

    def test_cross_session_and_retention(self):
        self.journal("save", "pilot", "--base", "0", data=self.state)
        latest = dict(self.state, decision="Approved internally", source="Review #2")
        self.journal("save", "pilot", "--base", "1", data=latest)
        self.journal("save", "pilot", "--base", "1", data=self.state, ok=False)
        self.assertEqual(self.journal("show", "pilot")["state"], latest)
        self.assertEqual(
            [r["state"] for r in self.journal("show", "pilot", "--history")], [self.state, latest]
        )
        other = self.project.parent / "other"
        other.mkdir()
        self.assertEqual(self.journal("list", cwd=other), [])
        self.journal("show", "pilot", cwd=other, ok=False)
        subprocess.run(["git", "init", "-q"], cwd=self.project, check=True)
        record = self.project / ".ai-pm/pilot/00000001.json"
        subprocess.run(["git", "check-ignore", "-q", str(record)], cwd=self.project, check=True)
        call(ROOT, self.install, "uninstall", str(self.project))
        self.assertFalse(self.folder.exists())
        self.assertTrue(record.is_file())

    def test_reject_bad_writes_and_corrupt_history(self):
        for topic in ["../x", ".", "PILOT", "draft/child"]:
            self.journal("save", topic, "--base", "0", data=self.state, ok=False)
        self.journal("save", "empty", "--base", "0", data={}, ok=False)
        self.journal("save", "empty", "--base", "0", data='{"source":1,"source":2}', ok=False)
        self.assertFalse((self.project / ".ai-pm").exists())
        self.journal("save", "a", "--base", "0", data=self.state)
        self.journal("save", "a", "--base", "1", data=dict(self.state, source="Verified"))
        first = self.project / ".ai-pm/a/00000001.json"
        first.write_text(first.read_text().replace("Draft only", "Approved"))
        self.journal("show", "a", ok=False)
        self.journal("save", "a", "--base", "2", data=self.state, ok=False)

    def test_refuse_symbolic_link(self):
        folder = self.project.parent / "outside"
        folder.mkdir()
        (self.project / ".ai-pm").symlink_to(folder, target_is_directory=True)
        self.journal("save", "a", "--base", "0", data=self.state, ok=False)
        self.assertEqual(list(folder.iterdir()), [])

    def test_matrix(self):
        def results(*values):
            data = [audit.parse(v, k) for v, k in zip(values, audit.NAMES)]
            return audit.audit(data)

        a = "REQ-9 wait: 1 s"
        self.assertTrue(results(a, "REQ-9 wait: 1000 ms", "REQ-9 wait: 1.0 秒")["ok"])
        self.assertFalse(results(a, a, "REQ-9 wait: 1%")["ok"])
        self.assertFalse(results(a, a, a + "\n" + a)["ok"])
        self.assertFalse(results(a, a, a + "\nREQ-10")["ok"])
        self.assertFalse(results(a, a)["ok"])
        mismatch = results(a + "\nREQ-9 owner: PM", a, "REQ-9 wait: 2 s")
        self.assertEqual(
            sorted(r["kind"] for r in mismatch["issues"]),
            ["contradiction", "missing_property", "missing_property"],
        )
        self.assertIn("release:1", str(mismatch))
        self.assertTrue(
            json.loads(
                call(self.project, self.scripts / "audit.py", "--json", "--stdin", data=[a] * 3)
            )["ok"]
        )
        call(self.project, self.scripts / "audit.py", "--json", "--stdin", data=[a], ok=False)

    def test_decimal_and_boundary(self):
        def calc(*args, ok=True):
            return json.loads(call(self.project, self.scripts / "calc.py", *args, ok=ok))

        r = calc(
            "profit", "--price", "9", "--quantity", "3", "--variable-cost", "1", "--fixed-cost", "4"
        )
        self.assertEqual(r["net_profit"], "20")
        self.assertTrue(r["roi"].startswith("2.85714"))
        r = calc(
            "capacity", "--capacity", "100", "--reserved", "20", "--load", "10", "--per-unit", "3"
        )
        self.assertEqual((r["max_units"], r["load_at_max"], r["load_at_next"]), (23, "99", "102"))
        self.assertFalse(
            calc("capacity", "--capacity", "8", "--load", "10", "--per-unit", "3")["feasible"]
        )
        for invalid in ["NaN", "1e99999999", "Infinity", "0.0000000000001"]:
            calc("capacity", "--capacity", "1", "--per-unit", invalid, ok=False)

    def test_blind_package_keeps_tools_but_no_project_history(self):
        dest = self.project.parent / "pilot"
        prepare(dest, "M6", "pilot", "natural")
        self.assertEqual(set(score(dest / "operator.json").values()), {"NOT_RUN"})
        for d in (dest / "participant").iterdir():
            self.assertTrue((d / "ai-pm/scripts/calc.py").is_file())
            self.assertFalse(list(d.rglob(".ai-pm")))
