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

## State (updated 2026-12-05 ~04:55 UTC)

- **The owner's S7 instruction** is recorded in `plan/slices.md` ("S7: prove it", "Models").
  Executors run on Sonnet; critics, reviewers, graders and the red team on Opus. E2E: haiku smoke,
  Sonnet proving, Opus final pass. New features freeze Sun 6 Dec 23:00 CET (22:00 UTC); the full
  freeze is Tue 8 Dec 23:00 CET.
- **Landed:** PR #1-#24, all merge commits.
  - #20 cleanup;
  - #22 ext-2, the code check behind a rule (extension 2; no third extension, recorded);
  - #23 hardening-1;
  - #24 hardening-2, the `find` allow-list after ten review rounds.
- **In flight:** nothing. No worktree besides main.
- **Next:**
  1. A hardening-3 lane from `plan/hardening.md`. Candidates:
     - the glob store-name class: a glob in any path part names the store, and only real path
       arguments are tested (tried and reverted in hardening-2 revision 7);
     - the applied CLAUDE.md block with a redacted reason never matching the store;
     - pipes into `xargs`.
  2. Refresh `plan/status.md` when stopping.
- **Waiting for Paulo:** nine items in `plan/waiting-for-paulo.md`, the PATH-folder readers newest.
- **Lesson from hardening-2:** a guard on shell text cannot be completed by deny patterns. Prefer an
  allow-list or a structural rule from the first round, and tell the reviewer which classes are
  out of scope.

## Process reminders

- Task files are `plan/sN/TASK.md`, copied to the lane root as `TASK.md` (gitignored).
- Executor commits on its lane; the reviewer appends `## Review` to `plan/sN/audit.md`.
- Work log: one entry per reply in `.worklog/`, time from `date -u`, checked against `./check`'s
  secret patterns. No AI attribution in any commit.
