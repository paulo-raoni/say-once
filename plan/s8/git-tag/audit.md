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
