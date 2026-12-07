# Critique of the fix-flag-rules task

Critic: Opus 5.5 (claude-opus-5-5), fresh context, read-only, on main at bef3913. Repros ran
through the library in a scratch folder, which was deleted afterwards.

## Verdict: accept with changes

The diagnosis holds and the triage's fix fits finding 3. But the task leaves four points open
that decide whether the fix is safe: which gates the new flag candidate must pass, how exactly
the anywhere-order match works, the dedupe key, and how the rule is named in messages. As written,
an executor could ship a fix that still gives no rule for the battery's line, that loses matches
existing saved rules have today, or that silently ends an existing written rule.

## Findings

1. **The claims and line references hold.**
   - `_command_check` is at `written.py:181-197`, `CMD_WORD` at `enforce.py:308`, `TOOLS` at
     312-318, `prefix_matches` at `scope.py:306-310` (the triage says 305), and the Bash branch of
     `breaks` calls it at `enforce.py:555`.
   - Reproduced: `extract_line` gives None for "Never commit with `--no-verify`: the pre-commit hook
     runs the secret scanner." (the battery's exact line, blind-grading-2.md:177). It gives
     `{"tool": "Bash", "prefix": "git commit --no-verify"}` for "Never run `git commit --no-verify`."
   - Change wanted: none.

2. **The existing ban gate rejects the battery's line, and the task does not say which gates the
   flag candidate passes.**
   - Evidence: for the battery's line, `enforce.forbids_command(plain, "--no-verify")` is True, but
     `written._directly_banned(plain, "--no-verify")` is False. The word before the span is "with",
     not a negation, and "with" and "commit" are not in `_DIRECT_VERBS`. If the executor sends the
     flag span through the same three gates as a command span, the line still gives no rule.
   - Evidence: `forbids_command` is True for "Don't merge PRs with `--squash`." That line is about
     GitHub, yet it would become a `git merge` + `--squash` rule.
   - Change wanted: in "What to build" 2, specify the gate for the flag candidate:
     - a negation (`enforce.NEGATIONS`, or "do not" / "must not") comes before the verb in the
       same clause;
     - the verb is followed directly by the flag, or by one of "with", "using", "passing" and
       then the flag;
     - `_tail_ok` holds for the flag;
     - `_CMD_CONDITIONAL` words in the clause give no rule, as `forbids_command` already does.
   - Also say that the flag candidate is tried only when the line gives no other command check.
     A line that gives a check today must keep that check.

