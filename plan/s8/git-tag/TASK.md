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

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

First merge origin/main in, which really is behind (finding 8); never rebase. Then:

1. **Finding 1, must fix.** The "is released", "is shipped" and "ships" phrasings accept a version
   only when it has a leading `v` or contains a dot. A bare number is never a version, and no `v` is
   added to a bare number on lookup. Add tests: "part 2 is released", "phase 2 ships" and "Python 2
   is released" in a repo with a `v2` tag must not end the rule.
2. **Finding 2, the author's call: do it.** Filter the tag reading with the same stop words the
   branch reading uses ("the", "it", "this" and the rest), and also with "next", "nightly",
   "release", "latest" and "stable". A moving or common tag name never ends a rule. Add tests for
   "until the nightly is tagged" and "until release is tagged" with such tags present.
3. **Finding 4.** Take a tag name only as a whole token. A name glued to `~`, `:`, `^` or `@` before
   it gives no lookup, rather than a lookup of the part after the symbol. Add a test.
4. **Finding 6.** Write down in the audit, as a known limit, that a rule naming two versions ends
   when either tag exists.

Show each new test failing on the reviewed code first. Run the gates again, all of them, including
`tests/run-py39` and `claude plugin validate solution`. Correct the audit's merge claim. Append
"## Fix round" and commit. Do not push. This is the one fix round.
