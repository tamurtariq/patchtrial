"""The public CLI and integrated launcher, without provider calls."""
from contextlib import redirect_stderr, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from patchtrial import native
from patchtrial.__main__ import main
from phase4 import evaluate
from phase5 import CASES, CONFIRM
from replay import HERE


class AlphaTests(unittest.TestCase):
    def cli(self, *argv):
        output = StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            try:
                code = main(list(argv))
            except SystemExit as error:
                code = error.code
        return code, output.getvalue()

    def test_demo_and_legacy(self):
        path = str(HERE / "examples/observed.json")
        demo = self.cli("demo")
        self.assertEqual(demo[0], 1)
        self.assertEqual(json.loads(demo[1])["missing"], ["held-out win"])
        self.assertEqual(demo, self.cli("judge", path))
        self.assertEqual(demo, self.cli(path))

    def test_live_is_explicit(self):
        with patch.object(native, "trial") as launch:
            for args in [[], ["--diagnostics"], ["--liv"], ["--live", "--mxc"]]:
                self.assertEqual(self.cli("run", "claude", "procbox", *args)[0], 2)
            launch.assert_not_called()

    def test_active_comparison(self):
        record = json.loads((HERE / "examples/alpha/comparison.json").read_text())
        self.assertEqual(record["primary"].keys(), CASES.keys())
        self.assertEqual(set(record["confirmation"]), set(CONFIRM))
        screen = evaluate(record["primary"], dict.fromkeys(CASES, "known"), "PT-I04")
        self.assertEqual(screen["decision"], "hold")
        self.assertFalse(screen["latency_ok"])
        for key, value in screen.items():
            self.assertEqual(record["screen"][key], value)

    def test_run_reserves_one_receipt_and_passes_diagnostics(self):
        with TemporaryDirectory() as tmp, patch.object(Path, "cwd", return_value=Path(tmp)), \
                patch("patchtrial.__main__.os") as platform, patch.object(
                    native, "trial", side_effect=RuntimeError("blocked: PRIVATE")) as trial:
            platform.name = "nt"
            args = ("run", "codex", "procbox", "--live", "--mxc", "--diagnostics")
            code, output = self.cli(*args)
            self.assertEqual(code, 2)
            self.assertTrue(trial.call_args.kwargs["diagnostics"])
            receipt = Path(tmp) / ".patchtrial/mxc/codex-procbox.json"
            saved = receipt.read_bytes()
            self.assertEqual(json.loads(saved), json.loads(output))
            self.assertEqual(json.loads(saved)["diagnostics"], "PT-I04")
            self.assertNotIn(b"PRIVATE", saved)
            self.assertEqual(self.cli(*args)[0], 2)
            self.assertEqual(trial.call_count, 1)
            self.assertEqual(saved, receipt.read_bytes())

    def test_failure_diagnostics_opt_in(self):
        for name, (_, outcome, data, count, flags) in CASES.items():
            if outcome == "ok":
                continue
            for enabled in (False, True):
                with self.subTest(case=name, enabled=enabled), patch.object(
                        native.subprocess, "Popen") as launch, patch.object(
                        native, "interrupt"), patch.object(
                        native, "git", return_value="?? PRIVATE\n" * count) as status:
                    child = launch.return_value.__enter__.return_value
                    child.returncode = child.poll.return_value = 1
                    events = [(data, b"usage:" if outcome == "usage" else b"")]
                    if outcome == "timeout":
                        events.insert(0, subprocess.TimeoutExpired("client", 120))
                    child.communicate.side_effect = events
                    receipt = {}
                    error = subprocess.TimeoutExpired if outcome == "timeout" else RuntimeError
                    with self.assertRaises(error):
                        native.invoke(HERE, ["client"], {}, receipt, diagnostics=enabled)
                    self.assertEqual(launch.call_count, 1)
                    self.assertEqual(status.call_count, int(enabled and bool(flags)))
                    self.assertEqual(receipt.get("changed_paths"), count if enabled and flags else None)
                    expected = flags if isinstance(flags, list) else [flags]
                    for key in ("transport_reset", "read_completed"):
                        self.assertEqual(key in receipt, enabled and key in expected)
                    self.assertNotIn("PRIVATE", str(receipt))

    def test_malformed_or_unavailable_diagnostics_preserve_failure(self):
        data = b"[" * 2000 + b'\n{"type":"error","error":"connection reset PRIVATE"}'
        with patch.object(native, "git", side_effect=RuntimeError("PRIVATE")):
            receipt = {}
            native.failure(Path("."), data, receipt)
            self.assertEqual(receipt, {"transport_reset": True})
