# Audit: timing test limits on CI

Changed only tests/test_hardening_3.py: limits (0.5, 1.0, 1.0) are doubled when CI is set.

Mutation (prediction written first): a sleep planted at the top of guard.on_PreToolUse in solution/lib/say_once/guard.py.
- 0.7 s: predicted local FAIL, CI=true PASS. Seen: local failed (0.81 s vs 0.5), CI passed.
- 1.5 s: predicted both FAIL. Seen: local failed (1.61 vs 0.5), CI failed (1.61 vs 1.0).
Reverted with git checkout; status shows only the test file modified; test passes again.

Gates: tests/run_parallel.py 1339 tests, 0 failures; ./check all good.
