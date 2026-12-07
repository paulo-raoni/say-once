# S8 lane "refactor-d": one shell splitter for remember, scope and failures

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 95cd181.

## Source

`plan/slices.md`, S8 item 4 (owner, 2026-12-05), point d:
- merge the splitters in remember, failures and scope into one;
- keep guard's splitter separate, with one comment saying why;
- delete every "splitter N of 5" comment.

Item 4's rules: no behaviour change, no weakened test, one PR. The basis is
`/home/raoni/projects/say-once/plan/s8/code-review/verify.md`, section d, written on d2cad04.
Re-check it on 95cd181.

## Setup

- **Branch and worktree:** branch `refactor/s8-one-splitter`, in worktree `.worktrees/refactor-d`,
  from main at 95cd181. This file is copied to the worktree root.
- **Audit:** `plan/s8/refactor-d/audit.md`, committed. Record the model in it.
- **Scratch:** use `/tmp/claude-1000/s/210135349012/scratchpad/refactor-d-exec/`. Never use
  `git stash`.
- **Owns:** `solution/lib/say_once/{remember,scope,failures,enforce,guard,common,cli}.py`, and a new
  `tests/test_s8_one_splitter.py`. guard.py may be touched only for comments. No other lane is in
  flight.

## The three splitters today (verify.md; re-check)

- `remember._split_segments`: a regex that ignores quotes and does not split on a lone `&`. It finds
  `say-once` calls, and `enforce.cli_calls` also uses it.
- `scope.split_segments`: built on shlex. It respects quotes, drops heredoc bodies and comments,
  and splits on parentheses and `;;`. On a shlex error it falls back to splitting on whitespace. It
  feeds scope and enforce (`enforce._segments`).
- `failures.segments`: built on shlex. It drops redirects, stops at a heredoc, does not split on
  parentheses, and returns None on an error.

## What to build

1. **Inventory first, in the audit.** List every difference in output among the three, each with a
   one-line example command. Build a differential corpus of at least 150 commands, a mix of real
   and adversarial: quotes, `&`, `&&`, pipes, heredocs, comments, parentheses, `;;`, redirects,
   `$( )`, backslashes, unbalanced quotes, and `say-once` calls written in each form the tests use.
   Record each old splitter's output on main for every command in the corpus.
2. **One splitter.** Put it in the module the design picks. The old call sites keep their exact
   results: each one gets the merged splitter's output through options or a thin adapter. Choose
   whichever leaves the least code, and justify the choice in the audit. Remove the three old
   bodies. If an existing test reaches an old name, keep that name as an alias and list it for 4e.
3. **Same results.** For every corpus command, each call site's result on the branch must equal
   main's exactly. Store the corpus and main's outputs as test data in
   `tests/test_s8_one_splitter.py`, as literals, so the test does not need main to run.
4. **guard's two splitters stay.** Write one comment at `guard._SEGMENT_SPLIT` that says why they
   stay separate. Delete every "splitter N of 5" text in lib/, docstrings included. Read
   `secrets.own_text` to see whether a deleted docstring removes words from it, and say so in the
   audit (refactor-c's review found that function docstrings are skipped).
5. **Mutation.** Write a prediction first. Change one option or branch of the merged splitter that
   only one call site uses, run the corpus test, then revert and show the tree is clean.

## Gates

- **The usual gates:**
  - `python3 -B -m unittest discover -s tests` green, under 60 s;
  - the same run with `SAY_ONCE_TEST_NO_GIT=1`;
  - `tests/run-py39`;
  - `claude plugin validate solution`;
  - `./check`, all PASS.
- **Byte-for-byte hooks and CLI on main and the branch:** use the method of PR #51's review,
  `plan/s8/refactor-c/audit.md` "Landing review". Add Bash payloads from the corpus to
  PreToolUse, PostToolUse and PostToolUseFailure. Record the count.
- **Live, normal config:** never set CLAUDE_CONFIG_DIR, and never read credentials. Run
  `test_s2_scope`, `test_s3_failures` and `test_s4_enforce` on sonnet, one at a time, in the
  foreground. test_s3_failures is known to fail on main on sonnet (the model does not run
  `make test` after the refusal). Say whether it fails the same way.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.
