"""Compatibility entry point. Prefer python -m patchtrial."""
from patchtrial.__main__ import main

if __name__ == "__main__":
    raise SystemExit(main())
