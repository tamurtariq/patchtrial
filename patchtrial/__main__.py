"""Compare a change to a coding workflow using paired checks."""
import argparse
import json
import os
from pathlib import Path
import shutil
import sys

from . import __version__, judge, native, replay, unique_fields


def main(argv=None):
    parser = argparse.ArgumentParser(prog="patchtrial", description=__doc__, allow_abbrev=False)
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("demo", help="judge the bundled example offline (expected hold, exit 1)")
    check = commands.add_parser("judge", help="evaluate a trusted patchtrial/1 report")
    check.add_argument("report", type=Path)
    play = commands.add_parser("replay", help="run a trusted project fixture in temporary clones",
                               allow_abbrev=False)
    live = commands.add_parser("run", help="request one candidate from a Windows client",
                               allow_abbrev=False)
    live.add_argument("client", choices=native.CLIENTS)
    for sub in (play, live):
        sub.add_argument("project", choices=replay.BASE)
        sub.add_argument("--source", type=Path, help="clean checkout (default: ../PROJECT)")
    play.add_argument("--reviewed-patch", type=Path, help="execute a trusted diff you inspected")
    play.add_argument("--node", type=Path, help="Node executable for ProcBox")
    live.add_argument("--live", required=True, action="store_true", help="use configured quota")
    live.add_argument("--mxc", action="store_true", help="require Codex Windows MXC preflight")
    live.add_argument("--diagnostics", action="store_true",
                      help="collect PT-I04 failure flags and conditional Git path counts")

    argv = sys.argv[1:] if argv is None else argv
    if len(argv) == 1 and not argv[0].startswith("-") and argv[0] not in commands.choices:
        argv = ["judge", *argv]  # Original single-report invocation.
    args = parser.parse_args(argv)
    try:
        if args.command == "run":
            if args.mxc and args.client != "codex":
                live.error("--mxc requires codex")
            if os.name != "nt":
                live.error("live sessions require Windows")
            return native.execute(args)
        if args.command == "replay":
            if args.project == "procbox" and args.node is None and (node := shutil.which("node")):
                args.node = Path(node)
            return replay.execute(args)
        path = replay.HERE / "examples/observed.json" if args.command == "demo" else args.report
        result = judge(json.loads(path.read_text(encoding="utf8"), object_pairs_hook=unique_fields))
    except (ValueError, OSError, RecursionError) as error:
        parser.error(str(error))
    print(json.dumps(result, indent=2))
    return 0 if result["decision"] == "review" else 1


if __name__ == "__main__":
    sys.exit(main())
