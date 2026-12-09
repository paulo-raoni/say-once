**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- README pass: the Sonnet executor made the three wraps and two wording fixes. I read the diff (two long lines left, each ending in a link; I accepted them) and opened PR #102.
- Wrapper forms:
  - The Opus critique came back "accept with changes" and corrected one claim (options before `-c` were already handled).
  - I wrote Revision 1: one reader in guard.py, the store guard included, a cut line at 23:00 UTC, and docs/limits.md held until the README lands.
  - The Sonnet executor closed every listed form for the blocked-line, secret and store checks, with about 40 harmless versions still allowed and no change in timing.
  - An Opus landing review is running.
- Blind grading 3 (Opus grader) finished:
  - Sonnet 12/18 (was 9), Opus 12/18 (was 11); secrets pass for both.
  - Top findings: the learner misses failures inside compound or piped commands; a save inside a failing Bash call is not seen; keyword scoping missed `updated_at`; wide scopes are noisy; a rename ends a still-true rule early.
  - The `--no-verify` block was not exercised.
  - I started an Opus triage of its findings.
- PRs #99 to #102 still wait on queued macOS runners. A watcher is running.

**Files changed:** plan/s8/blind-grading-3.md (written by the grader, uncommitted), plan/s8/wrapper-forms/TASK.md (Revision 1); commits on docs/s8-readme-final and fix/s8-wrapper-forms, made by the agents.

**Where it stands:** Not finished. Waiting for the grading triage, the wrapper review and CI.
