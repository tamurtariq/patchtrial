# MVP roadmap

**First user** · A maintainer who uses a coding CLI on multiple checkouts and has seen the same preventable failure twice.

**First promise** · Given a reproducible failure and one suggested instruction change, show whether that change helps on fresh tasks, what it costs, and whether it breaks something that used to work.

Start with one maintainer, one repository and one worker at a time. Add concurrency only after serial runs leave no unexplained changes or processes. Estimates below are planning allowances for one developer, excluding external review and waiting for trial users.

## 0 · Prove the boundary — complete locally

- [x] Check the three installed CLI surfaces without making model calls.
- [x] Write portable worker, retrospective and improvement roles.
- [x] Reproduce a healthy wrong-server response in a disposable two-worktree repository.
- [x] Capture ProcBox shutdown and FailRecall diagnostic preservation. Make the judge hold a known-only win.
- [x] Cover malformed input, blocked outcomes, regression, safety and review decisions in unit tests.

**Evidence** · [Experiment 01](experiment.md). This establishes interoperability on one Windows machine. Agent adoption and effectiveness remain untested.

## 1 · Make one task reproducible — complete locally

- [x] Pin a failure and a passing control in FailRecall and the ProcBox example server. Keep commands and markers outside both clones.
- [x] Prepare two disposable clones, apply a single-file change and capture a receipt using existing commands.
- [x] Compare staged trees, detect new or modified files, check command exits, service identity and cleanup.
- [x] Exercise cancellation, port reuse, stale job ID, startup failure, missing executable and lost assertion.
- [x] Run both replays and the offline unit suite on Windows and Ubuntu under WSL2. Check the source and unrelated listener.

**Evidence** · [Phase 1 receipts and limitations](phase1.md). Both cases reproduced on both operating systems. No live model calls. The first unseen-case trial still belongs to Phase 3.

## 2 · Use native clients — minimum exit met on Windows

- Start with one client chosen by the maintainer. Try a manual invocation with a short prompt before writing a wrapper. Compare explicit role input with native skill discovery separately.
- Record effective working directory, version, model, policy, status and available usage. Validate one read-only request, scoped edit, denied action and interruption per client. Keep sanitized fixtures for exit and event formats.
- Repeat for the second client. Extract common code only where both clients need it. Probe the third and publish any unsupported mode honestly.
- Use an externally timed job with one owner, no recursive delegation and no inherited permission expansion. If a client cannot meet a required policy, keep that mode interactive or mark it unsupported.

**Exit evidence** · [Six implementation trials](phase2.md). Claude Code and OpenCode both completed the ProcBox task with the same external checks. Claude Code also completed FailRecall. Codex remained blocked. The timeout ended the session without a retry. Native skill discovery and permission enforcement were only partially observed. Keep Codex outside unattended use until a scoped edit can be verified.

## 3 · Test retro and improvement — first cycle complete, candidate on hold

[PT-I03 investigation and verdict](phase3.md). One Retro and one Improve pass produced an offline experiment. Two known diagnostic failures improved, the control passed, and the scheduled comparison retained missing cases. No independently withheld cases or production adoption yet.

1. Select two recurring failures or one reproducible false success. Supply only the sanitized known evidence and a counterexample to [Retro](../skills/patchtrial-retro/SKILL.md).
2. Check that irrelevant noise produces no action. Ask [Improve](../skills/patchtrial-improve/SKILL.md) for a single reversible edit after the owner accepts a diagnosis.
3. Have an independent maintainer choose held-out variants. Freeze the original and candidate instructions, model, runner, revision, case manifest and cost limits. Keep the exact held-out inputs away from the author.
4. Recreate each environment for each arm. Alternate which arm goes first. Use fresh sessions without cross-arm memory. Supply identical task text and verification. Only the instruction differs.
5. Record all scheduled outcomes, including denials, timeouts and unchanged failures. Report verified pass counts, paired wins and losses, required cleanup, latency and usage where available. Compute cost per verified success only if usage is complete and at least one succeeded.
6. Require human review of the candidate diff, provenance, remaining failures and costs. Apply as a separate Git commit only after approval. Roll back via a reviewed revert. A failed proposal ends the cycle.

