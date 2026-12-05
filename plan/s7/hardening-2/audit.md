# Audit: S7 lane hardening-2

Model: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/hardening-2` from main 03b86d6, five commits, one per item.
Nothing pushed. All five items done; nothing cut.

## Conflicts with the contract

None. TASK.md and CLAUDE.md agree. One slip of mine, undone (see "Slip").

## Findings by item

1. **H2.** `_BRACKET_CLASS` (the critique's pattern) turns every bracket class into `?` in `names_env_file`.
   `.[ef]nv`, `.[!x]nv`, `.[^x]nv`, `.[a-z]nv`, `.[[:alpha:]]nv` and `.[]e]nv` are refused with `.env`;
   `docs/[a-z]*.md`, `.*v`, `.*[v]` and ordinary Markdown brackets stay allowed.
   - `Routes.test_b1_glob_forms`, the one existing test changed. Before: `(".e*", ".[ef]nv", ".[!x]nv", ".[[:alpha:]]nv")`.
     After: `(".e*", ".*v", ".*[v]")`. The three refused forms are gone, two replacements added, so the tuple is
     one shorter (the revision's "three become refused, two replacements" gives 3 forms, not 4). Every assertion
     and the `>= 2` threshold are unchanged; the test now sees 3 allowed forms.
2. **find on the store.** Lines are joined, quotes removed and braces expanded before a `find` is read
   (`_find_words`, `_find_writes_store`); `_STORE_IN_TEXT` also ends at a backtick or `)`. Closes the brace,
   quoted, backslash-newline and substitution forms, and `rm -rf $(echo .say-once)`. The "path cannot be
   known" clause is dropped as the revision says; the ordinary `find` controls (`$(git rev-parse ...)`, `$(pwd)`,
   `` `pwd` ``, `$TMPDIR`) stay allowed. `bash_writes_store` now joins backslash-newline once at the top, so
   it applies to every store check, not only `find`.
3. **H1.** The stdin branch of `_ONE_LINER` allows `<<` with no space, `-X`/`-W` with their value, and
   `/dev/stdin`, `/dev/fd/0`, `/proc/self/fd/0`. Controls: the six of `test_controls_allowed`, plus
   `python3 -m json.tool -`, `python3 -X dev x.py <<EOF`, `python3 -W ignore x.py - CLAUDE.md`.
4. **Reason at recall.** Fixed at scope (refusal, reminder, prompt keyword), enforce (block line, lift refusal,
   "maybe" context) and failures (refusal). Each scrubs text, why, who, scope, forbidden code, glob/prefix, hit
   one by one, then scrubs the joined line without the prose pass and marks the answer `fields_scrubbed`, so
   `main.build_output` does not undo it. `list`, recall, the CLAUDE.md block, the strike line and the cue line
   are untouched. Tests: each of the three places, four rule texts (keyword at the end and in the middle,
   "password", "api key"), recall/`list` as controls.
   - The other-fields test needs a prose-only secret ("the password is X") hand-edited into the stored rule:
     `store.add` scrubs a forbid or path on write, and `password = X` is caught by the non-prose passes anyway.
     I made each of three per-field scrubs fail the test by removal (forbid in enforce, scope in scope, hit in
     failures).
5. **Placeholders.** One trailing `.,;:)` is set aside, and only for an all-caps word or 1 to 3 digits
   (`_FLAG_PLACEHOLDER`); references already passed by their first character. Controls still redacted:
   `--password Sunflower!`, `--pass 123!`, `--password Dragon?`, `--password sunflower.`, `--password hunter2!`.
   README line 209 (plain word, number, placeholder not redacted) still holds; no README change.

## Gates

1. Fast suite, median of three: main 22.17 s (615 tests), branch 24.7 s (628 tests). +2.5 s, all of it the new
   `test_hardening_2.py` (hook-level tests start real processes, 4 s on its own for 13 tests). Not trimmed; the
   suite budget (P6) is the owner's.
2. `SAY_ONCE_TEST_NO_GIT=1`: 628 OK (skipped 39). `tests/run-py39`: ran under docker, 628 OK (skipped 41).
3. `claude plugin validate solution`: passed with warnings (the tool's own). `./check`: all PASS (254 files, no secrets).
4. Secret search over the added lines (373): the plugin's scrubber flagged only comment and test lines that
   name made-up values (`Zq7hunterXy`, `Sunflower`, `Dragon`). No credential shape.
5. Sorted `-v` results, main vs branch: 13 added lines (the 13 new tests), none removed or changed. The edited
   test keeps its name and passes.
6. Mutation. Prediction, written before: neutering the brace expansion in `_find_words` fails exactly one
   subtest, `find .say-once -{delete,true}`, and nothing else. Result: exactly that one failure out of 628.
   Reverted (`git checkout`); tree status clean.
7. Scrubber over README, plugin files and plan docs, main vs branch: 3 differing lines, all in
   `plan/s7/hardening-1/audit.md:283-285`, which quote the item-5 repros (`--token TOKEN.` and its siblings).
   They were redacted on main and are kept now. Intended.
8. E2E: none. The scope refusal changes only in the reason (the first word of "(why:" is kept), and the hook
   tests prove each place through the real hook process.

## Only the owner can confirm

- Whether +2.5 s on the fast suite is acceptable (P6). Nothing here needed the e2e run.

## Slip, undone

My first item-5 edit and test file landed in the main checkout (`/home/raoni/projects/say-once`) because a
`cd` pointed there. I moved them to the worktree, restored `solution/lib/say_once/secrets.py` with
`git checkout`, and deleted the stray `tests/test_hardening_2.py` there. `git status` of `solution` and `tests`
in main is clean again. The plan files in main were not touched.

## Found, not done (same on main)

- `find . -name '*.json' -delete` can delete the store; `find .say-once -type f | xargs rm` is allowed.
- The obfuscated `find $(printf '.say-%s' once) -delete` stays open, and so does `D=$(printf ...); rm -rf $D`.
  Known limit for `plan/hardening.md` (outside this lane's boundary).
- The CLAUDE.md block, applied with its `[secret]` reason, never matches the store afterwards
  (`block_matches` and `in_block_on_disk` compare with the unscrubbed render). Critique finding 6, not an item
  here; a candidate for its own slice.
- `--token env:CI_TOKEN)` is redacted by a path other than the flag rule; not changed.

## Landing review

Reviewer: a fresh context that did not write this lane, on Opus 5.5 (claude-opus-5-5). I read the
diff against main 03b86d6, not the claims above, and probed `guard.on_PreToolUse`, the real hook
binary and real bash on scratch projects. Mutations ran on a scratch `git archive` of HEAD; the
worktree was never changed except by this section.

**Verdict: rework.** Item 2 leaves the store deletable through the very brace form it closes.
Everything else holds.

### Rework finding (blocks landing)

1. **Item 2, brace expansion is closed only up to the helper's bounds.** `_find_words` reuses
   `_brace_forms`, which expands at most 4 nested groups and keeps at most 64 forms; an unexpanded
   word is then read as neither an action nor a write. Both of these are allowed by the real
   PreToolUse hook, and in real bash each deletes `.say-once/` whole:
   - `find .say-once -{{{{{delete,true},true},true},true},true}` (5 levels);
   - `find .say-once -{true,true,...(70 times)...,delete}` (more than 64 alternatives).

   The fix is small: in a `find` that names the store, a word that still holds a `{...,...}` group
   after expansion, or an expansion that hit the limit, counts as a write. The same class also
   has `find .say-once $'-delete'` (ANSI-C quoting, which `shlex` does not remove), allowed and
   deleting. Add the three as fails-before tests. `find .say-once -dele${x}te` (an empty variable
   inside the word) is open too; a known-limit line is enough for that one.

### Findings by item

1. **H2.** The six classes of the test and `.[e-f]n[v]`, `.[[:lower:]][[:alpha:]]v`,
   `.[[:alpha:][:digit:]]nv`, `.[]]nv` are refused; the ten bracket controls of critique finding 2
   keep main's verdict. Still open, also on main, all expand to `.env` in bash:
   `.[[=e=]]nv`, `.[[.e.]]nv` (equivalence and collating classes) and `.[!]]nv` (the one-character
   substitution runs first and turns `[!]` into `!`). The backstop catches what they write; a
   known-limit line or a follow-up, not a blocker.
   - **The test edit keeps its purpose.** Assertions and the `>= 2` threshold are unchanged. With
     the guard made to refuse `.*v` and `.*[v]` (scratch copy), it fails "0 not greater than or
     equal to 2". The tuple is `(".e*", ".*v", ".*[v]")`, while the critique wrote
     `(".e*", ".*v", ".*[v]", ".[[:alpha:]]nv")`. Dropping the fourth form removes one backstop
     subtest of a guard-refused form; the test's claim (two allowed forms caught after the write)
     is untouched. A small deviation, recorded above by the executor, not a blocker.
2. **find and substitution.** All repros of the critique are refused, plus `.say-o{nce,x}`,
   `.say-o\<NL>nce`, `'find'`, `f\ind`, `-d{e,}lete`, `$(echo .say-once)/rules`,
   `rm -rf "$(echo .say-once)"`. Controls allowed: `find .say-once -exec cat|grep|jq`, `-exec grep
   -e -delete {} +`, `find . -name '*.py' -delete`, `$(git rev-parse ...)`, `` `pwd` ``, `$(pwd)`,
   `$TMPDIR`, `cat $(echo .say-once)`. Open, also on main: `find .say-once | xargs rm`. See the
   rework finding.
3. **H1 stdin.** All three repros refused, plus `-X dev /dev/stdin`, `-u -X dev -W ignore -`,
   `/dev/fd/0<<`, `-X importtime=1 -`, `ruby /dev/stdin`. All thirteen controls (the six, `-m
   json.tool -`, `-X dev x.py`, `-X utf8 manage.py`, `-W ignore x.py -`, `x.py <<EOF`, `-m pytest
   /dev/stdin`, `-m pytest -k`) stay allowed. `node -r fs /dev/stdin` and `node --require fs -`
   stay allowed (the critique made `-r` optional; the backstop covers it).
4. **The "already scrubbed" mark.** Every caller of `_body`, `refusal_line`, `context_line`,
   `_block_body` and `_blocks_what` passes the field scrubber; `id` and `said_at` are format-checked
   by the store; the lift id must match `ID_RE`. I planted secrets by hand into the stored rule
   (text, why, name, path, command, keyword, glob, forbid, fails), six kinds (a `.env` value,
   `ghp_`, `AKIA`, "the password is X", "my token: X", a URL password), with a plain and a
   symlinked `.say-once`, and fired the scope write, prompt keyword, command scope, enforce sure,
   maybe and lift, and failures hooks through the real binary: 204 of 216 fired (the 12 others are
   forbid rules, which never give a "maybe"), 0 leaks on the branch, 0 on main. The harness does
   see leaks: with the field scrubber neutered it found 28. The CLAUDE.md block, `list` and recall
   are untouched.
5. **Placeholders.** The four passwords and `hunter2!`, `Hunter2,`, `Sunflower)`, `x.`, `1234.`,
   `12345,`, quoted values stay redacted. Newly printed: an all-caps word or a 1-3 digit number
   followed by one `.,;:)` (`--password HUNTER.`, `--api-key ABCDEF)`), the same shapes main
   already prints without the mark, as the revision asked. `--password Sunflower;` and
   `-p Sunflower.` print on main and on the branch alike: not this lane's, worth a follow-up.

### Regression, e2e, mutation

- **Sorted `-v`:** main 615, branch 628; the diff is exactly the 13 new tests, none removed or
  changed; `test_b1_glob_forms` keeps its name and passes.
- **Own words:** the branch scrubber, run over `solution/`, README and the plan docs, redacts no
  line main does not; it redacts 13 fewer (the item-5 quotes and their comments). No printed
  sentence of the plugin is redacted by the change.
- **E2E skip: justified.** Revision 1 waived it with a reason; only one word of a reason changes,
  and each place is proven through the real hook process.
- **Mutation (mine, not the brace line).** Prediction, written first: `scope.field_scrubber`
  returning its input fails exactly `test_other_fields_are_still_scrubbed` and nothing else; in my
  harness the prose kinds leak at scope and enforce, failures never, shapes and `.env` values
  never. Result: exactly that one failure out of 628. Harness: 28 leaks, all of the kind
  "the password is X" at scope and enforce, none at failures, none of shapes or `.env`, as
  predicted; "my token: X" did not leak, which I had predicted it would (a non-prose pass catches
  it). The mutation lived only in a scratch copy, now deleted.

### Gates

- Fast suite, median of three: main 22.38 s (615), branch 25.07 s (628), +2.7 s. The budget is
  the owner's (P6).
- `SAY_ONCE_TEST_NO_GIT=1`: 628 OK, 39 skipped. `tests/run-py39`: 628 OK, 41 skipped.
- `claude plugin validate solution`: passed with warnings. `./check`: all PASS.
- Secret search over the 455 added lines (token-shape regexes and the scrubber): only made-up
  values in tests, comments and this audit; no credential.
- Merged tree: main is still 03b86d6, the branch's base, so the merge is a fast-forward and the
  merged tree is the tested tree.
- Main checkout: `git status --short -- solution tests` is empty, and no `__pycache__` there.
- README: no line changed and none made false by this lane, beyond the rework finding, which
  the "disguised command" known limit does not excuse for a form the lane set out to close.

## Fix round

Revision 2, one `fix(guard)` commit. In a `find` that names the store, `_find_unreadable` now counts as a
write: a word that still holds a `{a,b}` group after expansion (nesting deeper than `_brace_forms` goes), an
expansion cut at its 64-form limit, and any `$'...'` (ANSI-C) quoting, which `shlex` does not remove.
- Fails-before tests (added to `Item2StoreThroughFind.test_denied`): the 5-level nested brace, the 70-alternative
  brace and `find .say-once $'-delete'`. With the new check disabled, exactly these three fail; restored.
  `find .say-once -exec cat {} \;` and the other controls stay allowed.
- Gates after the fix: 628 tests OK; no-git run OK; `tests/run-py39` OK; `claude plugin validate` passed;
  secret search over the diff found no credential shape.
- **Known limit, not fixed:** `find .say-once -dele${x}te` (an empty variable inside the word) is still allowed,
  as are the equivalence and collating classes `.[[=e=]]nv`, `.[[.e.]]nv` and `.[!]]nv`; the backstop catches
  what they write.
