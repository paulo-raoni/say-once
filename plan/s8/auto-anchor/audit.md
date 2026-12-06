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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff of
`remember.py` and `tests/test_s8_auto_anchor.py` at eb26467; ran attacks as scratch tests outside the
repo (deleted afterwards).

### Findings
1. **Path traversal holds.** `../etc/hosts` (bare and backticked), `src/../../etc/hosts`, an absolute
   path outside the project and `/etc/passwd` are all not anchored. An absolute path inside the
   project, `src/./a.js` and `src/../src/a.js` are stored as `src/a.js`.
2. **Symlinks hold.** A symlink to a file outside (`/etc/...`), a two-link loop and a self loop are
   not anchored, with no error. A symlink inside the project to a file inside is anchored under the
   link's own name, which is right.
3. **Secret-shaped segment holds.** A folder segment shaped like a GitHub token is dropped, the
   other path is kept, and the token does not appear in the add output.
4. **Backticks.** ` ``src/a.js`` `, a span holding a stray backtick, and triple backticks give no
   crash and no wrong path. The anchors are only real files (`src/a.js`, `src/b.js`).
5. **Markdown links.** `[x](https://...)` and `file:///...` are not anchored. `[y](src/a.js#L3)` is
   anchored as `src/a.js`.
6. **Tokenizer cost.** `auto_anchors` on 10,000 path-shaped words that match nothing takes
   0.02-0.07 s. `add` refuses text over 300 characters anyway, so a 10,000-word rule is never saved.
7. **Directory only.** `src/lib` and `` `src/lib/` `` are not anchored.
8. **Rules with a check.** `--forbid`, a `--path` glob that derives a check, and a `--command` rule
   (its check is derived again when the rule is used, not stored) all get no auto anchor. The skip
   uses the same `derived` value as `written.find`, so it matches what is enforced.
9. **`add --supersedes`** gives the new rule its own auto anchor. The old rule is superseded with its
   anchors unchanged.
10. **No git.** The anchor is saved. If the file is removed, SessionStart prints the stale line once,
    with no hint, and the rule stays active because there is no default branch to check. That is
    expire's existing behaviour.
11. **Extra check: an end condition and an anchor on the same file.** I tested a rule saved with
    `--until-path-absent src/old.js` that also names that file, then removed the file and committed.
    The rule expires with one "rule ended" line and no second stale line.
12. **Design: skipping rules that carry a check is right.** A stale rule is no longer injected or
    enforced, so an auto anchor on a check rule would let a rename quietly switch off a block. The
    reason is a comment at the call site and item 2 of the audit's Decisions. The add output
    does not say why no anchor was added; that is acceptable. The remaining effect, that a rule
    with no check goes stale and is no longer injected after its file is renamed on the default
    branch, is already raised for the owner above.
13. **Design: the "anchored to ..." line is safe.** The parsers of add output match one line,
    `^saved r...$` (tidy.py:45, expire.py:1153). No unit test compares the whole output of a real
    add (the tests at test_expire.py:327-351 feed in output written by hand). SKILL.md names only
    `--anchor <path>`, which is still true. No e2e test checks anchors or exact add output. The live
    s1 test passed on Sonnet, but its rule names no file, so it did not exercise auto anchoring live.
14. **Design: the stale lines at SessionStart have no cap. Acceptable for tonight.** Each rule and
    path is asked about only once (`_once` in `_anchors`), so a big folder move gives one burst of
    lines, not a burst every session. The executor measured 30 moved files: 31 lines, about 8 KB,
    0.21 s. A cap in expire stays a possible follow-up.
15. **Mutation (a different line from the executor's).** I wrote the prediction first (scratch
    file `prediction.md`): changing `if not anchors and not derived:` to `if not anchors:` should
    make exactly `test_a_rule_that_gets_a_check_is_not_anchored` fail, and the rest of the suite
    should stay green. Result: 1 failure of 1126 tests, exactly that test, as predicted. I
    restored the file from a saved copy, and `git status` and `git diff` are empty.
16. **The audit is out of date on one point.** It says origin/main had not moved. It has
    (d010a19: the status-verbatim fix and plan docs). `git merge-tree` against it is clean, and I
    ran the gates on that merge.

### Gates (on a temporary merge of eb26467 with origin/main d010a19, since removed)
- Full suite: 1126 tests OK (2 skipped), 50.7 s, within the 60 s budget.
- `SAY_ONCE_TEST_NO_GIT=1`: 1126 tests OK (89 skipped), 47.7 s.
- `./check`: All good.
- Secrets in the diff: none. A grep and the plugin's own scrubber flagged only prose ("secret
  scrubber") and an unchanged context line (`session_id`).
- Live test: `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest
  tests.e2e.test_s1_remember`: OK, 12.5 s (model resolved to claude-sonnet-5-5). The harness
  removed its sample folder.
- Not re-run by me: `tests/run-py39` and `claude plugin validate solution`. The executor reports
  both green; this diff adds no syntax newer than Python 3.9.

### Verdict: land
