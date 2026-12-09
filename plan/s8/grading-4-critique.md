# Critique of the three grading-4 task files

Critic: Opus 5.5 (claude-opus-5-5), a context that wrote neither the triage nor the tasks. Main at
884a2fc, 2026-12-07. Read: `plan/s8/grading-4-triage.md`, the three `TASK.md` files, ADR 0009,
grading-3 triage item 6, `plan/status.md` (grading-4 decision line), and the code they name
(`scope.py`, `remember.py`, `store.py`, `tidy.py`, `cli.py`, `secrets.py`, `main.py`, `common.py`,
`enforce.py`) and the tests that pin it. Claims were checked by reading the code and by running
`tidy.same` and `secrets.own_text()` in a throwaway Python process; no code, test or plan file was
changed, no Claude Code run.

## Verdicts

| Task | Verdict |
|---|---|
| A `refusal-wording` | **accept with changes** |
| B `seen-and-dupes` | **accept with changes** (part 1 needs its mechanism corrected; part 2 is sound) |
| C `keyword-help` | **rework** (names the wrong file; as written it is not file-disjoint with B) |

Disjointness after the corrections below: A = `scope.py`, `tests/test_scope.py`,
`tests/test_enforce.py`; B = `remember.py`, `store.py`, `tidy.py`, `docs/how-it-works.md`, one new
test file; C = `cli.py`, one new test file. No file is shared.

## Claims checked

| Claim | True? |
|---|---|
| `scope.refusal_line` at `scope.py:579-581`, tail "Retry if your change follows it." | Yes. |
| Pinned by `tests/test_scope.py:182` (exact tail) and head by `tests/test_hardening_2.py:302` | Yes. No other test, README, docs or solution file quotes the tail (only plan/ history). |
| "Shown" marks: `scope.SHOWN = "shown"`, kept with `state.add_item/has_item` in the per-session file | Yes (`scope.py:33`, `457-460`, `588-599`). remember.py can set the mark with `state.add_item(ctx, "shown", id)` without touching or importing scope.py. |
| The mark is cleared on compaction | Yes: `remember.COMPACT_RESETS = ("shown", "refused", "fails_refused")`, reset in `remember.on_SessionStart` when `source == "compact"` (`remember.py:141`, `536-539`). |
| "The save is seen by the save watcher in remember.py" | **Half true.** `remember.on_PostToolUse` (`remember.py:613-619`) only checks the command and clears `pending`; it never reads the rule id from `tool_response`. Only the failure path (`on_PostToolUseFailure`, `remember.py:625-645`) parses `saved r<id>` and checks `source.session_id`. The success path must be written, not reused. |
| Scopes compared in `store.overlapping` (`store.py:622-637`) and `tidy._scope_key` (`tidy.py:131-134`), raw strings | Yes. The overlap list `add` prints is in `remember.cmd_add` (`remember.py:364-370`), calling `store.overlapping`. Nothing in `cli.py`. |
| `scope.normalize_pattern(pattern, root=None)` | Yes (`scope.py:96-103`): `src/` becomes `src/**`; `src` becomes `src/**` only if the folder exists under `root`. |
| `add`'s help lives in `cli.py` (task C) | **False.** Every `add` help string is in `remember.cmd_add` (`remember.py:230-252`). `cli.py` (32 lines) holds only `Parser` and the `--by` hint. |
| The grader's B13 pair is `near` | Yes: `tidy.same` gives `near`, Jaccard 0.8. |

## A `refusal-wording`: accept with changes

1. **Keep the condition, and fit writes as well as commands.** The refusal is also the first Edit
   or Write in a folder (`scope.on_PreToolUse`, `kind == "write"` covers both). A tail that says
   only "not a block, make the call again" invites a blind retry and empties the refusal of its
   purpose (ADR 0009: one round trip so the rule is read before the first act). Replace the task's
   first bullet's wording guidance with this exact tail, every word of which is already in
   `secrets.own_text()` (checked):
   `"This is a reminder, not a block: if your call follows the rule, make it again and it goes through."`
   The full line becomes `say-once: before this, the rule for `%s`: %s. This is a reminder, not a
   block: if your call follows the rule, make it again and it goes through.`
