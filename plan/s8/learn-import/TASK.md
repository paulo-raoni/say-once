# S8 lane "learn-import": ImportError learning, then 8b

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Owner answers and the order to the freeze" (2026-12-06 about 16:25 UTC),
items 2 and 3, and `plan/s8/grading-2-triage.md` findings 2 and 8b.

## Setup
- Branch `feat/s8-learn-import`, worktree `.worktrees/learn-import`, from main. This file is copied
  to the worktree root. Audit: `plan/s8/learn-import/audit.md`, committed, with the model recorded.
- Owns: `solution/lib/say_once/failures.py`, `solution/lib/say_once/scope.py`, new test files, and
  `tests/test_s8_decisions.py` (case 23 only, see part B). Off limits: every other file. Other lanes
  run now on `secrets.py`, `remember.py` and `SKILL.md`.
- Scratch: `/tmp/claude-1000/s/210135349012/scratchpad/learn-import-exec/`. Never `git stash`.
- Two commits, one per part, each a Conventional Commit with no attribution; each builds and passes
  on its own.

## Part A: ImportError is "does not work here" (grading finding 2, first half)
`failures.looks_unusable` fires only on exit 126/127 or `_UNUSABLE`. A Python run that fails with
"ImportError: attempted relative import with no known parent package" gets no nudge, so Claude
repeats `python3 app/cli.py` every session. Add that message (`attempted relative import` /
`no known parent package`) to `_UNUSABLE`. Decide from the code whether `ModuleNotFoundError: No
module named ...` belongs too; record the judgement and its reason in the audit (a missing package
can be an install step, not a wrong way to run). Tests:
- the hook nudge on `PostToolUseFailure` for the exact grading payload (exit 1);
- a lesson saved with `--fails` refuses the same command in the next session;
- a plain failing test run (exit 1, assertion output) still gets no nudge.
Show each new test failing on main first.

## Part B: 8b, a recommended command goes through on first use (owner ruling)
`scope.recommends` returns False when the command is not strictly longer than the rule's `--command`
prefix (`len(words) <= len(want)`), so a rule "run them with `npm test`, not Jest" scoped to
`--command "npm test"` refuses the first `npm test`. The owner ruled: a command that a rule
recommends goes through on first use. Allow equal length when the text recommends exactly that
command.
- Case `23_same_as_prefix` in `tests/test_s8_decisions.py` changes its expected value by the
  owner's ruling (record the quote from slices.md in a comment next to it). This is the only
  existing test whose expectation may change; if any other existing test fails, stop and report.
- A rule that forbids the command must still refuse it on first use: add tests for "Never run
  `npm publish`" scoped to `--command "npm publish"`, "`npm publish` requires approval", and
  "don't run `npm test`, use `pnpm test`" scoped to `npm test`.
- Polarity mutation: predict in writing which tests fail, then make the recommend check ignore the
  negation (or return True for every equal-length command), run, compare, revert, and show the tree
  clean.

## Gates
`python3 -B -m unittest discover -s tests` (under 60 s), the same with `SAY_ONCE_TEST_NO_GIT=1`,
`tests/run-py39`, `claude plugin validate solution`, `./check` all green, and `git merge-tree`
against `origin/main` clean. One live check: `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m
unittest tests.e2e.test_s3_failures` alone (never two live tests at once, never set
CLAUDE_CONFIG_DIR, never read a credentials file). The visible result for the audit: the hook's
nudge text for the ImportError payload, and the first `npm test` allowed with the rule shown.
Leave a clean tree; do not push.

---

## Revision 1 (author, after `plan/s8/learn-import/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/learn-import/critique.md` (main checkout,
read-only). Every finding's "Change wanted" applies. In particular:
- `No module named` is already in `_UNUSABLE` and pinned by a test. It stays exactly as it is; drop
  the "decide" step.
- Part A's fail-first applies only to the nudge test. The other two (a saved `--fails` lesson is
  refused; a plain failing test gets no nudge) are regression guards that pass on main; say so in
  the audit.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Part A stands. Fix landing-review finding 1 in part B, for the equal-length case only. Commands
longer than the rule's command keep today's behaviour; that older gap is already a known limit.

At equal length, allow the command on first use only when the rule plainly recommends it:
- the rule's text has the "use X, not Y" or "X instead of Y" shape, or a plain "use/run X";
- no ban, condition or approval word appears anywhere in the text, apart from the negation attached
  to the rejected alternative Y. That covers words such as only, after, before, approval, approve,
  permission, ask, unless, until, once, when, if, without, forbidden, never, don't, avoid, review,
  first, but, with, Fridays, and anything of that kind you find in the code's existing lists.
  Collect them in one named set.
- Everything else refuses once, as main did.

Tests:
- Every reviewer text in finding 1 is a must-refuse test at equal length, all 11 of them.
- The grading case must still be allowed: "Run them with `npm test`, not Jest" scoped to
  `npm test`. So must the other allow tests.
- Show the new must-refuse tests failing on the reviewed code first.

Mutation: write the prediction into the audit before running. Drop the condition-word set, run,
compare and revert.

Gates: run all of them again, including `tests/run-py39` and `claude plugin validate solution`.
Merge origin/main in; never rebase. Append "## Fix round" to the audit and commit. This is the one
fix round. If it cannot be done safely within 40 minutes, stop and report: part B is then cut, and
part A lands alone.
