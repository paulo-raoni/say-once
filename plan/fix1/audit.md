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
- What is exempt (corrected in the fix round): in a say-once segment with no substitution, every
  word is dropped from path and command-prefix matching, not only its path arguments; only its
  redirect targets (`>`, `>>`, `&>`, `>|`, `>&` and their file) stay, judged as a write. What is
  not exempt: a say-once segment whose words hold a backtick, `$(`, `>(` or `<(` is judged whole,
  exactly as on main; every other segment of the command is judged as on main.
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

## Landing review

Verdict: **rework**. Reviewed at `f1023cb` against main `95473f8`, by a context that did not
write the lane. One reason: two writes into a scoped path that main refuses once are let through
by HEAD (finding 1). Fix 1 is sound and leaks nothing.

### Findings

1. **Regression: substitutions inside a say-once segment are now exempt.** `_exempt_say_once`
   drops every word of a segment whose first word is `say-once`, so a command the shell runs
   inside that segment is no longer judged. With an unshown rule on `web/legacy/**`, main refuses
   once and HEAD allows:
   - `` say-once list `cp a web/legacy/y` `` (backtick substitution: shlex keeps it as words of
     the say-once segment; main caught it through the path word `` web/legacy/y` ``);
   - `say-once list >(tee web/legacy/y)` (process substitution: `>(` is a word, not a redirect,
     so `tee`'s target is a say-once argument).
   Unquoted `$(...)` stays refused, because `(` and `)` split segments. A repair that stays inside
   the boundary: in `_exempt_say_once`, judge a say-once segment whole (no exemption) when any of
   its words holds a backtick, `$(`, `>(` or `<(`, and add these two cases to `SayOnceExempt`.
2. **Ways round, all still refused once on HEAD, same as main:** `say-once list > web/legacy/y`,
   `say-once list; echo x > web/legacy/y`, `say-once list && cp a web/legacy/y`,
   `say-once add --text x | tee web/legacy/y`, `cp x/say_once_run.py web/legacy/y`,
   `FOO=1 say-once list > web/legacy/y`, `cd web/legacy && say-once list > y`,
   `cd web && say-once list > legacy/y`, `2>`, `>>`, `&>`, `./web/legacy/y`, `env say-once ...`,
   `python3 lib/say_once_run.py list > web/legacy/y`, `say-once list & echo x > ...`,
   `say-once list || rm -rf web/legacy`, `(say-once list) > ...`, `{ say-once list; } > ...`,
   unquoted `$(...)`, and three heredoc forms (a heredoc fed to say-once with a redirect, a heredoc
   whose body names say-once, and a write after a say-once heredoc).
   `bash -c "say-once list; echo > web/legacy/y"` is allowed on both main and HEAD (scope does not
   look inside `bash -c`): not a regression.
3. **Secrets: no command prints them.** A runtime-built token, an exact `.env` value under
   `API_TOKEN`, and a random 40-character string were hand-edited into two rules' text, why,
   `fails`, keywords and paths. `add` (overlap and global), `list`, `list --all`, `forget`,
   `block`, `supersede` and `tidy` (with a duplicate pair so it quotes rule text) print `[secret]`
   and none of the three values on stdout or stderr; `--help` and a failing `forget` print no rule
   content. On main, seven of these leak all three values. These six commands are the whole
   registry (`remember.COMMANDS` and `tidy.COMMANDS`).
4. **The audit's "seen failing on main" holds:** the six tests of `tests/test_cli_scrub.py`, run
   against main's code, all fail.
5. **Boundary holds.** In `scope.py` only two new private helpers and two lines in
   `rules_for_call` are added; `bash_touches`, `split_segments`, `_split_redirects`,
   `strip_assignments` and the other helpers S4 imports are unchanged. `tidy.py` is unchanged.

### Audit versus diff

- The audit says `_exempt_say_once` calls `bash_touches`; it calls `split_segments`,
  `strip_assignments`, `_split_redirects` and `relpath_of`, and gets `bash_touches`' result from
  `rules_for_call`. Wording only.
- The audit says a say-once segment loses only its "path arguments and command prefixes". The
  diff drops every word of the segment, substitutions included; that difference is finding 1.
- No other disagreement found.

### For hardening (not blocking)

- Quoted substitutions (`say-once list "$(cp a web/legacy/y)"`, and the same with backticks) are
  allowed on main and HEAD alike; scope cannot see into a quoted word.
- `add` now loads `.env` values on every call, also for a scoped rule with no overlaps, where
  nothing is printed that needs them.
- `tests/test_scope.py`: three blank lines before `class SayOnceExempt` and one after it.
- `say-once cp a web/legacy/y` is no longer refused; nothing is written, so this is the intended
  exemption, but it shows that any word after `say-once` is trusted.
- The accepted side effect (a scrubbed block differs from the raw render until the next
  SessionStart) is recorded above and stands.

### Mutation

Prediction, written before the change: neutering `remember._block_report`'s
`return _scrub("\n".join(lines), env)` to `return "\n".join(lines)` fails exactly
`test_add_global_block_report`, `test_block`, `test_forget` and `test_supersede` in
`test_cli_scrub`; `test_add_overlap_list`, `test_list` and the rest of the suite stay green.
Result: 283 run, exactly those 4 failed. Reverted with `git checkout` on the file; `git status`
and `git diff --stat` were empty afterwards. (The audit names no mutation by the executor.)

### Gates

- Unit suite: 283 OK, 12.99 s (13.09 s wall).
- No-git run: 283 OK, 20 skipped.
- `tests/run-py39`: 283 OK, 22 skipped.
- `claude plugin validate solution`: passed with warnings.
- `./check`: only the README FAIL; "no secrets" PASS.
- Secret search over the added lines of `git diff main...HEAD`: one hit, `self.token =
  gh_token()`, a runtime builder, not a value. No literal secret.
- `git merge-tree --write-tree main HEAD`: clean (main is the merge base).
- Each commit on its own (`20d5d52`, `c7a80f8`, `f1023cb`): suite OK and no-git run OK.
- E2E: not run, as the task says.

## Fixes

Revision 3, after the landing review. One commit, `fix(scope): judge a say-once segment whole
when it holds a substitution`, then this audit update.

- Finding 1 (regression): `_exempt_say_once` now applies no exemption to a say-once segment when
  any of its words holds a backtick, `$(`, `>(` or `<(`. The check sits inside the helper; no
  other function and no module constant changed. Two tests added to `SayOnceExempt`:
  `` say-once list `cp a web/legacy/y` `` and `say-once list >(tee web/legacy/y)` are refused once
  on an unshown `web/legacy/**` rule, then allowed. Both were seen failing on the code before the
  fix (allowed instead of refused), and pass after it.
- Finding 6 (audit wording): the Fix 2 section now says that every word of an exempt say-once
  segment is dropped, not only path arguments, and names what stays judged. The review's other
  wording point stands as written: `_exempt_say_once` calls `split_segments`,
  `strip_assignments`, `_split_redirects` and `relpath_of`, and receives `bash_touches`' result
  from `rules_for_call`.
- Not changed: the "for hardening" items (quoted substitutions, `.env` loaded on every `add`,
  blank lines in `test_scope.py`, `say-once <anything>` trusted) are outside this round.
- While working I created a `solution/lib/say_once/__pycache__` folder by importing the package
  without `-B` during an inspection; `test_packaging` caught it and I deleted it. None was
  committed.

### Gates (fix round)

- Unit suite: 285 OK, 13.0 s wall.
- No-git run: 285 OK, 20 skipped.
- `tests/run-py39`: OK, 22 skipped.
- `claude plugin validate solution`: passed, with the existing `bin/` warning.
- `./check`: only the README FAIL; "no secrets" PASS.
- Secret search over the added lines against main: no hit.
- E2E: not run, as the task says.
