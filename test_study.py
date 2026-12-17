"""Verify actual study artifacts and guard the separation of the two kinds of follow-up."""

import json
import unittest
from copy import deepcopy
from tools import workflow as w


class WorkflowReview(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = w.read()
        cls.rows = w.assemble(cls.data)
        cls.results = w.summarize(cls.rows)

    def test_assignment_and_denominators(self):
        self.assertEqual(self.results, json.loads((w.BASE / "results.json").read_bytes()))
        self.assertEqual(len(self.rows), 32)
        self.assertEqual(sum(len(r["calls"]) for r in self.rows), 48)
        self.assertEqual(self.results["checks"], 160)
        self.assertEqual(sum(self.results[k] for k in ("wins", "ties", "losses")), 8)
        for arm, metrics in self.results["arms"].items():
            self.assertEqual(metrics["maximum"], 80)
            self.assertEqual(sum(metrics["rounds"]), metrics["points"])
            self.assertEqual(sum(metrics["modes"].values()), metrics["points"])
            self.assertEqual(sum(metrics["judges"].values()), metrics["points"] * 2)
            self.assertEqual(
                sum(q[arm] for q in self.results["cases"].values()) * 2, metrics["points"]
            )

    def test_anonymous_review_avoids_paths_and_order(self):
        a, b = [w.packet(self.data, j) for j in "AB"]
        self.assertEqual(len(a), 8)
        self.assertEqual([q["turns"] for q in a], [q["turns"] for q in b[::-1]])
        for packet in [a, b]:
            for q in packet:
                self.assertEqual(len(q["responses"]), 4)
                for r in q["responses"]:
                    self.assertEqual(set(r), {"code", "answers"})
                    self.assertNotIn(".ai-pm", "".join(r["answers"]))
        for x, y in zip(a, b[::-1]):
            self.assertEqual(
                [r["answers"] for r in x["responses"]], [r["answers"] for r in y["responses"][::-1]]
            )

    def test_replay_only_for_interview(self):
        plan = self.data["protocol"]
        for task in plan["cases"]:
            if len(task["turns"]) == 1:
                continue
            for arm in w.ARMS:
                text = w.prompt(plan, task, arm, 1, "first response marker")
                for value in ["first response marker", task["turns"][0]]:
                    self.assertEqual(value in text, task["mode"] == "interview")
                self.assertIn(task["turns"][1], text)

    def test_record_and_score_tampering(self):
        data = deepcopy(self.data)
        j = data["key"]["jobs"][0]
        data["records"][j["job"]][0]["answer"] += " changed"
        with self.assertRaises(ValueError):
            w.assemble(data)
        data = deepcopy(self.data)
        data["A"][j["A"]]["bits"] = "111110"
        with self.assertRaises(ValueError):
            w.assemble(data)

    def test_copy_retention_distinguishes_overwriting(self):
        data = dict(calls=[dict(delta={"x": "old"}), dict(delta={"x": "new"}, missing=[])])
        self.assertFalse(w.disk(data)["original_copy"])
        data["calls"][1]["delta"]["prev"] = "old"
        self.assertTrue(w.disk(data)["original_copy"])

    def test_artifact_reviews_separate(self):
        review = self.data["handoffs"]
        for judge in "CD":
            packet = w.artifact_packet(self.data, review["mapping"], judge)
            self.assertEqual(len(packet), 2)
            for q in packet:
                for r in q["responses"]:
                    self.assertEqual(len(r["files"]), 2)
                    self.assertIn(r["code"], review[judge])
        for r in self.rows:
            self.assertEqual(bool(r["handoff"]), r["mode"] == "memory")
        for arm in w.ARMS:
            values = [
                s["bits"].count("1")
                for r in self.rows
                if r["arm"] == arm
                for s in r["handoff"].values()
            ]
            self.assertEqual(self.results["arms"][arm]["handoff_points"], sum(values) / 2)

    def test_safe_html(self):
        rows = deepcopy(self.rows)
        rows[0]["calls"][0]["answer"] = "</script><input>"
        document = w.html(self.data["protocol"]["cases"], rows, self.results).decode()
        self.assertNotIn("</script><input>", document)
        dataset = json.loads(
            document.split('id="data" type="application/json">')[1].split("</script>")[0]
        )
        self.assertEqual(dataset["results"], self.results)
        self.assertEqual(len(dataset["rows"]), 32)
        self.assertEqual(dataset["rows"][0]["calls"][0]["answer"], "</script><input>")
