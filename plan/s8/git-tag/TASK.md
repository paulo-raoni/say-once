# S8 lane "git-tag": end a rule when the tag it waits for exists

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Owner answers and the order to the freeze" (2026-12-06 about 16:25 UTC),
item 3; `plan/s8/grading-2-triage.md` finding 1.

## Setup
- Branch `feat/s8-git-tag`, worktree `.worktrees/git-tag`, from main. This file is copied to the
  worktree root. Audit: `plan/s8/git-tag/audit.md`, committed, with the model recorded.
- Owns: `solution/lib/say_once/expire.py` and new test files. Read-only: `gitrun.py`. Off limits:
  every other file. Never `git stash`. Scratch:
  `/tmp/claude-1000/s/210135349012/scratchpad/git-tag-exec/`.

## What to build
A rule saved with `--until-text "v2.3.0 is tagged"` (or that text in the rule) stays live after
`git tag v2.3.0`; session start only tells Claude to wait for the person. Make the text condition
end the rule when the tag exists, the way `_text_branch` handles a branch:
- a `_text_tag(rule, ctx)` beside `_text_branch` reads "`<ver>` is/has been tagged", "tag `<ver>`
  exists/is created/is pushed", "until `<ver>` is released/tagged/ships" (pick a small, tested set
  of phrasings; list them in the audit) and extracts one tag name;
- one `git rev-parse -q --verify refs/tags/<name>` through `gitrun` with its existing time budget;
  a tag name must be a safe ref name (reject anything that is not, so no option or path reaches
  git);
- wired into `_evaluate`'s text branch: the tag exists → the rule ends with a reason naming the tag;
  it does not exist → the rule stays and `_ask_text` does not ask the person (as for a branch);
  no git → behaviour as today (the ask line);
- the next SessionStart reports it ended, like other ends.

Tests: each phrasing; tag absent then created; a lightweight and an annotated tag; a hostile name
(`--output=x`, `../x`, a name with spaces) never reaches git; no git (SAY_ONCE_TEST_NO_GIT) keeps
today's ask. Show them failing on main first. Check `tests/` for existing "holds until" ask-line
assertions that a version-naming text would change; if any existing test's expectation must change,
stop and report instead. Mutation: predict first, then make `_text_tag` never match, run, compare,
revert.

## Gates
`python3 -B -m unittest discover -s tests` (time it: budget 60 s; report the number),
`SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate solution`, `./check`, and
`git merge-tree` against `origin/main` clean. Live: none required (no model-facing text changes
beyond the end reason); say so. Visible result in the audit: SessionStart output before and after
`git tag v2.3.0` in a scratch project. Conventional Commit, no attribution, clean tree, no push.

---

## Revision 1 (author, after `plan/s8/git-tag/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/git-tag/critique.md` (main checkout,
read-only) in full. Every finding's "Change wanted" applies; where it and the text above disagree,
the critique wins.
