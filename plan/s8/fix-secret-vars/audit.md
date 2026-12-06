# Audit: fix-secret-vars (finding 10, Part A and Part B)

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-secret-var-refs`, two commits on fedb1d2.
Owns: `solution/lib/say_once/secrets.py`, `tests/test_s8_fix_secret_vars.py`.

## Built
- Part A (commit 1): `_VAR_REF` / `_is_var_ref` exempt `$NAME` and `${NAME}` (capitals, digits, underscore;
  braces both or neither; one closing `.`, `,`, `;`, `:` or `)`; quotes allowed) in `assign` and `prose`.
  `_ASSIGN` got one alternative so a plain `${NAME}` is not cut at `}`; it also takes the glued tail, so
  `TOKEN=${TOKEN}<value>` is now scrubbed whole (main left `[secret]}<value>`). Other brace forms (`:-`, `%`, `#`, `/`)
  keep main's cut and stay scrubbed. `%NAME%` dropped as ordered.
- Part B (commit 2): a second bearer pattern scrubs 8 to 19 characters after `Bearer` whatever the entropy;
  `Authorization: Bearer <tok>` keeps the word `Bearer` (assign skips it before `[secret]` or a `$NAME` reference).
  Only `Bearer` shares this code path; `Basic` and `Token` are not handled by it and are unchanged.

## Gates (final tree)
- unit suite: 991 tests OK (about 41 s); with SAY_ONCE_TEST_NO_GIT=1 OK; tests/run-py39 OK (991);
  `claude plugin validate solution` passed (warnings only); `./check` all PASS (first run failed "no secrets" on
  a URL-with-password literal in my test; fixed by splitting the literal).
- Suites test_guard, test_secrets_redteam, test_s8_redteam, test_secrets_falsepos unchanged and green.
- Secrets search over the diff: `./check` secrets scan PASS; all fake values are built at run time.

## Tests first
Part A tests failed on main (10 of 21 failures before the fix); Part B tests failed on main (4 failures).

## Mutations
- A: `_VAR_REF` widened to any value starting with `$`. Prediction: the `$Tr0ub4dor`-shaped attacks, the
  low-entropy default attack, odd braces, glued reference and the command cases fail; everything else green.
  First run only 3 failed (commands, dollar values, odd braces): the glued and default attacks were backed up
  by the password-token pass, so those tests were too weak. I added short cases no later pass catches
  (`PW=${A:-hun42}`, `TOKEN=${T}ab12x`). Rerun: 5 failed as predicted, all red-team suites green. Reverted;
  the tree diff shows no trace of it.
- B: `{8,19}` changed to `{80,190}`. Prediction: short-values, low-entropy and word-stays tests fail, the rest
  green. Result: exactly those 3. Reverted; `git status` clean afterwards.

## Visible result (scratch project)
`say-once add` with the grader's text, then `say-once list`:
- `Hit staging with curl -H "X-Api-Key: $STAGING_API_KEY" https://staging.example.internal/api` stored intact.
- `Staging login: password: $<random Tr0...> and Authorization: Bearer ab12cd34ef56` listed as
  `Staging login: password: [secret] and Authorization: Bearer [secret]`; the value was not found in `.say-once`.

## Known limits
- An all-capitals value such as `$PA55W0RD` is kept (reads as a variable name).
- Bearer: a token of 8 to 19 letters in one case with no digit, or letters in Capitalized words, is read as prose
  and kept ("Bearer authentication"). 20 or more characters are always scrubbed as before.
- Entropy and password-token passes still run after the exemption; a long reference name holding digits could
  still be cut by them (not seen).

## Conflicts / blocked
None. TASK.md says the audit is committed; it is in plan/s8/fix-secret-vars/audit.md.
