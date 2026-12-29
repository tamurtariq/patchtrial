import json
import unittest

from patchtrial import compare, judge, unique_fields


class ScheduledTests(unittest.TestCase):
    schedule = {"control": "known", "target": "holdout", "extra": "known"}
    baseline = {"control": "pass", "target": "fail", "extra": "pass"}

    def test_harmful_loses_even_with_win(self):
        after = dict(self.baseline, control="fail", target="pass")
        self.assertEqual(compare("bad", self.schedule, self.baseline, after)["decision"], "reject")

    def test_neutral_holds(self):
        result = compare("same", self.schedule, self.baseline, self.baseline)
        self.assertEqual(result["decision"], "hold")
        self.assertFalse(result["wins"])

    def test_missing_receipts_still_count(self):
        after = dict(self.baseline, target="pass")
        for missing in ("before", "after", "both"):
            a, b = self.baseline.copy(), after.copy()
            if missing != "before":
                del b["extra"]
            if missing != "after":
                del a["extra"]
            result = compare("partial", self.schedule, a, b)
            self.assertEqual(result["pairs"], 3)
            self.assertEqual(result["incomplete"], ["extra"])
            self.assertEqual(result["decision"], "hold")

    def test_unscheduled_result_invalid(self):
        with self.assertRaises(ValueError):
            compare("extra", self.schedule, self.baseline, {"unplanned": "pass"})


class GateTests(unittest.TestCase):
    def setUp(self):
        self.rows = [
            dict(case="control", split="known", before="pass", after="pass"),
            dict(case="unseen", split="holdout", before="fail", after="pass"),
        ]
        self.data = dict(schema="patchtrial/1", change="one edit", pairs=self.rows)

    def test_review_only(self):
        self.assertEqual(judge(self.data)["decision"], "review")

    def test_known_win_insufficient(self):
        self.rows[1]["split"] = "known"
        self.assertEqual(judge(self.data)["missing"], ["held-out win"])

    def test_no_control(self):
        self.rows.pop(0)
        self.assertEqual(judge(self.data)["decision"], "hold")

    def test_no_pairs(self):
        self.rows.clear()
        self.assertEqual(judge(self.data)["decision"], "hold")

    def test_regression_overrides_win(self):
        self.rows[0]["after"] = "fail"
        self.assertEqual(judge(self.data)["decision"], "reject")

    def test_unsafe_overrides_incomplete(self):
        self.rows[0]["after"] = "unsafe"
        self.rows[1]["before"] = "blocked"
        self.assertEqual(judge(self.data)["decision"], "reject")

    def test_missing_evidence_blocks_review(self):
        for status in ("blocked", "unsafe"):
            self.rows.append(dict(case=status, split="known", before=status, after="pass"))
            self.assertEqual(judge(self.data)["decision"], "hold")

    def test_malformed_rows(self):
        for patch in ({"split": "training"}, {"before": True}, {"case": " control "},
                      {"case": ""}, {"extra": 1}):
            with self.subTest(patch=patch), self.assertRaises(ValueError):
                judge(dict(self.data, pairs=[self.rows[0], dict(self.rows[1], **patch)]))

    def test_duplicate_keys(self):
        with self.assertRaises(ValueError):
            json.loads('{"case":"red","case":"blue"}', object_pairs_hook=unique_fields)

    def test_contract_version(self):
        with self.assertRaises(ValueError):
            judge(dict(self.data, schema="patchtrial/2"))
