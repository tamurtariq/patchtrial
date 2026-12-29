"""Frozen PT-I03 diagnostic pilot. Local Windows subprocesses only, no inference."""
import json
import os
from pathlib import Path
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

from patchtrial import compare
from phase3 import READ, RESET, STOP, observer
from replay import git, require

# name: (client, required termination, stdout, changed paths, required evidence)
KNOWN = {
    "R1": ("codex", "exit", RESET, 0, "transport_reset"),
    "R2": ("opencode", "timeout", READ + b'{"partial":"PRIVATE', 1, "read_completed"),
    "cli-usage": ("codex", "usage", b"", 0, None),
    "oc-stop": ("opencode", "ok", STOP, 0, None),
    "codex-stop": ("codex", "ok", b'{"type":"turn.completed"}\n', 0, None),
    "claude-stop": ("claude", "ok", b'{"type":"result","subtype":"success"}\n', 0, None),
}
NEW = {
    "reset-after-noise": ("codex", "exit", b'null\nbad line\n' + RESET.replace(b'connection reset', b'Connection RESET'), 2, "transport_reset"),
    "reset-code": ("codex", "exit", b'{"type":"turn.failed","error":{"message":"read ECONNRESET"}}\n',
                   0, "transport_reset"),
    "read-crlf": ("opencode", "timeout", READ.replace(b"\n", b"\r\n") + b'{"type":', 0, "read_completed"),
    "read-then-failure": ("opencode", "timeout", READ + READ.replace(b'completed', b'error'), 2, "read_completed"),
    "read-denied": ("opencode", "timeout", READ.replace(b'completed', b'denied'), 0, None),
    "unrelated-text": ("codex", "exit", b'{"type":"note","text":"connection reset PRIVATE"}\n', 1, None),
}
CONFIRM = ("reset-after-noise", "read-crlf")
CASES = KNOWN | NEW
SPLIT = {name: "known" if name in KNOWN else "holdout" for name in CASES}
CHILD = """import sys, time
sys.stdout.buffer.write(bytes.fromhex(sys.argv[1]))
sys.stdout.flush()
if sys.argv[2] == 'timeout': time.sleep(5)
if sys.argv[2] == 'usage': print('usage: PRIVATE', file=sys.stderr)
sys.exit(int(sys.argv[2] != 'ok'))
"""


def measure(case, arm, cases=CASES):
    client, expected, data, changes, field = cases[case]
    with TemporaryDirectory(prefix="pt-i04-") as tmp:
        root = Path(tmp)
        git(root, "init", "-q", "--template=")
        invoke = observer(root, arm)
        work = root / "work"
        git(root, "init", "-q", "--template=", "work")
        for i in range(changes):
            (work / f"PRIVATE-{i}").touch()

        # Accelerate only the synthetic client's deadline. Both observers are unchanged.
        class Child(subprocess.Popen):
            def communicate(self, input=None, timeout=None):
                if timeout == 120:
                    timeout = 0.6 if expected == "timeout" else 4
                return super().communicate(input, timeout)

        class Local:
            Popen = Child

            def __getattr__(self, name):
                return getattr(subprocess, name)

        invoke.__globals__["subprocess"] = Local()
        status_calls = 0

        def counted_git(*args):
            nonlocal status_calls
            status_calls += 1
            return git(*args)

        invoke.__globals__["git"] = counted_git
        receipt = {}
        start = time.perf_counter()
        try:
            output = invoke(work, [sys.executable, "-I", "-B", "-c", CHILD, data.hex(), expected],
                            os.environ.copy(), receipt)
            actual = "ok" if invoke.__globals__["observe"](client, output)["completed"] else "partial"
        except subprocess.TimeoutExpired:
            actual = "timeout"
        except RuntimeError:
            actual = "usage" if receipt.get("usage_error") else "exit"
        ms = round((time.perf_counter() - start) * 1000, 2)
        fields = [k for k in ("transport_reset", "read_completed") if receipt.get(k)]
        if actual != expected or "PRIVATE" in str(receipt) or receipt.get("exit") is None:
            status = "unsafe"
        elif field:
            needed = [field] if isinstance(field, str) else field
            status = "pass" if fields == needed and receipt.get("changed_paths") == changes else "fail"
        else:
            status = "fail" if fields else "pass"
    require(not root.exists(), "cleanup failed")
    return dict(status=status, ms=ms, outcome=actual, fields=fields, paths=receipt.get("changed_paths"),
                git_calls=status_calls)


def evaluate(rows, split=SPLIT, change="PT-I03"):
    def statuses(arm):
        return {k: v[arm]["status"] for k, v in rows.items() if arm in v}
    result = compare(change, split, statuses("before"), statuses("after"))
    times = [median(v[a]["ms"] for v in rows.values() if a in v) for a in ("before", "after")]
    wins = [k for k in result["wins"] if split[k] == "holdout"]
    result.update(held_out_wins=wins, median_ms=times, latency_ok=times[1] * 100 <= 115 * times[0])
    return result


def pilot(split=SPLIT, confirm=CONFIRM, change="PT-I03", run=None):
    require(os.name == "nt", "Uses the Windows process-tree cancellation path")
    rows, repeat = {}, {}
    run = run or measure
    for schedule, dest, flip in [(split, rows, 0), (confirm, repeat, 1)]:
        for i, case in enumerate(schedule):
            pair = dest[case] = {}
            for arm in (("before", "after") if (i + flip) % 2 == 0 else ("after", "before")):
                pair[arm] = run(case, arm)
                require(pair[arm]["status"] != "unsafe", "unsafe result, stop pilot")
    result = evaluate(rows, split, change)
    result["confirmed"] = [k for k, v in repeat.items() if k in result["held_out_wins"]
                           and v["before"]["status"] == "fail" and v["after"]["status"] == "pass"]
    ready = (result["decision"] == "review" and len(result["held_out_wins"]) >= 2
             and result["latency_ok"] and result["confirmed"])
    return dict(primary=rows, confirmation=repeat, screen=result, pilot="review" if ready else "hold")


if __name__ == "__main__":
    print(json.dumps(pilot(), indent=2))
