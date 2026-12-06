# S8 lane "auto-anchor": a rule about a file notices when the file is renamed

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Owner answers and the order to the freeze" (renamed-file rules, after
ImportError, Marta and git-tag have landed: they have, PRs #64, #67, #68), and
`plan/s8/grading-2-triage.md` finding 7.

## Setup
- Branch `feat/s8-auto-anchor`, worktree `.worktrees/auto-anchor`, from main **after the status lane
  lands** (both own remember.py; the author creates the worktree then). This file is copied to the
  worktree root. Audit: `plan/s8/auto-anchor/audit.md`, committed, with the model recorded.
- Owns: `solution/lib/say_once/remember.py` and new test files. Read-only: `expire.py`. Never
  `git stash`. Scratch: `/tmp/claude-1000/s/210135349012/scratchpad/auto-anchor-exec/`.

## What to build
Stale detection exists for rules saved with `--anchor` (`expire._anchors`, which marks the rule
stale and names the likely new place). A rule saved without `--anchor` is never checked, and the
models do not pass it. When `add` gets no `--anchor`, anchor the path-shaped or backticked tokens in
`--text` that exist in the project tree at save time, reusing `expire.path_token` (and the CLAUDE.md
check's candidate reader, if that is what the triage names) so globs, URLs and non-existent paths are
never anchored. Explicit `--anchor` keeps today's behaviour exactly. Cap the number of auto anchors
(say 3) and record the cap. Tests: a rule naming `src/flags.js` saved without `--anchor`, then
`git mv src/flags.js src/featureFlags.js`, gives the stale line at the next SessionStart naming the
new place; a glob, a URL, a missing path and a directory-vs-file case are not anchored (decide
directories from the code and record it); explicit `--anchor` unchanged; existing add tests that
compare a whole record need their `anchors` field updated only if they name an existing path (a
fixture change, never a loosened assertion; list each one in the audit). Fail-first on main;
mutation with the prediction written to a file first.

## Gates
`python3 -B -m unittest discover -s tests` (timed, budget 60 s), `SAY_ONCE_TEST_NO_GIT=1`,
`tests/run-py39`, `claude plugin validate solution`, `./check`, `git merge-tree` against
`origin/main` clean. Visible result in the audit: SessionStart before and after the rename in a
scratch project. Conventional Commit, no attribution, clean tree, no push.

---

## Revision 1 (author, after `plan/s8/auto-anchor/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/auto-anchor/critique.md` (main
checkout, read-only) in full. Every finding's "Change wanted" applies; where it and the text above
disagree, the critique wins. Merge origin/main in before starting (the status lane will have
landed); never rebase.
