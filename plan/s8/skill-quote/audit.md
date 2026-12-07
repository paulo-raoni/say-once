# Audit: skill-quote (executor model: Sonnet 5.5)

- SKILL.md: both `--path <glob>` (scope line, strike line) now `--path '<glob>'`; scope line adds "quote it so the shell does not expand it". Line with bare `--path` and no glob left as is.
- No existing test asserted the old text. New test: tests/test_s8_skill_quote.py (no `--path <` left, at least two quoted).
- Visible result (plain sh -c, folder with web/a.ts and web/b.ts): unquoted `web/*` printed web/a.ts and web/b.ts; quoted `'web/*'` printed web/*.
- Mutation (predicted: new test fails, rest green): unquoted the strike line; new test failed. Reverted; diff shows only the intended change.
- Gates: run_parallel 1270 tests 0 failures; run-py39 OK; ./check All good.
