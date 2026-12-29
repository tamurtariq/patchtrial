# Phase 3 · Why three native runs stopped

**Follow-up** · [Phase 4](phase4.md) tested the unchanged candidate against six new cases. The Codex tasks subsequently passed with the MXC sandbox.

**Decision: hold PT-I03.** One [Retro](../skills/patchtrial-retro/SKILL.md) pass and one [Improve](../skills/patchtrial-improve/SKILL.md) pass identified a small change to failure reporting. It recovered two signals in synthetic replays. The proposed change cannot restore the Windows runtime or a broken provider connection.

[Sanitized evidence](../examples/phase3/evidence.json) · [Phase 2 receipts](../examples/phase2/pilot.json) · [Candidate diff](../examples/phase3/PT-I03.patch) · [Offline experiment](../phase3.py)

## Retro findings

| Signal | Observation | Assessment |
| --- | --- | --- |
| Codex on ProcBox | Phase 2 completed with exit 0 and failed scope. A fresh run completed in 20.11 s with a failed file-change event, a sandbox diagnostic and zero changed paths. | A completed turn can leave the requested edit undone. |
| Codex on FailRecall | Phase 2 exited 1. The fresh run took 24.28 s, exited 0 and showed the same failed change and zero paths as ProcBox. | The new run reproduced the current blocker. The original nonzero exit remains unexplained. |
| OpenCode on FailRecall | A completed read preceded a transport error, internal retries and the 120-second launcher cutoff. No patch or final stop was recorded. | The run stalled during provider communication. The patch never reached verification. |
| Shared 401 warning | Both the successful OpenCode ProcBox run and failed FailRecall run logged a configuration fetch warning. | No action based on the warning alone. It cannot distinguish these outcomes. |

### Windows sandbox check

The two diagnostic sessions used the original pinned tasks, worker skill, permissions and Codex 0.180.0. Each had a 120-second limit, a fresh disposable checkout and no retry. They used configured quota. No model cost is inferred from the token counts.

A separate local `codex sandbox -- cmd.exe /d /c echo PATCHTRIAL_CHECK` test exited 1 before printing the marker. The runtime provisioning service was unavailable and Codex refused its helper fallback. This is a confirmed environment failure and the leading explanation for the current edit failures. A separate write-policy restriction is still possible. The independent sandbox command and a native edit need not follow the same execution path.

Keep the existing permissions. Before further paid Windows trials, repeat the harmless readiness check after the runtime is available. A successful echo establishes startup only. A scoped edit still needs independent verification.

### OpenCode timeline

The existing OpenCode 2.4.2 session was matched by temporary checkout and time window. Times below start at session creation, approximately four seconds after the launcher started.

| Elapsed | Recorded event |
| --- | --- |
| 8.114 s | File read completed. |
| 85.303 s | Provider transport error. A socket reset interrupted a response with HTTP status 200. |
| Around 90 s | A separate provider configuration request exceeded five seconds. It followed the reset. |
| 110.454 s | Last recorded assistant update. Retry metadata reached attempt 6 with a network connection error. |

The outer launcher ended at 120.16 seconds. The client retried internally even though PatchTrial launched it once. The available records cannot distinguish a provider outage from a local network interruption. No OpenCode model session was repeated. Retain the existing deadline. A longer wait or different coding prompt has no demonstrated benefit here.

## Improve proposal PT-I03

**Target.** The launcher raises on nonzero exits and timeouts before its usual event and scope checks. A worker instruction cannot recover events after the process ends. The agents recommended a separate observer experiment. No role, permission, deadline, hook or approval policy was edited.

**Prediction.** Preserve a structured connection-reset signal for a nonzero exit and a completed-read signal for a timeout, together with the number of changed paths. Keep the original failure, discard incomplete JSON and never persist the sensitive fixture marker. Reject the change if the signals disappear, a failed invocation becomes a success, the control regresses or sensitive content survives.

**Method.** The 18-line proposal is stored as a diff against the pinned native launcher. The harness verifies both source hashes before loading either version in a temporary directory. It alternates arm order, uses a fresh Git checkout for every arm, and substitutes fixed process events. Only the observer changes. The fixtures are synthetic and include no original provider text. Run from PatchTrial with Python 3.11+ and Git.

~~~sh
python -B phase3.py
python -B -m unittest -v
~~~

| Scheduled check | Original | Candidate |
| --- | --- | --- |
| R1 · exit 1 with a structured connection reset | Signal missing | Reset retained, zero paths, still failed |
| R2 · timeout after a read, partial final record and one new file | Signal missing | Read retained, one path, still timed out |
| Successful OpenCode completion event | Pass | Pass |

Two known wins, one preserved control, zero regressions. The [actual OpenCode ProcBox patch](../examples/phase2/opencode-procbox.patch) was also replayed once using the Phase 1 verifier. The resulting tree matched Phase 2, the default and alternate ports worked, and all four shutdowns were verified. This control replay used no model.

**Limits.** One pair per fixture. No additional provider calls for the experiment. Missing receipt arms count as blocked in the [scheduled comparator](../patchtrial/__init__.py). Tests cover an intentionally harmful result, a neutral result, missing receipts and unexpected cases. Missing entries are never subtracted from the scheduled count.

**Verdict.** Both failure examples are known. The synthetic timeout assumes complete bytes can be recovered after stopping the child. That is not established for every live platform or failure. The narrow reset check recognizes a specific event shape. No independent maintainer supplied unseen cases. The observer diff remains outside the active launcher and was applied only to temporary copies. Discarding it requires no production rollback.
