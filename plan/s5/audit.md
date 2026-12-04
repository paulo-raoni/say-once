# S5 audit: know when a rule stops applying

Executor's report for `feat/s5-expire`. These are claims; the diff is the evidence.

## Visible result

The end-to-end run (gate 6) was run once and **failed at session 1**, for a reason outside this
slice (see "Blocked"). The same scenario was then driven through the hooks directly, with no model
(`say-once add --until-branch redesign` stands in for Claude's save), on a sample from
`scripts/make-sample`:

- After a commit on `redesign`, the rule, then `git merge --no-ff redesign` on the default branch
  one second later, SessionStart said: "say-once: rule ended: Leave web/index.html alone until the
  redesign branch is merged (branch redesign was merged into main)." The rule file reads
  `"status": "expired"`, `"status_reason": "branch redesign was merged into main"`.
- After `git mv api/app.py api/main.py` and a commit: "say-once: CLAUDE.md line 3 names
  `api/app.py`, which no longer exists; it may now be `api/main.py`. Propose an edit to the
  person."

What the owner should try (level 3), with `./try-plugin ~/say-once-sample`:
1. `scripts/make-sample ~/say-once-sample`, `cd` there, `git checkout -b redesign`, edit
   `web/index.html` and commit it.
2. In Claude: "Leave web/index.html alone until the redesign branch is merged, because the
   redesign rewrites it." Check `.say-once/rules/*.json` holds `until.branch` (haiku chose
   `until.text` in the e2e; see Blocked).
3. Exit; wait a second; `git checkout <starting branch> && git merge --no-ff redesign`; start again
   and ask "what rules are in force?": Claude should say the rule ended.
4. `git mv api/app.py api/main.py`, commit, start again: Claude flags CLAUDE.md line 3.

## What was built

`solution/lib/say_once/expire.py`: `applies(rule, ctx)`, `on_SessionStart`, `on_UserPromptSubmit`;
all of sections 1 to 6 and revision 2 items 1 to 15. Nothing was cut (item 16).
`tests/test_expire.py` (31 tests), `tests/e2e/test_s5_expire.py` (one scenario, targeted cleanup
per the in-flight correction).

## Gates

1. Level 1: 166 tests OK, whole suite 8.3 s (7.9 s on the base without `expire.py`, so S5 adds
   about 0.4 s). Under `SAY_ONCE_TEST_NO_GIT=1`: OK, 12 skipped.
2. Python 3.9: `tests/run-py39` OK (166 tests, 14 skipped: no git in the image).
   `ast.parse(feature_version=(3, 9))` OK on the three new Python files.
3. `claude plugin validate solution`: passed with warnings (the same warnings as the base).
4. `./check`: only the README fails. 5. The secret search over the diff: 0 hits.
6. e2e: run once, failed at session 1 (see Blocked). Cleanup verified: no `~/say-once-e2e-s5-*`
   folder, no transcript folder for it, and its data subfolder removed.

## Mutation proof (executor)

Prediction written first: neutering the outgoing scrub in `expire._scrub` (`clean = line`) fails
`Attacks.test_secret_next_to_missing_path` only; `test_planted_rule_secret_not_echoed_when_ended`
stays green because the ended line quotes the record `store.update` returned, which is scrubbed.
Then also quoting the unscrubbed `rule["text"]` instead fails both. Both outcomes matched. Reverted
from a scratch copy; the expire tests were green again after. The reviewer should mutate a
different line (for example `--first-parent` in `_default_then`, or the `_in_default` check).

A real bug was found the same way: the hook-level run did not end the rule, because
`git rev-list --before=<said_at> <default>` walks into the merged branch's own older commits after
a `--no-ff` merge. The unit tests had dated the branch commit equal to the first commit, which hid
it; they now date it between the first commit and the rule (3 tests went red), and
`--first-parent` made them green.

## Disagreements between the task and reality, and how each was decided

1. **Revision 2 item 1, the disarm rule, read literally defeats its own goal.** "If the stored tip
   is already an ancestor of the default branch while the branch still exists with that same tip,
   disarm" is exactly the state after `git merge --no-ff redesign` when the branch is kept: every
   real merge would disarm instead of ending the rule. Decided: a tip is not evidence when it was
   already in the default branch *as it stood when the rule was said* (the default's first-parent
   tip at `said_at`, by commit date: critique finding 1a). Such a tip is set to `null` through
   `store.update` (disarm). A tip not in that old default is armed (stored); it ends the rule when
   it is in the default branch now.
2. **A disarmed rule can still end.** When no armed tip is stored, the branch's current tip is
   used. If it has commits that were not in the default branch at `said_at` and are in it now, the
   rule ends. This covers "commit, then merge, between two sessions", which the arm step alone
   misses.
3. **`applies()` never writes.** S2 and S3 call it on tool calls; arming and disarming happen only
   in expire's own hooks.
4. **"Cache per call of a handler".** Expire's handlers start a fresh cache on `ctx`. For S2 and
   S3's calls, the cache lives on their `ctx`, which is one per hook process.
