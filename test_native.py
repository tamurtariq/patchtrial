"""Offline client contracts. Never dispatch a live model from unittest."""
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

from patchtrial.native import CLIENTS, command, invoke, observe, prompt_for, trial
from patchtrial.replay import HERE, SCOPE


class NativeTests(unittest.TestCase):
    def test_mxc_preflight_blocks_before_model_call(self):
        with patch("patchtrial.native.snapshot", return_value=("base", "")), patch("patchtrial.native.git"), \
                patch("patchtrial.native.prompt_for", return_value="task"), patch("patchtrial.native.invoke") as launch, \
                patch("patchtrial.native.run", return_value=b"failed") as check:
            with self.assertRaisesRegex(RuntimeError, "preflight failed"):
                trial("codex", "procbox", None, {}, mxc=True)
            self.assertIn("windows.sandbox=mxc", check.call_args.args)
            self.assertIn("--include-managed-config", check.call_args.args)
            launch.assert_not_called()

    def test_prompt_is_one_argument_not_an_option(self):
        with patch.object(Path, "read_text", return_value="---\nname: role\n---\nbody"):
            prompt = prompt_for(HERE, "procbox")
        self.assertFalse(prompt.startswith("-"))
        for client in CLIENTS:
            env = {}
            args = command(client, SCOPE["procbox"], prompt, env)
            self.assertIn(prompt, args)
            self.assertFalse({"--auto", "--dangerously-skip-permissions",
                              "--dangerously-bypass-approvals-and-sandbox"}.intersection(args))
            if client == "opencode":
                rules = json.loads(env["OPENCODE_CONFIG_CONTENT"])["permissions"]
                self.assertEqual(rules[0], {"action": "*", "resource": "*", "effect": "deny"})
                self.assertEqual([r["resource"] for r in rules[1:]], [SCOPE["procbox"]] * 2)

    def test_codex_needs_completion(self):
        events = b'{"type":"item.completed","item":{"type":"file_change","status":"failed"}}'
        self.assertFalse(observe("codex", events)["completed"])
        result = observe("codex", events + b'\n{"type":"turn.completed","usage":{"input_tokens":3}}')
        self.assertEqual(result["file_change"], "failed")
        self.assertEqual(result["usage"]["input_tokens"], 3)

    def test_claude_denial_and_result(self):
        event = b'{"type":"result","subtype":"success","permission_denials":[{}],"result":"private"}'
        info = observe("claude", event)
        self.assertTrue(info["completed"])
        self.assertEqual(info["denials"], 1)
        self.assertNotIn("private", str(info))
        self.assertFalse(observe("claude", b'{"type":"result","is_error":true}')["completed"])

    def test_opencode_partial_steps(self):
        step = b'{"type":"step_finish","part":{"reason":"tool-calls","tokens":{"input":5}}}'
        self.assertFalse(observe("opencode", step)["completed"])
        last = b'{"type":"step_finish","part":{"reason":"stop","tokens":{"input":2}}}'
        data = observe("opencode", step + b"\n" + last)
        self.assertTrue(data["completed"])
        self.assertEqual(data["usage"]["input"], 7)

    def test_error_after_completion(self):
        with self.assertRaises(RuntimeError):
            observe("codex", b'{"type":"turn.completed"}\n{"type":"turn.failed"}')

    def test_timeout_stops_one_launch(self):
        with patch("patchtrial.native.subprocess.Popen") as launch, patch("patchtrial.native.interrupt") as stop:
            process = launch.return_value.__enter__.return_value
            process.communicate.side_effect = subprocess.TimeoutExpired("client", 120)
            with self.assertRaises(subprocess.TimeoutExpired):
                invoke(HERE, ["client"], {}, {})
            stop.assert_called_once_with(process)
            self.assertEqual(launch.call_count, 1)

    def test_all_six_trials_accounted_for(self):
        folder = HERE / "examples/phase2"
        rows = json.loads((folder / "pilot.json").read_text())["trials"]
        self.assertEqual(len(rows), 6)
        self.assertEqual({(r["client"], r["project"]) for r in rows},
                         {(c, p) for c in CLIENTS for p in SCOPE})
        for r in rows:
            if r["status"] == "blocked":
                self.assertIsNone(r["verifier"])
                continue
            v = r["verifier"]
            self.assertTrue((folder / v["patch"]).is_file())
            self.assertTrue(v["source_unchanged"] and v["removed"])
            self.assertEqual(v["decision"], "hold")
