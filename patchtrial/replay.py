"""Replay two pinned, trusted project cases. Never run a command supplied by a report."""
from contextlib import contextmanager
from http.client import HTTPConnection
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import judge

HERE = Path(__file__).resolve().parent
if not (HERE / "examples/port.patch").is_file():
    HERE = HERE.parent  # Source checkout. The wheel bundles these assets inside the package.
BASE = {"failrecall": "7cd2cd8731b6d9aa7b9cad9722198c2b9b39c06b",
        "procbox": "3304b6444c4c78c6858b4baece4ec81f94fa5cd5"}
FIX = "1044e6cfae295d018e5da0c7f54c5cf0304b4c5c"
SCOPE = {"failrecall": "failrecall/compress.py", "procbox": "examples/demo/server.js"}


def require(ok, reason):
    if not ok:
        raise RuntimeError(reason)


def run(root, *argv, data=None, env=None, code=0, timeout=20):
    p = subprocess.run(argv, cwd=root, env=env, input=data, capture_output=True, timeout=timeout)
    require(p.returncode == code, f"{Path(argv[0]).name} exit {p.returncode}, expected {code}: "
            + p.stderr.decode(errors="replace")[-350:])
    return p.stdout


def git(root, *args):
    return run(root, "git", "--no-optional-locks", "-c", "core.hooksPath=disabled",
               *args).decode().rstrip("\n")


def snapshot(root):
    return git(root, "rev-parse", "HEAD"), git(root, "status", "--porcelain", "-uall")


def check_scope(root, tree, arm):
    arm["paths"] = git(root, "status", "--porcelain", "--ignored", "-uall").splitlines()
    require(not git(root, "diff", "--name-only", tree, "--") and
            git(root, "write-tree") == tree and
            not any(p.startswith(("??", "!!")) for p in arm["paths"]), "unexpected checkout edits")


def prepare(root, project, after, arm, reviewed=None):
    path = SCOPE[project]
    if after:
        if reviewed is not None:
            run(root, "git", "apply", "--index", "-", data=reviewed)
        elif project == "failrecall":
            git(root, "restore", "--source", FIX, "--staged", "--worktree", "--", path)
        else:
            run(root, "git", "apply", "--index", "-", data=(HERE / "examples/port.patch").read_bytes())
    tree = git(root, "write-tree")
    check_scope(root, tree, arm)
    require(arm["paths"] == (["M  " + path] if after else []), "patch outside allowed scope")
    arm["tree"] = tree


def jest_result(output):
    require(b"FAIL stock.test.js" in output and b"wrong value" in output and
            b"trace.js:10:3" in output, "lost failure evidence")
    return "fail" if b"PASS other.test.js" in output else "pass"


def failrecall(root, arm):
    python = [sys.executable, "-B", "-E", "-s", "-m"]
    run(root, *python, "unittest", "tests.test_compress.Compress.test_passthrough")
    raw = (b"FAIL stock.test.js\nPASS other.test.js\nwrong value\ntrace.js:10:3\n"
           b"Tests: 1 failed, 2 passed, 3 total\n")
    output = run(root, *python, "failrecall", "compress", data=raw)
    arm.update(test_exit=0, compressor_exit=0, raw_bytes=len(raw), output_bytes=len(output))
    return {"passthrough": "pass", "jest-noise": jest_result(output)}


@contextmanager
def service(root, box, node, port, requested, receipt):
    env = os.environ.copy()
    env.pop("PORT", None)
    if requested:
        env["PORT"] = str(requested)
    job = json.loads(run(root, box, "start", "--name", "demo", "--port", str(port),
                         "--http", "/", "--timeout", "6s", "--json", "--", node,
                         SCOPE["procbox"], env=env))
    identity = job["id"]
    receipt.update(id=identity, port=job["port"], requested=requested, start_exit=0)
    try:
        require(identity and job["port"] == port and job["portState"] == "owned"
                and job["httpStatus"] == 200, "invalid service identity")
        conn = HTTPConnection("127.0.0.1", port, timeout=2)
        try:
            conn.request("GET", "/")
            response = conn.getresponse()
            require(response.status == 200 and response.read() == b"Hello from ProcBox\n",
                    "unexpected demo response")
        finally:
            conn.close()
        receipt["http"] = 200
        yield job["port"]
    finally:
        stop = json.loads(run(root, box, "stop", "demo", "--id", identity,
                              "--force", "--verify", "--json"))
        receipt.update(stop_exit=0, verified=stop["verified"], active=stop["active"],
                       port_state=stop["portState"])
        require(stop["id"] == identity and stop["port"] == port and stop["verified"] is True
                and stop["active"] == 0 and stop["portState"] == "free", "unverified stop")