**Exit** · One end-to-end proposal reaches an explainable verdict. A knowingly harmful variant is rejected. A neutral edit stays on hold. A missing receipt cannot be dropped from the denominator.

## 4 · Pilot with maintainers — internal comparison complete, external validation pending

[Pilot results and maintainer check](phase4.md). The frozen PT-I03 observer gained three wins on six new internal cases. Two repeated successfully, but median overhead exceeded the 15% limit. Keep PT-I03 unapplied. The two separate Codex trials passed under MXC. No external adoption results have been collected.

| Fixed budget | Plan |
| --- | --- |
| Cases | 12 total across three failure families. Six known and six withheld, with at least three previously passing controls across the suite |
| Arms | Existing instructions vs one proposed edit. One client and model per comparison |
| Maximum initial worker sessions | 24, one per arm and case, no automatic reruns |
| Confirmation | At most four preselected pairs repeated once, eight more sessions |
| Diagnosis | At most one Retro and one Improve call before the pilot, no new proposals during it |
| Spend | Zero by default. Owner must set a dollar or quota ceiling before starting. Stop at the first exhausted limit |
| Stop early | Confirmed safety violation, contaminated holdout, lost cleanup evidence or incompatible environments |

Choose failures with a common mechanism the edit could plausibly address. For a routing change, vary checkout layout, startup order and endpoint configuration. A control must still work when the ordinary default is correct. Never promote the public demo to a holdout.

**Go** · Require at least two distinct held-out wins, no pass-to-fail regressions, no blocked or unsafe results, all controls preserved, and no more than a 15% increase in median elapsed time or reported cost per verified success. Require a win to repeat on a preselected confirmation case. Missing cost data leaves cost claims unresolved. Report raw counts and variability. These are product thresholds for a small pilot, not statistical proof.

**Hold or narrow** · If an existing CLI option or deterministic preflight resolves the issue more reliably, ship that recipe and remove the extra model call. If a learned edit adds no benefit, keep the verifier, archive the proposal and stop. Never tune on a revealed holdout and continue calling it unseen.

**Adoption** · Invite three independent maintainers after the offline suite is reproducible. Seek two who can collect a report without assistance and return with another failure. Measure setup time, unexpected cleanup work and which decisions they acted on. Publish only sanitized cases with owner consent.

## 5 · Reduce failure reporting overhead — reviewed

[PT-I04 results](phase5.md). Six new internal cases, three new wins, two confirmed wins and zero regressions. Diagnostic Git calls fell from 11 to 6. The candidate passed the relative latency screen against PT-I03. All six cases are now public regression fixtures.

## 6 · First public alpha — prepared locally

[0.1.0a1 release notes](alpha.md). One CLI handles the demo, report judgment, project replays and optional client runs. PT-I04 gained six diagnostic wins over the original launcher. Its 31.6% median overhead exceeded the pilot limit, so enable it explicitly with `--diagnostics`. Independent maintainer validation is still open.

## Later, when there is demand

| Request | First response | When custom infrastructure earns its cost |
| --- | --- | --- |
| Nightly checks | CI schedule, systemd timer or Windows Task Scheduler | Durable cross-host leases and recovery are genuinely needed |
| Parallel work | Existing CI matrix or independent native worktrees | Serial checks are reliable and concurrent tasks have a tested isolation boundary |
| Dashboard | Render a Markdown summary as a CI artifact | Reviewers repeatedly need cross-run search or shared triage |
| Shared history | Private files and Git for approved changes | Measured retrieval or coordination problems justify a database |
| Chat approvals | Existing pull request review | Owners need an auditable decision outside Git |
| New integrations | Document a command and add a fixture | More than one integration needs a common implementation |

No custom model runtime, vector memory, role marketplace or company hierarchy is planned for the MVP.
