"""PT-I04 vs frozen PT-I03. One Windows pilot, 12 pairs and two confirmations."""
import argparse
import json

from phase4 import CASES as PRIOR, READ, measure, pilot

KNOWN = {k: PRIOR[k] for k in ("R1", "cli-usage", "R2", "oc-stop", "reset-code", "unrelated-text")}
NEW = {
    "socket-code": ("opencode", "exit",
                    b'{"type":"error","error":{"code":"ECONNRESET","message":"socket closed PRIVATE"}}\r\n',
                    1, "transport_reset"),
    "read-then-reset": ("opencode", "timeout", READ +
                        b'{"type":"error","error":{"cause":{"code":"ECONNRESET"}}}\n{"partial":',
                        2, ["transport_reset", "read_completed"]),
    "wrapped-reset": ("codex", "exit",
                      b'{"type":"turn.failed","error":{"message":"read (econnreset): remote peer"}}\n',
                      0, "transport_reset"),
    "lookalike": ("codex", "exit",
                  b'{"type":"turn.failed","error":{"message":"PRIVATE ECONNRESETTING"}}\n', 0, None),
    "quoted-tool": ("opencode", "exit",
                    b'{"type":"tool_use","part":{"tool":"write","state":{"status":"error",'
                    b'"output":"PRIVATE: ECONNRESET"}}}\n', 1, None),
    "truncated-code": ("opencode", "timeout",
                       b'null\n{"type":"error","error":{"code":"ECONNRESET"', 0, None),
}
CASES = KNOWN | NEW
SPLIT = {k: "known" if k in KNOWN else "holdout" for k in CASES}
CONFIRM = ("socket-code", "read-then-reset")


def experiment(original=False):
    def run(case, arm):
        baseline = "before" if original else "after"
        return measure(case, baseline if arm == "before" else "PT-I04", CASES)

    split = dict.fromkeys(CASES, "known") if original else SPLIT
    report = pilot(split, CONFIRM, "PT-I04", run)
    report["baseline"] = "pre-alpha launcher" if original else "PT-I03"
    report["git_calls"] = {arm: sum(row[arm]["git_calls"] for row in report["primary"].values())
                           for arm in ("before", "after")}
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--original", action="store_true",
                        help="compare against the pre-alpha launcher on all known cases")
    print(json.dumps(experiment(parser.parse_args().original), indent=2))
