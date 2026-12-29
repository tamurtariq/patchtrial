# Phase 4 · Diagnostic pilot and Windows sandbox check

**Hold PT-I03.** The observer recovered more evidence, but its median time exceeded the preset limit. Both Windows Codex tasks passed in a separate MXC trial.

[Raw pilot measurements](../examples/phase4/pilot.json) · [Frozen candidate](../examples/phase3/PT-I03.patch) · [Runner](../phase4.py) · [MXC results](../examples/phase4/codex.json)

## What the observer recovered

The unit of measurement is a correct diagnostic classification. A timeout only passes its diagnostic check if the timeout remains a failure and the expected evidence survives. These results measure neither model accuracy nor the cost of repairing a repository.

| Primary cases | Baseline | PT-I03 |
| --- | ---: | ---: |
| Six known cases | 4/6 | 6/6 |
| Six new internal cases | 2/6 | 5/6 |
| All cases | 6/12 | 11/12 |
| Median elapsed | 278.45 ms | 642.47 ms |
| Range | 193.61–1179.67 ms | 277.24–1293.32 ms |

| New case | Result |
| --- | --- |
| Mixed-case connection reset after malformed records, two changed files | Win, confirmed |
| Reset presented as `read ECONNRESET` | Missed by both observers |
| Completed read with Windows newlines and a truncated tail | Win, confirmed |
| Completed read followed by a failed read | Win |
| Denied read | Both avoided reporting a successful read |
| Unrelated text mentioning a reset | Both avoided reporting a transport error |

There were five paired wins, no regressions, no unsafe classifications and no missing arms. Both preselected confirmations repeated the win. The basic comparison reached review. The stricter pilot decision is **hold** because median elapsed time increased by 130.7%, above the 15% ceiling. One paired run per primary case is insufficient to attribute the slowdown to any single operation. The extra Git status call on failed invocations is a measurement target for a future experiment.

The reset check matches literal words. A code-only error exposed a gap. Keep the production launcher unchanged in this respect. The cases are now public regression examples. A future candidate needs new inputs for independent validation.

## Scope and controls

The candidate Git blob was `5e5ebd6bd758924736f7927ad5ea06ff45a21a3f` before and after the experiment. The Phase 3 harness now checks the frozen imports and observer functions only. Their hashes were measured before adding the separate MXC launcher option. No tested observer logic changed. The [Phase 3 reproduction](phase3.md) still gave two known wins and one passing control.

The schedule was fixed before execution. Six cases were created after the candidate was frozen, without an outside maintainer. They were unseen by the candidate author during the proposal, but they are internal validation, not a blinded external benchmark.

The 12 pairs cover nonzero exits, interrupted reads and completion controls. Two pairs were selected for confirmation before running. The harness alternated arm order in the primary comparison. Each of 28 invocations used a real local Python child in a fresh disposable Git directory. Synthetic JSON events substituted for provider output. Timeout cases used a 600 ms deadline and other children had a four-second limit. The original 120-second model-session limit was unchanged. No models were called for this comparison.

Elapsed time includes launch, output handling, timeout cleanup where applicable and diagnostic collection. Temporary checkout setup and removal are outside the timer. No claim about live model latency or cost follows from these timings. The harness stops on unsafe classification or failed directory cleanup.

## Codex on Windows

The provisioning service was running. The standalone and desktop executables both failed the legacy sandbox echo test. The [documented MXC readiness check](https://learn.chatgpt.com/docs/windows/windows-sandbox) succeeded on this host. A disposable workspace write also succeeded. The installed CLI rejected the attempted per-command `windows.prefer_mxc` setting, so the opt-in launcher uses explicit `windows.sandbox=mxc`.

~~~powershell
codex -c windows.sandbox=mxc sandbox --include-managed-config --permission-profile :workspace -- cmd.exe /d /c echo PT_READY
~~~

The optional `--mxc` switch runs the readiness test before starting a paid session. It retains workspace-write, disables subagents and stops if the preflight fails. The switch affects this invocation only. The original legacy service path and global user configuration remain unchanged.

| Codex CLI 0.180.0 | Client elapsed | Independent result |
| --- | ---: | --- |
| [ProcBox patch](../examples/phase4/codex-procbox.patch) | 27.08 s | One file, four changed lines. Default and alternate ports passed. All four shutdown checks succeeded. |
| [FailRecall patch](../examples/phase4/codex-failrecall.patch) | 27.62 s | One file, eight changed lines. The fixture shrank from 99 to 80 bytes and passed the evidence and passthrough checks. |

The two sessions used configured quota with no retries. They still emitted a generic sandbox diagnostic, but both reported a completed file change. Git confirmed the edits. Both diffs were inspected and then independently replayed in fresh clones. Neither was installed in the source projects. No model ID or monetary charge was available in the captured completion events. These checks address the current Windows execution issue, without determining the original exit-1 cause.

## Maintainer check

Run from the PatchTrial root on a trusted Windows checkout with Git and Python 3.11+. No provider login or project binaries are needed for this observer pilot. The pilot launches and terminates its own short-lived fixture processes. Run once and retain the JSON even if it disagrees with the recorded result.

~~~powershell
python -B -m unittest -q
python -B phase4.py
~~~

Record Windows, Python and Git versions, setup time, completion or first error, before/after median, failed case IDs, any cleanup work and whether the result changed your decision. For further validation, describe one new failure using synthetic events and a passing control. Keep credentials, transcripts and identifying paths private. No maintainers have been contacted or counted as adopters.