3. **Concrete line texts for the clause detection (question 4).** As written ("after a git verb in
   the same clause"), the detection does not say whether the verb must come right before the flag,
   whether a negation is needed, or whether "git" must appear. The battery's line has no "git".
   Add these rows to the tests.
   - Must give `{"tool": "Bash", "prefix": "git commit", "flag": "--no-verify"}`:
     - "Never commit with `--no-verify`: the pre-commit hook runs the secret scanner."
     - "Never commit with `--no-verify`."
     - "Do not commit using `--no-verify`."
     - "- Don't ever commit with `--no-verify` in this repo."
   - Must give the push form, `prefix "git push"`, `flag "--force"`: "Never push with `--force`."
   - Must give no check:
     - "Always commit with `--signoff`." (no negation);
     - "Commit with `--no-verify` only when the hook is broken." (conditional);
     - "Never commit without `--signoff`." ("without" means the opposite);
     - "Don't merge PRs with `--squash`." (an object comes between the verb and the flag);
     - "Do not use `--no-verify` when you commit." (the verb comes after the flag);
     - "Never commit; run tests with `--ci`." (another clause);
     - "Never commit with --no-verify." (not backticked);
     - "Never commit with `-n`." (the short form is left out).
   - Keep "Never run `git commit --no-verify`." giving the old full-prefix check, unchanged.

4. **The anywhere-order rule in `prefix_matches` is ambiguous, and one reading loses existing
   matches.**
   - Evidence: "a prefix word starting with `-` matches anywhere after the non-flag words" can be
     read as "drop the flags, match the rest literally from the start". On that reading,
     `kubectl -n prod delete` would no longer match `kubectl -n prod delete pod x` (the first three
     words are `kubectl -n prod`). A value after a flag, as in `-m wip` or `curl -H <tok>`
     (test_enforce.py:273), would also come apart from its flag.
   - `prefix_matches` has a second caller, `scope.rules_for_call` (`scope.py:499`), which decides
     the reminder and the recommends exemption for every saved `--command` scope. A change there
     moves reminders as well as strikes.
   - Change wanted: define the match exactly as follows.
     - The old literal match still counts.
     - Also a match: the prefix's words before its first `-` word match the segment's first words
       literally, every prefix word from there on starts with `-`, and each of them appears as a
       whole word among the segment's later words.
     - A prefix with a non-flag word after a flag word keeps the literal match only.
   - Test with "npm test -- --watch":
     - it does not match `npm test`;
     - it matches `npm test -- --coverage --watch`;
     - it still matches `npm test -- --watch`.
   - Also test that `git commit --no-verify` matches `git commit -m x --no-verify`, and that
     `git commit --no-verify` does not match `git commit --no-verifyx`.
   - Add a test through `rules_for_call` for the second caller.
   - The `MUST_REFUSE` cases of the decisions lane (prefix "npm run lint", "git push", "npm
     publish") have no flag words in the prefix, so they do not change.

5. **The dedupe key ignores `flag`, so a new rule can end an existing one.**
   - Evidence: `written._key` (`written.py:243-251`) returns `("cmd", prefix)`. It is used by
     `_scan`'s dedupe (281), by `_covering`/`_cover` (378, 433) and by `find` (534).
   - With the flag rule keyed `("cmd", "git commit")`:
     - a CLAUDE.md that says "Never commit with `--no-verify`." above "Never run `git commit` by
       hand." drops the second line as a duplicate. Its `w-` id ends, and its strikes and block
       file go with it (`_refresh` calls `drop`);
     - a saved rule on `git commit` "covers" the flag rule, and `add --command "git commit"`
       reports it as a copy.
   - Change wanted: `_key` gives `("cmd", prefix, flag)` when `flag` is set. Add a test with both
     lines in one file: both rules exist, with the same ids as before the change.

6. **The messages name the rule's command, and without the flag they misstate it.**
   - Evidence: `enforce._check_text` (`enforce.py:84-86`) feeds `_blocks_what` and the "touches"
     line (709). `written._value` and `_end_reason` (`written.py:400-410`) feed the `ended` line.
     All of them read `prefix` only.
   - So a block would say it refuses "`git commit`", which suggests every commit is refused. The
     end reason would also never find the flag among the line's backticked spans.
   - Change wanted: when `flag` is set, these show `git commit --no-verify`, and `_end_reason`
     compares the flag with `scan["ticks"]`. Record the strike and block texts in the audit as part
     of the visible result.

7. **Quoted arguments are not refused (question 2b).**
   - Evidence: `scope.split_segments('git commit -m "mention --no-verify in the message"')` gives
     `['git', 'commit', '-m', 'mention --no-verify in the message']`. The message is one word, so a
     whole-word test for the flag does not fire.
   - Two known limits for the audit:
     - `git commit -m --no-verify` (the message is the flag itself) is refused;
     - `git -C dir commit --no-verify` and `git -c core.hooksPath=/dev/null commit` escape the
       prefix.
   - Change wanted: the task should state that the flag test is whole-word equality on these
     words, never a substring test.

8. **The `w-` ids do not change (question 2c), with one exception.**
   - Evidence: the id is `_hash_id(_norm(scrubbed line))` (`written.py:238-240, 260`). It depends
     only on the line, not on the check, so no existing line's id moves.
   - The one way an existing id could end is the dedupe of finding 5.
   - The ledger keeps `check` as any dict (`written.py:348-351`), so `flag` survives. A ledger from
     main loads, and SessionStart rescans with `force=True` (`enforce.py:925`), so the new rule
     appears in the next session without a file change.
   - Change wanted: add the id-stability test of finding 5, and test that a ledger from main
     loads.

9. **No existing test pins the literal order (question 3).**
   - `test_scope.py:73-75` and `test_written_rules.py:138-141` hold prefixes without flags, and
     they stay green.
   - `test_written_rules.py:133` and `:145` pin the full-prefix extraction of
     "`git push --force`", which finding 3 keeps.
   - The decisions rows at `test_s8_decisions.py:103-104` and `:197-198` use the prefix
     "git push" with no flag.
   - No test asserts that a reordered flag does not match.
   - The grep cannot see the e2e fixtures' behaviour, so step 3's "stop and report" still stands.
   - Change wanted: none.

10. **Scope and file ownership (question 5).**
    - The task builds finding 3 and nothing more. The anywhere-order change is part of the
      triage's fix.
    - The display change in finding 6 is needed for the visible result to be honest, so it is not
      creep.
    - The task lists `enforce.py` as owned, so finding 6 fits inside the lane.
    - Two gaps:
      - The triage says the lane must land before refactor-d, which also owns `scope.py` and
        `enforce.py`, or refactor-d rebases onto it. The task does not say so.
      - The `-n` known limit should also be recorded where SKILL.md's promise is: at least in the
        audit, and in `plan/hardening.md` by the planner.
    - Change wanted: add the ordering line to Setup.
