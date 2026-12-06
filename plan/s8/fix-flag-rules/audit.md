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
