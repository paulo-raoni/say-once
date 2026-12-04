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

## State

- main (local, ahead of origin): plan commits a70d716, 1dde990, f44024e; later plan edits
  uncommitted until the next commit.
- S1: worktree `.worktrees/s1`, branch `feat/s1-write-path-recall`. Revision 5 (last fix round) in
  progress by the S1 executor agent. Next: a fresh reviewer checks revision 5 for regressions and
  known-shape secrets only; on "land": land main's plan commits first (docs PR), then push the
  branch, open S1's PR against main, merge with a merge commit.
- S2 and S3: TASK.md written, critiqued, revision 2 applied; cut worktrees from main after S1 merges; dispatch both in parallel.
- Then S5 (third lane with S2 and S3 once S1 merges), S4 after S2 lands,
  S6. Each needs its TASK.md written and critiqued. Carried review items for S6 and S7 are in
  `plan/slices.md`.

## Process reminders

- Task files are `plan/sN/TASK.md`, copied to the lane root as `TASK.md` (gitignored).
- Executor commits on its lane; the reviewer appends `## Review` to `plan/sN/audit.md`.
- Work log: one entry per reply in `.worklog/`, time from `date -u`, checked against `./check`'s
  secret patterns. No AI attribution in any commit.
