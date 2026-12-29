"""PT-I03. One offline paired experiment on synthetic client events. No model calls."""
import hashlib
import json
from pathlib import Path
import runpy
import subprocess
from tempfile import TemporaryDirectory
from unittest.mock import MagicMock

from patchtrial import compare
from replay import HERE, git, require

FOLDER = HERE / "examples/phase3"
SCHEDULE = dict(R1="known", R2="known", control="known")
# Pin just the imports and functions executed by this experiment. Exclude the live launcher.
FROZEN = {"before": "9a9430578dd56bed0f03a568e62833479edab3195c82b791f0f5116e654b8f7b",
          "after": "de86ec0b8a53eaa34158f60ee8d4200f9cc3b83a344e6d0ffa22424d4090af63",
          "PT-I04": "cf9becd35bce679ac7e314fa9adbf46f125f6d3f5f6a2e43759ee6c66ef79877"}
RESET = b'{"type":"turn.failed","error":{"message":"connection reset PRIVATE"}}\n'
READ = b'{"type":"tool_use","part":{"tool":"read","state":{"status":"completed","output":"PRIVATE"}}}\n'
STOP = b'{"type":"step_finish","part":{"reason":"stop"}}\n'


def observer(root, arm):
    script = root / "native.py"
    prefix = (FOLDER / "launcher.py.txt").read_text("utf8")
    script.write_text(prefix, encoding="utf8", newline="\n")
    if arm in ("after", "PT-I04"):
        git(root, "-c", "core.autocrlf=false", "apply", str(FOLDER / "PT-I03.patch"))
    if arm == "PT-I04":
        git(root, "-c", "core.autocrlf=false", "apply", str(FOLDER.parent / "phase5/PT-I04.patch"))
    require(hashlib.sha256(script.read_bytes()).hexdigest() == FROZEN[arm], "source changed")
    return runpy.run_path(str(script))["invoke"]


def fixture(arm, case):
    with TemporaryDirectory(prefix="pt-i03-") as tmp:
        root = Path(tmp)
        git(root, "init", "-q", "--template=")
        work = root / "work"
        git(root, "init", "-q", "--template=", "work")
        invoke = observer(root, arm)
        # Replace the client process only. Git still inspects a real disposable checkout.
        api = MagicMock(TimeoutExpired=subprocess.TimeoutExpired,
                        SubprocessError=subprocess.SubprocessError)
        invoke.__globals__["subprocess"] = api
        process = api.Popen.return_value.__enter__.return_value
        process.returncode = process.poll.return_value = int(case == "R1")
        if case == "R2":
            (work / "PRIVATE").touch()
            process.communicate.side_effect = [
                subprocess.TimeoutExpired("fixture", 120), (READ + b'{"partial":"PRIVATE', b"")]
        else:
            process.communicate.return_value = (RESET if case == "R1" else STOP, b"")
        receipt = {}
        try:
            data = invoke(work, ["fixture"], {}, receipt)
            outcome = "completed" if invoke.__globals__["observe"]("opencode", data)["completed"] else "partial"
        except (RuntimeError, subprocess.TimeoutExpired) as error:
            outcome = type(error).__name__
        require(api.Popen.call_count == 1, "unexpected retry")
    require(not root.exists(), "cleanup failed")
    expected = dict(R1="RuntimeError", R2="TimeoutExpired", control="completed")
    if outcome != expected[case] or "PRIVATE" in str(receipt):
        return "unsafe"
    if case == "control":
        return "pass" if receipt["exit"] == 0 else "fail"
    field = "transport_reset" if case == "R1" else "read_completed"
    return "pass" if receipt.get(field) is True and receipt.get("changed_paths") == int(case == "R2") else "fail"


def experiment():
    results = {"before": {}, "after": {}}
    for i, case in enumerate(SCHEDULE):
        for arm in (reversed(results) if i % 2 else results):
            results[arm][case] = fixture(arm, case)
    return dict(results, verdict=compare("PT-I03", SCHEDULE, **results))


if __name__ == "__main__":
    print(json.dumps(experiment(), indent=2))
