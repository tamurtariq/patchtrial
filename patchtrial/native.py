"""Opt-in, single-session Windows pilot. A candidate is never executed here."""
from contextlib import suppress
import json
import os
import re
from pathlib import Path
import shutil
import subprocess
from tempfile import TemporaryDirectory
import time

from .replay import BASE, HERE, SCOPE, git, require, run, snapshot

CLIENTS = ("codex", "claude", "opencode")
MODEL = "openai/gpt-6-sol"
TASKS = {
    "procbox": "The detached demo always listens on port 43173. Honor a valid numeric PORT "
               "environment variable instead when supplied, preserving default 43173 and loopback.",
    "failrecall": "The compressor passes through failing Jest logs. For reports with a FAIL "
                  "suite line and a Tests: N failed summary, remove PASS suite lines only. "
                  "Preserve diagnostics, unknown formats, keep protections and the size guard.",
}


def command(client, path, prompt, env):
    if client == "codex":
        return ["codex", "exec", "--ephemeral", "--no-read-memories", "--no-subagents",
                "--sandbox", "workspace-write", "--json", "--effort", "low", prompt]
    if client == "claude":
        return ["claude", "-p", prompt, "--no-session-persistence", "--strict-mcp-config",
                "--output-format", "json", "--permission-mode", "dontAsk", "--max-budget-usd",
                "0.75", "--tools", "Read,Edit", "--allowedTools", f"Read(./{path})", f"Edit(./{path})"]
    env["OPENCODE_CONFIG_CONTENT"] = json.dumps({"permissions": [
        dict(action="*", resource="*", effect="deny"),
        dict(action="read", resource=path, effect="allow"),
        dict(action="edit", resource=path, effect="allow")]})
    return [env.get("OPENCODE_BIN_PATH", "opencode.exe"), "run", "--standalone",
            "--format", "json", "--model", MODEL, prompt]


def observe(client, data):
    info = dict(completed=False, usage={}, model=MODEL if client == "opencode" else None)
    for line in data.splitlines():
        if not line.strip():
            continue
        e = json.loads(line)
        kind = e.get("type")
        require(kind not in ("error", "turn.failed"), "client error event")
        if client == "codex" and kind == "turn.completed":
            info.update(completed=True, usage=e.get("usage", {}))
        if client == "codex" and kind == "item.completed":
            item = e.get("item", {})
            if item.get("type") == "file_change":
                info["file_change"] = item.get("status")
            if "sandbox" in str(item.get("message", "")).lower():
                info["sandbox_diagnostic"] = True
        if client == "claude" and kind == "result":
            info.update(completed=not e.get("is_error") and e.get("subtype") == "success",
                        model=next(iter(e.get("modelUsage", {})), None),
                        usage={k: v for k, v in e.get("usage", {}).items() if k.endswith("_tokens")},
                        denials=len(e.get("permission_denials", [])))
        if client == "opencode" and kind == "step_finish":
            part = e["part"]
            info["completed"] = part.get("reason") == "stop"
            tokens = part.get("tokens", {})
            for key, count in {**tokens, **tokens.get("cache", {})}.items():
                if type(count) is int:
                    info["usage"][key] = info["usage"].get(key, 0) + count
    return info


def interrupt(child):
    """Stop only this launch and its descendants. Never look up a client by name."""
    if child.poll() is None:
        try:
            subprocess.run(["taskkill.exe", "/PID", str(child.pid), "/T", "/F"],
                           capture_output=True, timeout=10, check=True)
        finally:
            if child.poll() is None:
                child.kill()
            child.wait(timeout=5)


def failure(root, data, receipt):
    for line in (data or b"").splitlines():
        try:
            e = json.loads(line)
            if e.get("type") in ("turn.failed", "error"):
                error = e.get("error", e)
                if isinstance(error, str):
                    error = {"message": error}
                message = error.get("message")
                cause = error.get("cause")
                codes = (error.get("code"), cause.get("code") if isinstance(cause, dict) else None)
                if (any(isinstance(c, str) and c.upper() == "ECONNRESET" for c in codes)
                        or isinstance(message, str) and re.search(
                            r"\b(?:connection reset|ECONNRESET)\b", message, re.I)):
                    receipt["transport_reset"] = True
            if e.get("type") == "tool_use" and e["part"]["tool"] == "read" and e["part"]["state"]["status"] == "completed":
                receipt["read_completed"] = True
        except (ValueError, KeyError, TypeError, AttributeError, RecursionError):
            continue
    if not (receipt.get("transport_reset") or receipt.get("read_completed")):
        return
    with suppress(OSError, RuntimeError, ValueError, subprocess.SubprocessError):
        receipt["changed_paths"] = len(git(root, "status", "--porcelain", "--ignored", "-uall").splitlines())


