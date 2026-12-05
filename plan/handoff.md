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

## State (updated 2026-12-05 ~01:25 UTC)

- **The owner's S7 instruction** is recorded in `plan/slices.md` ("S7: prove it", "Models").
  Executors run on Sonnet; critics, reviewers, graders and the red team on Opus. E2E: haiku smoke,
  Sonnet proving, Opus final pass. New features freeze Sun 6 Dec 23:00 CET (22:00 UTC); the full
  freeze is Tue 8 Dec 23:00 CET.
- **Landed:** PR #1-#20, all merge commits. S7 so far: #11 e2e-models, #12 secrets-store,
  #13 secrets-instr, #14 blind-a, #15 blind-b, #16 secrets-backstop, #17 ext-retire (extension 1),
  #18 docs records, #19 README, #20 cleanup (plain code, central output scrub; four review rounds,
  the later ones under the regression/secret exception, recorded in `plan/slices.md`).
- **In flight:** nothing. No worktree besides main.
- **Visible results:** `plan/s7/blind-grading.md`, `plan/s7/red-team.md`, `plan/s7/judges-read.md`.
- **Next:**
  1. S7d: at most two more extensions before the Sunday freeze; candidate: a real "back an
     instruction with a check".
  2. Items left in `plan/hardening.md`.
  3. Refresh `plan/status.md` when stopping.
- **Waiting for Paulo** (`plan/waiting-for-paulo.md`): the hash question; a secret in CLAUDE.md
  blocking every stop; a plain word in a failure signature; Claude declining to remove a secret
  when told "do nothing else".

## Process reminders

- Task files are `plan/sN/TASK.md`, copied to the lane root as `TASK.md` (gitignored).
- Executor commits on its lane; the reviewer appends `## Review` to `plan/sN/audit.md`.
- Work log: one entry per reply in `.worklog/`, time from `date -u`, checked against `./check`'s
  secret patterns. No AI attribution in any commit.
