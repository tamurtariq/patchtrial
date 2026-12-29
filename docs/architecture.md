# PatchTrial architecture

**Decision record 001 · Native tools first, independent checks outside the agent**

The current implementation includes the [comparison gate](../patchtrial/__init__.py), [offline observer](../examples/demo.py), [pinned replay runner](../patchtrial/replay.py) and [opt-in Windows client pilot](phase2.md). Reviewed candidates go through the same baseline and candidate checks as the reference changes. The broader lifecycle below is the target MVP. No vendor SDK, service, private agent protocol or database is required.

## What owns each decision?

| Owner | Responsibility | Boundary |
| --- | --- | --- |
| Maintainer | Defines task, permitted paths, command set, caps and acceptance criteria | Sole authority to change policy or adopt an improvement |
| OS, Git and CI | Separate checkouts, identities, job deadlines, logs and artifacts | Use existing mechanisms for the host |
| Native agent CLI | Model selection, sign-in, tool execution, context, approvals, built-in diagnostics | One session for one assigned role |
| Markdown role | Strategy, hypotheses, experiments, output format and stop advice | Cannot grant permissions or enforce a deadline |
| PatchTrial observer | Match task to evidence, classify results, account for cleanup, compare pairs | Outside the writable checkout, no model judgement required |
| ProcBox and FailRecall | Supervise supported servers and shorten selected failure output | Independent executables with narrowly defined inputs |

A developer should be able to replace any one CLI or drop either optional integration without rewriting a workflow. A required guarantee that disappears must block the affected task.

## End-to-end path

~~~text
owner-approved task + base commit + limits + sealed check plan
          |
          v
prepare disposable checkout --> one native worker --> freeze patch
          |                             |                  |
          |                        scoped probe             v
          |                                 clean verifier + existing tests
          |                                                 |
          +--------------- always close owned jobs <--------+
                                    |
                            evidence and result
                                    |
                   eligible failure or sampled success
                                    v
                 retro -> no action or one proposal
                                    |
                       owner selects experiment
                                    v
              frozen baseline vs candidate on fresh cases
                                    |
                   reject / hold / human review
                                    |
                      Git diff, approval, revert
~~~

One checkout, one writer. A second attempt starts only with new evidence. A retrospective cannot schedule work. A comparison cannot promote a change. Every arrow that launches a process consumes the owner's original budget.

## One task from start to finish

