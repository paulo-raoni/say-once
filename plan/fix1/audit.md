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
  not exempt: a say-once segment where any raw token, before redirects are split off (so a
  redirect's operand included, as in `> >(tee x)` or `< <(cp a x)`), holds a backtick, `$(`, `>(`
  or `<(` is judged whole, exactly as on main (corrected in fix round 2); every other segment of
  the command is judged as on main.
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

## Landing review 2

Verdict: **rework**. Reviewed at `ce14c02` against main `c076e03` (merge base `95473f8`), by a
context that did not write the lane and did not do the first review. One reason: finding 1 is
fixed for substitutions that are words of the say-once segment, but not for a process
substitution used as a redirect target, so four writes into a scoped path that main refuses once
are still let through by HEAD (finding 1 below).

### Findings

1. **Regression, still open: a process substitution after a redirect operator stays exempt.**
   With an unshown rule on `web/legacy/**`, main refuses once and HEAD allows (also allowed at
   `91791b5`, so the first review's finding 1 is only partly fixed):
   - `say-once list > >(tee web/legacy/y)`
   - `say-once list 2> >(tee web/legacy/y)`
   - `say-once list >> >(tee web/legacy/y)`
   - `say-once list < <(cp a web/legacy/y)`

   Cause: the new check looks at `words`, the output of `_split_redirects`. There `>(` is taken
   as the target of `>` (and for `<` the `<(` word is dropped), so no remaining word holds `>(`
   or `<(`; `tee web/legacy/y` stays as plain say-once words and is dropped by the exemption. The
   redirect target `>(` itself resolves to no scoped path. A repair inside the boundary: test the
   segment's raw tokens (before `_split_redirects`, as `_exempt_say_once`'s first loop already
   has them) for a backtick, `$(`, `>(` or `<(`, not only the remaining words; add the
   `> >(...)` and `< <(...)` cases to `SayOnceExempt`.
2. **The two cases of the fix round are fixed.** `` say-once list `cp a web/legacy/y` `` and
   `say-once list >(tee web/legacy/y)` are refused once, as on main; so are
   `say-once list <(cp a web/legacy/y)`, `say-once list $(cp a web/legacy/y)`,
   `` say-once list --x=`cp a web/legacy/y` ``, `` say-once list `true` web/legacy/y ``,
   `` say-once list > `cp a web/legacy/y` `` (allowed at `91791b5`, refused on HEAD) and
   `say-once list > $(cp a web/legacy/y)`.
3. **The previous bypass list, each compared with main, is unchanged: all refused once on both.**
   `>`, `>>`, `2>`, `&>`, `./web/legacy/y`, `;`, `&&`, `||`, `&`, `| tee`,
   `cp x/say_once_run.py web/legacy/y`, `FOO=1 say-once ...`, `cd web/legacy && say-once list > y`,
   `cd web && say-once list > legacy/y`, `env say-once ...`, `python3 lib/say_once_run.py ...`,
   `(say-once list) > ...`, `{ say-once list; } > ...`, `(say-once list; cp a web/legacy/y)`, and
   the three heredoc forms. `bash -c "say-once list; echo > web/legacy/y"` is allowed on both (not
   a regression). The exemptions hold: `say-once add --text t --quote q --by person --path
   'web/legacy/**'` is allowed on HEAD (refused once on main, the intended change) and
   `say-once list` is allowed on both. The same probe gives the same results on the merged tree.
4. **Secrets: no command prints them, S4's included.** On the merged tree, a runtime-built token,
   an exact `.env` value under `API_TOKEN` (randomised per run) and a random 40-character string
   were hand-edited into three rules (text, why, `fails`, keywords, a path), and in a second run
   into text and keywords only. `add` (overlap and global), `list`, `list --all`, `block` (before
   and after a block exists), `tidy`, `supersede`, `forget`, `strike` (first, second that blocks,
   third on a blocked rule, `--command`, unknown id), `unblock` (blocked, not blocked, bad id), a
   failing `forget`, `--help` and every command's `--help` print none of the three values on
   stdout or stderr. `strike` and `unblock` print only the rule id and fixed text, never stored
   content; they do not leak. On main, `add` (overlap), `list` and `list --all` leak all three
   values, as the first review found.
5. **Audit versus diff.** The corrected Fix 2 wording says a say-once segment "whose words hold a
   backtick, `$(`, `>(` or `<(` is judged whole, exactly as on main". The diff checks the words
   left after redirects are split off, so a `>(`/`<(` that follows a redirect operator does not
   count; that difference is finding 1. The `## Fixes` section otherwise matches the diff: one
   line in `_exempt_say_once`, its docstring, and two tests; nothing else in `solution/` changed
   since `91791b5`.

### For hardening (not blocking)

- A say-once `add` whose quoted text holds a backtick or `$(` (for example `--text 'use `x`'`)
  together with a scoped `--path` is now refused once, as on main, since the segment is judged
  whole; a false positive the person can retry through.
- `say-once list $(true)web/legacy/y` is allowed on main and HEAD alike.
- The items carried from the first review stand: quoted substitutions are invisible to scope,
  `.env` is loaded on every `add`, the blank lines around `class SayOnceExempt`, and any word
  after `say-once` is trusted.

### Mutation

Prediction, written before the change: replacing `re.search(r"`|\$\(|[<>]\(", w) for w in words)`
in `_exempt_say_once` with `False for w in words)` fails exactly
`SayOnceExempt.test_backtick_substitution_is_still_judged` and
`SayOnceExempt.test_process_substitution_is_still_judged`; the other 283 stay green.
Result: 285 run, exactly those 2 failed. Reverted with `git checkout` on the file; `git status`
and `git diff --stat` were empty afterwards. (A first attempt with `sed` matched nothing, changed
nothing, and ran green; it is not counted.)

### Gates

- Unit suite: 285 OK, 12.48 s wall.
- No-git run: 285 OK, 20 skipped.
- `tests/run-py39`: 285 OK, 22 skipped.
- `claude plugin validate solution`: passed with warnings.
- `./check`: only the README FAIL; "no secrets" PASS (99 files).
- Secret search over the added lines of `git diff main...HEAD`: no token shape, key, credential
  URL or long encoded string; the test values are built by concatenation (`gh_token()`,
  `"Plum" + "Harbor" + "93q"`).

### Merged tree

`git merge-tree --write-tree main HEAD` is clean (tree `e050459`). A throwaway
`git commit-tree` (parents main and HEAD, no ref) was checked out detached under the scratch
folder: suite 317 OK (13.54 s wall), no-git run 317 OK, 20 skipped, with S4's `enforce.py`
present. The four regressions of finding 1 reproduce there. The worktree was removed and no
branch was created.

## Fixes 2

Revision 4, after landing review 2 (its finding 1). One commit, `fix(scope): check a say-once
segment's redirect operands for substitutions`, then this audit update.

- Cause, as the review found: the substitution check read the words left after
  `_split_redirects`, which takes the word after `>`, `>>` or `2>` as a target and drops the word
  after `<`; a `>(…)` or `<(…)` there was never seen.
- Change: `_exempt_say_once` keeps each segment's raw tokens (after `split_segments`, before
  assignments and redirects are stripped) and runs the check on them. Only that helper changed.
- Tests added to `SayOnceExempt`, all four seen failing on the code before the change (allowed
  instead of refused), all passing after it: `say-once list > >(tee web/legacy/y)`,
  `say-once list 2> >(tee web/legacy/y)`, `say-once list >> >(tee web/legacy/y)` and
  `say-once list < <(cp a web/legacy/y)`; each is refused once on an unshown `web/legacy/**`
  rule, then allowed.
- Audit: the Fix 2 "what is not exempt" sentence now says the check covers raw tokens, redirect
  operands included. The `## Fixes` sentence ("any of its words holds …") is left as it was: it
  describes revision 3's code, which this round replaces.

### Gates (fix round 2)

- Unit suite: 289 OK, 12.7 s wall.
- No-git run: 289 OK, 20 skipped.
- `tests/run-py39`: OK, 22 skipped.
- `claude plugin validate solution`: passed, with the existing `bin/` warning.
- `./check`: only the README FAIL; "no secrets" PASS.
- Secret search over the added lines against main: no hit.
- E2E: not run, as the task says.

## Landing review 3

Verdict: **land**. Reviewed at `166a171` against main `c076e03` (merge base `95473f8`), by a
context that did not write the lane and did not do either earlier review. Landing review 2's
finding 1 is fixed, no write into a scoped path that main refuses is let through by HEAD, and no
CLI command prints a secret.

### Findings

1. **Landing review 2's finding 1 is fixed.** With an unshown rule on `web/legacy/**`, each of
   `say-once list > >(tee web/legacy/y)`, `say-once list 2> >(tee web/legacy/y)`,
   `say-once list >> >(tee web/legacy/y)` and `say-once list < <(cp a web/legacy/y)` is refused
   once, then allowed, on HEAD, on main and on the merged tree. So are the neighbouring forms
   `&> >(…)`, `>| >(…)`, `1> >(…)`, `0< <(…)`, `2>&1 > >(…)`, `>>(…)` and `2>>(…)` with no space,
   `<<(…)`, `<<< $(…)`, `` <<< `…` ``, `< $(…)`, a `<<'EOF' > >(…)` heredoc, `cat <<EOF |
   say-once list > >(…)`, the `python3 lib/say_once_run.py`, `/usr/bin/say-once`, `"say-once"`
   and `s'ay-once'` spellings, `cd web/legacy && say-once list > >(tee y)` and
   `X='>(' say-once list > >(…)`.
2. **No regression found.** 129 forms were compared on main, HEAD and the merged tree:
   substitutions (bare, in a flag, in an assignment, in `${x:-…}`), every redirect operator with
   and without spaces, fd numbers, `<>`, separators (`;`, `&&`, `||`, `&`, `|`, `|&`, newline),
   heredocs, `env`, `command`, `exec`, `nohup`, `timeout`, `sudo`, `time`, `!`, `coproc`,
   subshells and groups, `cd` chains, quoting tricks, `$IFS` and brace expansion. Every form main
   refuses once is refused once on HEAD and on the merged tree, with four exceptions, none of
   which writes into `web/legacy` (each run in a real bash against a stub `say-once`):
   - `say-once add --text t --quote q --by person --path 'web/legacy/**'`, with or without
     `> /dev/null 2>&1`: the intended exemption.
   - `say-once list >$IFS web/legacy/y`: bash stops with "ambiguous redirect"; nothing is written.
   - `say-once list >\(tee web/legacy/y\)`: writes a file named `(tee` in the current folder;
     `web/legacy/y)` is only an argument.
   - `` say-once list $'\x3e' web/legacy/y ``: a literal `>` argument, not a redirect.

   `say-once list` is allowed on all three trees.
3. **Secrets: no CLI command prints one.** On the merged tree, a runtime-built `ghp_` token, a
   random `.env` value under `API_TOKEN` and a random 40-character string were hand-edited into
   three rules (text, why, keywords, one path). `add` (overlap and global), `list`, `list --all`,
   `block` (before and after a block exists), `tidy`, `strike` (`--command`, `--path`, bare, bad
   id), `unblock` (blocked, not blocked, bad id), `supersede`, `forget` (and a bad id) and
   `--help` printed none of the three values on stdout or stderr. The same probe on main finds
   all three in `add` (overlap), `list` and `list --all`, so it can see a leak.
4. **Audit versus diff: they agree.** `## Fixes 2` matches the diff since `c079362`: one helper,
   `_exempt_say_once`, now keeps each segment's raw tokens (before assignments and redirects are
   stripped) and runs the substitution check on them; its docstring; four tests. The corrected
   Fix 2 sentence describes that code.

### For hardening (not blocking)

- Quoted substitutions are invisible to scope on main and HEAD alike:
  `say-once list "$(cp a web/legacy/y)"`, `` say-once list "`cp a web/legacy/y`" ``,
  `say-once list > "$(cp a web/legacy/y)"`.
- Forms allowed on main and HEAD alike: `say-once list $(true)web/legacy/y`,
  `say-once list > web/leg*/y`, `say-once list > ${IFS}web/legacy/y`,
  `say-once list${IFS}>${IFS}web/legacy/y`, `say-once${IFS}list;cp${IFS}a${IFS}web/legacy/y`,
  `say-once list > $'web/legacy/y'`, `say-once list > $PWD/web/legacy/y`,
  `say-once list >${HOME}/../../web/legacy/y`, `say-once list ${x:=web/legacy/y}`,
  `cd web/legacy; say-once list $(cp a y)` and `bash -c "say-once list; echo > web/legacy/y"`.
- A say-once `add` whose text holds a backtick or `$(` together with a scoped `--path` is refused
  once, as on main (a false positive the person can retry through).
- Carried from the earlier reviews: `.env` is loaded on every `add`, the blank lines around
  `class SayOnceExempt`, and any word after `say-once` is trusted.

### Mutation

Prediction, written before the changes:
- A: `… for t in tokens)` changed to `… for t in words)` in `_exempt_say_once` (the check reads
  the words left after redirects, as at revision 3). 289 run, exactly the four new tests fail
  (`test_process_substitution_after_redirect_is_still_judged`, `…_after_stderr_redirect_…`,
  `…_after_append_…`, `…_after_input_redirect_…`); the rest stay green.
- B: `re.search(r"`|\$\(|[<>]\(", t) for t in tokens)` changed to `False for t in tokens)`.
  289 run, exactly six fail: the four above plus `test_backtick_substitution_is_still_judged`
  and `test_process_substitution_is_still_judged`.

Result: A, 289 run, exactly those 4 failed. B, 289 run, exactly those 6 failed. Each was reverted
with `git checkout` on the file; `git status --short` and `git diff --stat` were empty afterwards.

### Gates

- Unit suite: 289 OK, 12.50 s wall.
- No-git run: 289 OK, 20 skipped.
- `tests/run-py39`: 289 OK, 22 skipped.
- `claude plugin validate solution`: passed with warnings.
- `./check`: only the README FAIL ("still the challenge brief"); "no secrets" PASS (99 files).
- Secret search over the 517 added lines of `git diff main...HEAD`: no token shape, key,
  credential URL or long encoded string; the only long-string hits are test method names.
- Each commit on its own (suite and no-git run, in a detached scratch checkout):
  `20d5d52` 279 OK, `c7a80f8` 283, `f1023cb` 283, `91791b5` 283, `9d5072e` 285, `ce14c02` 285,
  `c079362` 285, `f177b84` 289, `166a171` 289; every no-git run OK, 20 skipped.

### Merged tree

`git merge-tree --write-tree main HEAD` is clean (tree `c94f839`). A throwaway
`git commit-tree` (parents main and HEAD, no ref) was checked out detached under the scratch
folder: suite 321 OK (14.01 s wall), no-git run 321 OK, 20 skipped, with S4's `enforce.py`
present. The probes of findings 1 to 3 were run there. The checkout was removed and no branch was
created.
