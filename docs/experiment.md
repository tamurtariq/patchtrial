# Experiment 01 · Which server did the test reach?

**Question.** Can native commands plus the two existing projects catch a healthy response from the wrong checkout without a scheduler, model or database?

## Reproduce locally

Use a trusted Windows x64 or Linux x86-64 environment with Git, Python 3.11+, Node 24, ProcBox and FailRecall. Run everything in the same OS. The demo opens two loopback listeners in a temporary repository, writes no global settings and calls no model. Only the demo's own ProcBox jobs permit forced shutdown by ID. Each fixture server also has a 60-second timer. The optional output path must be new.

Installed tools on PATH and FailRecall installed for the current Python:

~~~sh
python examples/demo.py --out trial.json
python patchtrial.py trial.json
~~~

For sibling checkouts on Windows PowerShell, from the PatchTrial root:

~~~powershell
$env:PYTHONPATH = (Resolve-Path ..\failrecall).Path
$box = (Resolve-Path ..\procbox\procbox.exe).Path
python examples/demo.py --procbox $box --out trial.json
python patchtrial.py trial.json
~~~

The second command should return 1. Use a fresh output filename for another run. With no `--out`, the demo sends JSON to stdout and diagnostics to stderr.

## Method and measured result

The fixture creates two detached worktrees at one empty commit and serves different identity files. A Node TAP check verifies both status and response body. The same test runs four times. Both strategies see the same servers. This deliberately tests routing alone.

| Observation | Baseline | Candidate |
| --- | --- | --- |
| Blue identity | blue | blue |
| Green identity | blue | green |
| Checks passing | 1 of 2 | 2 of 2 |

On Windows, Git 2.54.0, Python 3.14.4, Node 24.15.0, ProcBox 0.6.0-alpha.1 and FailRecall 0.5.0, the failing TAP log went from 1,581 to 480 bytes. The test name and `wrong-worktree` marker survived. Output size depends on the runner. The input includes 50 deliberately noisy lines. This is not an estimate of real token savings.

ProcBox reported ownership and HTTP 200 at startup, then verified zero active members and a free port for each job. The first sandboxed attempt stopped when Windows denied TCP listener inspection. The permitted host run completed. Never turn that denial into a passing result. The fixture probes a free port before binding, so another process can win the race. Startup then has to fail safely.

The [observed pairs](../examples/observed.json) come from these checks. The log is compressed only after capturing the failing exit code. Failure to start, unexpected TAP output, lost diagnostic markers or failed teardown aborts the demo before a new report is written.

## Example retrospective

Human-written illustration using the observed results. No agent session was run.

- **Signal** · Blue passed both strategies. Green failed only on the shared URL.
- **Evidence** · The owned endpoints started healthy. The Green check received the wrong identity.
- **Explanation** · The test picked a URL shared across checkouts. An alternative explanation would be the Green server serving stale content.
- **Discriminating check** · Request the same identity from Green's owned endpoint. It returned green.
- **Disposition** · One reproducible false success warrants a proposal.

## Example improvement

Replace “test against the default dev URL” in a project worker skill with “use the endpoint recorded for this job and check the expected build identity before accepting a smoke test.” Roll back by reverting that one skill edit.

The scripted experiment changes URL selection directly. It cannot establish whether a model will read or follow the instruction. A separate maintainer should prepare unseen cases before testing the actual skill. Both existing cases remain known forever. The current verdict is **hold**.

## Stop rules used here

One fixed comparison, two worktrees, four checks, one allowed retry for an environment blocker, no model calls. No more experimentation once the expected control, failure, recovery and verified shutdown were observed.
