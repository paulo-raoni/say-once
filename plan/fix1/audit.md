# fix1 audit

Branch `fix/add-scrub-scope-exempt`, three commits on main: fix 1, fix 2, this audit. Nothing pushed.

## Fix 1: CLI output scrubbed

- `remember._block_report` now scrubs its whole output with the project's `.env` values. It is
  the one path shared by `add`, `forget`, `block` and S6's `supersede`, so `tidy.py` is unchanged.
  It takes an optional `env`; `add` passes the values it already loaded, every other caller lets it
  load them once. Each command loads `.env` once.
- `add`'s overlap lines, and `list`'s rule and scope lines, are scrubbed with values loaded once
  per command.
- Other output checked and left alone: `saved <id>`, `retired <id>`, `superseded <a> by <b>`, the
  "secrets removed" kinds, and `_fail` messages hold no stored rule content. `say-once tidy`
  already scrubs through `tidy.Quoter`.
- Test `tests/test_cli_scrub.py`: two rules hand-edited after saving (valid JSON) to hold a token
  built at runtime and a `.env` value under `DB_PASSWORD`; the scoped one also has the token in a
  keyword. Covers add's overlap list (asserts the rule's id and the `[secret]` text appear),
  add's block report, `list` (keyword scope line), `block`, `forget`, `supersede`. All six were
  seen failing on main before the change, each printing both values.
- Known side effect, accepted (revision 2 item 5): a block printed with `[secret]` no longer
  matches the raw rule text, so `block_matches` reports a difference until the next SessionStart
  rescan scrubs the file itself.

## Fix 2: say-once's own commands not judged as writes

- New private helpers in `scope.py`: `_runs_say_once` (judges a segment by its first word after
  assignments) and `_exempt_say_once`, called from `rules_for_call` for Bash only. No other helper
  was edited; `bash_touches`, `split_segments`, `strip_assignments` and `_split_redirects` are
  called, not changed.
- A say-once segment keeps only its redirect targets, judged as a write; its path arguments and
  command prefixes are dropped. Other segments are untouched.
- `_exempt_say_once` re-splits the command to recover each segment's redirect targets, so it
  repeats `bash_touches`' `cd` tracking (three lines) to resolve relative targets after a `cd`.
  If its segment count ever differs from `bash_touches`', it returns the touches unchanged (no
  exemption) rather than guess.
- Trust: any executable whose basename is `say-once` is exempt, whatever folder it is in; so is
  `python`/`python3` whose next word's basename is `say_once_run.py`. A flag between the
  interpreter and the script (`python3 -B .../say_once_run.py`) is not matched, per the spec.
  A rule whose own command prefix is `say-once ...` can therefore never fire.
- Tests in `tests/test_scope.py` class `SayOnceExempt`: five forms (bare, with an assignment,
  `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`, `python3 .../say_once_run.py`, `python
  ./lib/say_once_run.py`) give no hit, and the hook returns nothing for the `add --path` form;
  `say-once list; echo x > web/legacy/y`, `say-once list > web/legacy/y` and
  `cp x/say_once_run.py web/legacy/y` are each refused once, then allowed. The exemption test
  was seen failing on main for all five forms; the three refusal tests passed on main too, as
  they guard behaviour that must not change. `strike` is not on main, so the tests use `add`
  and `list`.

## Gates

- Unit suite: 283 tests OK, 12.8 s wall (`python3 -B -m unittest discover -s tests`). After
  commit 1 alone: 279 OK, 12.5 s.
- No-git run (`SAY_ONCE_TEST_NO_GIT=1`): 283 OK, 20 skipped.
- `tests/run-py39`: 283 OK, 22 skipped, under docker.
- `claude plugin validate solution`: passed, with the existing warning about files in `bin/`
  (not touched here).
- `./check`: only the README FAIL; "no secrets" PASS.
- Secret search over `git diff main...HEAD`: no token shape, private key, credential URL or
  password assignment; the only test value is built by concatenation.
- E2E: not run, per the task (neither fix changes the hooks' answers in the e2e scenarios).

## Task versus contract

No conflict found. The session's default commit attribution trailer was left out, as the task
and the owner's rules require.