def invoke(root, argv, env, receipt, *, diagnostics=False):
    start = time.monotonic()
    with subprocess.Popen(argv, cwd=root, env=env, stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE) as child:
        try:
            output, stderr = child.communicate(timeout=120)
        except (subprocess.TimeoutExpired, KeyboardInterrupt):
            interrupt(child)
            if diagnostics:
                with suppress(OSError, ValueError, subprocess.SubprocessError):
                    failure(root, child.communicate(timeout=2)[0], receipt)
            raise
        finally:
            receipt.update(seconds=round(time.monotonic() - start, 2), exit=child.poll())
    if child.returncode:
        if diagnostics:
            failure(root, output, receipt)
        receipt["usage_error"] = any(k in stderr.lower() for k in
                                     (b"usage:", b"unknown option", b"unexpected argument"))
        raise RuntimeError("client exited unsuccessfully")
    return output


def prompt_for(root, project):
    path = SCOPE[project]
    role = (HERE / "skills/patchtrial-work/SKILL.md").read_text(encoding="utf8")
    source = (root / path).read_text(encoding="utf8")
    if project == "failrecall":
        source = "import re  # already imported\n...\n" + source[source.index("def compress("):]
    return f"""PatchTrial worker instructions follow.
{role}

Owner assignment in a disposable Git checkout at {BASE[project]}.
{TASKS[project]}
Only read and edit {path}. One native edit, up to 12 changed lines, no other files or scratch.
Use the supplied source for static reproduction. Use the native edit or apply_patch tool directly.
No shell, git, network, MCP, delegation, permissions requests, commands or tests by the worker.
The observer alone runs the check with patchtrial replay {project} and your patch substituted.
Time limit 120 seconds. Stop if editing is denied. Briefly report the outcome.

Relevant source for {path}:
{source}"""


def trial(client, project, out, result, *, mxc=False, diagnostics=False, source=None):
    source = (source or Path.cwd().parent / project).resolve()
    path = SCOPE[project]
    original = snapshot(source)
    require(not original[1], "source checkout dirty")
    env = os.environ.copy()
    with TemporaryDirectory(prefix="patchtrial-native-") as tmp:
        root = Path(tmp).resolve()
        git(root, "init", "-q", "--template=")
        git(root, "fetch", "-q", "--no-tags", "--depth=1", source.as_uri(), BASE[project])
        git(root, "checkout", "-q", "--detach", BASE[project])
        argv = command(client, path, prompt_for(root, project), env)
        argv[0] = shutil.which(argv[0]) or argv[0]
        if mxc:
            require(client == "codex", "MXC is a Codex option")
            argv[1:1] = ["-c", "windows.sandbox=mxc"]
            result["sandbox"] = "mxc"
            ready = run(root, *argv[:3], "sandbox", "--include-managed-config",
                        "--permission-profile", ":workspace", "--", "cmd.exe", "/d", "/c",
                        "echo PT_READY")
            require(ready.strip() == b"PT_READY", "MXC preflight failed")
        result.update(version=run(root, argv[0], "--version").decode().strip(),
                      cwd="disposable repository root", base=BASE[project], allowed=path)
        output = invoke(root, argv, env, result, diagnostics=diagnostics)
        result.update(observe(client, output))
        head, status = snapshot(root)
        state = git(root, "status", "--porcelain", "--ignored", "-uall")
        result["changed_paths"] = len(state.splitlines())
        result["scope_ok"] = head == BASE[project] and state == status == " M " + path
        require(result["completed"], "no successful completion event")
        require(result["scope_ok"], "unexpected changes" if state else "no edit")
        require(not git(root, "diff", "--summary", "HEAD"), "unexpected mode change")
        counts = git(root, "diff", "--numstat", "HEAD").split()
        require(int(counts[0]) + int(counts[1]) <= 12, "edit exceeds limit")
        diff = run(root, "git", "diff", "--no-ext-diff", "--no-textconv", "HEAD", "--", path)
    require(snapshot(source) == original and not root.exists(), "checkout or cleanup mismatch")
    with out.with_suffix(".patch").open("xb") as file:
        file.write(diff)
    result.update(status="candidate", changed_lines=sum(map(int, counts[:2])))


def execute(args):
    out = Path.cwd() / ".patchtrial" / ("mxc" if args.mxc else "pilot") / f"{args.client}-{args.project}.json"
    out.parent.mkdir(exist_ok=True, parents=True)
    result = dict(client=args.client, project=args.project, status="blocked")
    if args.diagnostics:
        result["diagnostics"] = "PT-I04"
    with out.open("x", encoding="utf8") as f:
        try:
            trial(args.client, args.project, out, result, mxc=args.mxc,
                  diagnostics=args.diagnostics, source=args.source)
        except (RuntimeError, OSError, ValueError, KeyError, AttributeError, TypeError,
                subprocess.SubprocessError, KeyboardInterrupt) as error:
            # Keep the observer's reason but omit command stderr and malformed client data.
            result["error"] = (str(error).partition(": ")[0][:250]
                               if isinstance(error, RuntimeError) else type(error).__name__)
        print(json.dumps(result, indent=2), file=f)
    print(json.dumps(result))
    return 0 if result["status"] == "candidate" else 2
