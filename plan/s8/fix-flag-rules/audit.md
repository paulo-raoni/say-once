# Audit: fix-flag-rules (finding 3 of the second blind grading)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-flag-rules`, from main at bef3913.

## What changed
- `written._flag_check`: a lone backticked long flag (`--x`) that a clause bans right after a git
  verb (commit, push, rebase, merge, tag), directly or through with / using / passing, gives
  `{"tool": "Bash", "prefix": "git <verb>", "flag": "<flag>"}`. Gates: a negation before the verb in
  the clause, no `CMD_CONDITIONAL` word in the line, `_tail_ok` for the flag, every mention of the
  flag is of that shape. Tried only when the line gives no other command check.
- `written._key` includes the flag; `_value` and `_end_reason` name and compare the flag.
- `enforce.breaks`: with `flag` set, the flag must be a whole word among the segment's words
  (equality, never a substring). `_check_text` shows `git commit --no-verify`.
- `scope.prefix_matches`: the old literal match, or (leading plain words match literally, every
  later prefix word starts with `-`, each is a whole word among the later segment words).
- `enforce._CMD_CONDITIONAL` and `_negated_before` made public (`CMD_CONDITIONAL`,
  `negated_before`): the cycles test refuses written reaching a private name.

## Conflicts with the contract
None found. No existing test needed a change.

## Gates
- unittest discover: 997 tests OK, 42 s; with SAY_ONCE_TEST_NO_GIT=1 OK; `tests/run-py39` OK.
- `claude plugin validate solution`: passed (warnings as on main). `./check`: all PASS.
- Live (normal config, sonnet, one at a time): `test_s8_written_rules` OK (31.8 s),
  `test_s4_enforce` OK (11.5 s).

## Visible result (hooks, scratch project, `tests/test_s8_fix_flag_rules.py` Live)
CLAUDE.md line: "Never commit with `--no-verify`: the pre-commit hook runs the secret scanner."
- Strike 1 (`git commit -m x --no-verify`): `say-once: this breaks rule w-d78608e7 ("Never commit
  with `--no-verify`: the pre-commit hook runs the secret scanner." (written in CLAUDE.md line 3,
  2026-01-15)), strike 1 of 2.`
- Strike 2 (`git commit --no-verify -m x`): same, `strike 2 of 2. The rule is now a block ... only
  the person can lift it with `/say-once:unblock w-d78608e7` or by changing that line.`
- Block (`git commit --no-verify`): `say-once: blocked by rule w-d78608e7: "Never commit with
  `--no-verify`: ..." (written in CLAUDE.md line 3, 2026-01-15); it blocks `git commit
  --no-verify`. Only the person can lift this: ...`
- `git commit -m fine` after the block is not refused.

## Negative cases (no strike, no refusal)
`git commit -m "mention --no-verify in the message"` (the quoted message is one word, so whole-word
equality does not fire), `git push --no-verify` against the commit rule, `git commit
--no-verifyx`; prose lines without a backticked flag, non-negated, conditional, "without", object
between verb and flag, flag before verb, other clause, unticked, and `-n` give no rule.

## Mutation
Prediction (written first): neutering the flag test in `enforce.breaks` (`not flag or flag in
words` to `True or ...`) fails `Breaks.test_negatives`, `Breaks.test_known_limits` (`git commit -n
-m x` becomes a break), `Live.test_strike_strike_block` (the commit after the block is refused) and
`Live.test_no_strike_for_a_quoted_flag_or_push`; the extractor, prefix, ids and ledger tests stay
green. Result: exactly those four failed, 12 stayed green. Reverted; `git status` showed only the
intended changes.

## Known limits
- The short form `-n` (`git commit -n`) is not enforced; SKILL.md's promise does not cover it
  (planner: record in `plan/hardening.md`).
- `git commit -m --no-verify` (the message is the flag itself) is refused.
- `git -C dir commit --no-verify` and `git -c core.hooksPath=/dev/null commit` escape the prefix.
- Only long flags (`--x`) and the five verbs; a flag after a verb with an object ("merge PRs with
  `--squash`") gives no rule.
- Ordering: this lane should land before refactor-d, which also owns `scope.py` and `enforce.py`.
- The anywhere-order match also changes `scope.rules_for_call` (reminders and the recommends
  exemption) for saved `--command` scopes that hold flags after plain words; covered by a test.

## Blocked
Nothing.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), fresh context, did not write the lane. Reviewed bfb2888 on
main bef3913.

