# S8 lane "status-cmd": `say-once status` and `/say-once:status`

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Usability pass", item 2 (owner, 2026-12-06 about 04:00 UTC), and
"Owner answers and the order to the freeze" (4d dropped, so this lane may start).

## Setup
- Branch `feat/s8-status`, worktree `.worktrees/status`, from main. This file is copied to the
  worktree root. Audit: `plan/s8/status-cmd/audit.md`, committed, with the model recorded.
- Owns:
  - the module that should own the command. Choose the least intrusive owner and record why: an
    existing module's `COMMANDS` (for example `remember`, which owns `list`), or a new module, which
    means adding it to `main.MODULES`;
  - `solution/commands/status.md`;
  - new test files;
  - the README's "Try it in five minutes" step 1 and the commands table only.

  Off limits: `expire.py`, because the git-tag lane is running on it. Also off limits:
  `.github/`, and every module not named above.
- Scratch: `/tmp/claude-1000/s/210135349012/scratchpad/status-exec/`. Never use `git stash`.

## What to build
One short screen, read-only. No new writes anywhere, and no rule, state or data file is touched.
Reuse `list`'s store reading and the existing Python detection. It shows:
- whether the plugin is on (how to tell from inside a Bash call: decide and record it);
- the Python it runs on (path and version);
- the project root;
- the data folder;
- the counts of active, scoped, blocked and retired rules. Define each count from the store's fields
  and say how it relates to `list` and `list --all`.

When Python is missing or too old, the `bin/say-once` wrapper cannot reach the module. Check what
the wrapper does today in that case. If it can print a plain message pointing to the README's
Troubleshooting section without breaking its rule "a hook must never fail the session" (hooks exit
0), add it for the `status` subcommand only. Otherwise record why not.

`solution/commands/status.md` follows the pattern of `rules.md`: `allowed-tools` grants only
`say-once status *`.

The README's "Try it in five minutes" step 1 uses `/say-once:status` instead of `/say-once:rules`.
Add `status` to the commands table.

## Tests
- Unit tests for each count, built from fixture rules in each state.
- A CLI test of the whole screen.
- Read-only: the project and data folders are byte-identical before and after, including mtimes.
- A mutation check on the counts: write the prediction first, then swap two statuses in the
  counting, run, compare and revert.
- Show the new tests failing on main first.

## Gates
- `python3 -B -m unittest discover -s tests`, timed: the budget is 60 s and main is near 55 s, so
  keep the new tests fast.
- The same with `SAY_ONCE_TEST_NO_GIT=1`.
- `tests/run-py39`.
- `claude plugin validate solution`.
- `./check`.
- `git merge-tree` against `origin/main`, clean.

The visible result: the `status` output in a scratch project with rules in three states, pasted into
the audit. Conventional Commit, no attribution, a clean tree, and no push.

---

## Revision 1 (author, after `plan/s8/status-cmd/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/status-cmd/critique.md` (main checkout,
read-only) in full. Every finding's "Change wanted" applies, F1 to F4 above all; where the critique
and the text above disagree, the critique wins. The freeze is 22:00 UTC: if the missing-Python
message in the wrapper cannot be done safely in 15 minutes, leave it out and record why.
