# S8 lane "ci-readme": the CI badge and "Verified and not verified", before CI lands

Read this file first; it is the only source of truth. Planner: Opus 5.5. Spared the critique under
C-74 (one file, README.md); the review still applies. Source: the owner's queue addition: "add a true
CI badge once Ubuntu and macOS are green, and update 'Verified and not verified'", and the owner's
answer of 2026-12-06 (macOS fixed now; native Windows is an attempt on its own branch, decided by
Tuesday 12:00 CET).

## Setup
Work on the existing branch `ci/s8-actions` in `.worktrees/ci` (draft PR #66; it already holds the
workflow and the merged macOS fix). Owns `README.md` only, plus the audit
`plan/s8/ci-readme/audit.md` (model recorded). Never `git stash`. Do not push.

## Facts (checked by the author)
- CI run 47692905297 on this branch (2026-12-06, about 19:40 UTC): the fast suite (`python -B -m
  unittest discover -s tests`, 1146 tests) passes on ubuntu-latest with Python 3.10-3.13, on
  ubuntu-24.04 with 3.9, and on macos-latest with 3.9-3.13. windows-latest fails on all five
  (informational, `continue-on-error`).
- Workflow file `.github/workflows/tests.yml`, workflow name `tests`. Badge:
  `[![tests](https://github.com/paulo-raoni/say-once/actions/workflows/tests.yml/badge.svg?branch=main)](https://github.com/paulo-raoni/say-once/actions/workflows/tests.yml)`.
- The macOS fix (on this branch): a file path that reaches the project through a link now counts as
  inside (`scope.relpath_of` resolves the path when the direct compare misses), so scoped rules,
  strikes and blocks apply through `/var` vs `/private/var`; `~` shortening works with `HOME` behind a
  link. Remaining, the same as before: a link inside the project that points to another folder inside
  it is matched by its own name, not its target. A random-looking folder name in a path the plugin
  shows (macOS temp folders) is redacted as `[secret]`.

## Change
- Put the badge next to the existing badges.
- "Verified and not verified": CI on Ubuntu and macOS, Python 3.9-3.13, fast suite, every push to a
  PR and to main; no live tests in CI. macOS now verified by CI (it was not before: check what the
  README said and correct it). Native Windows: not supported; CI runs it for information and it
  fails; works through WSL2 (verified); a native attempt is in progress on its own branch. Keep any
  live-run claims as they are.
- Known limits: remove or correct any sentence saying a symlinked path never matches a scoped rule;
  add the two remaining items above, briefly.
- Check every changed sentence against the code on this branch and the workflow file. `./check`
  green. A claim table in the audit. Conventional Commit, no attribution, clean tree, no push. Aim
  for 20 minutes.

---

## Revision 1 (author, after the landing review; this section wins)

Finding 6 of the landing review: the native Windows attempt has not started (it waits for the owner's
yes on `plan/s8/windows/PLAN.md`), and no branch exists. Change "in progress on its own branch" (and
any other sentence saying it is under way) to say it is planned, on its own branch, with a decision
by Tuesday. Nothing else. `./check`, one line in the audit, commit README only, no push.