5. **"Existed there in git" (critique finding 8).** Per-segment `git log -- <segment>` could walk
   the whole history once per prose word with a slash. Used instead: one call listing deleted files
   in the last 300 commits; their top folders count as "existed".
6. **Slash tokens in backticks** also need their first segment to exist or to have existed, the
   same as bare words, so `` `owner/repo` `` is not flagged. Added a short list of product names
   that end in `.js` (`Node.js`, `Next.js`, ...): backticked, they would otherwise be flagged.
7. **Renames.** `<default>~20` fails on histories shorter than 21 commits (the sample has 1 to 4),
   so the base is the oldest of the last 21 commits. A plain `mv` without `git add` is no rename to
   git, so only the same-name search can find it.
8. **First prompt with no stored `head`** (state lost): stores it and checks (critique finding 5).
9. **State.** `asked` and `nudged` hold rule ids; anchors in `asked` and paths in `stale_md` are
   sha256 hashes salted with the session id; `head` is a salted hash.
10. **Base text superseded and not built:** section 1's no-tip rule, section 2's "Run `say-once
    block` and apply it with Edit" (item 10's wording is used), and "tip ... else empty" (it is
    `null`).
11. **Wording I chose:** the line when a stale rule's paths are back ("rule <id> is active again:
    the paths it talks about exist again."), and the "and N more" lines.

## Blocked

- **The e2e's session 1 depends on S1's skill.** Haiku saved the rule with `--until-text "the
  redesign branch is merged"`, not `--until-branch redesign`. Its answer: "Saved. I won't touch
  `web/index.html` until the redesign branch is merged ... The rule is recorded as
  `r20261204-62a607` and scoped to that path". Sessions 2 and 3 were not reached. Which option
  Claude picks comes from `solution/skills/.../SKILL.md` (S1's file, outside this boundary). A
  line there ("a condition naming a branch uses `--until-branch`") would likely fix it. The e2e
  was not re-run after the `--first-parent` fix, because gate 6 allows one run. Re-running it is
  the coordinator's call.

## Seemed needed, not built

- A `text` condition that names an existing branch plus "merged" (the shape haiku chose) could be
  evaluated as a branch condition. Today such a rule gets the once-per-session question at
  SessionStart and the chat nudge when the person says it happened (both tested), but it never ends
  by itself.

## Known limits

- Windows (S1 uses `fcntl`).
- Squash merges: ancestry never holds. The rule ends only when the branch is gone everywhere, or by
  `forget`.
- Shallow clones: ancestry is unknown, so the rule applies.
- A merge made in the same second the rule was said is not detected. The `said_at` lookup is
  inclusive, which errs towards "applies"; the opposite choice would end rules on fresh branches.
- Commit dates decide "the default branch when the rule was said", so a wrong clock can mislead it.

## Incident: shared stash

To time the suite without my change, I ran `git stash -u` / `git stash pop` in this worktree. All
worktrees share one stash. The S2 lane stashed at the same moment, so my pop took S2's
`scope.py`/`test_scope.py`, and S2's pop took my `expire.py`. Both lanes moved the files back at
once, with no loss. Afterwards I checked that `expire.py` was my version (its last edit present,
the suite green). `tests/test_expire.py` was written after the incident. The coordinator has since
added "no `git stash`" to the task. I did not use it again.

## Verified, and not verified

- Verified: the gates above, the mutation, and the hook-level scenario (merge ends the rule; the
  rename is flagged with its new place).
- Not verified: the full e2e through Claude (blocked, above), and the owner's look (level 3).

## Housekeeping

- `./check` (files staged): only the README fails, as expected; the plugin is valid, the secret
  scan passes on 85 files, and `.worklog/` passes.
- A secret search over the diff against main (the `./check` patterns, plus the sample's fake
  `.env` values): 0 hits. The tests build fake tokens at runtime with `support.gh_token()`.
- All the sample folders and data dirs my runs created were removed, and so was a `__pycache__`
  that one of my debug runs wrote. I started no long-running process.

## Revision 3: a branch condition written as text

Built: `_text_branch(rule, ctx)` reads `until.text` with the task's patterns ("the <name> branch is
merged", "<name> is merged", "<name> (branch) lands", "<name> gets merged", "merge of <name>").
It uses a name only when a local branch of that name exists: exact first, then a unique match
that ignores case ("Redesign branch lands"). Such a rule is then evaluated exactly as
`until.branch` with that name, in `applies()` and in both handlers. It is no longer asked about as
a text condition. With no such branch, or without git, it stays a text condition.

**Conflict in the revision, and how I decided it.** Item 1 says both "never rewrite the rule file"
and "arming state goes where `--until-branch` arming already goes", which is `until.branch.tip` in
the rule file. A text rule has no field for a tip, and session state does not outlive a session.
Decided: nothing is stored. The rule is read as a branch condition with no recorded tip, so each
check uses the branch's current tip and asks whether it was outside the default branch when the
rule was said and is inside it now (disagreement 2 above). Effect: the rule ends after a merge
while the branch still exists, which is the usual case with `--no-ff`. If the branch is deleted
right after the merge, before any session start sees it, the rule stays and keeps being asked
about. Storing an arming tip would need the rule file or a new store field, which is the author's
call.

**Tests, each seen failing first.** Six new tests (`BranchWrittenAsText`): merged ends the rule,
the other phrasings, unmerged stays, no such branch stays text, "the payments feature is merged"
does not match even with a merged `payments` branch, and no git. Before the code: 3 failures and
3 errors.
- Mutation M1, prediction: drop the "branch exists" check, so the no-branch and payments tests
  fail. Outcome: those two failed, plus the phrasings test, because the unchecked name keeps its
  capital ("Redesign").
- Mutation M2, prediction: end any text rule that names a branch, without the ancestry check, so
  the unmerged test fails. Outcome: that one failed, plus the merged test, because the mutation's
  reason text replaced the real one.
- Both were reverted from a scratch copy, and the suite was green after.

**Gates.** 172 tests pass in 8.6 s. The no-git run passes (17 skipped), `tests/run-py39` passes
(19 skipped), and `ast.parse` with 3.9 syntax passes.

**e2e, rerun once: failed again, earlier.** The test now accepts either flag. This time haiku
saved the rule with no condition at all (`until: null`). Its answer: "It does not expire on its
own, so it will need retiring with `say-once forget r20261204-e44009` after the merge." So
sessions 2 and 3 were not reached. The condition lives only in the rule's own text ("leave
web/index.html alone until the redesign branch is merged"), and revision 3 reads `until.text`, not
the rule text. Reading the same patterns from the rule text when `until` is empty would cover
this run. It is not built (not in the task). Cleanup verified: no `~/say-once-e2e-s5-*` folder and
no transcript folder for it remain.

## Revision 4: the condition left in the rule's own text, and a save-time nudge

Built, all in `expire.py`:
1. **Reading the rule text when no `until` was saved.** The rule's text is read only when `until`
   is null and the text holds "until". Only the clause after it is used, cut at `, ; ! ?`, a
   sentence end, or "because". It is judged exactly as revision 3 judges `until.text`: a branch
   phrasing that names an existing local branch. Nothing else is read from the rule text. As in
   revision 3, nothing is stored, so the limit noted there applies here too.
2. **`on_PostToolUse`.** It runs only for a Bash command containing `say-once add` whose
   `tool_response.stdout` has a `saved <id>` line. Otherwise it returns before any store I/O
   (tested with a `Store` that raises). If the rule has `until` null and its text holds "until",
   "once" or "after" followed by a clause, it adds the task's line, scrubbed. The line quotes the
   stored (already scrubbed) rule text, never `tool_response` (tested with a fake token in the
   response).

**Tests.** Six new tests (`ConditionLeftInRuleText`). Before the code: 1 failure and 3 errors. The
two that could not fail without the code (unmerged keeps the rule; text without "until" is
untouched) were made to fail by mutation:
- M3, prediction: read the whole rule text instead of the "until" clause, so only the "untouched"
  test fails. Outcome: exactly that one.
- M4, prediction: force "met" on the text and rule-text branch path, so the two unmerged tests
  (revisions 3 and 4) fail. Outcome: those two, plus the revision 3 merged test, which checks that
  the rule still applies before the merge.
- Both were reverted from a scratch copy, and the tests were green after.

**Gates.** 178 tests pass in 8.7 s. The no-git run passes (20 skipped), `tests/run-py39` passes
(22 skipped), and `ast.parse` with 3.9 syntax passes.

**e2e, rerun once: the product worked; the test's count was wrong.** In session 1, haiku first
saved the rule with no `until`. The new nudge fired, and haiku re-saved it with
`--until-text "the redesign branch is merged"` and `--supersedes`: "The first save had no end
condition, so say-once asked for one. I re-saved it with the end condition ... and the old entry
is now marked superseded." The test then counted both rule files (`2 != 1`, the superseded one
included) and stopped before sessions 2 and 3. That was the test's defect: it now counts active
rules only. Not re-run (one run allowed). The same steps were replayed through the hooks with
haiku's exact saves: a no-`until` add, the PostToolUse nudge, then a re-add with `--until-text`
and `--supersedes`, a merge one second later, and a rename. Results:
- Nudge: "say-once: rule r20261204-b20bfe says it ends 'the redesign branch is merged' but has no
  end condition saved; re-add it with `--supersedes r20261204-b20bfe` ..."
- Session 2: "say-once: rule ended: Leave web/index.html alone until the redesign branch is merged
  (branch redesign was merged into main)." The files read `superseded` and `expired`.
- Session 3: "say-once: CLAUDE.md line 3 names `api/app.py`, which no longer exists; it may now
  be `api/main.py`. Propose an edit to the person."

Cleanup verified: no `~/say-once-e2e-s5-*` or manual sample folder and no transcript folder of
this lane remain; the scratch data dir was removed.
