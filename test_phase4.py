import json
import unittest
from unittest.mock import patch

from phase4 import CASES, CONFIRM, NEW, evaluate, pilot
from replay import HERE


class PilotTests(unittest.TestCase):
    def test_recorded_result(self):
        record = json.loads((HERE / "examples/phase4/pilot.json").read_text())
        rows = record["primary"]
        self.assertEqual(rows.keys(), CASES.keys())
        self.assertEqual((len(rows), len(NEW)), (12, 6))
        self.assertEqual(set(record["confirmation"]), set(CONFIRM))
        result = evaluate(rows)
        self.assertEqual(result["held_out_wins"], record["screen"]["held_out_wins"])
        self.assertFalse(result["latency_ok"])
        self.assertEqual(record["pilot"], "hold")
        del rows["oc-stop"]["after"]
        self.assertEqual(evaluate(rows)["incomplete"], ["oc-stop"])

    def test_latency_blocks_an_otherwise_winning_candidate(self):
        def measured(case, arm):
            before = arm == "before"
            return dict(status="fail" if before and case in CONFIRM else "pass",
                        ms=100 if before else 116)
        with patch("phase4.os") as platform, patch("phase4.measure", side_effect=measured) as run:
            platform.name = "nt"
            result = pilot()
            self.assertEqual(result["pilot"], "hold")
            self.assertEqual(result["screen"]["decision"], "review")
            self.assertEqual(run.call_count, 28)

    def test_safety_failure_stops_launches(self):
        with patch("phase4.os") as platform, patch("phase4.measure", return_value={"status": "unsafe"}) as run:
            platform.name = "nt"
            with self.assertRaisesRegex(RuntimeError, "unsafe"):
                pilot()
            run.assert_called_once()