def procbox(root, arm, box, node, after, override):
    jobs = arm["jobs"] = [{}, {}]
    with service(root, box, node, 43173, None, jobs[0]):
        pass
    # The old demo ignores PORT. Observe its actual listener, not a timeout on a free port.
    with service(root, box, node, override if after else 43173, override, jobs[1]) as actual:
        return {"default-port": "pass", "port-override": "pass" if actual == override else "fail"}


def faults(root, box, node, receipt):
    failed = run(root, box, "start", "--name", "broken", "--port", "43173", "--timeout",
                 "2s", "--json", "--", node, "-e", "process.exit(7)", code=1)
    require(not failed and json.loads(run(root, box, "status", "--json")) == [],
            "failed startup left a job")
    receipt["startup_exit"] = 1
    receipt["cancel"] = {}
    try:
        with service(root, box, node, 43173, None, receipt["cancel"]):
            raise KeyboardInterrupt
    except KeyboardInterrupt:
        require(receipt["cancel"].get("verified"), "cancel cleanup lost")
    # Upstream fixture checks stale ID rejection, port reuse and an unrelated server.
    shutil.copyfile(box, root / box.name)
    (root / box.name).chmod(0o755)
    env = dict(os.environ, CASES="reuse", PATH=str(node.parent) + os.pathsep + os.environ["PATH"])
    row = json.loads(run(root, node, "test/compare.mjs", "procbox", env=env, timeout=40))
    require(row["siblingOK"] and row["listener"] == "replacement" and row["stop"] == 2
            and row["free"] is False, "replacement or control listener lost")
    receipt["reuse"] = row


def replay(project, source, node, receipt, reviewed=None):
    before = snapshot(source)
    require(not before[1], "source has local changes")
    receipt.update(project=project, source_head=before[0], base=BASE[project], arms={})
    if project == "procbox":
        box = source / ("procbox.exe" if os.name == "nt" else "procbox")
        receipt["version"] = run(source, box, "version").decode().strip()
        with socket.socket() as s:
            s.bind(("127.0.0.1", 0))
            override = s.getsockname()[1]
        require(override != 43173, "override equals default")
    try:
        with TemporaryDirectory(prefix="patchtrial-") as tmp:
            for label in ("before", "after"):
                root = Path(tmp) / label
                arm = receipt["arms"][label] = {}
                git(tmp, "clone", "-q", "--no-hardlinks", "-n", str(source), label)
                git(root, "checkout", "-q", "--detach", BASE[project])
                after = label == "after"
                prepare(root, project, after, arm, reviewed)
                if project == "failrecall":
                    results = failrecall(root, arm)
                else:
                    results = procbox(root, arm, box, node, after, override)
                check_scope(root, arm["tree"], arm)
                arm["results"] = results
            if project == "procbox" and reviewed is None:
                receipt["faults"] = {}
                faults(root, box, node, receipt["faults"])
        receipt["removed"] = not Path(tmp).exists()
        require(receipt["removed"], "temporary checkout remains")
    finally:
        receipt["source_unchanged"] = snapshot(source) == before
        require(receipt["source_unchanged"], "source changed")
    a, b = (receipt["arms"][k]["results"] for k in ("before", "after"))
    require(a.keys() == b.keys(), "unpaired cases")
    report = dict(schema="patchtrial/1", change=SCOPE[project], pairs=[
        dict(case=k, split="known", before=a[k], after=b[k]) for k in a])
    verdict = judge(report)
    receipt.update(report=report, decision=verdict["decision"])
    matched = (len(verdict["wins"]) == 1 and verdict["missing"] == ["held-out win"]
               and verdict["decision"] == "hold")
    receipt["status"] = "reproduced" if matched else "failed"


def execute(args):
    receipt = dict(status="blocked", platform=sys.platform)
    try:
        source = (args.source or Path.cwd().parent / args.project).resolve()
        require(args.project != "procbox" or args.node, "node required")
        reviewed = None
        if args.reviewed_patch:
            reviewed = args.reviewed_patch.read_bytes()
            receipt["patch"] = args.reviewed_patch.name
        replay(args.project, source, args.node and args.node.resolve(), receipt, reviewed)
    except (OSError, RuntimeError, subprocess.TimeoutExpired, ValueError, KeyError, KeyboardInterrupt) as e:
        receipt["error"] = str(e) or type(e).__name__
    print(json.dumps(receipt, indent=2))
    return 0 if receipt["status"] == "reproduced" else 2
