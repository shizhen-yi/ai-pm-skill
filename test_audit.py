import unittest
from scripts import audit


class AuditTests(unittest.TestCase):
    def test_consistent_three_docs(self):
        ds = [
            audit.parse("- REQ-1 owner: team\n- REQ-1 timeout: 5 min\n", "prd.md"),
            audit.parse("- REQ-1 owner: team\n- REQ-1 timeout: 5 min\n", "accept.md"),
            audit.parse("- REQ-1 owner: team\n- REQ-1 timeout: 5 min\n", "release.md"),
        ]
        self.assertTrue(audit.audit(ds)["ok"])

    def test_missing_orphan_contradiction_and_evidence(self):
        ds = [
            audit.parse("- REQ-1 timeout: 5 min\n- REQ-2 owner: team\n", "prd"),
            audit.parse("- REQ-1 timeout: 5 s\n- REQ-9 x: 1\n", "accept"),
            audit.parse("plain prose", "release"),
        ]
        r = audit.audit(ds)
        kinds = {x["kind"] for x in r["issues"]}
        self.assertTrue(
            {"missing_requirement", "orphan_id", "contradiction", "unstructured_input"} <= kinds
        )
        self.assertTrue(any("prd:1" in str(x) for x in r["issues"]))

    def test_prose_is_not_pass(self):
        self.assertFalse(audit.audit([audit.parse("REQ-1 exists", "x")])["ok"])
        self.assertIn(
            "unstructured_input",
            {x["kind"] for x in audit.audit([audit.parse("hello", "x")])["issues"]},
        )


if __name__ == "__main__":
    unittest.main()
