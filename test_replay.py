import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from patchtrial import judge
from patchtrial.replay import BASE, HERE, check_scope, git, jest_result, run, service


class ReplayTests(unittest.TestCase):
    def test_lost_assertion_is_not_a_win(self):
        with self.assertRaisesRegex(RuntimeError, "lost failure evidence"):
            jest_result(b"FAIL stock.test.js\ntrace.js:10:3\n")

    def test_missing_executable(self):
        with TemporaryDirectory() as tmp, self.assertRaises(FileNotFoundError):
            run(tmp, Path(tmp) / "missing-executable")

    def test_bad_exit_with_success_text(self):
        with self.assertRaisesRegex(RuntimeError, "exit 7"):
            run(HERE, sys.executable, "-c", "print('pass'); raise SystemExit(7)")

    def test_timeout(self):
        with self.assertRaises(subprocess.TimeoutExpired):
            run(HERE, sys.executable, "-c", "import time; time.sleep(2)", timeout=0.1)

    def test_unexpected_changes(self):
        with TemporaryDirectory() as tmp:
            git(tmp, "init", "-q", "--template=")
            allowed = Path(tmp) / "allowed"
            allowed.write_bytes(b"original\n")
            git(tmp, "add", "allowed")
            tree = git(tmp, "write-tree")
            check_scope(tmp, tree, {})
            extra = Path(tmp) / "unplanned"
            extra.write_bytes(b"unexpected\n")
            arm = {}
            with self.assertRaisesRegex(RuntimeError, "unexpected checkout edits"):
                check_scope(tmp, tree, arm)
            self.assertIn("?? unplanned", arm["paths"])
            git(tmp, "add", "unplanned")
            with self.assertRaises(RuntimeError):
                check_scope(tmp, tree, {})
            git(tmp, "read-tree", tree)
            extra.unlink()
            allowed.write_bytes(b"changed by verifier\n")
            with self.assertRaises(RuntimeError):
                check_scope(tmp, tree, {})

    def test_shutdown_requires_same_job_and_free_port(self):
        start = dict(id="mine", port=1234, portState="owned", httpStatus=200)
        stop = dict(id="mine", port=1234, verified=True, active=0, portState="free")
        for change in (dict(id="other"), dict(portState="foreign"), dict(verified=False),
                       dict(active=1), dict(port=1111)):
            with self.subTest(change=change), patch("patchtrial.replay.HTTPConnection") as http, \
                    patch("patchtrial.replay.run", side_effect=[json.dumps(start), json.dumps(stop | change)]):
                response = http.return_value.getresponse.return_value
                response.status = 200
                response.read.return_value = b"Hello from ProcBox\n"
                with self.assertRaisesRegex(RuntimeError, "unverified stop"):
                    with service(HERE, "procbox", "node", 1234, None, {}):
                        pass

    def test_captured_reports_agree_across_hosts(self):
        for project, commit in BASE.items():
            receipts = [json.loads((HERE / "examples/phase1" / f"{project}-{os}.json").read_text())
                        for os in ("win32", "linux")]
            left, right = receipts
            self.assertEqual(left["report"], right["report"])
            for side in ("before", "after"):
                self.assertEqual(left["arms"][side]["tree"], right["arms"][side]["tree"])
            for receipt in receipts:
                self.assertEqual(receipt["base"], commit)
                self.assertTrue(receipt["source_unchanged"] and receipt["removed"])
                self.assertEqual(judge(receipt["report"])["missing"], ["held-out win"])
