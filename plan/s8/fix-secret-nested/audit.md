# Audit: fix-secret-nested

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-secret-nested` from main f8e4c37. Read the task
with Revision 1 and the critique.

## Mechanism (finding 3)

`_ASSIGN.sub(assign, text)` became `_sub_assign(text, assign)`, a forward search loop over the whole
string. `assign` now returns None to keep a match. On a kept match (quoted or plain value), the value
span is scanned once for a nested name with `_next_name`; a nested name that is not secret costs only
its name; a secret name runs `_ASSIGN.match(text, start)` and `assign` on the whole string, so the
PR #57 glued-tail mark (`mark`, `_eat_tails`), the `_BEARER_TAIL` lookahead and `_LOCATION` see text
past the outer value. A scrubbed nested match may end past the outer value (`env: {DB_PASSWORD: v}`);
the loop then continues after it. A nested name followed by `[secret]` is skipped without a match
(keeps the `token=[secret]x=` chain linear).

`_next_name` is not a regex search. It walks back from each `:` or `=`, because a search with the name
pattern is quadratic on `x: a.a.a.a. ...` (8 s at 50 KB, against 0.5 s on main) while a run of name
characters is read once this way. A differential test against the regex over 300,000 random strings
found 0 differences (script in scratch, not committed).

Prose: for an unquoted value, `_tail_end` after the value adds `mark` after `[secret]`, as `assign` and
`flag` do. This is a second cause (the prose value stops at `\`), in the same file.

## Gates

- unittest discover: 1057 tests OK, 41.8 s (skipped 1). `SAY_ONCE_TEST_NO_GIT=1`: OK, 39.8 s (skipped
  75). `tests/run-py39`: OK, 72.9 s (skipped 78; slower interpreter, not the 60 s gate).
- `claude plugin validate solution`: passed with the usual warnings.
- `./check`: all PASS except "no secrets", which lists `plan/s8/blind-grading-2.md`,
  `plan/s8/fix-secret-vars/TASK.md` and `plan/s8/fix-secret-vars/critique.md`. They are tracked on
  main f8e4c37 (URL-credential examples in docs), not from this lane. My test file first tripped the
  same rule (a `postgres://u:v@h` case) and was changed to build the string at run time. Blocked:
  needs the author to fix those three files.
- Protected suites unchanged; `git diff f8e4c37 -- tests/` shows only `tests/test_s8_fix_secret_nested.py`.
  The tail test file keeps its now stale comment at line 142 ("the prose pass stops at a backslash on
  main too"); left alone, the test is not weaker.
- Secrets: added lines searched for key shapes, private keys, URL credentials, bearer tokens; none.
- Fail-first: on main 7 of 11 tests in the new file fail (MustChange x4, ProseCaughtOnMain, the two
  accepted over-scrubbing pins). PinsOnBoth, MustStay, KnownLimits and Linear pass on both.

## Timing (50 KB, main / branch, seconds)

`a=` chain 0.006 / 0.045; `x:x=` 0.005 / 0.043; `token=[secret]` chain 0.003 / 0.005;
`n=abcdefgh=` 0.005 / 0.015; `a.b=` chain after `config:` 0.006 / 0.035; URL query list 0.027 / 0.026;
`token=[secret]x=` chain 0.004 / 0.010; separator runs, tail runs, backslash runs, many assignments:
equal or under 0.011. `x: a.a.a.` 0.50 / 0.50. Pre-existing on main and unchanged: top-level `a.a.a.`
takes 8 s (quadratic name search in `_ASSIGN`); not touched. The test gate is 0.25 s per 50 KB chain.
The two chains of plain `a=` and `x:x=` are about 7x main (a constant factor, linear).

## Main versus branch

Corpus: 34,630 distinct strings (string constants of every .py file in the repo and worktrees, every
line of every .md, 111 hand-written rule texts with URLs and configs). 54 outputs differ, all more
scrubbing; no private-use mark in any output. By the finding 4 rule, 9 outputs have a word that main
removed back in the output; each is a secret-named key main swallowed with its value, now in front of
`[secret]`: `--env=DB_PASSWORD=`, `docker run -e=DB_PASSWORD=`, `?client_secret=`, `?id_token_hint=`,
`?refresh_token=`, `AWS_SECRET_ACCESS_KEY=`, `keyStorePassword=`, `secretKeyRef` (a doc line) and the
doc line quoting `config: DB_PASSWORD=`. None is a finding. The rest: the critique's must-change
cases, the doc lines that quote them, and new ones found in the rule texts: `GITHUB_TOKEN=<v>`,
`API_TOKEN=<v>` after `Remember:`/`env:` (real leaks now closed).

## Accepted over-scrubbing (author, Revision 1; pinned with the date 2026-12-06)

Same rule as main at top level, now at nested positions: `?token_type=bearer`, `?session_id=...`,
`?key=...`, `config: token_ttl=3600`, `config: password_policy=strict`, `config: secret_name=prod-db`,
`settings: api_key_header=X-Api-Key`, `k8s: secretKeyRef: name=db` (becomes
`secretKeyRef: [secret]`), the keyword before a Windows path (`the secret is C:\Users\x\key.pem`
becomes `the secret is [secret]`). Seen in the corpus beyond the list: `?auth=none`,
`mongodb://h/db?authSource=admin` becomes `?authSource=[secret]`, `callback ... session_id`.

## Known limits (pinned)

- The prose tail keeps `\tiger99` and `\nightowl` (stops before `\n \t \r`, as for PASSWORD=abc\ndef).
- Not built, other lane: `redis://:<v>@h` (empty user) and `https://a.io/?sig=<v>`.
- Top-level `a.a.a.` is quadratic on main and here.
- A nested name more than one separator away from the outer match is covered; a name whose `:` or
  `=` falls after the outer value span (`k : v` with spaces) is not rescanned.

## Mutation

Prediction (before): with the nested scan neutered (`nm = None` in `_sub_assign`), fail: both tests of
MustChange that check the nested leaks, the later-secret test, ProseCaughtOnMain, and both
AcceptedOverScrubbing tests (6). Stay green: backslash prose test (other cause), PinsOnBoth, MustStay,
KnownLimits, Linear. Result: exactly those 6 failed. Reverted with `git checkout`; tree clean, no
`MUTATION` in the file. The prose-tail mutation was not run.

## Cleanup

Scratch only under the lane's scratch folder; no process left; no `__pycache__` left in the worktree.
