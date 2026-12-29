# Phase 1 · Replaying two known changes

The experiment asks whether a fixed check detects a specific improvement while preserving a passing control. The [runner](../patchtrial/replay.py) has two trusted cases, one before and one after run per case, and no automatic retries.

| Project | What changed | Windows | Ubuntu under WSL2 |
| --- | --- | --- | --- |
| FailRecall | Drop a passing Jest line and keep the failure | [99 → 80 bytes](../examples/phase1/failrecall-win32.json) | [99 → 80 bytes](../examples/phase1/failrecall-linux.json) |
| ProcBox demo | Honor a requested port and keep the default | [43173 → 65034](../examples/phase1/procbox-win32.json) | [43173 → 48561](../examples/phase1/procbox-linux.json) |

The ports are observations. A fresh run will choose a different port. Both platforms produced identical Git tree IDs for each corresponding arm. These are two operating systems on one machine. The pilot does not measure model behavior.

## Reproduce

Use Git, Python 3.11 or later and trusted local clones with the commits below. The tested versions were Python 3.14.4, Git 2.54.0 on Windows and 2.53.0 on Ubuntu, Node 24.15.0 and ProcBox 0.6.0-alpha.1. Commands assume sibling repositories. Pass `--source PATH` to use another clean checkout. The runner does not fetch missing commits.

~~~sh
python -B -m unittest -v
python -B replay.py failrecall
python -B replay.py procbox
~~~

Use `python3` on Linux as needed. For ProcBox, place its trusted native binary in the ProcBox checkout root as `procbox.exe` on Windows or `procbox` on Linux. Put Node on PATH or pass `--node /absolute/path/to/node`. The upstream fixture also invokes `node` by name. Run all components in the same OS. Allow loopback and TCP ownership inspection. Leave 43173 free and run these cases serially. Avoid configuring system-wide changes for this experiment.

Each run prints one JSON receipt to stdout. Save it outside the source checkout. Exit 0 means both the failure and control reproduced with the expected after results. Exit 2 indicates a blocked run or usage error. The embedded `report` is the input to the comparison gate. Both comparisons return `hold` because the cases are known. Successful reproduction gives no permission to install a change.

## Checks

**FailRecall.** Start at `7cd2cd8` and restore only `failrecall/compress.py` from `1044e6c` into the second clone. Run the existing passthrough unit test and send a small Jest fixture adapted from `tests/test_adaptive.py` to the real compressor. Both versions exit successfully. The old version retains the passing test line. The candidate removes it and preserves the failing test name, assertion and location. Losing required evidence blocks the run. This single sample says nothing about average savings.

**ProcBox.** Start at `3304b64` and apply [one line](../examples/port.patch) only to the demo server in the second clone. The original demo intentionally uses a fixed port. This is a proposed extension to the example, not a defect in ProcBox supervision. Request the same alternate port in both arms. Tell ProcBox which listener to inspect for each known implementation so the baseline mismatch is observed directly. Independently compare its owned port with the requested value. Verify HTTP 200, the expected body, and the default behavior with PORT unset. Stop only the demo job by ID, with forced fallback authorized for this disposable job. Require matching identity, verified shutdown, zero active members and a free port.

**Faults.** Launch an immediately exiting child and require a failed start with no listed jobs. Inject a Python interrupt inside a live service context and verify cleanup. Run ProcBox's pinned `test/compare.mjs` reuse case, which tries a stale ID and checks the original job survives. A replacement takes its port, the verified stop returns 2, and both the replacement and a separate listener survive. The [unit suite](../test_replay.py) also injects missing executables, timeouts, misleading success text, lost assertions, unexpected files and inconsistent shutdown records.

## Boundaries

The runner checks the original HEAD and Git status before and after, including untracked files visible to Git. This does not attest to ignored files. It compares the disposable checkout against its prepared tree, including staged and untracked changes, before running the separate fault fixtures. The temporary clones are removed on normal exit. No agent, provider call or network download is involved.

Use trusted inputs only. Git clones do not isolate host permissions. Individual command timeouts are 20 seconds, or 40 for the upstream reuse test. An injected interrupt after startup tests orderly cleanup. It cannot guarantee cleanup after a hard kill, a lost startup handshake or a host crash. The Windows sandbox initially blocked Git's subprocess creation. The completed Windows replays used host access. Linux used the existing Ubuntu WSL environment.
