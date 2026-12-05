# Audit: S7 lane hardening-2

Model: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/hardening-2` from main 03b86d6, five commits, one per item.
Nothing pushed. All five items done; nothing cut.

## Conflicts with the contract

None. TASK.md and CLAUDE.md agree. One slip of mine, undone (see "Slip").

## Findings by item

1. **H2.** `_BRACKET_CLASS` (the critique's pattern) turns every bracket class into `?` in `names_env_file`.
   `.[ef]nv`, `.[!x]nv`, `.[^x]nv`, `.[a-z]nv`, `.[[:alpha:]]nv` and `.[]e]nv` are refused with `.env`;
   `docs/[a-z]*.md`, `.*v`, `.*[v]` and ordinary Markdown brackets stay allowed.
   - `Routes.test_b1_glob_forms`, the one existing test changed. Before: `(".e*", ".[ef]nv", ".[!x]nv", ".[[:alpha:]]nv")`.
     After: `(".e*", ".*v", ".*[v]")`. The three refused forms are gone, two replacements added, so the tuple is
     one shorter (the revision's "three become refused, two replacements" gives 3 forms, not 4). Every assertion
     and the `>= 2` threshold are unchanged; the test now sees 3 allowed forms.
2. **find on the store.** Lines are joined, quotes removed and braces expanded before a `find` is read
   (`_find_words`, `_find_writes_store`); `_STORE_IN_TEXT` also ends at a backtick or `)`. Closes the brace,
   quoted, backslash-newline and substitution forms, and `rm -rf $(echo .say-once)`. The "path cannot be
   known" clause is dropped as the revision says; the ordinary `find` controls (`$(git rev-parse ...)`, `$(pwd)`,
   `` `pwd` ``, `$TMPDIR`) stay allowed. `bash_writes_store` now joins backslash-newline once at the top, so
   it applies to every store check, not only `find`.
3. **H1.** The stdin branch of `_ONE_LINER` allows `<<` with no space, `-X`/`-W` with their value, and
   `/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0`. Controls: the six of `test_controls_allowed`, plus
   `python3 -m json.tool -`, `python3 -X dev x.py <<EOF`, `python3 -W ignore x.py - CLAUDE.md`.
4. **Reason at recall.** Fixed at scope (refusal, reminder, prompt keyword), enforce (block line, lift refusal,
   "maybe" context) and failures (refusal). Each scrubs text, why, who, scope, forbidden code, glob/prefix, hit
   one by one, then scrubs the joined line without the prose pass and marks the answer `fields_scrubbed`, so
   `main.build_output` does not undo it. `list`, recall, the CLAUDE.md block, the strike line and the cue line
   are untouched. Tests: each of the three places, four rule texts (keyword at the end and in the middle,
   "password", "api key"), recall/`list` as controls.
   - The other-fields test needs a prose-only secret ("the password is X") hand-edited into the stored rule:
     `store.add` scrubs a forbid or path on write, and `password = X` is caught by the non-prose passes anyway.
     I made each of three per-field scrubs fail the test by removal (forbid in enforce, scope in scope, hit in
     failures).
5. **Placeholders.** One trailing `.,;:)` is set aside, and only for an all-caps word or 1 to 3 digits
   (`_FLAG_PLACEHOLDER`); references already passed by their first character. Controls still redacted:
   `--password Sunflower!`, `--pass 123!`, `--password Dragon?`, `--password sunflower.`, `--password hunter2!`.
   README line 209 (plain word, number, placeholder not redacted) still holds; no README change.

## Gates

1. Fast suite, median of three: main 22.17 s (615 tests), branch 24.7 s (628 tests). +2.5 s, all of it the new
   `test_hardening_2.py` (hook-level tests start real processes, 4 s on its own for 13 tests). Not trimmed; the
   suite budget (P6) is the owner's.
2. `SAY_ONCE_TEST_NO_GIT=1`: 628 OK (skipped 39). `tests/run-py39`: ran under docker, 628 OK (skipped 41).
3. `claude plugin validate solution`: passed with warnings (the tool's own). `./check`: all PASS (254 files, no secrets).
4. Secret search over the added lines (373): the plugin's scrubber flagged only comment and test lines that
   name made-up values (`Zq7hunterXy`, `Sunflower`, `Dragon`). No credential shape.
5. Sorted `-v` results, main vs branch: 13 added lines (the 13 new tests), none removed or changed. The edited
   test keeps its name and passes.
6. Mutation. Prediction, written before: neutering the brace expansion in `_find_words` fails exactly one
   subtest, `find .say-once -{delete,true}`, and nothing else. Result: exactly that one failure out of 628.
   Reverted (`git checkout`); tree status clean.
7. Scrubber over README, plugin files and plan docs, main vs branch: 3 differing lines, all in
   `plan/s7/hardening-1/audit.md:283-285`, which quote the item-5 repros (`--token TOKEN.` and its siblings).
   They were redacted on main and are kept now. Intended.
8. E2E: none. The scope refusal changes only in the reason (the first word of "(why:" is kept), and the hook
   tests prove each place through the real hook process.

## Only the owner can confirm

- Whether +2.5 s on the fast suite is acceptable (P6). Nothing here needed the e2e run.

## Slip, undone

My first item-5 edit and test file landed in the main checkout (`/home/raoni/projects/say-once`) because a
`cd` pointed there. I moved them to the worktree, restored `solution/lib/say_once/secrets.py` with
`git checkout`, and deleted the stray `tests/test_hardening_2.py` there. `git status` of `solution` and `tests`
in main is clean again. The plan files in main were not touched.

## Found, not done (same on main)

- `find . -name '*.json' -delete` can delete the store; `find .say-once -type f | xargs rm` is allowed.
- The obfuscated `find $(printf '.say-%s' once) -delete` stays open, and so does `D=$(printf ...); rm -rf $D`.
  Known limit for `plan/hardening.md` (outside this lane's boundary).
- The CLAUDE.md block, applied with its `[secret]` reason, never matches the store afterwards
  (`block_matches` and `in_block_on_disk` compare with the unscrubbed render). Critique finding 6, not an item
  here; a candidate for its own slice.
- `--token env:CI_TOKEN)` is redacted by a path other than the flag rule; not changed.
