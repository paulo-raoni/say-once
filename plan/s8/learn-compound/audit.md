# Audit: learn-compound

Change: `failures.on_PostToolUseFailure` picks the failed segment (`_failed_segment`): a segment the
error names wins (none guessed when the name points at a read-only or ambiguous one); else the one
segment that is not a skip word, `say-once` or read-only, unless a line of the error starts with the
word of another segment plus a colon (`ls:`, `bash: line 1: cd:`). `pwd` added to `_READ_ONLY`.
Single commands keep their behaviour. Two runners in one command now say nothing (ambiguous).

Exit seen: PostToolUseFailure payload for `ls app; python3 app/cli.py hello Ana` with the
ImportError, through `solution/bin/say-once hook PostToolUseFailure`, answered
"say-once: `python3 app/cli.py hello` failed here. If it does not work in this project at all ...".

Tests: `tests/test_s8_learn_compound.py` (7); 10 subtests/tests fail on main's failures.py
(`;`, `&&`, `||`, newline, `pwd` shapes; `cd nope && npm test`; naming; pwd read-only; two runners).
`cd app && python3 ...` is a regression guard (passes on main).

Mutation: prediction, only the four "failed read-only part" shapes fail (`rg` is covered by the
naming path). Disabled the error-line check; exactly those four failed. Reverted; diff shows no trace.

Conflict with the task/contract: none. Not confirmed: live Claude Code run.
