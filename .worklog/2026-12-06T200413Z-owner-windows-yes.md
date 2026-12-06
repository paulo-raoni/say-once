# Owner's yes on Windows (Git Bash required), README warning, timing test, workflow rule, redaction question

**Their words:**
[pasted: the owner's answers, drafted by the planning session and reviewed, about 30 lines. In short:
- the Windows plan is approved as written, with Git for Windows required;
- before W1: a README Install line now on main ("native Windows: not yet; on Windows use WSL2; never install it in Claude Code on Windows without Git Bash"), then an investigation with an estimate of the cheapest fail-open for the no-Git-Bash case, verified with a real PowerShell, brought to the owner before building;
- widen the flaky timing test's limit on CI or make it relative to a baseline, in its own commit;
- add to plan/workflow.md: never chain a merge with a branch deletion;
- random folder names: is it display only, or are stored anchors or scopes redacted too? The owner's rule: a segment that exists on disk is not redacted for looking random. If it is display only and low risk, fix it after the freeze; otherwise bring it to the owner.]

**What I did:**
- Wrote two lane tasks, both spared the critique under C-74 as one-file changes:
  - win-install-line: the README line, landing before 22:00 UTC;
  - timing-baseline: a relative baseline with a planted-quadratic check.
- Started a Sonnet executor for each.
- Started two Opus investigators, both read-only:
  - one on whether redaction reaches stored paths (plan/s8/redact-paths/investigation.md);
  - one on a fail-open hook command, verified with the real Windows PowerShell on this machine (plan/s8/win-failopen/investigation.md).
- Added the owner's rule to plan/workflow.md section 6, never to chain a merge with a destructive step, with the reason.

**Files changed:** plan/workflow.md, plan/s8/win-install-line/TASK.md and plan/s8/timing-baseline/TASK.md (uncommitted).

**Where it stands:** not finished. Running: win-install-line, timing-baseline and the two investigations. W1 waits for the fail-open answer.