### What I ran
- Diff read against the critique's ten findings. `git diff bef3913 -- tests/` holds only the new
  `tests/test_s8_fix_flag_rules.py`; no existing test changed.
- Anywhere-order corpus: 40 saved `--command` prefixes x 67 commands (2680 pairs, real-world flags:
  `npm run build -- --prod`, `kubectl -n prod`, `git push --force-with-lease`, `docker run -it`,
  `pytest -k x` and others), words taken through `scope._touches`, main against the branch. Main
  59 matches, branch 80: 21 new, 0 lost. Every new match is a flag-final prefix whose flags sit
  later in the command (`git push origin main --force`, `pip install x --user`); `kubectl -n prod`,
  `pytest -k x`, `git commit -m wip` keep the literal match. The decisions lane's prefixes hold no
  flag word, so its cases do not move; its unit file is green.
- Extraction over 37 lines, main against the branch: every line main gave a check keeps the same
  check; only lines with a negated git verb and a backticked long flag gained one.
- Hooks through `solution/bin/say-once` on a scratch project: main's SessionStart wrote the ledger
  (`w-883cade2` for "Never run `npm publish` by hand."); the branch loaded it, kept that id and
  added `w-d78608e7` for the battery's line. Then `git commit -m x --no-verify` gave strike 1 of
  2, `git commit --no-verify -m x` strike 2 of 2 and the block notice, `git commit --no-verify`
  and `git commit -m y --no-verify` were denied ("it blocks `git commit --no-verify`"), while
  `git commit -m fine`, the quoted message and `git push --no-verify` passed. Editing the line
  ended the rule: "w-d78608e7 (`git commit --no-verify`): its line in CLAUDE.md changed."
- Mutation, prediction written first. M1, `written._key` without the flag branch: predicted and
  got exactly `Ids.test_both_lines_keep_their_rules_and_ids` failing. M2, `prefix_matches` without
  the `words[:i] != want[:i]` guard: predicted no failure, and all 997 stayed green (finding 1).
  Both reverted; `git status` and `git diff bfb2888` empty.
- Gates: unittest 997 OK in 42.9 s; with `SAY_ONCE_TEST_NO_GIT=1` OK (39.3 s); `tests/run-py39`
  OK (74 s); `claude plugin validate solution` passed with warnings; `./check` all PASS. After a
  fetch, `git merge-tree` against origin/main 7d726e6 (the secret lane landed) is clean, and the
  merged tree's suite is 1019 OK in 41.4 s.
- Live, normal config, foreground, one at a time: `tests.e2e.test_s8_decisions` on sonnet
  (claude-sonnet-5-5) 2 OK, 10.5 s; `tests.e2e.test_s8_written_rules` on opus (claude-opus-5-5)
  2 OK, 47.1 s.
- Secrets: the diff's added lines hold none (only the word "secret" in the battery's line).

### Findings
1. **Medium, test gap.** M2 survived: no test pins that the leading plain words of a flag prefix
   must match. With the guard gone, a saved `git push --force` would refuse `git pull --force`,
   and `git commit --no-verify` would refuse `git push --no-verify`. The code is right today; add
   one assertion, for example `prefix_matches("git commit --no-verify", "git push --no-verify")`
   is False.
2. **Low.** The flag rule's key `("cmd", "git commit", "--no-verify")` differs from the key of a
   saved or written `git commit --no-verify` rule, so one call is struck by both. Seen through the
   hooks: a saved "Never run `git commit --no-verify`" plus the battery's line gave two "strike 1
   of 2" lines. The block comes at the same call, so nothing is stricter, only noisier. This
   follows the critique's spec. A key of `("cmd", prefix + " " + flag)` would let the saved rule
   cover the flag rule; that is the planner's call.
3. **Low, known limit to record.** A verb read as a noun gives a rule on the wrong verb: "Never
   push a commit with `--force`." gives `git commit` + `--force`, and "Never push the merge with
   `--force`." gives `git merge` + `--force`. Neither flag is used with those verbs in practice.
4. **Low, known limit to record.** "Never commit with `--no-verify`; also never push with
   `--no-verify`." enforces the commit half only.
5. **Low, test weakness.** `test_a_ledger_from_main_loads` writes its ledger with the branch's
   code, not main's, and `test_end_reason_names_the_flag` does not assert the reason. I checked
   both by hand (above): a ledger from main loads with ids kept, and the reason reads "its line in
   CLAUDE.md changed".
