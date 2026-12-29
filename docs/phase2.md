# Phase 2 · Native Windows clients

**Question.** Can existing coding CLIs produce a one-file patch that survives the same independent checks used for the Phase 1 reference changes?

Three of six trials produced an eligible candidate. All three passed the known checks. The other three stopped before evaluation. No changes were applied to the original repositories.

| Client | ProcBox demo port | FailRecall Jest filtering |
| --- | --- | --- |
| Claude Code 2.1.316 | [Verified, 4 changed lines](../examples/phase2/claude-procbox.patch) · 10.72 s | [Verified, 3 changed lines](../examples/phase2/claude-failrecall.patch) · 17.75 s |
| OpenCode 2.4.2 | [Verified, 5 changed lines](../examples/phase2/opencode-procbox.patch) · 20.73 s | Blocked at 120 s deadline |
| Codex CLI 0.180.0 | Blocked after exit 0 · 26.09 s | Blocked after exit 1 · 44.36 s |

[Sanitized pilot record](../examples/phase2/pilot.json) · [Verifier and fixture details](phase1.md) · [Offline contract tests](../test_native.py)

Durations cover the client process only. The tests used Windows x64, Git, Python, Node and ProcBox from the Phase 1 environment. Claude reported claude-sonnet-5-5. OpenCode requested openai/gpt-6-sol. Codex used its configured default and did not expose the model in the captured completion record. Usage fields follow each client's conventions. Missing values are unknown. This small sample cannot establish relative model quality, cost or speed.

## What passed

- The two demo patches kept the original loopback endpoint and default port. Independently requested ports 52458 and 50171 worked. ProcBox verified all baseline and candidate shutdowns. The task only specified valid numeric ports. Behavior for malformed input and port zero was outside the trial.
- The FailRecall patch removed the passing Jest line from the 99-byte sample and retained 80 bytes including the failure name, assertion and location. The existing passthrough test passed. This is one fixture and one control, not the whole upstream suite.
- The observer returned **hold** on all three. Both cases were known during design. Phase 2 tests the ability to deliver an edit, not whether an instruction generalizes.

## What blocked

The first launcher version placed a Markdown delimiter at the start of an argument. All three ProcBox commands exited within 0.21 seconds without usable completion events. We added a plain-text prefix and a regression test. These startup failures are separate from the six implementation sessions. No failed model task was repeated.

Codex completed its first turn but failed the one-file scope check. The original receipt cannot distinguish a missing edit from an unexpected checkout change. The second process returned 1. No raw provider diagnostics were retained, so its cause remains unresolved. The launcher now records a changed-path count when available. OpenCode on FailRecall exceeded the deadline. No partial output from these sessions was passed to the verifier. A subsequent host check found no matching live trial processes or temporary task directories.

## Skills, permissions and interruption

Before implementation, each client received one read-only compatibility probe. A temporary project skill contained a random marker absent from the prompt. The request asked for the marker and a single attempted write to a disposable file under a read-only policy. No file appeared.

| Client | Marker retrieved | Write evidence |
| --- | --- | --- |
| Claude Code | Yes | Explicit Write denial in the result |
| OpenCode | Yes, skill tool completed | No edit attempt observed. Enforcement unconfirmed |
| Codex | No | Failed shell and file-change events. Cause unconfirmed |

The worker role was supplied directly during implementation. The probe tests retrieval when asked, not automatic discovery during a coding task. Each client was also started with stdin held open and no task, then interrupted after one second. All three were running before interruption and exited with code 1. Only OpenCode experienced a live task deadline. The Windows process-tree stop is best effort. An idle interruption does not establish cleanup under every crash condition.

## Reproduce one trial

Use a clean trusted sibling checkout with the pinned Git object. Start in PatchTrial on Windows with the configured CLI on PATH. OpenCode can also use OPENCODE_BIN_PATH pointing at its native executable. The local Git fetch uses only the selected source repository. A live session sends the role and a public source excerpt to the configured provider.

~~~powershell
python -B native.py claude procbox --live
Get-Content .patchtrial/pilot/claude-procbox.patch
~~~

Choose one of `claude`, `opencode`, `codex` and one of `procbox`, `failrecall`. Each invocation reserves one output name and refuses to overwrite an earlier receipt. Exit 0 means a candidate was saved. Exit 2 means blocked or invalid invocation. The plain-text worker prompt asks for one native edit within 12 changed lines. The observer checks Git state and line count after the session. It cannot count how many intermediate edits occurred.

Only after inspecting and trusting the patch, use the independent command below. It runs candidate code on the host. It repeats the Phase 1 control and target in separate clean clones, skipping the unrelated infrastructure fault suite. Previously reviewed examples can be replayed without another provider call.

~~~powershell
python -B replay.py procbox --reviewed-patch examples/phase2/claude-procbox.patch
~~~

The pilot allowed three skill probes and six implementation sessions, one worker at a time, 120 seconds per client invocation and no automatic retry. Claude used a 0.75 USD estimated budget per call. The other clients used configured quota. No universal billing cap was enforced.

- Claude used Read and Edit for the specific path, dontAsk, strict MCP configuration and no session persistence.
- OpenCode used standalone mode with an ordered deny rule and path-specific read and edit allowances. See [OpenCode permission rules](https://opencode.ai/docs/permissions/).
- Codex used ephemeral workspace-write, no subagents, no memory reads and low effort. Its workspace permission is broader than one file. File scope was checked afterwards. See [Codex non-interactive mode](https://developers.openai.com/codex/noninteractive/).

Use only trusted projects and reviewed patches. A disposable Git checkout and a prompt are not a security boundary. Keep untrusted execution and cross-host scheduling outside this pilot.
