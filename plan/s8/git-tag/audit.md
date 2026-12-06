# Audit: git-tag lane

Executor: Sonnet 5.5. Branch `feat/s8-git-tag`, origin/main merged in (no rebase). Nothing pushed.

## Changed
- `solution/lib/say_once/expire.py`: `TEXT_TAG` patterns, `_safe_tag`, `_text_tag`, and a call in
  `_evaluate`'s text branch that runs only when `_text_branch` found nothing (branch keeps priority).
  Tag exists: rule ends, reason "tag <name> exists". Anything else: rule stays, today's ask line
  (`_ask_text` untouched, so no ask is lost, per the critique's finding 1).
- `tests/test_git_tag.py` (new, 16 tests). No existing test changed.

## Phrasings (all inside regexes, no word sets)
- any safe name: "X is/has been/gets tagged"; "tag X exists / is|gets created / is|gets pushed".
- version-like name only (optional v/V, digits, dots, optional -/+ suffix): "X is released",
  "X is shipped", "X ships". "the redesign ships" makes no lookup.
- Read from `until.text`, or from the clause after "until" in the rule text.

## Mechanism and limits
- One cached `_git(ctx, "for-each-ref", "--format=%(refname)", refs/tags/<a>, ...)`; exact compare
  of refnames, so only a real tag ref matches (lightweight and annotated both). Returncode other
  than 0, None, budget spent, or no repository: None, the rule stays.
- Version names also try the v-prefixed and bare twins (v2.3.0 / 2.3.0) in the same single call.
- Name safety: `_usable_name` plus no `//`, no trailing `.lock` `/` `.`, no leading `.`, no `/.`.
- Tags are local only: a tag not fetched stays unseen and the rule keeps its ask.
- Mid-session the end shows at the next SessionStart or next commit (`git tag` does not move HEAD).

## Tests and fail-first
- On main's expire.py: 14 of 16 new tests fail (12 error with no `_text_tag`, 2 fail on behaviour);
  the 2 that pass are the no-git ones.
- NO_GIT: tag-creating tests use `needs_git` and skip (11 skips in this file under
  `SAY_ONCE_TEST_NO_GIT=1`, 4 of 16 run: hostile, outside-repo, failure, one-call, plus the
  no-git-only test); the no-git-only test asserts today's ask.
- Hostile names assert `_git` is never called (mock). Option-shaped text reaches git only as a
  `refs/tags/` ref.

## Mutation
Prediction (written before): making `_text_tag` return None at its top fails exactly
absent_then_created, each_phrasing, lightweight_and_annotated, text_left_in_the_rule, v_prefix_twin,
one_call_serves (6); hostile, absent-ask, NO_GIT, failure, noun, branch-priority stay green.
Result: exactly those 6 failed. Reverted; tree shows only the intended diff.

## Gates
- Suite: `python3 -B -m unittest discover -s tests`: 1062 tests OK, 2 skipped, 45.5 s (budget 60).
- `SAY_ONCE_TEST_NO_GIT=1`: OK, 85 skipped, 42.2 s.
- `tests/run-py39`: OK (1062, 89 skipped, 76.9 s).
- `claude plugin validate solution`: passed (with the usual warnings). `./check`: All good.
- `git merge-tree --write-tree origin/main HEAD`: clean.
- Perf: one `_evaluate` with a tag rule measured about 1.1 ms in-process (single git call,
  cached across rules); `tests/test_s8_perf.py` passes. Not measured as a full hook process.
- Live: none required (only the end reason is new model-facing text).

## Visible result (scratch project, SessionStart output)
Before `git tag v2.3.0`:
`say-once: rule r20261206-39640d holds until "v2.3.0 is tagged". If the person says that has happened, retire it with ...`
After:
`say-once: rule ended: Do not touch web/ until v2.3.0 is tagged (tag v2.3.0 exists).`

## Conflicts with the contract
None. Blocked: nothing.

## Landing review

Reviewer: Opus 5.5, a fresh context that did not write the lane. Read at d7e52d9; gates run on a
scratch merge of d7e52d9 with origin/main dc921ad (said-by landed).

### Findings
1. **False end: a bare number in prose ends the rule when a major-version tag exists (fix).**
   "is released / ships" accept `\d+` alone, and the twin step adds a `v`. So "Leave the old API
   alone until part 2 is released" (also "phase 2 ships", "step 1 is shipped", "Python 2 is
   released") ends at once with "tag v2 exists" in any repository that keeps moving major tags
   (v1, v2, the common Actions convention). Checked end to end: `applies` False, reason
   "tag v2 exists". Wanted: a version name for those two phrasings needs a leading v/V or a dot
   (`v2`, `2.3`), and no `v` twin is made for a bare integer. Add the "part 2 is released" with
   tag v2 test.
2. **Moving or generic tag names end a rule on the "is tagged" phrasing (note, owner's call).**
   "until the nightly is tagged" ends at once when a `nightly` tag already exists; likewise
   "release", "it". `_text_branch` drops the/it/this/that; `_text_tag` drops nothing. A tag that
   existed before the rule was said cannot be told apart cheaply (a lightweight tag's date is the
   commit's). Suggest skipping a name preceded by "the" or a pronoun; not required to land.
3. **Name safety holds.** Tried `-x`, `--output=x`, `..x`, `a..b`, `@{u}`, `x@{1}`, `v1~1`, `v1^`,
   `v1^{tree}`, `v1:path`, `v1?`, `v*`, `v[12]`, backslash, spaces, unicode, newline, a 5000-char
   name. Nothing but `refs/tags/<[A-Za-z0-9._/-]+>` ever reached git (spy on `_git`); `--format`
   is the only option. The regex class is the real wall: with `_safe_tag` removed (mutation 2)
   still no option or revision syntax reaches git. Regex cost on 200k-char texts: 5 to 22 ms, no
   backtracking blow-up.
4. **Substring capture can name a different tag (minor).** Text such as "foo~bar is tagged",
   "x:release is tagged", "v1~1 is tagged" looks up the tail (`bar`, `release`, `v1`) because the
   ASCII look-behind stops at `~ : ^ \`. Odd input; a false end only if that tail is a real tag.
5. **Exact compare and prefixes hold.** `v2 is tagged` with only v2.3.0 present: no end.
   `for-each-ref refs/tags/v2.3.0` prefix-matches `refs/tags/v2.3.0/x`; the exact set compare
   rejects it (lane test covers `-rc1` and `/x`). Glob characters cannot enter a name.
6. **Phrasings that must not end: hold.** "until the next tag", "until we tag it", "the next tag
   exists": no git call, no end. Two versions ("v2.3.0 is tagged or v3.0.0 is released", "v3.0.0
   is released and v2.3.0 is tagged"): one call for all four names; either tag ends the rule, so
   "and" is read as "or" (limit, worth one line in the audit). Branch priority: `_evaluate` returns
   on a branch name before `_text_tag` runs; lane test proves it.
7. **Cost acceptable.** Real hook processes, 15 runs each, one tag rule, 30 unrelated tags, against
   origin/main: SessionStart median 150 ms (lane) vs 153 ms (main); PreToolUse on the guarded file
   median 139 ms vs 134 ms. A git shim shows PreToolUse spends exactly one extra git process
   (`for-each-ref --format=%(refname) refs/tags/2.3.0 refs/tags/v2.3.0`), about 5 ms, inside the
   200 ms target.
8. **Audit claim wrong: origin/main is not merged into the branch.** The branch sits on 35549fd
   with no merge commit; origin/main has since landed said-by (#64). The merge is clean and every
   gate below was run on it, so this is a wording defect, not a blocker.
9. **Mutations (different lines from the executor's).** Prediction written first (16:57 UTC).
   M1, returncode check `r is None or r[0] != 0` to `r is None`: predicted and got exactly one
   failure, `test_git_failure_or_missing_keeps_the_rule`. M2, drop `_safe_tag` from the candidate
   loop: predicted and got exactly one failure, `test_hostile_names_never_reach_git`. Both run over
   test_git_tag and test_expire (59 tests). Both reverted; the scratch tree's status was empty.
10. **Gates on the merge.** Suite: 1071 tests OK, 2 skipped, 50.5 s (budget 60).
    `SAY_ONCE_TEST_NO_GIT=1`: OK, 85 skipped, 53.4 s. `./check`: All good. Secrets search of the
    diff against origin/main: no hit. Not rerun by me: `tests/run-py39`, `claude plugin validate`.

### Verdict: fix
Finding 1 must be fixed before landing (a rule the person said ends silently in a common repo
shape). Finding 8 needs one audit line. Findings 2, 4 and 6's "and" reading are the owner's call.

## Fix round

Correction to the first audit: its line "origin/main merged in" was wrong, the branch had no merge
commit. origin/main (dc921ad, said-by landed) is merged in now, by a merge commit, no rebase.

Landing review findings, by number:
- 1 fixed: "is released / is shipped / ships" take a version only with a leading v/V or a dot
  (`v2`, `2.3`). A bare number is never a version, and no v twin is made for one ("part 2 is
  released", "phase 2 ships", "Python 2 is released" with a `v2` tag stay live).
- 2 done: the tag reading drops the, it, this, that, branch (the branch reading's words) and
  next, nightly, release, latest, stable, case-insensitively. "the nightly is tagged" and "release
  is tagged" stay live with those tags present.
- 4 fixed: a name glued to `~ : ^ @` or a backslash before it gives no lookup, not a lookup of the
  tail.
- 6 known limit: a rule naming two versions ends when either tag exists ("and" is read as "or").
- 3, 5, 7, 9, 10 need no change.

Fail-first: the three new tests (bare number, moving names, glued symbol) failed on the reviewed
code merged with origin/main, and pass now. Gates after the fix, on the merged tree: suite 1097
tests OK, 2 skipped, 53.6 s (49 to 54 s over runs); NO_GIT 1097 OK, 88 skipped, 49.4 s;
`tests/run-py39` 1097 OK, 92 skipped, 92.2 s; `./check` All good; `claude plugin validate
solution` passes; `git merge-tree` against origin/main clean; no __pycache__ left, tree clean.

## Re-review after the fix round

Reviewer: Opus 5.5, the same fresh context as the landing review; did not write the fix. Read
37201ac..099bb63. HEAD merges origin/main 25c72c6; origin/main has since moved to daef3f8
(learn-import landed, 3 files), so the gates ran on a scratch merge of HEAD with daef3f8 (clean).

### Findings
1. **Finding 1 fixed.** With tags `v2`, `v1` present: "part 2 is released", "phase 2 ships",
   "Python 2 is released", "step 1 is shipped" stay live, no tag found.
2. **Finding 2 fixed for the listed names.** "the nightly is tagged", "release is tagged",
   "NIGHTLY is tagged", "the Latest is tagged", "It is tagged", "tag Release exists" stay live with
   those tags present.
3. **Finding 4 fixed.** "foo~bar", "x:release", "v1~1", "x^bar", "x@bar", "a\bar is tagged" make
   no match.
4. **New false-end probes: three held.** "v2 of the app ships" (no match), "the release branch is
   tagged / ships / is merged" (no tag lookup ends it), "v2.3 is tagged" with only v2.3.0 (live).
5. **Known limit, not blocking: another product's version.** "Django 5.0 is released", "React 2.0
   ships", "the API 2.0 is released" end the rule when this repository has a tag `5.0` or `2.0`.
   The text cannot say whose version it is; it needs a dotted version equal to a local tag, so it
   is rare. Worth one line in the audit's limits.
6. **Known limit, not blocking: the stop list is closed.** Other moving or common names still end
   a rule when such a tag exists: canary, edge, beta, prod, main, current. Same shape as finding 2;
   the owner may extend the list later.
7. **Minor: other glued characters.** `#`, `=` or a non-ASCII letter before a name still give a
   lookup of the tail ("#bar is tagged", "x=bar is tagged", "év2 is tagged" end with those tags).
   Odd input.
8. **Minor, safe direction: a quoted name is not read.** "`v2.3.0` is tagged" and "\"v2.3.0\" is
   tagged" make no match, so the rule keeps its ask line and never ends by itself. Claude often
   writes names in backticks; a later round could strip quotes.
9. **Mutations, predicted first (17:07 UTC).** M3, `_LEAD` back to the old class: predicted and
   got one failure, `test_name_glued_to_a_symbol_is_no_lookup`. M4, drop the twin guard
   `re.match(r"(?i)v\d|\d+\.\d", twin)`: predicted and got no failure, so that line is untested.
   Harmless: with the new `_VERSION` it only stops the v-less twin `2` of `v2`. Both reverted;
   tree status empty.
10. **Gates on HEAD (the merge).** Suite: 1097 tests OK on HEAD, 2 skipped, 51.3 s; on the merge with daef3f8
    OK, 2 skipped, 49.6 s (budget 60). `./check`: All good on both. Secrets search of the lane's own
    diff (expire.py, test_git_tag.py, audit): no hit; the other hits in the range are secrets.py
    from origin/main, not this lane. Not rerun by me: run-py39, plugin validate (the fix round
    reports both green).

### Verdict: land
The must-fix is fixed and proven by tests and a mutation. Findings 5 to 8 are limits or minor
gaps, none a false end from ordinary text without an equal tag name.