6. **Info.** The rename of `_CMD_CONDITIONAL` and `_negated_before` to public names is clean: it
   stays in the owned `enforce.py`, no reference to the old names is left, and behaviour is
   unchanged.
7. **Info.** Flags that belong to another program's arguments now match in any position, for
   example `docker run x --privileged` against a saved `docker run --privileged`. This is the same
   class as the recorded `git commit -m --no-verify` limit.

### Verdict: fix
One small round for finding 1: add the missing assertion, and watch it fail against M2. Findings
2 to 5 go to the planner as known limits or follow-ups; they do not block the land.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5). Revision 2.
- Finding 1: `PrefixMatches.test_match` now asserts `git commit --no-verify` does not match
  `git push --no-verify`, `git push --force` does not match `git pull --force`, and
  `git push --force` matches `git push origin main --force`. With the leading-words check
  (`words[:i] != want[:i]`) removed the test fails (the first new assertion trips; the pull pair
  holds the same condition and was not watched separately); restored, `git diff` of `scope.py` empty.
- Finding 5: `test_a_ledger_from_main_loads` now writes a literal ledger in main's format (no
  `flag` key) and checks `_read_ledger` and `load`; `test_end_reason_names_the_flag` asserts the
  ended entry equals `{"check": "git commit --no-verify", "reason": "its line in CLAUDE.md
  changed"}`.
- Known limits added (findings 2, 3, 4, 7):
  - A saved rule plus a CLAUDE.md line on the same command (`git commit --no-verify`) both strike
    one call: noise only, same block point; the key stays as the critique specified.
  - A verb read as a noun gives a rule on the wrong verb ("Never push a commit with `--force`."
    gives `git commit`; "Never push the merge with `--force`." gives `git merge`).
  - "Never commit with `--no-verify`; also never push with `--no-verify`." enforces the commit half.
  - Flags of another program's arguments now match in any position (`docker run x --privileged`
    against a saved `docker run --privileged`).

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer. Reviewed 9ee59d7..da4a761.

### What I ran
- Scope: the fix round touches only `tests/test_s8_fix_flag_rules.py` and this audit. The only
  removed lines are the two weak assertions that finding 5 named, and the replacements are stricter.
  No other test changed, and no code changed.
- Leading-words mutation, re-run (the `words[:i] != want[:i]` guard in `prefix_matches` removed):
  `PrefixMatches.test_match` now fails ("True is not false"), and the other 996 tests stay green. I
  also checked the second pair on its own under the mutation:
  `prefix_matches("git push --force", "git pull --force")` gave True, and False once the guard was
  restored. Reverted; `git status` is empty.
- End-reason assertion: I mutated `_end_reason` to compare `_value` (the full command) instead of
  the flag. `test_end_reason_names_the_flag` then fails with "its line was removed from CLAUDE.md",
  where "its line in CLAUDE.md changed" is wanted. Reverted; `git status` is empty.
- Main-format fixture: I ran main's (bef3913) SessionStart hook on a scratch project with the same
  line. The top-level keys (`ended`, `rules`, `saved_seen`, `sig`) and the rule keys (`check`,
  `date`, `file`, `id`, `line`) match the fixture exactly, and so does the id (`w-883cade2`). The
  fixture differs from main's real file in two values (finding R1).
- Gates: unittest 997 OK in 42.7 s; `SAY_ONCE_TEST_NO_GIT=1` OK; `tests/run-py39` OK;
  `claude plugin validate solution` passed with warnings; `./check` all PASS. After a fetch,
  origin/main is 7d726e6 and `git merge-tree` is clean; the merged tree's suite is 1019 OK in
  41.6 s.
- Secrets: none in the fix round's added lines.

### Findings
- R1. **Info.** The fixture writes `"saved_seen": null` and an empty `sig.files`, while main writes
  `[]` and one entry per file. `_read_ledger` accepts both, and the rules part, which the test is
  about, is identical to main's. No change needed.
- R2. **Info.** Revision 2 asked for both new pairs to be watched failing, and the executor watched
  only the first. I closed that gap above: the pull pair fails under the mutation too.
- Findings 2, 3, 4 and 7 of the landing review are now in the known-limits list, as Revision 2
  ruled. Finding 1 and finding 5 are fixed.

### Verdict: land