2. **own_text moves with this string.** `refusal_line`'s template is a string constant inside a
   function, so `secrets.own_text()` reads it. Words not already in own_text would let a short
   `.env` value equal to them through the output scrub (`secrets.output_env_values`). Add to the
   task: "Use only words already in `secrets.own_text()`; show the check in the audit." The tail in
   finding 1 passes. ("one-time" does not: it is not in own_text; the triage's wording uses it.)
3. **One more test to update, or it goes hollow:** `tests/test_enforce.py:164`
   `self.assertNotIn("Retry", reason)` checks that a block's reason is not the first-use refusal.
   With "Retry" gone it passes whatever the block says. Change it to
   `self.assertNotIn("not a block", reason)` (same strength, new text). Add `tests/test_enforce.py`
   to the task's files.
4. **Owner rulings: not weakened** with finding 1's tail. ADR 0009 says "Every refusal gives the
   rule and its why; the retry goes through": unchanged and now stated. Grading-3 item 6 (the
   recommended `npm test` refused once; owner: leave it) is untouched: `scope.recommends` and the
   refusal path do not change. Report it to the owner in one line, as the triage says.
5. **Exit is checkable** as written. Add: use the grader's rule text (it does not recommend
   `npm test`, so the first call is refused, not allowed), and run the retry with the same
   `session_id` and data dir. `plan/look-windows.md` (untracked, main checkout only) quotes the old
   tail; the planning session updates it after A lands, not the executor.

## B `seen-and-dupes`: accept with changes

Part 1, duplicates across scope spellings:

