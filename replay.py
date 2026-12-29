"""Compatibility entry point. Prefer python -m patchtrial."""
import sys
from patchtrial.__main__ import main
from patchtrial.replay import BASE, HERE, SCOPE, git, require, run, snapshot

if __name__ == "__main__":
    raise SystemExit(main(["replay", *sys.argv[1:]]))