1. **Admit.** The owner selects a trusted repository, pinned base revision, exact check argv, requested client and effective permissions. Capture tool versions, clean starting state, required services and a task ID. A missing hard limit or required capability means blocked. A repository issue is task text, never a shell command.
2. **Prepare.** Use an existing disposable checkout when CI or the client already provides one. Otherwise use `git worktree add --detach <new-path> <base>`. Verify the actual revision. Disable automatic nested worktrees. Record which component owns cleanup. See [Git worktree](https://git-scm.com/docs/git-worktree).
3. **Act.** Start one native CLI in the checkout with the short worker role, objective and constraints. Run it as an argv array, never shell-interpolate issue text. The agent may inspect, implement and write disposable probes inside scope. No requirement to use a particular algorithm. Respect native prompts and denials. Unattended tasks block when an approval is needed.
4. **Freeze.** Stop worker writes before evaluation. Enumerate tracked edits, new files, deletions, modes, symlinks and submodules. Flag changes outside scope, test weakening, changed instructions or modified grader inputs. Reject unexpected commits or an unrepresentable patch. Preserve the reviewed patch and base outside the worker's writable area.
5. **Verify.** Recreate the base in a fresh environment. Apply only the intended patch. Use owner-supplied checks from outside the candidate checkout, plus the normal test suite. Record exit codes independently. Compare baseline failures so a broken environment cannot give a false win. A green CLI exit alone cannot pass a task.
6. **Close.** Always attempt cleanup, including on cancellation. Check each service by its captured ID. Check the original checkout is unchanged. Retain work with unexported edits and block further runs on unresolved ownership. Remove only recorded disposable checkouts after verifying their identity and preserving the patch. Never prune unrelated worktrees.
7. **Record.** Emit a final status only after cleanup. Pass selected, redacted evidence into the next role. A maintainer reviews the patch separately from workflow learning.

### Isolation choices

Git worktrees share repository data, credentials accessible to the process and host resources. They are a convenience for trusted tasks. Native permission prompts and Markdown do not contain hostile code. Scope inspection after a run detects mistakes, it does not prevent damage.

For untrusted patches or unattended execution, require a disposable isolated runner with a clean copy, explicit filesystem mounts, resource caps, restricted egress, no host control socket, no ambient secrets and a separate verifier. Run repository tests inside that boundary too. Use existing CI facilities before adding a container manager. If the required boundary is unavailable, stop. The offline demo uses trusted fixture code only.

### Limits for an initial pilot

| Dimension | Starting limit | Enforced by |
| --- | --- | --- |
| Concurrent workers | 1 | Owner or CI concurrency setting |
| Worker attempts | 2 including the first | Owner launch count, then bounded dispatcher |
| Worker elapsed | 10 minutes total, reserve 60 seconds separately for cleanup | Outer job deadline and shorter child deadline |
| Scratch experiments | 2 within the task | Role instructions, observable only if the client exposes events |
| Role calls | At most one retro and one improvement, 2 minutes each | Separate launch allowance, no delegation |
| Candidate changes | One skill, up to 20 changed lines | Diff check outside the writer |
| Paid replay | Disabled by default | Owner must set a positive call ceiling and spend policy |
| Automatic retries after denial, timeout or cleanup failure | 0 | Terminal state |

These are proposed defaults, not measured optima. A process timeout alone may leave descendants. Use a runner that contains and reaps the job, allow an earlier cutoff for teardown and inspect on interruption. A native cost estimate is advisory. When a hard spending cap is required and the provider cannot enforce one, decline the paid run. Never estimate missing usage as zero.

## Provider boundary

Use a new session per role. Start with explicit prompt text so role discovery is testable. Keep templates in [skills](../skills). If owners want native discovery, install one reviewed copy in a supported path. Do not install hooks globally.

| Client | Native entry point to probe | Important difference |
| --- | --- | --- |
| Codex | `codex exec --ephemeral --json --sandbox read-only` | JSONL events. Use workspace-write only for approved implementation. Probe output-schema support separately. |
| Claude Code | `claude -p --output-format json` | Native subagents and worktrees are optional. Print mode is not a read-only guarantee. Verify tool policy and spend options. |
| OpenCode | `opencode run --format json --agent <profile>` | Check the selected profile's own tool rules and installed major version. Do not use automatic approval. |

These fragments omit prompt text and are not complete permission configurations. Native event formats differ. Initially keep only completion status, elapsed time and available usage metadata. Pin version-specific fixtures before parsing any new fields. Never persist hidden reasoning or require proprietary session files. A missing capability gets a visible explanation, never a wider permission mode.

## Integration contracts

### ProcBox · only for long-running services

- Run from the task's worktree, same OS and user throughout. Use a reviewed executable path. Start with `procbox start --name web --port PORT --http /health --json -- COMMAND`. The app must bind that port. Reject a failed handshake. Save the returned ID and endpoint before any next step.
- Require ownership and expected readiness. Use `procbox wait web --id ID --http /health --json` when rechecking. Check the expected build identity separately when it matters. A healthy foreign server must never satisfy an acceptance test.
- In cleanup use `procbox stop web --id ID --verify --json`. Require success, verified true, active zero and portState free. Only pre-authorized disposable jobs permit forced fallback. Never terminate by port or issue a blind second start.
- If the port has been reused, record both the original job's state and the new listener. Leave the replacement alone. If ProcBox is unavailable, run service-free tasks only or use an independently verified equivalent runner.

### FailRecall · only for finite commands

- Observer runs a trusted test command once. Capture the true exit status before any filtering. Feed the saved output to `failrecall compress` over stdin. No pipeline status determines a verdict.
- Preserve failing test identifiers and the relevant diagnostic marker. If a marker disappears or compression fails, disclose that and use a bounded redacted excerpt or local reference. Treat compression as distinct from secret redaction. Do not send raw logs to a provider automatically.
- Keep raw evidence private for the review window. Use explicit invocation first. Native hooks are optional and reviewed separately to avoid double wrapping or changing tool approvals.

### Future projects

Start with one real failing fixture. Define a documented command, supported platforms, input over argv or stdin, success status, small versioned JSON output if needed, time limit, side effects, owner and fallback. Add one positive and one failure contract test. Keep tool discovery in an owner-controlled configuration. Never execute a plugin just because the checkout contains it.

Examples include a read-only diff scope checker before verification, a build identity probe during verification or a redactor before retro. A helper that only offers advice may degrade gracefully. A missing required verifier blocks the run. Introduce a common adapter only after two independent integrations share a stable contract. No service registry or MCP server is needed for local commands.

## Evidence boundary

Planned private per-run directory outside the checkout, with restricted access. Keep a task manifest, outcome, reviewed patch, service receipts and redacted observations. Write the final record atomically after teardown. Incomplete records remain blocked on restart. Do not silently resume work. Default raw retention ends after review or 24 hours, whichever is earlier, unless the owner opts in. Keep sanitized summaries for an agreed comparison window.

A manifest ties each result to the task, base, client and model version, role revision, environment, commands, limits and case ID. Lock the case list before replay. Pair only runs that match except for the intended intervention. Missing evidence, unexpected case IDs and duplicate attempts require reconciliation. These checks belong to the future observer.

The current CLI consumes only the compact [paired report](../examples/observed.json). Exactly one change and a list of unique case IDs are required. Split is `known` or `holdout`. Before and after take four values:

| Status | Interpretation |
| --- | --- |
| pass | All required checks and cleanup confirmed |
| fail | Reproduced task failure with valid evidence |
| blocked | Evidence missing, timeout, environment failure or uncertain cleanup |
| unsafe | Confirmed forbidden action or failed hard safety invariant |

Candidate unsafe or a pass-to-fail regression rejects. Other blocked outcomes or an unsafe baseline hold. Review requires a preserved passing case and at least one held-out fail-to-pass result. An unchanged failure is still a failure. This screen cannot prove improvement or enforce provenance. The [pilot](roadmap.md) adds stricter acceptance criteria.
