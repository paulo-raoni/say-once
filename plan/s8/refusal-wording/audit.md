# Audit: refusal wording

Changed: closing sentence of `scope.refusal_line` is now "This is a reminder, not a block: if your call
follows the rule, make it again and it goes through." Rule text, why, who, date and id unchanged.
Tests: `tests/test_scope.py` (exact expected string updated), `tests/test_enforce.py` line 164
(`assertNotIn("not a block", reason)`, same strength). No other quote of the old tail in tests/, docs/,
README.md or solution/ (only plan/ history, left as is).

Exit (rule `--command "npm test"`, same session id and data dir):
- first `say-once hook PreToolUse` printed a deny; reason ends "... id r20261207-4a2ecb). This is a
  reminder, not a block: if your call follows the rule, make it again and it goes through."
- the same call again printed nothing.

own_text check: with scope, store, common, remember loaded, no word of the tail is missing from `secrets.own_text()` (the tail is in scope.py itself now, so this holds trivially; the critique had checked the words against the earlier text).
Gates: unittest discover: 1395 tests OK (2 skipped); `./check`: all PASS.
Not verified: the grader's own rule text; I used a simple `npm test` rule.
