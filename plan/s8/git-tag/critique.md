# Critique of plan/s8/git-tag/TASK.md

Critic: Opus 5.5, a fresh context that did not write the task. Read against main at 3e50383.

## Verdict: accept with changes

The diagnosis is right and the boundary holds: one owned module (`expire.py`) plus new tests,
file-disjoint from the three running lanes. Two specified behaviours are wrong (finding 1, the
"no ask when the tag is absent" line, and finding 2, "no git" is not what the task's test toggle
means), and the safety rule and the phrasing set need tightening. Fix these in the task before
dispatch.

## Claims checked and true

- `_evaluate` (expire.py 399-431) handles date, path_exists, path_absent and branch. The text case
  runs only through `_text_branch` (364-390, `TEXT_BRANCH` 52-56). `_refs` (132-147) lists only
  `refs/heads` and `refs/remotes/origin`, so tags are never seen. `_ask_text` (577-597) skips a
  rule only when `_text_branch` returns a name. `_condition_text` (355-361) reads the words after
  "until" from the rule's text when `until` is None. All as the task and triage say.
- Budget: `_git`, through `_git_run`, is cached per ctx and capped by `GIT_BUDGET = 2.0` s shared
  per hook, with each call at most `GIT_TIMEOUT = 3.0`. It runs through `gitrun.run(...,
  confined=True)`. "Its existing time budget" means `_git(ctx, ...)`. Not `_git_alone`.
- End report: `on_SessionStart` → `_end_rules` → `_evaluate`. A met text condition is stored as
  expired with the reason and printed as `say-once: rule ended: ... (<reason>).` Nothing extra
  needs building for "the next SessionStart reports it ended". `on_UserPromptSubmit` runs
  `_end_rules` only when HEAD's hash changes, and `git tag` does not change it. So mid-session the
  end line waits for the next SessionStart or the next commit. That is acceptable, but the audit
  should say it.
- Injection stops without touching scope.py: `scope.applies` (scope.py 405-408), `enforce` (78)
  and `failures._applies` (559-561) all call `expire.applies` → `_evaluate`. True.
- File-disjoint: `fix/s8-secret-nested` touches secrets.py and a new test. `feat/s8-learn-import`
  touches failures.py, scope.py, test_s8_decisions.py and a new test; its scope.py change is in
  `recommends`, not `applies`. `feat/s8-said-by` touches remember.py, SKILL.md and a new test.
  None touches expire.py or test_expire.py. True.
