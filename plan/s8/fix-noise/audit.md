# Audit: fix-noise lane (8a and 4; 8b held)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-reminder-noise`, from main at fedb1d2.

## Built
- 8a: `scope.bash_touches` drops the exact target `/dev/null` after the empty-segment check
  (scope.py). Splitter and enforce.py untouched. No corpus result changes besides redirects to
  that exact word. Same as Revision 1; nothing differs from it.
- 8b: held per Revision 1 (owner ruling on test 23). `recommends` not touched.
- 4: the refusal on a blocked CLAUDE.md line now ends "This call may drop or change that line.
  Use Edit: an Edit that keeps the line goes through." with the `/say-once:unblock <id>` and rule
  id kept (enforce.py `_line_guard`). The old "can change that line" claim is gone. No append allowance.
- Tests: `tests/test_s8_fix_noise.py` (11 tests): reads with `2>/dev/null`, `&>/dev/null`,
  `>/dev/null 2>&1` stay reads; every attack in the task and critique finding 6 stays a write
  (also in the hook, refused); wording pinned for Bash and Edit; truncation, tee, heredoc append,
  sed plus append, append with no final newline and symlink append still refused.
- The test for "refused once" of `cat f 2>/dev/null > src/a.js` passed on main too (it is an
  attack pin, not a repro). Repros that failed on main: reads-stay-reads, the hook context test,
  and both wording tests (4 failures before the fix, 0 after).

## Mutation (prediction written first)
- M1 neuter the `/dev/null` filter: predicted test_reads_stay_reads and the hook context test fail,
  rest green. Result: exactly those 2 failed.
- M2 alter the new sentence: predicted the two wording tests fail, rest green. Result: exactly those 2.
- Both reverted; `git status` showed only the intended staged files.

## Gates
- unittest discover: 981 tests OK in 41 s; with SAY_ONCE_TEST_NO_GIT=1 OK; `tests/run-py39` OK.
- `claude plugin validate solution`: passed (with the usual warnings); `./check`: all PASS.
- Live on sonnet (claude-sonnet-5-5): test_s2_scope OK, test_s4_enforce OK, test_s8_written_rules OK.
  Deviation: s2 and s4 were started at the same time, not one after the other; both passed.

## Visible result (hook output on a scratch project, rule scoped to `src/**`)
- `grep -rn x src 2>/dev/null` -> `{"hookEventName": "PreToolUse", "additionalContext": "say-once: the rule for `src/**`: Every handler validates input with validate_payload (why: ...; id r20261206-927a54)."}` : context, no deny.
- `cat f 2>/dev/null > src/a.js` -> refused once in a fresh state (test `test_write_after_dev_null_is_refused_once`). In my demo script the grep before it had already shown the rule, so it passed, as designed.
- Bash append under a block: `say-once: rule w-883cade2 is blocked and its line is in CLAUDE.md: "Never run `npm publish` by hand.". Only the person can lift the block by typing `/say-once:unblock w-883cade2`. This call may drop or change that line. Use Edit: an Edit that keeps the line goes through.`

## Blocked / for the owner
- 8b waits for the owner's answer on test 23.
- No conflict with CLAUDE.md found.
