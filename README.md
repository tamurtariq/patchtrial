# PatchTrial

**Did that new coding-agent instruction actually help?**

PatchTrial compares the same checks before and after one change. It shows wins, regressions and missing evidence. You decide what to adopt.

**0.1.0a1 · Python 3.11+ · MIT · Zero runtime dependencies**

## Try the alpha

Install the pinned [GitHub release](https://github.com/tamurtariq/patchtrial/releases/tag/v0.1.0a1) in a virtual environment. The demo runs offline and requires no model account.

~~~sh
python -m pip install --no-deps https://github.com/tamurtariq/patchtrial/releases/download/v0.1.0a1/patchtrial-0.1.0a1-py3-none-any.whl
patchtrial --version
patchtrial demo
~~~

From a checkout, run `python -m patchtrial demo` without installing. The PyPI version pin for this alpha is `patchtrial==0.1.0a1`.

**Maintainers** · [Try a ten-minute check](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/feedback.md) and [tell us where you got stuck](https://github.com/tamurtariq/patchtrial/issues/new?template=alpha-feedback.md). A failed setup is useful feedback too.

**Expect `hold` and exit 1.** Two servers both return HTTP 200. The original check always visits the blue build. Using the port owned by each checkout fixes the green build and keeps blue working. Both examples were known during design, so the evidence is still missing a win on an unseen case. [Reproduce the example](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/experiment.md).

## Bring your own results

Run `patchtrial judge trial.json` on a UTF-8 report from a trusted observer. This illustrative report would qualify for human review.

~~~json
{
  "schema": "patchtrial/1",
  "change": "Check the build identity after startup",
  "pairs": [
    {"case": "default", "split": "known", "before": "pass", "after": "pass"},
    {"case": "alternate", "split": "holdout", "before": "fail", "after": "pass"}
  ]
}
~~~

Freeze the cases before the first run. Keep holdouts away from the author until the change is fixed. Use `pass`, `fail`, `blocked` or `unsafe` for each arm. Mark missing observations as `blocked`. The judge cannot detect omitted rows or verify who ran a check.

| Command | Exit 0 | Exit 1 | Exit 2 |
| --- | --- | --- | --- |
| `judge FILE` or `demo` | `review` | `hold` or `reject` | Invalid input |
| `replay PROJECT` | Reproduced the expected result | — | Blocked or unexpected result |
| `run CLIENT PROJECT --live` | Saved a candidate | — | Blocked or invalid invocation |

A regression or unsafe candidate means **reject**. Incomplete evidence, a missing passing control or no held-out win means **hold**. **Review** requires human inspection. No command promotes a change.

## Replay a project

These fixtures run trusted code on your host. Use Git and clean local checkouts with the [pinned commits and prerequisites](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/phase1.md). ProcBox needs its executable at the checkout root, Node and free loopback port 43173.

~~~sh
patchtrial replay failrecall --source ../failrecall
patchtrial replay procbox --source ../procbox
~~~

The default source is `../PROJECT` relative to the working directory. Each replay uses temporary clones and prints a receipt. Its `report` field contains the paired input for the judge. A reproduced fixture exits 0 even though its public cases earn a **hold**.

## Request one edit on Windows

**Optional and billable.** Configure Codex, Claude Code or OpenCode first. The client receives a worker prompt and source excerpt. Review its permissions and budget. A temporary checkout provides no host isolation.

~~~powershell
patchtrial run codex procbox --mxc --diagnostics --live
Get-Content .patchtrial/mxc/codex-procbox.patch
~~~

Choose `codex`, `claude` or `opencode` and either project. `--mxc` requires the Codex Windows sandbox preflight. Each launch allows 120 seconds, one scoped file and at most 12 changed lines, with no automatic retries. Receipts and any candidate go under the current directory in `.patchtrial/mxc/` or `.patchtrial/pilot/`. Existing receipts block another launch.

**Review the entire diff first.** Only if you trust it, run `patchtrial replay procbox --reviewed-patch .patchtrial/mxc/codex-procbox.patch`. This executes the patch locally. See [client limits](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/phase2.md) and [Codex results](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/phase4.md).

`--diagnostics` enables PT-I04 on failures. The [alpha comparison](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/alpha.md) recovered six missing signals across 12 public checks. Median fixture time rose 31.6%, so this option defaults off.

## Contribute

Run `python -B -m unittest -v` with Git. A useful first contribution is a small sanitized failure with a passing control and a trusted check. Keep raw logs, credentials, private paths and provider transcripts out of submissions.

Use [Worker](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/skills/patchtrial-work/SKILL.md), [Retro](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/skills/patchtrial-retro/SKILL.md) and [Improve](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/skills/patchtrial-improve/SKILL.md) as separate, manually selected Markdown roles. See the [first investigation](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/phase3.md), [architecture](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/architecture.md), [roadmap](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/roadmap.md) and [research](https://github.com/tamurtariq/patchtrial/blob/v0.1.0a1/docs/research.md).
