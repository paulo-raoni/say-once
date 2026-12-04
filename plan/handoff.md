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

## State (updated 2026-12-04 ~22:00 UTC)

- Landed on main, all merge commits: PR #1 planning, #2 S1, #3 S2, #4 S3, #5 S5, #6 S6, #7 S4,
  #8 fix1. No worktree, lane branch or agent is left. `plan/status.md` holds the summary for Paulo.
- Next: S7 (all six end to end, README, hardening from `plan/hardening.md`, top item the S1 guard's
  `python3 -c` gap), after Paulo looks at the slices and answers `plan/waiting-for-paulo.md`.
- Rules learned this run: no `git stash` in lanes; each agent uses its own scratchpad subfolder;
  reviewers run only their own e2e file; before each merge, run the full suite on the slice merged
  with current main.

## Process reminders

- Task files are `plan/sN/TASK.md`, copied to the lane root as `TASK.md` (gitignored).
- Executor commits on its lane; the reviewer appends `## Review` to `plan/sN/audit.md`.
- Work log: one entry per reply in `.worklog/`, time from `date -u`, checked against `./check`'s
  secret patterns. No AI attribution in any commit.