6. **`store.py` cannot import `scope`.** `scope.py` imports `store` at the top, so any import of
   scope from store (lazy or not) is a new cycle `(scope, store)`, and
   `tests/test_s8_cli_and_cycles.py` fails on any cycle not in `KEPT_CYCLES`; adding it there would
   loosen that test. Replace "Normalise paths with `scope.normalize_pattern(p, root)`" with: "Add one
   public helper in `store.py`, e.g. `scope_path_key(p)`: backslashes to `/`, leading `./` and
   doubled `/` removed, then a trailing `/` or `/**` dropped, so `src`, `src/`, `./src` and `src/**`
   all give `src`. Use it in `store.overlapping` and in `tidy._scope_key`. Do not import scope from
   store." No `root` is needed once `/**` is dropped, and the result matches what
   `normalize_pattern` then trimming gives. (A private name used across modules is also refused by
   the same test's `KEPT_PRIVATE`; hence public.)
7. **Exit (ii) cannot be printed by `add` itself.** `cmd_add` is in `remember.py`; calling
   `tidy.same` from there needs `remember -> tidy`, and tidy imports remember at the top: another
   new cycle. And widening `tidy.compare` (used by the `tidy` report) breaks
   `tests/test_tidy.py:103-106` `test_other_scope_is_not_compared`, which pins that the report does
   not compare across scopes: changing it would loosen an existing test (owner). Correction: put the
   cross-scope check in `tidy.new_rule_hits` only (the PostToolUse hook that runs right after every
   `say-once add` and whose lines reach Claude): for an active rule with a **different** scope key,
   report `exact` or `near` from `tidy.same`, never `contradiction`, worded so the different scope
   is plain, e.g. "say-once: rule %s may say the same as %s %s, saved with another scope: if so,
   merge them into one rule: ...". Leave `compare` and `report` as they are except for the key.
8. **Rewrite exit (ii)** to the grader's real pair and the real channel: "`say-once hook
   PostToolUse` for the `say-once add --path src/` of "No default exports in this repo; use named
   exports only", after "Use named exports, no default exports" saved with `--keyword export`,
   gives context naming the older rule's id as possibly the same." The task's "same text" makes it
   an `exact` case and never tests `near`, which is what the grader hit.
9. Exit (i) stands: `add --path src` after the same text with `--path src/` prints the older rule
   under "Active rules with an overlapping scope", and `say-once tidy` prints it under "Duplicate
   rules". Add the converse to the tests: `src` vs `src/*` and `src` vs `srcx` stay apart.

Part 2, no refusal in the saving session:

10. **Write the success path; do not assume it exists** (see "Claims checked"). In
    `remember.on_PostToolUse`, after `is_save_command`: read `tool_response["stdout"]` (or a string
    response, as `tidy._saved_id` does), take every `^saved (r\d{8}-[0-9a-f]{6})$` line, and for each
    id whose rule is in the store, active, with `source.session_id == ctx.session_id` and the session
    not `"unknown"`, call `state.add_item(ctx, "shown", id)`. Same in `on_PostToolUseFailure` with the
    id it already proves. Use the literal key `"shown"`, the one `COMPACT_RESETS` already names; no
    new key, no import of scope, no `usage.record` (a save is not the rule coming up; the
    "never comes up" nudge must not count it).
11. **Can a rule now go never shown? Not through compaction.** The mark the save sets is the same
    `shown` mark `COMPACT_RESETS` clears, so after a compaction (however much later) the first
    in-scope write is refused once again, as today. This holds only if finding 10's key is used;
    make it a test: save, PostToolUse with `saved r<id>`, SessionStart `{"source": "compact"}`,
    then PreToolUse Edit in scope is denied once. Remaining paths, both already true today for any
    shown mark and not made worse: a subagent sharing the session id (a save there marks the parent
    too, as a subagent's Read already does), and the 500-item state cap (fails toward refusing).
    A save whose output is hidden (`| head -0`) leaves the rule unmarked, so it is refused: the safe
    side.
12. **Consequence to state in the task:** `enforce._in_context` (`enforce.py:578-580`) counts a
    break as a strike only for a rule that was shown. After this part, a check-backed rule broken
    in the saving session right after the save gets a strike instead of a refusal. That follows
    from "Claude was just told the rule", but name it and test it (one strike, not a block), so the
    reviewer sees it was meant.
13. **Exit (iii) tests**, made to fail first: same session denied before the change and silent
    after; another session id (rule saved with `CLAUDE_CODE_SESSION_ID` of another session) still
    denied once; a non-save command whose stdout holds `saved r<id>` marks nothing; finding 11's
    compaction test.
14. **ADR 0009 and docs.** ADR 0009 lists reading or searching as how a rule becomes shown; a save
    is a new way. The ADR line is the planning session's to add (decision documents are not the
    executor's), next to the status.md entry. `docs/how-it-works.md:79-83` describes when a refusal
    happens: add `docs/how-it-works.md` to B's files for one sentence ("a rule Claude saves in this
    session counts as shown"). Status.md records this part as decided by the planning session, not
    in the owner's own words; it stays its own commit, as the task says.

Files line for B: `remember.py`, `store.py`, `tidy.py`, `docs/how-it-works.md`, one new test file.
Not `scope.py`, `cli.py`, `guard.py`, `enforce.py`. B does not need `cli.py`.

## C `keyword-help`: rework

15. **Wrong file.** `add`'s options and help are in `remember.cmd_add` (`remember.py:233-252`),
    not `cli.py`. Editing them there collides with B (`remember.py`). Two ways out; pick one in the
    task:
    - **(preferred, parallel):** stay in `cli.py`, following the `--by` precedent
      (`cli.py:10-12, 29-30`): a module-level tuple of words, e.g. `_ADD_SCOPE_NOTE`, joined at run
      time, and in `Parser.__init__`, when `prog == "say-once add"` and no epilog was given, set it
      as the epilog. `say-once add --help` then ends with the two sentences. Files: `cli.py`, one
      new test file. Disjoint from A and B.
    - **(sequenced):** run C after B lands, editing the `--keyword` help in `remember.py` with the
      same tuple-of-words form.
16. **own_text would grow with a plain string.** `secrets.own_text()` collects every string
    constant of a loaded module (module level and inside functions), and `cli.py` is loaded by
    every command. "message", "convention", "zone", "money", "brings", "units", "naming", "cents"
    are not in own_text today (checked), so a plain help string would let a short `.env` value equal
    to any of them through `output_env_values`. A tuple of words is skipped (`_module_strings` keeps
    only `str` values). Add to the task: "The sentences are a tuple of words joined at run time;
    the test asserts no `own_text()` entry contains them, as
    `tests/test_s8_skill_scope.py:38-58` does for the `--by` hint."
17. **The scrubber question:** help text cannot trip it. argparse writes `--help` straight to
    stdout; it never passes through `remember.say` or `secrets.scrub`. The only interaction is
    finding 16.
18. **Match SKILL.md word for word**, not the task's paraphrase ("a time zone, money, ids": SKILL
    has no "ids"). SKILL.md lines 34-37: data conventions "(time zones such as UTC, units, money in
    cents, naming)" and "A `--keyword` brings the rule back only when that exact word is in the
    person's message, so a convention gets no keyword." Use those two sentences (drop the
    backticks if argparse output reads badly; keep the words).
19. **Exit:** checkable. The test normalises whitespace (argparse rewraps an epilog) and asserts
    both sentences in `say-once add --help`, and that `say-once supersede --help` does not carry
    them. Made to fail first.

## What only a live run can show

Whether Sonnet runs the suite after A's wording, and whether models stop choosing keywords after
C. Neither is a gate for these slices.
