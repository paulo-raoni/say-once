# S8 lane "said-by": credit the person who decided ("Marta")

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Owner answers and the order to the freeze" (2026-12-06 about 16:25 UTC),
item 3, and `plan/s8/grading-2-triage.md` finding 6.

## Setup
- Branch `feat/s8-said-by`, worktree `.worktrees/said-by`, from main. This file is copied to the
  worktree root. Audit: `plan/s8/said-by/audit.md`, committed, with the model recorded.
- Owns: `solution/lib/say_once/remember.py`, `solution/skills/say-once/SKILL.md`, new test files.
  Off limits: every other file (other lanes run now on `secrets.py`, `failures.py`, `scope.py`).
- Scratch: `/tmp/claude-1000/s/210135349012/scratchpad/said-by-exec/`. Never `git stash`.

## What to build
Today `add --by person` stores `said_by_name` from `git config user.name`, so "Marta decided we
freeze releases" is credited to whoever types. Add `--said-by "<name>"` to `add`:
- used instead of the git name when given; accepted only with `--by person` (with `--by claude` it
  is an error with a plain message, exit non-zero, nothing saved);
- scrubbed like the other text fields, trimmed, and capped in length (pick a cap, say 80, and record
  it); an empty value after trimming is an error;
- no schema change: it fills the existing `said_by_name`. `why`, `list` and the session-start
  reminder show it through the existing display path; check each and show the output in the audit.
- `add --supersedes` keeps working with it.
- SKILL.md: one line in the add section: when someone other than the person typing decided it
  ("Marta decided"), pass `--said-by Marta`. Keep the SKILL's `allowed-tools` unchanged.

Tests: the option sets the name; absent, behaviour is byte-identical to main (an existing record
round-trip); with `--by claude` it is refused; a secret-shaped value is scrubbed; an over-long value
is cut; `why` shows "Marta". Show the new tests failing on main first, and do one mutation (predict
first, e.g. ignore the option), then revert.

## Gates
`python3 -B -m unittest discover -s tests` (under 60 s), the same with `SAY_ONCE_TEST_NO_GIT=1`,
`tests/run-py39`, `claude plugin validate solution`, `./check`, and `git merge-tree` against
`origin/main` clean. One live check on Sonnet: `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m
unittest tests.e2e.test_s1_remember` alone (never two live tests at once, never set
CLAUDE_CONFIG_DIR, never read a credentials file). Visible result: `say-once why <id>` naming Marta,
in the audit. Conventional Commit, no attribution, clean tree, no push.

---

## Revision 1 (author, after `plan/s8/said-by/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/said-by/critique.md` (main checkout,
read-only). Every finding's "Change wanted" applies. In particular:
- `say-once why <id>` sets a reason and does not show a rule. Replace every "why shows Marta" (the
  test and the visible result) with `say-once list` and the SessionStart reminder, plus the
  scoped-rule context where the critique says so.
- Never cut a name before it is scrubbed. Refuse an over-long `--said-by` with a plain error,
  saving nothing; do not truncate it.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Fix landing-review finding 1. Refuse a `--said-by` name that contains any non-printable character
(`not c.isprintable()`: newline, carriage return, tab, ESC, BEL and the rest), with a plain error.
Exit non-zero and save nothing. The check goes in `remember.py`, before the store opens.

Add tests for `\n`, `\r`, ESC and a tab. Show them failing on the reviewed code first. Run the
gates again, including `tests/run-py39` and `claude plugin validate solution`, which the reviewer
did not run. Append "## Fix round" to the audit and commit. This is the one fix round.
