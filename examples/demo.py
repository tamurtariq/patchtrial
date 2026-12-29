"""Offline integration probe. Run from the PatchTrial root with Python 3.11+."""
import argparse
from contextlib import ExitStack
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Timer

HERE = Path(__file__).resolve().parent


def run(root, *args, stdin=None):
    p = subprocess.run(args, cwd=root, input=stdin, capture_output=True, timeout=18)
    if p.returncode:
        raise RuntimeError(f"{args[0]} exited {p.returncode}: {p.stderr.decode(errors='replace')}")
    return p.stdout


def stop(box, root, job):
    report = json.loads(run(root, box, "stop", "web", "--id", job["id"],
                            "--verify", "--force", "--json"))
    if not (report["verified"] is True and report["active"] == 0
            and report["portState"] == "free"):
        raise RuntimeError(f"unverified shutdown: {report}")
    print(f"{root.name}: verified stop, port free", file=sys.stderr)


def start(box, root, stack):
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = sock.getsockname()[1]
    job = json.loads(run(root, box, "start", "--name", "web", "--port", str(port),
                         "--http", "/identity", "--timeout", "6s", "--json", "--",
                         sys.executable, "-I", str(Path(__file__).resolve()), "serve", str(port)))
    stack.callback(stop, box, root, job)
    if job["portState"] != "owned" or job["httpStatus"] != 200:
        raise RuntimeError("unverified startup")
    return port


def probe(root, port):
    p = subprocess.run(["node", "--test", "--test-reporter=tap", str(HERE / "identity.test.cjs")],
                       cwd=root, env=dict(os.environ, TRIAL_PORT=str(port), TRIAL_EXPECTED=root.name),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=10)
    if p.returncode == 0 and b"ok 1 - response belongs" in p.stdout:
        return "pass"
    if p.returncode != 1 or b"wrong-worktree" not in p.stdout:
        raise RuntimeError(p.stdout.decode(errors="replace"))
    short = run(root, sys.executable, "-m", "failrecall", "compress", stdin=p.stdout)
    if not all(token in short for token in (b"wrong-worktree", b"not ok 1 - response belongs")):
        raise RuntimeError("failure evidence lost")
    print(f"TAP: {len(p.stdout)} -> {len(short)} bytes, failure retained", file=sys.stderr)
    return "fail"


def experiment(box):
    with TemporaryDirectory(prefix="patchtrial-") as tmp, ExitStack() as jobs:
        repo = Path(tmp).resolve()
        run(repo, "git", "init", "-q", "--template=")
        run(repo, "git", "-c", "user.name=Fixture", "-c", "user.email=fixture@example.invalid",
            "-c", "core.hooksPath=disabled", "commit", "--no-gpg-sign", "--allow-empty", "-qm", "base")
        ports, pairs = {}, []
        for name in ("blue", "green"):
            root = repo / name
            run(repo, "git", "-c", "core.hooksPath=disabled", "worktree", "add",
                "--detach", "-q", name, "HEAD")
            (root / "identity").write_text(name, encoding="ascii")
            ports[name] = start(box, root, jobs)
        for name, port in ports.items():
            pairs.append(dict(case=name, split="known", before=probe(repo / name, ports["blue"]),
                              after=probe(repo / name, port)))
        if [(p["before"], p["after"]) for p in pairs] != [("pass", "pass"), ("fail", "pass")]:
            raise RuntimeError("unexpected fixture result")
    # No report can be emitted before both shutdown checks complete.
    return dict(schema="patchtrial/1", change="Use the current worktree's owned port", pairs=pairs)


if __name__ == "__main__":
    if sys.argv[1:2] == ["serve"]:
        with ThreadingHTTPServer(("127.0.0.1", int(sys.argv[2])), SimpleHTTPRequestHandler) as server:
            Timer(60, server.shutdown).start()
            server.serve_forever()
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("--procbox", default="procbox", help="trusted executable name or absolute path")
        parser.add_argument("--out", type=Path, help="new file only, defaults to stdout")
        args = parser.parse_args()
        report = json.dumps(experiment(args.procbox), indent=2)
        if args.out:
            with args.out.open("x", encoding="utf-8") as file:
                print(report, file=file)
        else:
            print(report)
