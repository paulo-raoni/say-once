# skill-scope audit

SKILL.md (existing unscoped line, extended): "...formatting, how tests run, and data conventions (time
zones such as UTC, units, money in cents, naming). A `--keyword` brings the rule back only when that
exact word is in the person's message, so a convention gets no keyword."

Error, `say-once add --by <wrong>` only (supersede untouched, value never echoed):
`say-once add: a bad value for --by; --by is person or claude; the name of who decided it goes in --said-by (see say-once add --help)`

Tests (tests/test_s8_skill_scope.py): the SKILL.md sentence and the add hint were watched failing on
main's sources; supersede has no hint; every word of the hint already exists in other modules'
strings, so secrets.own_text does not grow (this check failed on my first wording).

Gates: tests/run_parallel.py green (1343 tests, 0 failures); ./check "All good".
Only a live run shows whether models follow the new SKILL.md text.

## Landing review

Reviewer: Opus 5.5, independent of the executor, 2026-12-07. Read TASK.md (Revision 1), the
critique's "skill-scope" section and `git diff origin/main..HEAD` (base 484691c, still origin/main).

Verdict: **land.** Findings 3 and 4 are test gaps worth a later fix, not blockers.

1. SKILL.md: the convention text extends the existing unscoped line (critique 1) and carries the
   keyword clause (critique 2). It matches the code: `keyword_in` is checked against the prompt
   only (`scope.py:636`), whole word, case-insensitive; "exact word" is close enough. No other
   SKILL.md line or `docs/how-it-works.md` says otherwise. Plain and correct.
2. Error text: only for `prog == "say-once add"` and `--by`; it names the option and the two
   choices (`person`, `claude`, as in `remember.py:236`), never the rejected value, no secret.
   `supersede --by` (`tidy.py:416`) is untouched and prints no hint (checked by test and by M1).
3. `own_text` is not literally unchanged, and the test does not prove that it is. Compared
   main's and this branch's `own_text` (all modules loaded): every word of the hint was already
   present, but 13 new minimal substrings of 24 chars or less appear, all spanning a space or a
   `;` (e.g. " the na", "oes i", "d it g"). A short `.env` value holding one of those (say, the
   literal "the name") was scrubbed on main and now passes. No space-free substring is new, so
   no token-shaped secret is affected; the risk is negligible, but the audit's "does not grow"
   is a word-level claim, not a substring one.
4. `test_hint_adds_no_word_to_own_text` checks the test's own `HINT` constant, not the string in
   `cli.py`. Mutation M2 below changed the hint in `cli.py` to "the name of someone who decided
   it" ("someone" is not in the plugin's words, per the critique): all four new tests stayed
   green. The check cannot fail on a change to the code it guards. Fix later: read the hint from
   the real stderr of `add --by x` and check it against `own_text` of the other modules.
5. Every other new test can fail: the SKILL.md test needs text main lacks; the add test needs the
   hint; the supersede test failed under M1.
6. Mutations, predictions written first (scratch, now removed).
   M1: dropped `self.prog == "say-once add" and` from the condition. Predicted: only
   `test_supersede_by_has_no_hint` fails. Result: exactly that one failed.
   M2: as in finding 4. Predicted: all four green (the gap). Result: all four green.
   Both reverted with `git checkout -- solution/lib/say_once/cli.py`; `git status --short` empty
   and `git diff origin/main..HEAD --stat` unchanged (4 files, 79+/1-).
7. `python3 -B tests/run_parallel.py`: 59 modules, 1343 tests, 0 failures, 0 errors, 2 skipped
   (none in the new file). `./check` not run by me. The diff holds no secret.
8. Only a live run shows whether models follow the new SKILL.md text; not checked here.

## Fix round

Cause: the hint was a new string constant in `cli.py`, and `secrets.own_text` collects string
constants, so it grew. Fix: the hint is now a tuple of words in `cli.py`, joined when printed.
`own_text` reads string constants only (a tuple is skipped), so the hint adds nothing to it. The
`--by` check no longer compares against a new literal either (it uses the matched option name);
the printed error text is unchanged.

Test: `own_text` is built in a subprocess from every real module on this branch and compared with a
fixed snapshot of main at 484691c (`tests/fixtures/s8_skill_scope_own_text.json`, one string per line,
`__file__` paths dropped); nothing may be new. It also reads the hint from the real stderr of
`add --by x`. Watched failing on the previous wording (it reported the new string) and on the
literal `a bad value for --by`; green now. Caveat: the snapshot is main's at 484691c, so a later
change to any module's strings needs the snapshot regenerated.

Gates: run_parallel and ./check, see the commit.
Revision 3: the snapshot fixture is deleted; the test now builds `own_text` from the real modules and asserts no entry holds the hint (read from real stderr), "goes in --said-by" or "--by is person or claude"; it failed on the first commit's wording. "who decided it" is not asserted: remember.py's `--said-by` help already contains it on main.
