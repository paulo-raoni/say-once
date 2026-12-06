# Audit: fix-anchor-block

Executor model: Sonnet 5.5.

## Change
`expire._anchors`: an active rule whose anchor is gone from the default branch goes stale only when
`_enforced(rule)` is false. `_enforced` = a stored `check` or `mode == "block"`. Enforced rules stay
active; the stale line gets one more sentence ("still enforced until the person updates or retires
it"). The "talks about ... ask the person" line is kept for both.

## Findings
- Conflict with the task: the task says to use the notion auto_anchors/cmd_add uses, which includes
  checks derived from the text (`enforce.derive_command_check` / `derive_check`). expire cannot
  import enforce: `test_s8_cli_and_cycles` fails on the new cycle enforce -> ... -> expire ->
  enforce, even with a lazy import. Adding it to KEPT_CYCLES is outside my boundary. So `_enforced`
  sees only the stored check (cmd_add stores the path check from derive_check) and block mode. Gap:
  a rule whose check is only a derived command check (scope commands or global text forbidding a
  command, not yet blocked) and that has an explicit anchor still goes stale on rename. A block on
  it is covered by mode. The author decides whether to accept the gap or allow a KEPT_CYCLES edit.
- run-py39 green (OK, 98 skipped); it needs more than 120 s wall time here.

## Tests (tests/test_s8_fix_anchor_block.py)
Fail-first on main's expire.py: the three block/check tests failed (two-strikes block, anchor+forbid,
block without stored check); no-check-goes-stale and active-again passed, as predicted.

## Mutation
Prediction written first (scratchpad file prediction.txt): drop `and not enforced`; the three
enforced tests fail, the other two and the rest stay green. Result: exactly those three failed.
Reverted; tree shows only expire.py and the new test file modified.

## Gates
Suite 1131 tests, 45-48 s (budget 60 s), green; with SAY_ONCE_TEST_NO_GIT=1 green; claude plugin
validate passes (warnings only); merge-tree against origin/main clean.
