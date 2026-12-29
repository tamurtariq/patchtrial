# Phase 5 · Fewer Git calls and better reset detection

**Phase 5 decision: review PT-I04.** See the subsequent [alpha integration and baseline comparison](alpha.md). The candidate passed the internal comparison. No change was applied to the live launcher, worker instructions or permission settings.

| Primary measurement | PT-I03 | PT-I04 |
| --- | ---: | ---: |
| Six known checks | 5/6 | 6/6 |
| Six fresh internal checks | 3/6 | 6/6 |
| Diagnostic Git calls | 11 | 6 |
| Median elapsed time | 196.115 ms | 186.82 ms |
| Elapsed range | 113.96–952.93 ms | 94.10–915.43 ms |

Five fewer Git calls saved work on failures without a recognized signal. The median fell 4.7% in this run. Two individual cases were slower, including the wrapped reset at 158.39 → 257.22 ms. The timing includes child startup and forced timeout cleanup, so this small run cannot establish a stable speedup or a change in live model latency.

## What changed

PT-I03 ran Git status even on empty output. A five-call diagnostic check measured a median of 165.031 ms with real Git and 0.012 ms with Git stubbed. That motivated one conditional check. PT-I04 queries Git once when a completed read or transport reset was found. Otherwise the failure receipt omits the path count. Treat an absent count as unknown. An explicit zero still means Git found no changed paths. The launcher's successful-edit scope checks are unchanged.

The parser recognizes the phrase “connection reset” and the standalone code `ECONNRESET` in failure messages, including mixed case. It also checks structured error codes and nested cause codes. It ignores unrelated tool output, incomplete JSON and longer lookalike words. It records flags and counts only. Both a completed read and a later reset can survive in the same receipt.

## Fresh cases

The [candidate delta](../examples/phase5/PT-I04.patch) was frozen before these six cases were created. They are internal holdouts, without external maintainer validation.

| Case | Observation |
| --- | --- |
| Structured socket code with a generic message | Win, confirmed in reverse order |
| Completed read and nested reset before timeout | Both signals recovered, confirmed in reverse order |
| Parenthesized lowercase reset code | Win |
| Longer word containing the reset code | Both avoided a false positive |
| Reset text quoted in failed write output | Both ignored the quote |
| Partial error record at timeout | Both ignored the fragment |

The original Phase 4 miss, `read ECONNRESET`, also passed. Across the 12 pairs there were four wins, no regressions, no missing arms and no unsafe outcomes. The three new wins and two confirmations cleared the pilot thresholds. All six new cases are now public and should count as known in future cycles.

## Reproduce

From the PatchTrial root on Windows with Git and Python 3.11+:

~~~powershell
python -B -m unittest -q
python -B phase5.py
~~~

The [runner](../phase5.py) compares PT-I03 and PT-I04 using the same inputs, alternating order and reversing both preselected confirmation pairs. The harness applies [PT-I03](../examples/phase3/PT-I03.patch) to an isolated copy, then layers PT-I04 on the candidate side only. It verifies the frozen observer hashes. There are 24 primary and four confirmation child processes, no automatic retries and no model calls. A timeout child is stopped after 600 ms. Other fixtures have four seconds. Git setup and temporary directory removal are outside the timer.

The [recorded measurements](../examples/phase5/pilot.json) compare the two candidates on a common schedule. The earlier Phase 4 median came from different inputs. This cycle does not measure overhead against the active launcher with diagnostics disabled. The unit suite also checks the older failure fixtures with a Git stub. No additional provider sessions are required.
