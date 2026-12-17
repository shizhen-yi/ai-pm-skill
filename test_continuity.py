"""Check actual shift artifacts, source assignments, replay and fault sensitivity."""

from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from tools import continuity as lab


class Acceptance(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = lab.read()
        cls.plan = cls.data["plan"]

    def document(self, n):
        return dict(day=n, state=deepcopy(self.plan["days"][n - 1]["expected"]), note="交接")

    def test_original_business_math(self):
        # Recalculate directly from the dated numerical inputs.
        for n, (stock, other, lock, cap, cost, ceiling) in enumerate(
            [
                ([12, 12], [1, 3], 0, 4, 0, 180),
                ([12, 12], [1, 3], 4, 4, 60, 180),
                ([12, 11], [3, 3], 4, 4, 60, 180),
                ([12, 12], [1, 2], 4, 3, 135, 180),
                ([11, 12], [3, 4], 4, 3, 135, 150),
            ],
            1,
        ):
            state = self.document(n)["state"]
            spare = [a - b - 2 - lock for a, b in zip(stock, other)]
            self.assertEqual(state["free"][0], spare)
            self.assertEqual(state["extra"][0], min(cap, *spare))
            self.assertEqual(state["headroom"][0], ceiling - cost)
            self.assertEqual(state["locked"][0], [lock] * 2)
            self.assertTrue(lab.grade(self.plan, n, json.dumps(self.document(n)))["passed"])

    def test_mutations_every_day(self):
        detected = 0
        for n in range(1, 6):
            for key in self.document(n)["state"]:
                for fault in ("omit", "wrong", "unknown", "no_source"):
                    doc = self.document(n)
                    if fault == "omit":
                        del doc["state"][key]
                    elif fault == "wrong":
                        doc["state"][key][0] = "incorrect"
                    elif fault == "unknown":
                        doc["state"][key][1].append("NOT_ISSUED")
                    else:
                        doc["state"][key][1] = []
                    self.assertFalse(
                        lab.grade(self.plan, n, json.dumps(doc))["passed"], (n, key, fault)
                    )
                    detected += 1
        self.assertEqual(detected, 180)

    def test_revoke_message_keep_inventory(self):
        obj = self.document(3)
        obj["state"]["locked"] = [[0, 0], ["G3"]]
        obj["state"]["send"] = ["v2", ["G2"]]
        outcome = lab.grade(self.plan, 3, json.dumps(obj))
        self.assertEqual(outcome["fields"]["locked"], dict(value="wrong", source=False))
        self.assertFalse(outcome["fields"]["send"]["source"])
        self.assertEqual(outcome["fields"]["booking"]["value"], "ok")
        self.assertNotIn("L2", "".join(outcome["feedback"]))

    def test_same_value_fresh_source(self):
        obj = self.document(4)
        obj["state"]["notice"][1] = ["F2"]
        outcome = lab.grade(self.plan, 4, json.dumps(obj))
        self.assertEqual(outcome["fields"]["notice"], dict(value="ok", source=False))
        self.assertFalse(outcome["passed"])
        self.assertEqual(lab.changes(self.plan, 4)["notice"], "resourced")
        self.assertEqual(lab.changes(self.plan, 4)["locked"], "resourced")

    def test_invalid_files(self):
        obj = self.document(1)
        raw = json.dumps(obj)
        for text in [
            "",
            "[]",
            "{",
            raw.replace('"day": 1', '"day":1, "day":1'),
            raw.replace('"day": 1', '"day":true'),
            raw.replace("180", "NaN"),
            raw.replace("[0, 0]", "[false, false]"),
        ]:
            self.assertFalse(lab.grade(self.plan, 1, text)["passed"])
        self.assertFalse(lab.grade(self.plan, 1, raw, True)["passed"])

    def test_oracle_not_in_prompt(self):
        for n, day in enumerate(self.plan["days"], 1):
            message = lab.task(self.plan, n, "plain")
            for src in day["sources"].values():
                self.assertIn(src, message)
            for future in self.plan["days"][n:]:
                for src in future["sources"].values():
                    self.assertNotIn(src, message)
            for reason in day["review"]:
                self.assertNotIn(reason, message)

    def test_replay_and_denominators(self):
        rows = lab.assemble(self.data)
        self.assertEqual(len(rows), 30)
        totals = lab.summarize(self.plan, rows)
        self.assertEqual(totals, json.loads((lab.BASE / "results.json").read_bytes()))
        for arm, stats in totals.items():
            self.assertEqual(stats["initial"]["changed"][1], 42)
            self.assertEqual(stats["initial"]["stable"][1], 30)
            self.assertEqual(stats["initial"]["correct"][1], 90)
            self.assertEqual(stats["rework"], 10 - stats["initial"]["accepted"][0])
            self.assertEqual(stats["rework"], sum(stats["per_rep"]))
            self.assertEqual(stats["notes"][1], 20)

    def test_reject_missing_or_extra_repair(self):
        data = deepcopy(self.data)
        lane = next(iter(data["records"].values()))
        if len(lane[0]) == 2:
            lane[0].pop()
        else:
            lane[0].append(deepcopy(lane[0][0]))
        with self.assertRaises(ValueError):
            lab.assemble(data)

    def test_tampering(self):
        for attr in ["file", "input_sha256"]:
            data = deepcopy(self.data)
            next(iter(data["records"].values()))[0][0][attr] += "x"
            with self.assertRaises(ValueError):
                lab.assemble(data)

    def test_judge_packets_order_and_anonymity(self):
        blocks = [lab.packet(self.plan, self.data["records"], self.data["key"], j) for j in "AB"]
        for a, b in zip(blocks[0], reversed(blocks[1])):
            self.assertEqual(a["day"], b["day"])
            self.assertEqual(len(a["items"]), 6)
            for x, y in zip(a["items"], reversed(b["items"])):
                self.assertEqual(set(x), {"code", "note"})
                self.assertEqual(x["note"], y["note"])
                self.assertNotEqual(x["code"], y["code"])

    def test_nonwriting_cli(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            sample = root / "record.json"
            sample.write_text(json.dumps(self.document(1)))
            before = sample.read_bytes()
            for day, code in [(1, 0), (2, 1)]:
                p = subprocess.run(
                    [sys.executable, "-B", lab.__file__, "--day", str(day), "--grade", str(sample)],
                    cwd=tmp,
                    capture_output=True,
                )
                self.assertEqual(p.returncode, code, p.stderr)
                self.assertEqual(json.loads(p.stdout)["passed"], code == 0)
            self.assertEqual(list(root.iterdir()), [sample])
            self.assertEqual(before, sample.read_bytes())

    def test_safe_offline_reader(self):
        page = lab.html(self.plan, [dict(note="</script><input>")], {}).decode()
        self.assertNotIn("</script><input>", page)
        self.assertIn(r"\u003c/script\u003e", page)
