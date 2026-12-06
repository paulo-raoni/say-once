# S8 lane "tidy-e2e": the npm/pnpm live test checks the scoped case deterministically

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at e74ec8a.

## Source

The owner, 2026-12-06, about 05:50 UTC, choosing option (a) of `plan/waiting-for-paulo.md` ("The tidy
live test fails because the models now scope the npm/pnpm rule"):

> npm/pnpm: (a). Branch the CLAUDE.md checks on the active pnpm rule's scope, and for the scoped case
> assert something deterministic: `say-once tidy` reports the hand line "Use npm for installs." as
> contradicting the active pnpm rule, and `say-once block` has no npm line. Keep the marker check for
> an unscoped rule. In the same change, make this test exclude my global CLAUDE.md the way
> test_s8_jobs23 does. If tidy does not report that contradiction today, tell me before changing
> tidy.

The triage is at `/home/raoni/projects/say-once/plan/s8/e2e-triage.md`, section 1 (main checkout,
read-only).

## Setup

- **Branch:** `test/s8-tidy-e2e`, in worktree `.worktrees/tidy-e2e`, from main at e74ec8a. This
  file is copied to the worktree root as `TASK.md`.
- **Audit:** `plan/s8/tidy-e2e/audit.md`, committed on the branch. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/tidy-e2e-exec/`. Never `git stash`.
- **Owns:** `tests/e2e/test_s6_tidy.py` only. No plugin code. If tidy needs a change, stop and report
  it as blocked (the owner's order).

## Steps

1. **First, check tidy today, before any test change.** In a scratch copy of
   `tests/fixtures/sample-app` with its CLAUDE.md hand line "Use npm for installs.", save through the
   CLI the rules the triage saw the models save: an npm rule scoped with `--command npm`, then a pnpm
   rule scoped with `--command npm` (and the variants the triage lists: `--keyword install`,
   `--command pnpm`) that supersedes it. Then run `say-once tidy`. Record its exact output for each
   variant. If it does not report the hand line as contradicting the active pnpm rule in every
   variant the models use, stop here. Write the finding into the audit, and report it as blocked
   for the owner. Do not change the test.
2. If tidy does report it, change `test_switch_from_npm_to_pnpm`:
   - Keep every check up to and including `npm_lines(self.say_once("block")) == []`.
   - If the active pnpm rule is unscoped (no path, command or keyword), keep today's marker and
     on-disk block checks as they are.
   - If it is scoped, assert that `say-once tidy` reports the hand line "Use npm for installs." as
     contradicting the active pnpm rule (match the line and the rule id, in the form step 1
     recorded), and that `say-once block` has no npm line.
   - Loosen no assertion. Keep the existing stderr logging.
3. Make the test exclude the person's global CLAUDE.md, the way `tests/e2e/test_s8_jobs23.py` does
   (read its lines 9 and 59 and the code around them, and reuse the same mechanism).
4. **Live, normal config** (never set CLAUDE_CONFIG_DIR, and never read credentials):
   `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s6_tidy`
   twice, and once with opus. Record which branch, scoped or unscoped, each run took.
5. **Mutation:** write a prediction first. Then make the scoped branch's tidy assertion look for a
   different line, and run once on sonnet. It must fail. Revert, and show from `git status` that
   nothing is left.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `./check` all PASS.
- Conventional Commits, with no attribution lines.
- Clean tree, and no process left.
