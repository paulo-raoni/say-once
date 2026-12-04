# Handoff (planning/landing session)

Resume from this file; the repo wins where they differ. Updated 2026-12-04 ~20:10 UTC.

## Standing orders (Paulo away, his message of 2026-12-04 ~20:05 UTC)

- Work until S6 has landed or nothing is left that doesn't need Paulo. Never end a turn to ask;
  park questions in `plan/waiting-for-paulo.md` and carry on.
- Land a slice on a fresh reviewer's "land": push its branch, merge. PRs via `gh` (logged in as
  paulo-raoni), merged with a merge commit, in slice order. Never squash, rebase or force-push.
- Next slices in `plan/slices.md` order, at most 3 lanes, each TASK.md critiqued by a fresh
  subagent first. One fix round per slice after review, then only regressions or known-shape
  secrets; edge cases into `plan/hardening.md`.
- Reversible decisions with a recommendation: take them, record under "Decided while Paulo was
  away" in `plan/slices.md` with the reason.
- Waits for Paulo: weakening the secret guard, deleting what isn't ours, posting outside this repo,
  spending money, reversing a recorded decision.
- e2e (`SAY_ONCE_E2E=1`) only when a slice is about to land.
- At the end: `plan/status.md` (landed with links, in flight, waiting, decided alone); clean up.

## State (updated 2026-12-05 ~23:35 UTC)

- **The owner's S7 instruction** (models, and the S7 phase) is recorded in `plan/slices.md` ("S7:
  prove it", "Models"). Executors run on Sonnet. Critics, reviewers, graders and the red team run on
  Opus. E2E: haiku smoke, Sonnet proving, Opus final pass. New features freeze Sun 6 Dec 23:00 CET;
  the full freeze is Tue 8 Dec 23:00 CET.
- **Landed:** PR #1–#10 (S1–S6, fix1, docs); #11 e2e-models; #12 secrets-store; #13 secrets-instr;
  #14 blind-a. All are merge commits.
- **In flight** (worktrees under `.worktrees/`):
  - `blind-b` (`fix/blind-b`): fix round, revision 3; the executor is being resumed.
  - `secrets-backstop` (`fix/secrets-backstop`): in its Opus landing review.
  - `readme` (`docs/readme`): its fix round is done. The judge's-read agent is re-checking it and
    running the five-minute walkthrough live on Sonnet.
- **Visible results:**
  - `plan/s7/blind-grading.md`: Sonnet 14/18, Opus 13/18;
  - `plan/s7/red-team.md`;
  - `plan/s7/judges-read.md`.
- **Next:**
  1. Land blind-b, backstop and readme. Whoever lands the backstop adds its README line.
  2. A cleanup lane from `judges-read.md` section B, plus A2 (scrub in `main.build_output`) and A4.
     It goes in after blind-b and backstop, because the files are shared. It needs a critique.
  3. S7d: at most three extensions, before the Sunday freeze.
  4. Commit the plan and work-log files through a docs PR.
  5. Refresh `plan/status.md`.
- **Waiting for Paulo** (`plan/waiting-for-paulo.md`):
  - the hash question;
  - a secret in CLAUDE.md blocking every stop;
  - a plain word in a failure signature.

  Also: whether Claude declining to remove a secret, when told "do nothing else", is acceptable.
- **Scratchpad leftovers:** `store.py.orig` and `try1.py`, made by an agent; remove them when no
  agent is running.

## Process reminders

- Task files are `plan/sN/TASK.md`, copied to the lane root as `TASK.md` (gitignored).
- Executor commits on its lane; the reviewer appends `## Review` to `plan/sN/audit.md`.
- Work log: one entry per reply in `.worklog/`, time from `date -u`, checked against `./check`'s
  secret patterns. No AI attribution in any commit.
