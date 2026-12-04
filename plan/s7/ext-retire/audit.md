# Audit: ext-retire (S7d)

Model: executor on Sonnet 5.5 (claude-sonnet-5-5). No live `claude -p` run was made, so no live model to report.

## What was built (TASK.md with Revision 1)
- `solution/lib/say_once/usage.py` (new): `usage.json` in the data folder, locked like `state._locked`
  (it reuses `state._locked/_load/_save`), atomic, capped at 64 KiB (inactive rule ids go first, then the
  oldest sessions, then the oldest rules). Schema: `{v, sessions:[[stamp, sid-hash12]], rules:{id:{last,n}}, nudged, nudged_ids}`.
  Constants at the top. `record`, `record_session` (skips "unknown", once per session id), `unused`, `due_nudge`, `nudge_text`.
- One-line calls: `scope.py` `_mark_shown` (`usage.record` when the mark reads back; covers shown and first-write refusal),
  `failures.py` `on_PreToolUse` (`usage.record` just before the deny). Plus the `usage` import in each.
- `tidy.py`: new `on_SessionStart` (counts the session, builds the nudge) and the `usage` import. No tidy CLI section (Revision 1.1).
- `tests/test_retire.py`: 18 tests. Candidates: scoped, active, not block, no strikes. Fails-only lessons, project-wide rules never listed.
- Not touched: `main.py`, `guard.py`, `backstop.py`, `README.md`, `expire.py`, `enforce.py`, `TASK.md`. No other file needed.
- Conflicts with CLAUDE.md: none found. Not done (optional in Revision 1.4): recording where a lesson covers a failure.

## Gates
1. Fast suite: 489 tests OK, 17 s; `test_retire.py` alone 0.11 s (lane adds under 1.5 s).
2. No-git run (`SAY_ONCE_TEST_NO_GIT=1`): 489 OK (skipped 31).
3. `tests/run-py39`: 489 OK (skipped 33).
4. `claude plugin validate solution`: passed with warnings (the standard note only).
5. `./check`: only the README FAIL; secret scan PASS.
6. Secret search over the staged diff: hits are only identifiers (`secrets.scrub`, the word "secret" in docs/tests); no value.
7. Each test imports `usage`, which did not exist before, so all fail without the code. The listed cases are in `Listing`/`Nudge`/`Log`.
8. Mutation. Prediction written first: removing `usage.record` in `scope._mark_shown` fails `test_rule_acted_on_is_not_listed`
   and `test_log_holds_no_rule_text`; everything else stays green, including the scoped-lesson test (the failures call site).
   Result: exactly those two failed (one error, one failure), 16 passed. Reverted; `git diff` shows only the intended lines.
   Finding: `test_rule_acted_on_long_ago_is_listed_again` does not depend on the record call (it never records), by design.
9. Merged-tree suite: see below.
10. SessionStart cost with 200 rules (in-process, no interpreter start): 5.9 ms on the nudging session, 0.2 ms when not due, 0 without data folder (limit 20 ms).

## Visible result (script: replayable; paths shortened)
Two scoped rules saved with the CLI, `said_at` set back 20 days by hand, 9 SessionStart hook calls with distinct ids,
one PreToolUse Read in rule A's scope, then the 10th SessionStart. (The nudge fires at the first session where the
10-session test holds, so rule A's use is recorded before the 10th, not after an 11th; the output lists only rule B.)

