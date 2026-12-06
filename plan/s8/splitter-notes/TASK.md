# S8 lane "splitter-notes": drop the "N of 5" numbering from the splitter comments (4d, as cut)

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Owner answers and the order to the freeze", item 4: "Drop the splitter
merge. Do the small shared helper for scope and failures only if it's trivial; otherwise leave it as
is with the 'N of 5' comments removed." The author judged the shared lexer not trivial (see
`plan/s8/refactor-d/critique.md` finding 3: it touches both modules, the ast test and own_text), so
only the comments change.

## Setup
- Branch `refactor/s8-splitter-notes`, worktree `.worktrees/splitter-notes`, from main. Audit:
  `plan/s8/splitter-notes/audit.md`, committed, model recorded.
- Owns: comments and docstrings only, in `guard.py`, `remember.py`, `scope.py`, `failures.py`,
  `enforce.py`. No code, no string constant outside a docstring or comment, no test. Never `git stash`.

## Change
Remove every "N of 5" / "splitter N of 5" numbering (today at guard.py:23 and :542, remember.py's
`_split_segments` docstring, scope.py:207, failures.py:114, enforce.py:392-393). Keep each comment's
reason (why this splitter differs: quotes, per-line, gives up on error, and so on). guard keeps one
comment that names its own splitters and says why they stay separate (critique finding 7 of
refactor-d: guard has three, counting `Parsed`). No splitter is renamed or moved.

## Gates
- `git diff main` holds only comment and docstring lines (show the check you used: for example
  compare `ast.dump` of each module with docstrings stripped, main against the branch, and record
  equal).
- `secrets.own_text()` unchanged for a hook run and for `say-once list` (docstrings are skipped; show
  it).
- The suite (timed), `SAY_ONCE_TEST_NO_GIT=1`, `./check`, `claude plugin validate solution`.
- Conventional Commit (`refactor: ...` or `docs: ...`), no attribution, clean tree, no push. Aim for
  20 minutes.

---

## Revision 1 (author, after `plan/s8/splitter-notes/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/splitter-notes/critique.md` (main
checkout, read-only) in full; every finding's "Change wanted" applies. In particular:
- Gates: `tests/test_s8_fix_secret_nested.py`, whose corpus reads docstrings, must pass.
- Check that `git diff main --stat` lists only the five lib files and the audit.
- guard.py:23 keeps its list of the other modules' splitters, without numbers, so a reader still
  finds them all.