- Existing ask-line assertions (`grep "holds until" tests/`): test_blind_b.py 112 ("the redesign
  PR #42 is merged"), test_expire.py 257 ("the redesign branch is merged") and 410 ("launch N is
  over"). No phrasing here names a tag or a version, so none should change, provided finding 1's
  narrowing is applied.

## Findings

1. **"Tag absent → `_ask_text` does not ask (as for a branch)" is not how the branch case works,
   and it is a regression.** `_text_branch` returns a name only when that local branch *exists*
   (expire.py 378-389). A text naming a branch that does not exist still gets the ask line. With
   the task as written, any text matching a tag phrasing loses its ask line for good. That
   includes a tag made in another repository, one pushed by CI and never fetched (`refs/tags` is
   local only), and a typo. Such a rule then never ends and nobody is asked. Worse, the task's
   own phrasing "until `<ver>` ships" with an unconstrained name matches "the redesign ships"
   (test_expire.py 429): "redesign" would lose its ask whenever git is present.
   **Change:** keep the ask line when the tag is absent. `_ask_text` skips only a rule whose tag
   exists, which by then has ended anyway. So `_ask_text` needs no tag code at all, or at most a
   test proving the ask still appears for an absent tag. Replace the "does not ask" bullet and add
   that test.

2. **"no git (SAY_ONCE_TEST_NO_GIT) keeps today's ask" mixes two things.** In tests/support.py:25,
   `SAY_ONCE_TEST_NO_GIT=1` makes every test project a bare folder with no `.git`. It does not
   remove the git binary. Checked: `git rev-parse -q --verify refs/tags/x` exits 1 when the tag is
   absent and 128 outside a repository. `gitrun.run` returns None only when git is missing or times
   out. **Change:** state that the result counts as "tag exists" only on returncode 0 with a SHA on
   stdout. Every other outcome (1, 128, None, budget spent) leaves the rule live with today's ask.
   This is automatic once finding 1 is applied. Say that tag-creating tests must skip under
   `SAY_ONCE_TEST_NO_GIT=1`, or build their own repository. Name which, so the NO_GIT gate is not
   met by tests that skip silently, and report the skip count in the audit.

3. **Name safety: say which check, and prefer a ref-only git command.** `rev-parse --verify` takes
   revision syntax. `refs/tags/v1^{tree}`, `refs/tags/v1:path`, `refs/tags/a..b` and `@{...}` are
   parsed as revisions, not tag names. `a..b` gave exit 1 here, but the meaning is not "tag
   absent". The prefix `refs/tags/` already stops `--output=x` from being read as an option, so the
   real risk is revision syntax and `..`. **Change:** require the existing `_usable_name` (expire.py
   251-253): `[A-Za-z0-9._/-]+`, no leading `-`, no `..`, no secret marker. Also reject a trailing
   `.lock`, a trailing `/` or `.`, and `//`. Use `git show-ref --verify --quiet refs/tags/<name>`,
   or `for-each-ref` with an exact compare, instead of `rev-parse`, so only a real tag ref can
   match. The hostile-name test should assert that git is never called (mock `_git` and count),
   not only that the rule stays.

4. **Bound the phrasings to tags and versions.** Taken from `TEXT_BRANCH`'s `_NAME`, "`<name>` is
   released" and "`<name>` ships" catch ordinary nouns ("the redesign ships", "the feature is
   released"). That costs a git call per hook (finding 5) and, without finding 1, hides asks.
   **Change:** "is/has been tagged" and "tag X exists/is created/is pushed" may take any safe
   name. "is released" and "ships" need a version-like name: an optional `v` or `V`, then a digit,
   e.g. `(?i)v?\d+(?:\.\d+)*(?:[-+][\w.]+)?`. The text comes from `until.text`, or from the clause
   after "until" in the rule text, which `_condition_text` already strips. So no pattern should
   require the word "until". Fix the task's "until `<ver>` is released" wording to match. Add a
   negative test: "the redesign ships" makes no tag lookup and keeps its ask.

5. **Cost per hook: this is not only a SessionStart cost.** `enforce`, `scope` and `failures` call
   `expire.applies` on every tool call they handle. So each active tag-phrased rule adds one git
   process to every PreToolUse hook. A branch-phrased text rule already adds one `for-each-ref`
   call this way. **Change:** go through the cached `_git` so rules naming the same tag share one
   call. Look up the tag only after the phrase matched and the name passed the safety check. In
   the audit, report the measured time of one PreToolUse hook with one tag rule, against the
   `tests/test_s8_perf.py` budgets. If `v2.3.0` is absent but the tag is `2.3.0`, or the reverse
   (a common split), look up both in one `for-each-ref refs/tags/<a> refs/tags/<b>` call. Or the
   task states that only the exact name is tried and lists that as a limit.

6. **Order inside `_evaluate`'s text branch.** When `_text_branch` finds a name, `_evaluate`
   returns at once (expire.py 424-429), so the tag check would never run for that text. That is
   fine, but the task should say the branch reading keeps priority and the tag check runs only when
   no branch matched. Then a test of "release/2.3 is merged" with an existing branch stays as it is.

7. **own_text / module-load effect: minor, say so.** `secrets.own_text` collects the plain string
   constants of loaded say_once modules (secrets.py 616-626). Regex-like strings are left out, but
   new non-regex literals are collected: the end reason ("tag %s exists") and any word list such
   as ("tagged", "released"). A `.env` value equal to one of those words would then be filtered
   out of the output scrub. The risk is negligible for a reason string. **Change:** keep the new
   words inside regex patterns, not in bare word sets, and add no new top-level import to
   expire.py (the comments in common.py 40/51 and guard.py 156 warn about load-order effects).

8. **py39.** Nothing here needs features newer than 3.9. Remind the executor to avoid `match`,
   `X | Y` annotations and `str.removeprefix` misuse in older forms. The `tests/run-py39` gate
   already covers this. No change, noted only.

9. **Mutation prediction is under-specified.** "Make `_text_tag` never match" should fail the
   phrasing tests and the tag-created-ends tests. It should leave the hostile-name, the absent-tag
   ask (finding 1) and the NO_GIT tests green. **Change:** write that prediction into the task, so
   the executor's prediction can be compared to the reviewer's. The reviewer should then mutate a
   different line (C-32): the returncode check, or the safe-name guard.