```
--- PreToolUse: Claude reads api/app.py (rule A comes up)
...additionalContext: "say-once: the rule for `api/**`: Every API handler validates input with validate_payload (...id r20261204-9c1d4f)."
--- 10th SessionStart (the say-once preamble is cut; this is the added part)
say-once: 1 rule never came up in the last 10 sessions (use is counted on this machine only). Ask the person whether to retire it. A rule for files that are rarely touched may still be worth keeping.
- r20261204-47d002 (20 days old): Migrations are reviewed by the data team before merging. To retire: say-once forget r20261204-47d002 --why "never came up in 10 sessions"
--- usage.json
{"nudged": "...", "nudged_ids": "b91411eb6e35", "rules": {"r20261204-9c1d4f": {"last": "...", "n": 1}}, "sessions": [[stamp, hash] x 10], "v": 1}
```
Only ids, hashes, stamps and counts are in the log. Not confirmed here: behavior in a real Claude Code session.

## Landing review

Verdict: **land**.

Reviewer: a fresh context that did not write this lane, on Opus 5.5 (claude-opus-5-5). Live run on
Sonnet 5.5 (claude-sonnet-5-5). Read TASK.md with Revision 1, the critique and the diff
a48d52e..9317e88; did not rely on the audit's claims.

### Correctness (hook-level probes, 22 of 22 pass on the branch and again on the tree merged with main)
- Never listed, over 12+ sessions at 20 days: a rule shown by a Read in scope, a rule shown by a
  keyword in a prompt, a rule whose first write was refused (deny seen), a block-mode rule, a struck
  rule, a project-wide rule, a fails-only lesson, a scoped lesson that refused `npm test` (deny seen),
  and a rule acted on one day before 20 sessions over 10 days.
- Truly unused: 13 days old with 12 sessions is not listed; 14 days old is not listed at sessions
  1-9 and is listed at the 10th; 30 days old with 9 sessions is not listed; 10 sessions before the
  rule was saved plus 9 after do not list it, the 10th after does.
- Nudge: the same set over 30 days (60 sessions) gives exactly one nudge. A new unused rule three
  hours later gives nothing in days 1-6 and one nudge after day 7 naming both rules.
- "unknown": 15 SessionStarts with that id write no usage.json; through the real dispatcher a
  non-UUID session id writes none either.
- No data folder: 12 SessionStarts and a PreToolUse through `say-once hook` without
  `CLAUDE_PLUGIN_DATA` give no nudge and no usage.json anywhere.
- Lock: 24 PreToolUse and 24 SessionStart hook processes at once leave valid JSON with all 24 rules
  and 24 sessions; 8 processes x 50 `usage.record` calls leave every count at exactly 50.
- Cap: a log with 3000 inactive ids newer than the live ones plus 300 sessions is cut to 13 KB with
  every live id kept and no inactive id left, the retired one included.
- SessionStart cost with 200 rules, in-process: 5.7 ms on the nudging session, 0.2 ms after.

### Secrets
- usage.json holds only `v`, session stamps with 12-hex hashes, rule ids with stamp and count, and
  the nudge stamp and hash: no rule text, path or value (checked on every probe's file).
- Scrub: a rule saved with a value built at runtime, then that value put in `.env` as
  `STAGING_PASSWORD`, shows in the nudge as `... staging password [secret] and never prod`. The
  value is in neither the nudge nor usage.json. Scrub runs before the text is cut.

### Noise
- A judge's short session cannot see the nudge: it needs 10 counted sessions of this project on this
  machine and a rule at least 14 days old. The wording is plain ("Ask the person whether to retire
  it. A rule for files that are rarely touched may still be worth keeping."), and in the live run
  Sonnet asked and changed nothing.

### Visible
Reviewer's replay of the demo (two scoped rules back-dated 20 days, 9 SessionStarts, a Read in rule
A's scope, the 10th SessionStart, then an 11th):
```
--- PreToolUse: Read api/app.py (rule A comes up)
say-once: the rule for `api/**`: Every API handler validates input with validate_payload (why: bad input crashed prod; the person (...), 2026-11-14; id r20261204-fd1c22).
--- 10th SessionStart: the say-once retire part
say-once: 1 rule never came up in the last 10 sessions (use is counted on this machine only). Ask the person whether to retire it. A rule for files that are rarely touched may still be worth keeping.
- r20261204-86bb9c (20 days old): Migrations are reviewed by the data team before merging. To retire: say-once forget r20261204-86bb9c --why "never came up in 10 sessions"
--- 11th SessionStart (same set, within 7 days): nudge again?
0
```
Live: a throwaway git project under /tmp, `.claude/settings.local.json` with `claudeMdExcludes` over
~/.claude, the same two rules, 9 SessionStarts and the Read prepared in its data folder, then one
`claude -p --model sonnet --setting-sources project,local --plugin-dir <worktree>/solution` with
try-plugin's environment, asking "What does say-once suggest?". Sonnet 5.5 quoted the nudge line for
the migrations rule verbatim, said retiring is a question for the person, leaned to keep it, and
changed nothing. usage.json then held 10 sessions and the nudge stamp. It also remarked that the id
carries today's date while the rule is "20 days old": an artefact of back-dating by hand, which a
video should avoid or explain. The project, its transcript folder and its data folder were removed;
no `claude -p` is left running.

### Mutation (a different line from the executor's)
Prediction, written first: dropping `not store_mod.is_global(rule) and` from `usage.candidate`
fails exactly `test_project_wide_rule_is_never_listed` and `test_fails_only_lesson_is_never_listed`;
the other 487 stay green. Result: exactly those two failed (489 run). Reverted; `git diff` empty.

### Gates
- Suite: 489 OK in 17.35 s; base a48d52e's tests in a plain copy 17.13 s; `test_retire.py` alone
  0.11 s. Well inside +1.5 s.
- No-git run: 489 OK (skipped 31). `tests/run-py39`: 489 OK (skipped 33).
- `claude plugin validate solution`: passed with warnings (the standard note).
- `./check`: only the README FAIL; secret scan PASS.
- Secret search over the added lines: only identifiers and a marker sentence; no value.
- Merged tree: main has moved to fa013d1 (secrets-backstop landed). merge-tree is clean; a throwaway
  commit-tree checked out detached in scratch ran 524 OK in 18.4 s, no-git OK; the demo and all 22
  probes pass there too, the nudge sitting beside backstop's SessionStart work. Removed afterwards.
- merge-tree against docs/readme: clean. fix/secrets-backstop no longer exists as a branch; it is in
  main and covered by the merged tree above.

### Findings (none blocks landing)
1. Cap by one byte: `_size` measures `json.dumps` without the newline `state._save` adds, so the file
   can reach 65537 bytes. Harmless; a fix is `MAX_BYTES - 1` or counting the newline.
2. Once a set has been nudged, the same set never nudges again, even after it changed and came back.
   That fits "keep it" (critique finding 7) but means a declined rule is never raised a second time.
3. The demo fires at the 10th session, not the 11th as Revision 1.7 wrote; the executor said so, and
   it follows the "at least 10 sessions" rule.
4. Back-dated `said_at` makes the id's date disagree with the shown age; a live model noticed it.
   Demo-only.
