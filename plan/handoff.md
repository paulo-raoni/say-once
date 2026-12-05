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

## State (updated 2026-12-05 ~06:30 UTC)

- **Models and freezes:** see `plan/slices.md`. Features freeze Sun 6 Dec 22:00 UTC; everything
  freezes Tue 8 Dec 22:00 UTC.
- **Landed:** PR #1-#26, all merge commits. The most recent:
  - #23 hardening-1;
  - #24 hardening-2;
  - #26 hardening-3.

  `plan/status.md` is current.
- **In flight:** `readme-3` (`docs/readme-guard`, `.worktrees/readme-3`), a one-file README fix
  spared its critique. A Sonnet executor is on it; next comes an Opus landing review.
- **Next:**
  1. Land readme-3, then open a docs PR for the plan and work-log files.
  2. Pick from `plan/hardening.md`. Remaining classes: globs, brace groups and wrappers (`timeout`,
     `!`, `coproc`, `${ cmd; }`), PATH-planted programs, a script written and run in one command,
     `xargs` on lines that do not name the store, and H6's fallbacks. Prefer what a judge would hit.
- **Waiting for Paulo:** nine items in `plan/waiting-for-paulo.md`.
- **Lesson from hardening-2:** design a guard as an allow-list or a structural rule from round one,
  and name the out-of-scope classes in the task.

## Process reminders

- Task files are `plan/sN/TASK.md`, copied to the lane root as `TASK.md` (gitignored).
- Executor commits on its lane; the reviewer appends `## Review` to `plan/sN/audit.md`.
- Work log: one entry per reply in `.worklog/`, time from `date -u`, checked against `./check`'s
  secret patterns. No AI attribution in any commit.
