# Audit: auto-anchor lane

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch feat/s8-auto-anchor, from main 3036e61 (status lane already in; origin/main unchanged, so no merge was needed).

## What changed
- `solution/lib/say_once/remember.py`: `auto_anchors()`, `AUTO_ANCHOR_MAX = 3`, a small tokenizer (backticks, `](target)` links, bare words with "/"), each token passed to the public `expire.path_token`. `remember` now imports `expire` (no cycle; no private reach, test_s8_cli_and_cycles green).
- `tests/test_s8_auto_anchor.py`: 9 tests.

## Decisions (each per the critique)
1. Tokenizer in remember, not `expire._md_candidates` (private).
2. A rule that ends up with a check (explicit/derived forbid, glob, or command prefix) gets no auto anchors, because a stale rule is no longer injected nor enforced. Computed from the same expression already used for `written.find`. Tested.
3. Rename test commits the move on main and asserts the line, the hint and status stale. Needs git. Without git (NO_GIT run) the rule is still saved with the anchor (tested, no git needed).
4. Confinement: realpath of the token must lie under realpath(root); the stored value is the normalised relative path. Tested with `src/../../etc/hosts` (a real file placed outside) and a symlink to a folder outside.
5. Files only (`isfile` on the confined real path): a folder and a dangling symlink are not anchored. Tested.
6. Known limit: a bare name (`flags.js`) is anchored only when it sits at the project root; never resolved through the index. A bare-name-in-subfolder case is tested as not anchored.
7. A path the scrubber would change is dropped. Tested with a token-shaped file name.
8. Cap: first 3 distinct in text order, after dedupe. "Explicit --anchor" means at least one; then behaviour and output are unchanged (tested).
9. Add prints one extra line only when auto anchors were added: "anchored to `a`, `b`: if a file is renamed or removed, the rule is flagged stale."

## Existing tests
Full suite unchanged: no existing test, fixture or expectation was edited (the fixture list is empty). No SessionStart or status expectation changed.

## Fail-first (tests copied onto an archive of main)
6 of 9 fail on main (rename, saved-without-git, root bare name and link, cap, secret-shaped, check-rule second assertion). The 3 that pass on main are negative cases (not anchored; explicit anchor unchanged; symlink out), which are guarded by the mutation below.

## Mutation (prediction written first, at /tmp/claude-1000/s/210135349012/scratchpad/auto-anchor-exec/prediction.md)
Mutation: in remember.auto_anchors drop the confinement test `not real.startswith(root + os.sep)`.
Predicted FAIL: test_not_anchored (the `src/../../etc/hosts` case, a real file outside) and
test_a_symlink_out_of_the_project_is_not_anchored. Predicted GREEN: the other 7 tests in
test_s8_auto_anchor.py, and test_s8_cli_and_cycles. Total 2 failures in this file.
Result: exactly those 2 failed (test_a_symlink_out_of_the_project_is_not_anchored, test_not_anchored), 7 stayed green, as predicted. Reverted by restoring the saved copy; grep shows the confinement line present again and the 9 tests pass.

## Gates
- `python3 -B -m unittest discover -s tests`: 1126 tests OK in 49.2 s (budget 60). With SAY_ONCE_TEST_NO_GIT=1: OK, 46.4 s.
- tests/run-py39: 1126 OK (87 s, in the container).
- `claude plugin validate solution`: passed (with the usual warnings). `./check`: All good.
- `git merge-tree --write-tree origin/main HEAD`: clean.

## Visible result (scratch project, 30 files, 30 rules saved without --anchor, then all moved in one commit)
- On main: SessionStart before 0 stale lines; after the move 0 stale lines (3698 bytes).
- With the lane: saving prints "anchored to `src/flag1.js`: ..."; SessionStart before the move 0 lines; after the move 31 stale lines (30 rules plus one extra overlapping rule), each with "It may now be `src/new/flagN.js`.", 8113 bytes, SessionStart 0.21 s total. Example line: rule ... talks about `src/flag1.js`, which no longer exists: ask the person whether to update or retire it (...). It may now be `src/new/flag1.js`.
- Finding for the author (critique point 8): N moved files give N lines, uncapped in expire; 31 lines is about 5 KB more context, time is not a problem. A cap in expire is a follow-up if wanted.

## Other findings
- The rename hint comes from `git diff -M` against the 21st commit back; in a repo with fewer commits where the file was added after the first commit, no hint is shown (expire behaviour, not touched).
- Effect to confirm with the owner (critique point 2): a rule that names a file and has no check goes stale, so stops being injected, when that file is renamed on the default branch.
