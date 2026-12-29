import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import Mock

from phase3 import observer
from phase4 import evaluate
from phase5 import CASES, CONFIRM, NEW, PRIOR, SPLIT
from replay import HERE, git


class DiagnosticTests(unittest.TestCase):
    def test_prior_failure_corpus_and_git_budget(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            git(root, "init", "-q", "--template=")
            functions = observer(root, "PT-I04").__globals__
            for name, (_, outcome, data, count, field) in PRIOR.items():
                if outcome == "ok":
                    continue
                with self.subTest(case=name):
                    status = functions["git"] = Mock(return_value="?? PRIVATE\n" * count)
                    receipt = {}
                    functions["failure"](root, data, receipt)
                    expected = {field: True, "changed_paths": count} if field else {}
                    self.assertEqual(receipt, expected)
                    self.assertEqual(status.call_count, int(field is not None))

    def test_recorded_pilot(self):
        record = json.loads((HERE / "examples/phase5/pilot.json").read_text())
        rows = record["primary"]
        self.assertEqual(rows.keys(), CASES.keys())
        self.assertEqual(len(rows), 12)
        self.assertEqual(len(NEW), 6)
        self.assertTrue(NEW.keys().isdisjoint(PRIOR))
        self.assertEqual(set(record["confirmation"]), set(CONFIRM))
        result = evaluate(rows, SPLIT, "PT-I04")
        for key, value in result.items():
            self.assertEqual(value, record["screen"][key])
        for arm in ("before", "after"):
            self.assertEqual(record["git_calls"][arm], sum(v[arm]["git_calls"] for v in rows.values()))
        self.assertLess(record["git_calls"]["after"], record["git_calls"]["before"])
        self.assertEqual(rows["reset-code"]["after"]["status"], "pass")
        for name, pair in rows.items():
            self.assertEqual(pair["after"]["outcome"], CASES[name][1])
            self.assertEqual(pair["after"]["git_calls"], int(bool(CASES[name][4])))
