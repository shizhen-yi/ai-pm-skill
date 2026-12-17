"""Verify the active package without invoking a model or touching any real install."""
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from evals.checks.blind import CURRENT, runtime, runtime_id, score
from evals.checks.core import FILES, ROOT, digest
from tools import cases


class ActiveSkill(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.output = Path(tmp.name) / "case output"

    def cli(self, *args):
        return subprocess.check_output([sys.executable, "-B", *map(str, args)], cwd=ROOT)

    def test_default_pack_and_previous_version(self):
        self.cli("pm.py", "pack", self.output)
        base = self.output / "ai-pm"
        package = {p.relative_to(base).as_posix(): p.read_bytes()
                   for p in base.rglob("*") if p.is_file()}
        self.assertEqual(set(package), set(FILES))
        self.assertEqual(package, runtime("M4"))
        original = runtime("M3")
        self.assertEqual([k for k in package if package[k] != original[k]], ["SKILL.md"])
        previous = json.loads((ROOT / "evals/history/fe7d472/offline.json").read_bytes())
        self.assertEqual(previous["candidate_sha256"], runtime_id("M3"))

    def test_default_blind_package_is_separate(self):
        self.cli("pm.py", "prepare", self.output, "--suite", "full")
        file = self.output / "operator.json"
        operator = json.loads(file.read_bytes())
        self.assertEqual(operator["group"], CURRENT)
        self.assertEqual(operator["revision"], runtime_id("M4"))
        self.assertEqual(len(operator["rows"]), 40)
        self.assertEqual(set(score(file).values()), {"NOT_RUN"})
        participant = self.output / "participant"
        self.assertFalse(list(participant.rglob("*.json")))
        sample = participant / "Q001" / "ai-pm" / "SKILL.md"
        self.assertEqual(sample.read_bytes(), (ROOT / "SKILL.md").read_bytes())
        sample.write_bytes(runtime("M3")["SKILL.md"])
        with self.assertRaises(ValueError):
            score(file)

    def test_reader_matches_published_answers_and_runtime(self):
        book = cases.records()
        self.assertEqual(cases.page(book), cases.PAGE.read_bytes())
        self.assertNotIn(cases.TOKEN.encode(), cases.PAGE.read_bytes())
        self.assertEqual(book["runtime_sha256"]["M4"], runtime_id(CURRENT))

    def test_prompt_is_exact_with_prefix(self):
        book = cases.read("runs.json")
        self.assertEqual(self.cli("tools/cases.py", "prompt", "03"),
                         (book["prefix"] + book["cases"][2]["prompt"]).encode())

    def test_embedded_data_cannot_terminate_script(self):
        value = {"text": "</script><b>&\"’中文"}
        encoded = cases.encode(value)
        self.assertNotIn("<", encoded)
        self.assertEqual(json.loads(encoded), value)

    def test_changed_text_requires_review(self):
        with self.assertRaises(ValueError):
            cases.verify_answer("revised wording", digest(b"original wording"))


if __name__ == "__main__":
    unittest.main()
