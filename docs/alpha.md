# PatchTrial 0.1.0a1

The first alpha exposes one command for offline comparison, pinned project replays and optional Windows client sessions. Run `patchtrial --help` or `python -m patchtrial --help` from source. The original scripts remain entry points. Paths for project defaults and local receipts now follow your working directory. Use `--source` to select a checkout explicitly.

## Release decision

**Ship PT-I04 as an option. Hold default activation.** With `run --diagnostics --live`, a failed exit or interrupted launch can leave two flags, `transport_reset` and `read_completed`. On interruption the launcher stops the process tree first, then allows up to two seconds to drain output. A recognized signal triggers at most one diagnostic Git status query. An absent `changed_paths` means unknown. Zero means a completed check found no changes.

The observer reads complete JSON events on stdout. It recognizes standalone reset messages, structured codes including `error.cause.code`, and completed tool reads. It ignores unrelated text, fragments and malformed records. It retains flags and counts without storing the diagnostic messages, tool output or changed filenames. These signals offer clues about a failed run. They cannot repair the connection, establish a root cause, authorize a retry or turn a failed run into a candidate.

## Comparison with the pre-alpha launcher

| Windows synthetic fixture | Original launcher | PT-I04 enabled |
| --- | ---: | ---: |
| Correct diagnostic outcomes | 6/12 | 12/12 |
| Git calls for diagnostics | 0 | 6 |
| Median elapsed | 321.38 ms | 422.90 ms |
| Range | 253.24–1145.55 ms | 276.44–1277.53 ms |

The [paired measurements](../examples/alpha/comparison.json) show six gains, six preserved controls, no regressions, no unsafe outcomes and no missing arms. Both preselected cases repeated their gains in reverse order. All inputs were already public, so the held-out confirmation list is empty and the judge returns **hold**. The median increased 31.6%, exceeding the [15% threshold](roadmap.md). The earlier [11 to 6 reduction](phase5.md) used PT-I03 as the baseline.

The experiment compared the frozen pre-alpha observer with the frozen proposal. The integrated launcher adds an explicit opt-in and handles excessively nested JSON. [Offline tests](../test_alpha.py) exercise both modes. Startup, timeout cancellation and real Git calls are timed. Temporary repository setup and teardown are excluded. These timings measure local diagnostic overhead on one Windows host. They say nothing about model quality, cost or live session latency.

To reproduce on Windows with Python and Git, run `python -B phase5.py --original` in the source checkout. The [archived launcher excerpt](../examples/phase3/launcher.py.txt) and both deltas are checked against frozen observer hashes before execution. The limit is 12 alternating pairs and two reversed confirmations, 28 synthetic child launches, no provider calls or retries. The default `phase5.py` command preserves the historical PT-I03 comparison.

## Local release check

1. From a clean checkout run `python -B -m unittest -v`. Build in an isolated environment with `python -m pip install build` and `python -m build`. Only the build step needs external packages.
2. Inspect the wheel and source archive. Exclude private receipts, local configuration, credentials and build environments. Verify the license and bundled example, patch and Worker role.
3. Install the wheel in a fresh environment outside the checkout. Check `patchtrial --version`, the expected demo hold, an explicit report, missing `--live` rejection and both [trusted replays](phase1.md). Confirm cleanup and unchanged sources.
4. Record SHA-256 checksums. Review release artifacts and distribution name before tagging or publishing. Keep live clients opt-in and ask independent maintainers for fresh cases before reconsidering the default.
