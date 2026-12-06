# Audit: S8 lane said-by

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Branch `feat/s8-said-by`.

## What changed
- `solution/lib/say_once/remember.py`: `add --said-by "<name>"`. Used in place of the git name,
  only with `--by person`. With `--by claude` it is refused (even empty), before the store is
  opened. Trimmed; empty after trim is refused; longer than 80 characters (`SAID_BY_MAX`) is
  refused with a plain error and nothing saved (never cut, per critique finding 2). Scrubbing is
  left to the store (`store.add`), which already scrubs `said_by_name`. No schema change.
- `solution/skills/say-once/SKILL.md`: one bullet for `--said-by`; `allowed-tools` unchanged.
- `tests/test_s8_said_by.py`: 8 tests.

## Fail-first and mutation
- On main's `solution/` the new tests fail: 6 of 8 (the two that stay green only check refusals that
  argparse rejects as an unknown option anyway).
- Mutation (prediction first): ignore the option, keep the git name. Predicted red: option+list+
  SessionStart, scoped context, env scrub, over-long boundary (80 chars saved), supersedes (5);
  green: absent, `--by claude` refusal, empty-after-trim (3). Result: exactly those 5 failed, 3
  green. Reverted; `git diff` shows no trace.
- A first crude mutation gave 6 failures, and exposed that the env-scrub test passed vacuously; I
  added an assertion that the stored name is `[secret]`.

## Gates
- unittest discover: 1054 tests OK, about 50 s. With `SAY_ONCE_TEST_NO_GIT=1`: OK.
- `tests/run-py39`: OK (first run caught my test calling `git` in an image without it; fixed).
- `claude plugin validate solution`: passed (warnings pre-existing).
- `./check`: All good. `git merge-tree` against origin/main: clean.
- Live: `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet ... tests.e2e.test_s1_remember`: OK (claude-sonnet-5-5).
  A regression run only; it does not exercise `--said-by`.

## Visible result (run in a scratch project, git user.name "Typist")
- `say-once add ... --by person --said-by Marta` -> `saved r20261206-fd14a9`
- `say-once list` -> `r20261206-fd14a9 [active] We freeze releases on Friday (why: stability; Marta, 2026-12-06)`
- SessionStart reminder: `- We freeze releases on Friday (why: stability; said by Marta, 2026-12-06; id ...)`
- Scoped PreToolUse context: covered by a test asserting "Marta" in the hook output.
- `--by claude --said-by Marta` -> `say-once: --said-by names a person, so it goes only with --by person`, exit 1.

## Notes
- No conflict between task and contract. Nothing blocked. Scratch demo folder removed.
