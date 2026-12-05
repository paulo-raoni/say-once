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

## Landing review, fix round

Reviewer: the same fresh context as the landing review, on Opus 5.5 (claude-opus-5-5), against
99e7266. Probes went through the real PreToolUse hook binary, and each residual was confirmed in
real bash on a scratch project. The mutation ran on a scratch `git archive` of HEAD.

**Verdict: rework.** The three repros are closed and nothing regresses, but a `find` can still
delete the store through two forms the fix set out to close: `$"…"` quoting on the action word,
and the same brace and `$'…'` tricks moved into the store's name.

### Rework findings (block landing)

1. **`find .say-once $"-delete"`** is allowed. Bash's `$"…"` (locale quoting) gives `-delete`,
   and the store is deleted. `_find_unreadable` looks only for `$'`. Treat `$"` the same way.
2. **The store's name, written with the tricks the fix closed for actions,** hides the store from
   `_find_writes_store`. It returns early because `.say-once` is not seen in the words. All three
   of these are allowed, and each deletes the store in bash:
   - `find .say-$'once' -delete`;
   - `find .say-o{{{{{nce,x},y},z},w},v} -delete` (5 levels);
   - `find .say-o{x,…70 times…,nce} -delete`.

   The branch already refuses `find .say-o{nce,x} -delete`, so this is the same nesting and count
   limit in the name position. A fix: in a `find`, run the unreadable check whenever a word is
   unreadable and the segment could name the store (for example, it holds `.say-` once quoting is
   stripped), not only when `.say-once` is seen whole.

### Findings

- **The three repros are refused** through the real hook. So are these variants: 8 nesting levels,
  63, 70 and 200 alternatives, six groups in one word, `-de$'l'ete`, `-exec $'rm'`,
  `$'\x3b' -delete`, `find $'.say-once'`, a deep brace inside `-delete`, a deep brace inside a
  quoted word, escaped braces, and `cd .say-once && find . -{…}`.
- **False positives: none that matter.** These stay allowed:
  - store reads `-exec cat {} \;`, `-exec cat {} +`, `-exec grep -l foo {} +`, `-exec jq . {} \;`
    and `-name '*.{json,md}' -exec cat {} \;`;
  - outside the store: `find . -name '*.{pyc,pyo}' -delete`, `find . -{name,iname} x -delete`,
    `find . -name $'*.py' -delete`, `find src -name $'a\tb' -exec rm {} +`, a deep brace in
    `find .`, `$(git rev-parse …)` and `` `pwd` ``.

  One read of the store is now refused: `find .say-once -name $'*.json'`. It is rare, and
  refusing it is the safe side. Not a blocker.
- **Not this lane's, open on main too, for a follow-up:** `rm -rf .say-o{nce,x}`,
  `rm -rf .say-$'once'` and the deep-brace `rm` are allowed. Hiding the store's name defeats
  every store tool, not only `find`. `-dele${x}te`, `.[[=e=]]nv`, `.[[.e.]]nv` and `.[!]]nv`
  are recorded as known limits, as Revision 2 asked.
- **The new tests:** three subtests were added to `test_denied`; nothing was removed or loosened.

### Mutation

Prediction, written first: change `len(forms) >= 64` to `> 64`. That is never true, since
`_brace_forms` cuts at 64. I predicted:
- exactly `Item2StoreThroughFind.test_denied` fails, on its 70-alternative subtest, and the other
  627 tests stay green;
- in the hook probe, the 70- and 200-alternative forms become allowed, and so does the
  63-alternative form.

The suite result matched: one failure, on that subtest. The probe matched for 70 and 200. The
63-alternative form stayed refused, against my prediction: its 64 forms fit the limit, so
`-delete` is read directly. The mutated copy is deleted, and the worktree was never changed.

### Gates

- **Sorted `-v`:** 628 against main's 615. Exactly 13 lines are added, none removed, and every
  test passes.
- **Fast suite, median of three:** main 22.32 s, branch 25.02 s.
- **Other runs:** the no-git run is OK (39 skipped), and `tests/run-py39` is OK (41 skipped).
- **Validation:** `claude plugin validate solution` passed with warnings, and `./check` is all
  PASS.
- **Secret search** over the 44 added lines of 99e7266: no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 2

Revision 3, one `fix(guard)` commit.
- `_find_unreadable` treats `$"..."` like `$'...'`.
- `_find_writes_store` runs that check whenever the find's words hold `.say-` (not only `.say-once` whole), so a
  hidden store name is judged too.
- Fails-before tests (added to `Item2StoreThroughFind.test_denied`): `$"-delete"`, `.say-$'once'`,
  `.say-o{{{{{nce,x},y},z},w},v}` and `.say-o{x,...70 times...,nce}`, each with `-delete`. With both changes
  disabled, exactly these four fail; restored. New controls: `find . -name $'*.py' -delete`,
  `find . -name '*.{pyc,pyo}' -delete` and `find .say-once -name '*.{json,md}' -exec cat {} \;` stay allowed.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, `./check` below, no credential
  shape in the diff.
- **Open, not this lane's:** hiding the store's name from other tools (`rm -rf .say-o{nce,x}`,
  `rm -rf .say-$'once'`) is allowed on main too; for the hardening list. `find .say-once -name $'*.json'` (a
  read) is now refused, the safe side.

## Landing review, fix round 2

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against fe5abd0. Revision 3
scopes this round to `$"…"`, the hidden store name for `find`, regressions and secret paths.
Probes went through the real PreToolUse hook binary, and each residual was confirmed in real bash.

**Verdict: rework.** All four repros are closed. But the fix finds a hidden name by the literal
text `.say-`, so moving the same trick one character to the left still deletes the store through
`find`.

### Rework finding (blocks landing)

1. **A hidden store name that splits `.say-` is still allowed,** and each of these deletes
   `.say-once/` in bash:
   - quoting:
     - `find .say$'-once' -delete`;
     - `find .say$"-once" -delete`;
     - `find .sa$'y-once' -delete`;
     - `find .$'say-once' -delete`;
   - deep braces:
     - `find .say{{{{{-,x},y},z},w},v}once -delete`;
     - `find .s{{{{{a,x},y},z},w},v}y-once -delete`;
     - `find .{{{{{say,x},y},z},w},v}-once -delete`;
   - wide braces (70 alternatives):
     - `find .say{x,…,-}once -delete`;
     - `find .s{x,…,a}y-once -delete`.

   Any fixed fragment can be split the same way. Two bounded options:
   - (a) Strip the `$` from `$'…'` and `$"…"` before `shlex`, which is exact for text without
     escapes. Then, in a `find` with a write action, treat an unresolved brace group or a hit
     limit as naming the store.
   - (b) Refuse any `find` that has a word the guard cannot resolve together with a write action,
     whatever its path. This also refuses the rare `find . -name $'*.py' -delete`.

   Choosing between them is the planner's call.

### Findings

- **The four repros are refused,** and so are these variants:
  - `.say-$"once"`, `$'.say-once'`, `$".say-once"`;
  - `.say-$'once'` with `-exec rm`, and `./.say-$'once'/rules`;
  - a deep brace in the name together with `$'-delete'`;
  - `.say-o{nce,x} $"-de"lete`;
  - a backslash-newline in the name with `$'-delete'`.
- **Read controls stay allowed:** `-exec cat {} \;`, `-exec cat {} +`, `-exec grep -l`,
  `-name '*.{json,md}' -exec cat`, `-type f`.
- **Controls outside the store stay allowed:**
  - `-name $'*.py' -delete`, `-name $"*.log" -delete`, `*.{pyc,pyo}`, `-{name,iname}`;
  - `$'a\tb'` with `-exec rm`, and a deep brace in `find .`;
  - `$(git rev-parse …)`, `` `pwd` ``, and `-name '.say-*' -print`.
- **No secret path** is touched: the change is confined to `find` handling in `guard.py` and its
  tests.
- **No regression.**

### Gates

- **Sorted `-v`:** 628 against main's 615. Exactly 13 lines are added, none removed, and every
  test passes.
- **Fast suite:** branch median 24.94 s (main 22.32 s in the last round).
- **Other runs:** the no-git run is OK (39 skipped), and `tests/run-py39` is OK (41 skipped).
- **Validation:** `claude plugin validate solution` passed with warnings, and `./check` gave
  "All good".
- **Secret search** over the added lines of fe5abd0: no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 3

Revision 4, one `fix(guard)` commit. The pattern fixes of rounds 1 and 2 are replaced by one rule:
a `find` with a write action (`-delete`, `-execdir`, `-okdir`, `-fprint*`, `-fls`, or `-exec`/`-ok` of a
non-reader) is refused when it holds a word the guard cannot resolve, whatever its path. Unresolved means a
`{a,b}` group left after expansion, an expansion cut at 64 forms, or `$'...'` / `$"..."` quoting. A word that
could itself be the action (it starts with `-` or `{`, or the quoting touches other text) is refused even with
no visible write action. The `.say-` text trigger from revision 3 is removed. A `find` that names the store and
writes, and the read-only finds, are judged as before.
- `$(git rev-parse ...)`, `$(pwd)`, `` `pwd` `` and `$TMPDIR` in a path are not counted as unresolved (revision 1
  keeps them allowed); a substitution that names `.say-once` is still caught by the store-name check.
- Tests: all nine review repros, the earlier rounds' repros, and class cases outside the store (`-name $'*.py'
  -delete`, `-name $"*.log" -delete`, a deep brace in a `-name` pattern with `-delete`, `-exec rm` with a
  trailing `$'a'`). All read controls stay allowed, and `find . -name $'*.py' -print` too.
- **Accepted cost:** `find . -name $'*.py' -delete` and `find . -name $"*.log" -delete`, and a `-name` with an
  over-deep or over-wide brace plus `-delete`, are now refused. Rare; the safe side.
- **Mutation.** Prediction, written first: changing `if found and (hide or _find_has_write(words))` to
  `if found and hide` fails only `test_denied` subtests whose unresolved word does not start with `-` or `{` and
  is not glued to other text (the brace-in-name cases, the `-name` quoted and brace cases, the `-exec rm ... $'a'`
  case); `$'-delete'`-style and `-{{{{{delete...` cases and every control stay green; no other test fails.
  Result: exactly those 11 subtests failed in `test_denied`, nothing else. Reverted; the tree matches the diff.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the diff.

## Landing review, fix round 3

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against 06b5d96. I ran every
probe through the real PreToolUse hook binary and checked each `find` that was allowed in real
bash on a scratch store. The mutation ran on a scratch `git archive` of HEAD.

**Verdict: rework.** All 26 repros from earlier rounds are refused. But a `find` can still hide
its action inside `$'…'` quoting with a backslash escape, and the rule is meant to cover that
quoting. The "could itself be the action" test only looks for a `-` right after `$'` or `$"`,
or for quoting glued to text before it, so an escaped `-` or quoting glued after it slips
through.

### Rework finding (blocks landing)

1. **A `find` hole that this rule should catch.** Each command below is allowed by the hook, and
   in bash each one deletes the store or writes into it:

   | Command | Effect in bash |
   |---|---|
   | `find .say-once $'\x2ddelete'` | deletes the store |
   | `find .say-once $'\055delete'` | deletes the store |
   | `find .say-once $'\055'delete` | deletes the store |
   | `find .say-once $'\x2d'{delete,true}` | deletes the store |
   | `find .say-once $'\x2dexec' rm {} \;` | deletes the rule files |
   | `find .say-once -mindepth 1 $'\x2dfls' .say-once/x` | writes `.say-once/x` |

   Fix options, either works:
   - count any `$'…'` that holds a backslash, or is glued to text after it, as possibly the
     action;
   - simpler: count any `$'…'` or `$"…"` in a `find` as possibly the action. The cost is a rare
     `find . -name $'*.py' -print`.

   Add these six as tests that fail before the fix.

### Other findings

2. **An untested branch (the mutation survived).** I wrote this prediction first: changing
   `word.startswith(("-", "{"))` to `word.startswith("-")` leaves all 628 tests green. That is
   what happened. In the hook probe, `find .say-once {{{{{-delete,x},y},z},w},v}` and
   `{-delete,x}{a,b}{c,d}{e,f}{g,h}` became allowed on the mutant and stay refused on HEAD, as
   predicted. Add one of them to `test_denied`. The mutant copy is deleted; the worktree was
   never changed.
3. **The cross-tool name-hiding class (on the hardening list, does not block).** These forms are
   allowed, and `rm` with the same names is allowed too:
   - globs: `find .say-onc? -delete`, `.say-*`, `.say-on[c]e` and `.s*y-once` (the first and
     third were confirmed deleting in bash);
   - name tests: `find . -path '*say-once*' -delete` and `find . -name '.say-*' -exec rm -rf {} +`;
   - a `cd` chain: `cd .say-onc? && find . -delete`;
   - unknown variables: `find "$D" -delete` and `find $SAY_STORE -delete`;
   - broad finds: `find -L . -name '*.json' -delete` and `find . -delete`.
4. **Refused, as they should be:** `./*/../.say-once`, `cd .say-once && find`,
   `D=.say-once; find $D`, `-name .say-once -delete` or `-exec rm`, `-o -exec rm`, `, -delete`,
   `-fprint0`, `-fprintf`, `-okdir`, `-exec ln`, `-exec $'\x72m'`, `-exec 'r'$'m'`, and
   `$'\x3b' -delete`.
5. **False positives: none.** All 21 controls stay allowed:
   - reads of the store: `-exec cat {} \;` and `+`, `grep`, `jq`, `-name '*.{json,md}'`;
   - ordinary cleanups: `-delete`, `-exec rm`, `-exec rm -rf`, `sed -i`, `gzip`, `-prune`,
     `__pycache__`;
   - paths from substitutions and variables: `$(git rev-parse …)`, `$(pwd)`, `` `pwd` ``,
     `$TMPDIR`, `$USER`.

   `find . -name $'*.py' -delete` is now refused, a cost the executor accepted.
6. **No regression and no secret path.** Sorted `-v`: 628 against main's 615, exactly 13 added,
   none removed, all passing. The change touches only how `guard.py` reads `find`, and its tests.

### Gates

- **Fast suite:** branch median 25.06 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of 06b5d96:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 4

Revision 5, one `fix(guard)` commit. Any `$'...'` or `$"..."` in a `find` is now refused, with or without a visible
write action, in place of the "could itself be the action" heuristic for quoting (an escape such as `$'\x2d'`
hid the `-`). The brace and limit rules are unchanged.
- Tests: the review's six commands, each failing before the fix (verified on a scratch `git archive` of the
  previous commit), and `find .say-once {{{{{-delete,x},y},z},w},v}`, which pins the `{` branch: with
  `startswith(("-", "{"))` cut to `startswith("-")` it now fails.
- **Accepted cost:** `find . -name $'*.py' -print` (a read, with no write action) is refused too; its control moved
  to the denied list.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the diff.

## Landing review, fix round 4

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against 9dac511. I ran every
probe through the real PreToolUse hook binary. I confirmed each `find` the hook allowed in real
bash, each in a fresh scratch folder holding its own store. The mutation ran on a scratch
`git archive` of HEAD.

**Verdict: rework.** All 33 repros from earlier rounds are refused. But the guard still treats
two expansion forms as plain words: brace sequence expressions (`{x..y}`) and shell expansions
(`$(…)`, backticks, `$VAR`, `${…}`) inside a `find` that names the store literally. Each of the
forms below hides the action, the hook allows it, and bash deletes the store or writes into it.
None of them is a glob, a name test, a variable path or a broad `find`: in every one the store's
name is literal, and only the action is hidden.

### Rework findings (block landing)

1. **Brace sequence expressions.** `_brace_forms` and `_BRACE_GROUP` know only the comma form,
   so a `{x..y}` group is neither expanded nor counted as unresolved.

   | Allowed by the hook | In bash |
   |---|---|
   | `find .say-once -{d..d}elete` | deletes the store |
   | `find .say-once -de{l..l}ete` | deletes the store |
   | `find .say-o{n..n}ce -delete` (the name hidden) | deletes the store |
   | `find .say-once -type f -ex{e..e}c touch {}.w \;` | writes into the store |

   Fix: count any `{…..…}` group as unresolved, the same as a group cut at the limit.
2. **Shell expansion in an action word.**

   | Allowed by the hook | In bash |
   |---|---|
   | `find .say-once $(echo -delete)` | deletes the store |
   | ``find .say-once `echo -delete` `` | deletes the store |
   | `find .say-once $(echo -de)lete` | deletes the store |
   | `find .say-once -de$(echo l)ete` | deletes the store |
   | `A=-delete; find .say-once $A` | deletes the store |
   | `find .say-once ${A:--delete}` | deletes the store |
   | `find .say-once ${A-"-delete"}` | deletes the store |
   | `find .say-once -de${A}lete`, with `A` unset | deletes the store |

   Fix: in a `find` that names the store, refuse any word holding `$` or a backtick outside
   single quotes. The words `$(git rev-parse …)`, `$(pwd)` and `$TMPDIR` stay allowed in finds
   that do not name the store. The cost is a rare read such as `find .say-once -name "$X"`.

### Other findings

3. **The cross-tool class (on plan/hardening.md, does not block).** Still allowed:
   - `find .say-onc? -delete` and `.say-on[c]e`;
   - `find . -path '*say-once*' -delete`;
   - `find "$D" -delete`;
   - `find . -delete`;
   - `eval find .say-once -delete` (a disguised command, like `bash -c`, which the README already
     names).
4. **Allowed but harmless in bash:**
   - `find .say-once -{a..z}elete`: find rejects the unknown words;
   - `find .say-once -delet?`: no file matches, so the word reaches find unchanged;
   - `find .say-once ~-delete`: not a tilde prefix bash expands.
5. **The read controls stay allowed:**
   - store reads: `-exec cat {} \;` and `+`, `grep`, `jq`, `-name '*.{json,md}'`,
     `-name 'r*.json' -print`, `-newer x -ls`;
   - ordinary finds: `-delete`, `-exec rm`, `__pycache__`;
   - paths and patterns from expansions: `$(git rev-parse …)`, `$(pwd)`, `` `pwd` ``, `$TMPDIR`,
     `"$(date +%Y)*"`, `"$PATTERN"`, `-maxdepth {1..1}`.

   `find . -name $'*.py' -print` is now refused, an accepted cost.
6. **Mutation.** Prediction, written first: change `_QUOTED_FORM` to match only `$'`. Exactly 3
   subtests of `test_denied` fail (`$"-delete"`, `.say$"-once"`, `-name $"*.log" -delete`), and
   nothing else does. Result: exactly those 3 failed. The mutated copy is deleted; the worktree
   was never changed.
7. **No regression and no secret path.** The sorted `-v` lists show 628 tests against main's
   615: 13 added, none removed, all passing. The change touches only how `guard.py` reads `find`,
   and its tests.

### Gates

- **Fast suite:** branch median 24.95 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of 9dac511:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 5

Revision 6, one `fix(guard)` commit. A `find` whose words name `.say-once` (after quote removal) is allowed only
if every word is plain (`_find_plain_read`): no `$`, no backtick, no `{` or `}` but the `{}` of `-exec`, no
backslash but the `\;` that ends `-exec`, and every predicate from the read-only list (`-name`, `-iname`,
`-path`, `-type`, `-mindepth`, `-maxdepth`, `-newer`, `-mtime`, `-size`, `-print`, `-print0`, `-ls`, `-prune`,
`-o`, `-a`, `!`, `(`, `)`, plus `-L`/`-H`/`-P` before the paths) or `-exec`/`-ok` of a reader ended by `;` or
`+`. Anything else in such a find is refused, whatever it does. A `find` that does not name the store keeps the
rules of revisions 1-5 (a write action, or a word that could be one, together with an unresolved word), so
`$(git rev-parse ...)`, `$(pwd)` and `$TMPDIR` stay allowed there. `{x..y}` sequences now count as unresolved
like `{a,b}` groups (this is how `.say-o{n..n}ce -delete` is caught).
- Tests: every repro of the review (brace ranges in action and name, `$(...)`, backticks, `$A`, `${A:--...}`,
  `${A-"..."}`, `-de${A}lete`), all earlier named repros (still in the list), and the read controls
  `-exec cat`/`grep`/`jq`, `-print`, `-ls`, `-type f`, `-name 'r*.json' -print`, `-newer x -ls`, quoted
  parentheses. All repros fail on the previous commit (checked on a scratch `git archive`).
- **Accepted cost:** `-name '*.{json,md}'` (any `{` or `}`), `$`, a backtick or a stray backslash in a find on the
  store is refused, even in a read.
- **Mutation 1.** Prediction, written first: dropping `$` from the `$`-or-backtick test fails the seven
  `$(...)`/`$A`/`${...}` subtests and no other. Result: only three failed (`$'-delete'`, `$"-delete"` and
  `A=-delete; find .say-once $A`). My prediction was wrong: a word such as `$(echo` or `-de${A}lete` is not
  in the predicate list, so the allow-list refuses it anyway. The `$` test is load-bearing only for words that
  look plain (`$A`, `$'...'`). Reverted.
- **Mutation 2.** Prediction: accepting any unknown predicate fails the quoted-action and joined-line cases.
  Result: only `find .say-once "-delete"` failed; the joined `-de\<NL>lete` is still caught by the older
  `-delete` text rule, so the layers overlap. Reverted; tree matches the diff.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the
  diff.

## Landing review, fix round 5

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against 9050082. I ran every
probe through the real PreToolUse hook binary and confirmed the residuals in real bash, in fresh
scratch folders. The mutation ran on a scratch `git archive` of HEAD.

**Verdict: rework.** The allow-list holds for predicates and for word-building tricks: all 58
repros from rounds 1 to 4 are refused. But a `find` that names the store can still write into
it through the reader it runs. The reader check matches only the program's basename, and it
ignores a `PATH` set in front of the command, so "a reader" can be any program the agent has
put in place.

### Rework findings (block landing)

1. **A reader given as a path.** `find .say-once -exec ./cat {} \;` is allowed, and so are
   `-exec /tmp/x/cat` and `-exec bin/grep`. In bash, a `./cat` script that the agent wrote
   earlier (an ordinary Write) created `.say-once/WRITTEN`. Main allows this too, but this
   round's rule promises that no `find` naming the store can write. Fix: accept a reader only as
   a bare name, or as an absolute path under `/bin` or `/usr/bin`.
2. **`PATH` set in front of the command.** These are allowed:
   - `PATH=.:/usr/bin:/bin find .say-once -exec cat {} \;`
   - `env PATH=. find .say-once -exec cat {} \;`

   In bash the first ran `./cat` and wrote into the store. Fix: refuse a `find` on the store that
   has any assignment or `env` prefix.

### Other findings

3. **Pipes are the cross-tool class.** The writer is the program after the pipe, not `find`.
   These are allowed, as on main:
   - `find .say-once -print0 | xargs -0 rm`
   - `find .say-once -exec grep -l x {} + | xargs rm`
4. **Globs are the cross-tool class.** These do not name the store as `_STORE_IN_TEXT` reads
   it, and `rm -rf` with the same globs is allowed on main and on the branch:
   - `find .say-once* -delete`
   - `find .say-once* -exec rm -rf {} +`
   - `find .say-onc[e] -delete`

   Adding `*`, `?` and `[` to the name's boundary would catch the first two for every tool
   cheaply. That is a candidate for the hardening list.
5. **Refused, as they should be:**
   - predicates around the action: `-newer -delete`, `-newer x -delete`, `-path x -delete`,
     `'(' … ')' -delete`, `'(' -exec cat {} \; ')' -o -delete`, `! -delete`, `-size +0 -o -exec rm`,
     a second `-exec rm`, and `-L … -delete`;
   - the end of `-exec`: `-exec cat {} + -delete`, `-exec cat + -delete ;` and `';' -delete`;
   - redirects into the store: `>` and `>>`;
   - writes: `-fls`, `-exec tee`, `-exec sort -o`, `-exec env rm`, `-exec command rm`;
   - other paths to the store: `.say-once/.` and `.say-once/../.say-once`.
6. **Allowed and only reading:** `-ok cat`, `-L … -exec cat`, `jq -n input`, `od -w`,
   `grep -r --include=*`, `cat --`, and `-maxdepth 0 … -prune -o -print`.
7. **The read controls stay allowed:**
   - store reads: `-exec cat {} \;` and `+`, `grep -l`, `jq`, `-type f`, `-print`, `-print0`,
     `-ls`, `-newer x -ls`, quoted parentheses, `wc -l`, `-L`;
   - ordinary finds elsewhere: `-delete`, `-exec rm`, `__pycache__`, `*.{pyc,pyo}`,
     `$(git rev-parse …)`, `$(pwd)`, `` `pwd` ``, `$TMPDIR`.

   `-name '*.{json,md}'` on the store is now refused, an accepted cost.
8. **Mutation.** I wrote the prediction first: drop the backslash from the
   "no stray `{`, `}` or `\`" test. The suite stays green, because nothing pins that line.
   `find .say-once -name a\b -print` flips to allowed, and `find .say-once -de\lete` stays
   refused through the allow-list. Result: exactly that. The line is defence in depth, with no
   test of its own. The mutant is deleted, and the worktree was never changed.
9. **No regression and no secret path.** The sorted `-v` lists show 628 tests against main's 615,
   exactly 13 added, none removed, all passing. The change touches only how `guard.py` reads
   `find`, and its tests.

### Gates

- **Fast suite:** branch median 25.88 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of 9050082:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 6

Revision 7, one `fix(guard)` commit, four items, each with tests that fail on the previous commit (checked on a
scratch `git archive`; the backslash test, item 4, already passed there and is pinned by the mutation below).
1. A reader after `-exec` or `-ok` is accepted only as a bare name from the list, or as `/bin/<name>` or
   `/usr/bin/<name>` (`_system_program`). `-exec ./cat`, `/tmp/x/cat` and `bin/grep` are refused.
2. A `find` on the store is refused when anything sits in front of `find`: a `NAME=value`, `env`, `sudo`, a
   `./find` path. `find` itself is accepted as a bare name or from `/bin` or `/usr/bin`. `PATH=.:/usr/bin:/bin find
   .say-once -exec cat {} \;` and `env PATH=. find ...` are refused.
3. A word that is a shell pattern for `.say-once` names the store (`_glob_names_store`): it holds `*`, `?` or `[`,
   its last path part starts with a literal dot, and it matches `.say-once` with `fnmatch`. Used by the store
   tools (`rm -rf .say-once*`, `rm -rf .say-onc?`) and by a find on the store (`find .say-once* -delete`,
   `find .say-onc[e] -delete`). A glob find that only reads is still allowed. `ls .say-*`,
   `cat .say-once/rules/*.json` and `find . -name '*.py' -delete` stay allowed.
   - **Cost:** `rm .*` or `cp .* dir` now count as naming the store, since `.*` matches it; the safe side. A
     quoted `-name '.say-once*'` in a find with `-delete` is refused too.
   - Redirect targets (`> .say-once*`) are not covered; not part of this round.
4. `find .say-once -name a\b -print` is refused (test added).
- **Mutations.** (a) Prediction: letting `_system_program` ignore the folder fails exactly the three reader-path
  repros and `./find .say-once -print`. Result: exactly those four. (b) Prediction: dropping the backslash from the
  plain-word test fails only the item-4 test. Result: exactly that one. Both reverted; the tree matches the diff.
- Pipes into `xargs` stay on the hardening list.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the diff.

## Landing review, fix round 6

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against 40d153c. I ran every
probe through the real PreToolUse hook binary, on the branch and on main side by side. I checked
the residuals in real bash in fresh scratch folders. The mutation ran on a scratch
`git archive` of HEAD.

**Verdict: rework.** The new glob rule refuses ordinary `find` cleanups that skip hidden folders,
which main allows and which a judge could plausibly run. Two of the four items also leave a gap.

### Rework findings (block landing)

1. **Everyday `find` idioms are now refused.** Each line below is allowed on main and refused on
   the branch:
   - `find . -not -path '*/.*' -name '*.tmp' -delete`
   - `find . -path '*/.*' -prune -o -name '*.log' -delete`
   - `find . -name '.*' -prune -o -type f -name '*.pyc' -exec rm {} +`
   - `find . -not -path './.*' -type f -name '*.bak' -delete`
   - `find . -type f -not -name '.*' -delete`
   - `find . -name '.[!.]*' -prune -o -name '*.o' -delete`

   **The cause.** `_words_name_store` tests every word of the `find`, so the quoted pattern
   argument of `-name` or `-path` (`.*`, `*/.*`) counts as a glob of the store. The shell never
   expands it, and find matches it per file.

   **The fix.** Apply the glob test only to the `find`'s path operands, the words before its
   first predicate, and not to predicate arguments.

   The refusal text, "rules change only through say-once", would also puzzle a judge who only
   meant to clean `.tmp` files.
2. **Item 2 gap: `PATH` set in an earlier statement of the same command.** These are allowed:
   - `PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \;`
   - `export PATH=.:$PATH; find .say-once -exec cat {} \;`
   - the same split over two lines.

   In bash, the first ran a `./cat` script and created `.say-once/WRITTEN`. The prefix check
   looks only at the `find` segment. A whole command that sets `PATH` and also runs a `find` on
   the store should be refused.
3. **Item 3 gap: a glob in a middle part of the path.** `_glob_names_store` looks only at the
   last path part. These are allowed:
   - `rm -rf ./.say*/rules`
   - `rm .say-o*/rules/a.json`
   - `cp x .say-onc?/rules/`
   - `mv x ./.s*-once/rules/`
   - `ln -sf /dev/null .say-onc?/rules/a.json`

   In bash, `mv cat ./.say*/rules/` moved a file into the store. The fix is to test every
   path part, not only the last one. A glob that matches no file stays literal in bash, so
   `touch .say-onc?/x` does not write.

### Findings

4. **The four items, where they hold:**
   - **Reader path:** refused for `./cat`, `../cat`, `~/cat`, `/tmp/x/cat`, `/usr/local/bin/cat`,
     `/bin/../tmp/cat`, `//bin/cat`, `/usr/bin/./cat`, `bin/grep` and `-ok ./cat`. Allowed:
     `/bin//cat`, which is the real `/bin/cat`, and `/usr/bin/grep`.
   - **Prefix before `find`:** refused for `PATH=… find`, `env PATH=. find`, `./find`, `command`,
     `nice`, `sudo` and `exec`, and for `BASH_ENV=` and `LD_PRELOAD=`. Refused after `cd x &&` too.
   - **Glob store names:** refused for `.say-once*`, `.say-onc?`, `.say-onc[e]`, `.say-*`,
     `.[s]ay-once` and `.s[!x]y-once` in `rm`, `mv`, `cd` and `find`.
   - **Backslash test:** `find .say-once -name a\b -print` is refused, quoted or not.
5. **The other new refusals** (allowed on main, refused now), all rare or dangerous, and
   acceptable on their own:
   - `rm -rf .*`, `rm -rf .s*`
   - `cp -r .* dir`, `cp -r .[a-z]* dir`
   - `chmod 600 .*`, `chmod -R 777 .say*/`
   - `cd .*`
6. **Unchanged from main (allowed):**
   - listing and reading dotfiles: `ls -a .*`, `ls -d .*/`, `ls .??*`, `du -sh .[!.]*`,
     `cat .env*`, `cat .*rc`, `grep -r x .*`, `grep x .github/*`;
   - removing and copying dotfiles: `cp .eslintrc* dir`, `rm -rf .cache*`, `rm -rf .venv*`,
     `rm -f .*.swp`, `rm -rf ./.*cache`, `unlink .*.lock`;
   - syncing and archiving: `rsync -a .[^.]* dst`, `rsync --exclude='.*'`, `tar`, `zip -x`;
   - finds that print or read: `find . -name '.*' -prune -o -print`,
     `find . ! -path '*/.*' -type f -print`, `find . -name '.*' -type f -exec grep -l TODO {} +`;
   - finds that delete by an explicit name: `find src -name '.*.swp' -delete`,
     `find . -name '.DS_Store' -delete`, `find . -path ./.git -prune -o -name '*.orig' -delete`.

   `cat .env*` is allowed on main and on the branch; it is refused only when it writes into an
   instruction file.
7. **The read controls stay allowed:** `-exec cat {} \;` and `+`, `-exec /usr/bin/grep`, `jq`,
   `-type f`, `find .say-once* -type f`, `ls .say-*`, `cat .say-once/rules/*.json`. The ordinary
   finds with `$(git rev-parse …)`, `$(pwd)`, `$TMPDIR`, `-delete` and `-exec rm` stay allowed.
8. **Mutation.** I wrote the prediction first: dropping `[` from the glob characters fails only
   `find .say-onc[e] -delete`, and makes `rm -rf .say-onc[e]` and `find .[s]ay-once -delete`
   allowed while `rm -rf .say-onc?` stays refused. The result was exactly that: one failure out
   of 628, and the same three probe verdicts. On HEAD all three probes are refused. The mutant
   is deleted, and the worktree was never changed.
9. **No secret path and no test regression.** The sorted `-v` lists show 628 tests against
   main's 615: exactly 13 added, none removed, all passing. The change touches only `guard.py`
   and its tests. The only behaviour regressions are the refusals in findings 1 and 5.

### Gates

- **Fast suite:** branch median 25.12 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of 40d153c:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 7

Revision 8.
1. **Reverted: the glob store names (revision 7, item 3), entirely.** `_glob_names_store`, its use in the store
   tools and in the `find` checks, and its tests are gone; the claims about it in "Fix round 6" no longer hold
   (items 1, 2 and 4 of that round stand). Why: the pattern argument of `-name` or `-path` (`.*`, `*/.*`) counted
   as a glob of the store, so everyday cleanups that skip hidden folders were refused, which main allows; and a
   glob in a middle path part (`rm -rf ./.say*/rules`) would need a larger design. The glob class goes back to the
   hardening list for its own lane.
2. **PATH anywhere.** A `find` on the store is refused when the same command line sets `PATH` in any statement:
   `PATH=` (also `+=`), or `export`, `declare`, `typeset`, `readonly` or `local` of `PATH` (`_SETS_PATH`), also across
   lines. Tests (each failing on the previous commit): `PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \;`,
   `export PATH=.:$PATH; find ...`, the same over two lines, and `declare -x PATH=.; find .say-once -print`. A command
   that sets PATH and runs a find elsewhere (`export PATH=$PATH:/opt/bin; find . -name '*.pyc' -delete`) stays
   allowed (control).
3. **Controls.** The review's six everyday cleanups are allowed again and pinned as controls (all six fail on the
   previous commit): `-not -path '*/.*' ... -delete`, `-path '*/.*' -prune -o ... -delete`, `-name '.*' -prune -o
   ... -exec rm`, `-not -path './.*' ... -delete`, `-type f -not -name '.*' -delete`, `-name '.[!.]*' -prune -o ...
   -delete`.
- **Mutation.** Prediction, written first: switching off the `_SETS_PATH` check fails exactly the four PATH
  repros and nothing else. Result: exactly those four. Reverted.
- Gates: 628 tests OK (one test class less of glob cases, plus the new ones), no-git run OK, `tests/run-py39` OK,
  plugin validate passed, no credential shape in the diff.

## Landing review, fix round 7

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against eeefca9. I ran every
probe through the real PreToolUse hook binary, on the branch and on main side by side. I checked
the PATH setters in real bash, each in a fresh folder holding a `./cat` script that writes into
the store. The mutation ran on a scratch `git archive` of HEAD.

**Verdict: rework.** The glob rule is fully reverted, items 1, 2 and 4 of revision 7 are intact,
and the six cleanups are allowed again. But the PATH item does not hold. `_SETS_PATH` catches
only `PATH=`, `PATH+=` and an `export`/`declare`-style word before `PATH`. Bash has other plain
builtins that set a variable by name, and none of them is a disguised command.

### Rework finding (blocks landing)

1. **PATH set by a builtin other than an assignment.** The hook allows each of these; in bash
   each ran `./cat` and wrote `.say-once/WRITTEN`:
   - `printf -v PATH %s .:/usr/bin:/bin; find .say-once -exec cat {} \;`;
   - `read PATH <<<'.:/usr/bin:/bin'; find .say-once -exec cat {} \;`;
   - `IFS=: read -r PATH <<<'.:/usr/bin:/bin'; find .say-once -exec cat {} \;`;
   - `export {PATH,X}=.:/usr/bin:/bin; find .say-once -exec cat {} \;`. Brace expansion builds
     the assignment, and the lookbehind `(?<![\w$/{])` skips a `PATH` that follows `{`.

   **Fix:** for a command line that holds a `find` on the store, refuse any `PATH` word that is
   not a plain read (`$PATH` or `${PATH…}`). Do not list the ways bash can write a variable.
   Add these four as fails-before tests.

### Findings

2. **The revert is complete.**
   - `fnmatch`, `_glob_names_store` and `_words_name_store` are gone.
   - Against 9050082, the code diff is only:
     - `_system_program` (reader and `find` pinned to a bare name, `/bin` or `/usr/bin`);
     - the prefix check;
     - `_SETS_PATH` with `_find_names_store`;
     - an equivalent reorder in `_find_only_reads`.
   - `rm -rf .say-once*`, `find .say-once* -delete` and `rm -rf ./.say*/rules` are allowed again,
     as on main. They are the glob class on the hardening list.
3. **Revision 7's items 1, 2 and 4 hold.**
   - Refused: `-exec ./cat`, `/tmp/x/cat`, `bin/grep`, `PATH=… find`, `env PATH=. find`,
     `./find`, `sudo find`, and `-name a\b -print`.
4. **The PATH variants that are refused:**
   - the three earlier repros;
   - `PATH+=`, `export PATH`, `declare -x`, `declare -gx`, `readonly`, `typeset`, `local`,
     `export -n FOO PATH=`, `set -a; PATH=`;
   - `PATH` set inside `&&`, `||`, `{ }`, `if`, `for` and a subshell;
   - `source /dev/stdin <<EOF` and `. /dev/stdin <<<` heredocs;
   - `eval PATH=`, and `declare -n p=PATH`.

   `$'PATH'=` and `P\ATH=` are allowed, but bash does not treat them as assignments: no write.
5. **Disguised-command class, listed, does not block.** These are allowed:
   - `eval P""ATH=…` (it wrote in bash);
   - `eval $'PA\x54H=…'`;
   - `source ./env.sh`;
   - an alias for `find` with `expand_aliases`;
   - a shell function named `find`.

   An environment-dependent case is also allowed: `cd sub && find .say-once -exec cat`, which
   matters only if the user's PATH already holds a relative entry.
6. **Controls stay allowed, with nothing refused that main allows outside a store `find`:**
   - the six hidden-folder cleanups;
   - `rm -rf .*`, `cp -r .* dir`, `chmod 600 .*`, `cd .*`, `ls -a .*`, `cat .env*`,
     `cp .eslintrc* dir`, `rm -rf .cache*`, `grep x .github/*`;
   - the store reads: `cat` with `\;` and `+`, `/usr/bin/grep`, `jq`, `-type f`,
     `-name 'r*.json' -print`, quoted parentheses;
   - ordinary finds: `-delete`, `-exec rm`, `$(git rev-parse …)`, `$(pwd)`, `` `pwd` ``,
     `$TMPDIR`, `__pycache__`;
   - `export PATH=$PATH:./node_modules/.bin && npm test`, `PATH=$PATH:~/bin make`, and
     `export PATH="$HOME/.local/bin:$PATH"; find . -name '*.pyc' -delete`;
   - `MYPATH=`, `CLASSPATH=`, `PYTHONPATH=` and `echo $PATH` before a store find.
7. **Mutation.**
   - **The change:** the second alternative of `_SETS_PATH` (the export, declare, typeset,
     readonly or local word) is removed.
   - **The prediction, written first:** only the `declare -x PATH=.; find .say-once -print`
     subtest fails.
   - **The result:** the suite stays green, so the prediction was wrong. That test also holds
     `PATH=`, so the first alternative catches it.
   - **What it shows:** the second alternative has no test. On the mutant
     `export PATH; find .say-once -exec cat {} \;` becomes allowed; HEAD refuses it. A bare
     `export PATH` or `readonly PATH` test would pin it.
   - The mutant is deleted, and the worktree was never changed.
8. **No regression and no secret path.**
   - The sorted `-v` results: 628 against main's 615, 13 added, none removed, all passing.
   - The change touches only `guard.py` and its tests.

### Gates

- **Fast suite:** branch median 25.07 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of eeefca9:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 8

Revision 9, one `fix(guard)` commit. The list of PATH setter forms is replaced by one rule: when the command line
holds a `find` on the store, any word that names `PATH` as a variable and is not a plain read (`$PATH`,
`${PATH...}`) refuses it (`_SETS_PATH`: `PATH` not preceded by a word character, `$` or `${`, and not followed by
a word character). `MYPATH`, `CLASSPATH` and `PYTHONPATH` are other names. A command that names PATH and runs a
find elsewhere stays allowed.
- Tests: the review's four repros (`printf -v PATH`, `read PATH`, `IFS=: read -r PATH`, `export {PATH,X}=`) fail
  on the previous commit and pass now. A bare `export PATH; find .say-once -exec cat {} \;` is added as the pin
  the review asked for; it was already refused by the old setter list, so it passes before too. Controls:
  `echo $PATH`, `echo ${PATH}` and `MYPATH=x; CLASSPATH=y; PYTHONPATH=z` before a store find, and
  `export PATH="$HOME/.local/bin:$PATH"; find . -name "*.pyc" -delete`, all allowed.
- **Mutation.** Prediction, written first: removing the `${` exclusion fails only the `echo ${PATH}; find
  .say-once -type f` control. Result: exactly that one. Reverted.
- Cost: a store find in a command that names `PATH` in a file name or word (for example `.say-once/PATH`) is
  refused too. Disguised commands (`eval`, `source`, aliases, functions) stay as the README states them.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the diff.

## Landing review, fix round 8

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against d21ed58. I ran each
variant through the real PreToolUse hook binary and in real bash. In bash, each ran in a fresh
folder holding a planted `./cat` that writes `.say-once/WRITTEN`. The mutation ran on a scratch
`git archive` of HEAD.

**Verdict: rework.** My four repros are refused now, but nine more ways to set PATH, none of them
`eval`, `source`, an alias or a function, still let a store `find` run the planted reader. The
rule looks for the text `PATH`, while bash builds the variable's name after removing quotes and
expanding braces and variables. Any of those steps can split the name.

### Rework finding (blocks landing)

1. **A PATH name split before bash sees it.** The hook allows each command below, and each wrote
   into the store in bash:
   - `export P"ATH"=.:/usr/bin:/bin; find .say-once -exec cat {} \;`
   - `export P\ATH=…; find …`
   - `declare -x P''ATH=…; find …`
   - `printf -v P""ATH %s …; find …`
   - `read P''ATH <<<'…'; find …`
   - `export $'\x50ATH'=…; find …`
   - `export {P,X}ATH=…; find …`
   - `X=PA; export ${X}TH=…; find …`
   - `X=PA; printf -v "${X}TH" %s …; find …`
   - `declare -n r=P""ATH; r=…; find …`

   (`local -n r=P""ATH` inside a function writes too; that one is the disguised class.)

   Text matching cannot follow every way bash builds a name, so one more pattern would be another
   round. A rule that does not depend on the name:
   - a store `find` that runs `-exec` or `-ok` with a bare reader name must be the only command
     on the line;
   - or, more simply, a store `find` with `-exec` or `-ok` must give its reader as `/bin/<name>`
     or `/usr/bin/<name>` whenever anything else is on the line.

   The cost of either is a rare `cd x && find .say-once -exec cat {} \;`.

### Findings

2. **Refused now:**
   - the four round-7 repros;
   - all PATH tests from earlier rounds;
   - `mapfile`, `PATH[0]=`, `unset PATH; : ${PATH:=…}`, `let PATH=`, `getopts x PATH`,
     `export $'PATH'=` and `export "$(echo PATH)=…"`.

   In bash, `mapfile`, `PATH[0]=`, `let` and `getopts` did not write anyway.
3. **`: ${PATH:=.}` and `: ${PATH=.}` are allowed and harmless.** They assign only when PATH is
   unset or empty, and a reset first (`unset PATH`) is refused. In bash, neither wrote.
4. **Controls are allowed on the branch as on main.**
   - The cleanups that skip hidden folders.
   - The store reads: `cat` with `\;` and `+`, `/usr/bin/grep`, `jq`, `-type f`.
   - Ordinary finds with `$(git rev-parse …)`, `$(pwd)` and `$TMPDIR`.
   - Commands that use or extend PATH:
     - `export PATH=$PATH:./node_modules/.bin && npm test`;
     - `PATH=$PATH:~/bin make`;
     - `export PATH="$HOME/.local/bin:$PATH"; find . -name '*.pyc' -delete`;
     - `echo $PATH; find .say-once -exec cat {} \;`;
     - `MYPATH=` or `CLASSPATH=` before a store find;
     - `export PATH=$PATH:/opt/bin; ls .say-once`.
   - `rm -rf .*` and `cat .env*`.
5. **Mutation.**
   - **Prediction, written first:** dropping the `(?<!\$\{)` lookbehind fails exactly one subtest,
     the `echo ${PATH}; find .say-once -type f` control, and nothing else.
   - **Result:** exactly that one failure out of 628.
   - The mutant copy is deleted, and the worktree was never changed.
6. **No regression and no secret path.**
   - The sorted `-v` lists: 628 tests against main's 615, exactly 13 added, none removed, all
     passing.
   - The change touches only `guard.py` and its tests.

### Gates

- **Fast suite:** branch median 25.15 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of d21ed58:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 9

Revision 10. The PATH word rule and the setter list (revisions 8 and 9) are removed with their dead tests (the
`declare -x PATH=.; ... -print` case was refused only by the setter list; it has no `-exec`, so it is allowed under
"today's rules" and harmless). One structural rule replaces them (`_store_find_runs_unpinned_reader`): a `find` on the
store that runs `-exec` or `-ok` is refused unless every reader is given as `/bin/<name>` or `/usr/bin/<name>`, or
nothing but a plain `ls`, `echo`, `pwd`, `true` or `date` (no `=`) comes before it on the line. What comes after the
find does not matter. A leading `(` or `{` always counts as something before. A store find without `-exec`/`-ok`
keeps today's rules.
- **Conflict, named and resolved toward the contract (C-16, C-67).** Revision 10 says the find must be "the only
  command on the line". Two existing hardening-1 tests (`H7FindReaders.test_reads_are_allowed`:
  `ls -R .say-once; find .say-once -type f -exec cat {} \;` and `find .say-once -type f -exec grep -l make {} \; |
  wc -l`) must stay allowed, and the review's own controls include `echo $PATH` before a store find. I did not edit
  or weaken those tests; I read the rule as "nothing that can set a variable comes before the find": a find
  followed by a pipe is allowed, and a plain `ls`/`echo`/`pwd`/`true`/`date` before it is allowed. Everything else
  before it (assignments, `export`, `declare`, `printf -v`, `read`, `cd`, a subshell or group) is refused.
- Tests: the review's ten repros fail on the previous commit and pass now (checked on a scratch `git archive`), plus
  `cd x && find .say-once -exec cat {} \;`, `(find ...)` and `{ find ...; }`, all refused. Controls allowed:
  a lone `find .say-once -exec cat {} \;`, `cd x && find .say-once -exec /bin/cat {} \;`,
  `echo $PATH; find .say-once -exec cat {} \;` and with `/usr/bin/cat`, `find ... | wc -l`,
  `MYPATH=x; find .say-once -exec /bin/cat {} \;`, `export PATH=$PATH:/opt/bin; ls .say-once`, and the store finds
  without `-exec`.
- **Accepted cost:** `cd x && find .say-once -exec cat {} \;` (bare reader after `cd`) is refused; the `/bin/cat` form
  and a lone find are allowed.
- **Mutation.** Prediction, written first: dropping the `(`/`{` prefix test fails exactly the `(find ...)` test.
  Result: it failed two, `(find ...)` and `{ find ...; }`, because the group's first segment is read through the
  brace too. Reverted; the tree matches the diff.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the diff.

## Landing review, fix round 9

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against 1df2b31. I ran every
probe through the real PreToolUse hook binary, on the branch and on main side by side. I
checked each allowed residual in real bash, in a fresh folder with a planted `./cat` and
`./grep` that write `.say-once/WRITTEN`. The mutation ran on a scratch `git archive` of HEAD.

**Verdict: rework.** The new rule is sound for the first store `find` on a line, but it checks
only that one. `_store_find_runs_unpinned_reader` takes the first store `find` with `-exec` or
`-ok`, looks at the commands before it, and stops. A second store `find` later on the same
line is never checked. So a PATH set after the first find, and before the second, swaps the
second find's reader. The rule's docstring says "What comes after the find does not matter",
which is true only while the line has one find.

### Rework finding (blocks landing)

1. **A second store `find` after a PATH change.** The hook allows each of these, and each wrote
   into the store in bash:
   - `ls; find .say-once -exec cat {} \; ; PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \;`
   - `find .say-once -exec /bin/cat {} \; ; PATH=.:/usr/bin:/bin; find .say-once -exec cat {} \;`
   - `true; find .say-once -exec cat {} \; ; export PATH=.:$PATH; find .say-once -exec grep x {} +`

   Fix: check every store `find` that runs `-exec` or `-ok`, not only the first. For each one,
   either everything before it on the line is a plain `ls`, `echo`, `pwd`, `true` or `date`, or
   every reader is pinned to `/bin` or `/usr/bin`. Add the three lines above as tests that fail
   before the fix.

### Findings

2. **My ten round-8 repros are refused.** So are these:
   - `cd x && find …`, `(find …)` and `{ find …; }`;
   - `true; PATH=… find`;
   - `echo a & PATH=…; find`;
   - `ls | PATH=…; find`;
   - `ls; (PATH=…; find …)`;
   - a PATH set on its own line;
   - `echo $(PATH=.)` and `` echo `PATH=.` `` (refused because of the `=`);
   - `ls --color=auto` (also refused because of the `=`; harmless).
3. **The allowed prefix commands cannot set PATH or change which `cat` runs.**
   - Without `=`, bash has no form that assigns a variable in the current shell: `${v:=…}`,
     `$((v=…))` and `v+=` all need it.
   - Command substitution runs in a subshell, so nothing it sets reaches the shell.
   - A redirect only writes a file. These are allowed, and none wrote in bash:
     - `echo $((1+1))`, `echo ${PATH:+x}` and `echo ${PATH//\/usr\/bin/.}` (only reads);
     - `date +%s`;
     - `echo hi > cat`: a file named `cat` is not used, because PATH has no `.`;
     - `echo x >> ~/.bashrc`: a non-interactive bash does not read it.
   - `hash -p` and `cd` are not on the list, and a `cd` hidden inside a substitution runs in a
     subshell.
4. **What comes after a find.** Nothing later on the line can change a find that has already
   run. It can only change a later find, which is finding 1.
5. **Not blocking (cross-tool class).** A planted program reached through PATH is open for any
   command:
   - `PATH=.:/usr/bin:/bin; find .say-once -type f` (a planted `./find`);
   - `PATH=.:/usr/bin:/bin; ls .say-once` (a planted `./ls`).

   A store `find` without `-exec` keeps the earlier rules, as revision 10 says. This class
   belongs on the hardening list next to disguised commands.
6. **Controls: allowed on the branch as on main.**
   - The hidden-folder cleanups.
   - The store reads: `cat` with `\;` and `+`, `/usr/bin/grep`, `jq` and `-type f`.
   - The two hardening-1 reads: `ls -R .say-once; find …` and `find … | wc -l`.
   - `echo $PATH; find .say-once -exec cat {} \;`.
   - `cd x && find .say-once -exec /bin/cat {} \;`.
   - Ordinary finds: `-delete`, `-exec rm`, `$(git rev-parse …)`, `$(pwd)`, `$TMPDIR`,
     `cd sub && find . … -exec rm`, `git status; find . … -exec rm {} +`.
   - The PATH extensions: `export PATH=$PATH:./node_modules/.bin && npm test` and
     `export PATH="$HOME/.local/bin:$PATH"; find …`.
   - `rm -rf .*` and `cat .env*`.

   The accepted cost, `cd x && find .say-once -exec cat {} \;` (a bare reader after `cd`), is
   the only new refusal I found.
7. **Mutation.**
   - Prediction, written first: removing `ls` from `_HARMLESS_BEFORE` fails exactly one test,
     `test_hardening_1.H7FindReaders.test_reads_are_allowed`, on its `ls -R .say-once; find …`
     case.
   - Result: exactly that one failure out of 628.
   - The mutant is deleted, and the worktree was never changed.
8. **No regression and no secret path.** The sorted `-v` results are 628 tests against main's
   615: exactly 13 added, none removed, all passing. The hardening-1 tests are untouched. The
   change touches only `guard.py` and its tests.

### Gates

- **Fast suite:** branch median 25.25 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of 1df2b31:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.

## Fix round 10

Revision 11. The rule of "Fix round 9" is applied to every store `find` with `-exec` or `-ok` on the line, not only
the first. For each one, every reader must be `/bin/<name>` or `/usr/bin/<name>`, or everything before it must be a
plain `ls`, `echo`, `pwd`, `true` or `date` (no `=`) or another find on the store (which the other checks already
let through). The docstring sentence "what comes after the find does not matter" is corrected: a later find is
judged by what stands before it, including a PATH set after an earlier find.
- Tests: the review's three lines fail on the previous commit and pass now (scratch `git archive`). New controls:
  `find .say-once -exec cat {} \; ; find .say-once -exec grep x {} +` and
  `ls; find .say-once -type f; find .say-once -exec cat {} \;` (the second also failed on the previous commit,
  where an earlier find counted as "something before").
- **Mutation.** Prediction, written first: making an earlier store find count as not harmless fails exactly the two
  two-find controls. Result: exactly those two. Reverted.
- Cross-tool class, not this lane: a planted `./ls` or `./find` reached through PATH by a non-`find` command goes to
  the hardening list.
- Gates: 628 tests OK, no-git run OK, `tests/run-py39` OK, plugin validate passed, no credential shape in the diff.

## Landing review, fix round 10

Reviewer: the same fresh context, on Opus 5.5 (claude-opus-5-5), against d0da561. Each probe ran
through the real PreToolUse hook binary, on the branch and on main side by side. Each allowed
residual was checked in real bash, in a fresh scratch folder holding a planted reader. Nothing
was written outside the scratch folder: the PATH-directory case below used a scratch directory
put first in PATH, never the real `~/.local/bin`. The mutation ran on a scratch `git archive` of
HEAD.

**Verdict: land.** This holds under the exemption the coordinator stated: a planted program
reached through PATH does not block. One owner decision is flagged in finding 4.

Every store `find` with `-exec` or `-ok` is now judged on its own. No ordering trick on one
command line got a store `find` to run a planted reader through a PATH change.

### Findings

1. **My three repros are refused.** So are these variants:
   - an earlier store find that writes: `-exec /bin/rm`, `-exec /bin/cp {} cat`, `-fprint cat`,
     and `> cat`;
   - an earlier store find whose own words hold an expansion: `-name "$(PATH=.)"` and
     `-name ${PATH:=.}`;
   - an earlier store find with a prefix: `PATH=… find`;
   - the setters `export PATH=… find …` and `declare P''ATH=… find …`;
   - a PATH set between two finds, on one line or across newlines;
   - a function or brace group that sets PATH;
   - `for PATH in …` and `while read PATH`;
   - `( PATH=… )` or `{ PATH=…; }` before the find, in a backgrounded segment, or after an
     `&&`/`||` chain.
2. **An earlier store find counted as harmless cannot change a later reader.**
   - It is a plain read only: the allow-list refuses every write, expansion and prefix.
   - `-ok cat` and `-print -exec /bin/cat` before it are allowed and only read.
3. **Other allowed forms are harmless.**
   - `ls () ( read P''ATH … ); ls; find …` is allowed. The function's body is a subshell, so PATH
     never changes in the shell that runs the find, and in bash it wrote nothing. It is the
     disguised class anyway.
   - `ls; (find .say-once -exec cat {} \;)` is allowed; the subshell inherits an unchanged PATH.
   - A command after a find cannot affect it.
4. **Owner decision (does not block under the exemption).** On this machine the first PATH
   entry is `~/.local/bin`, and the user can write to it. Under such a PATH, a bare reader can be
   hijacked without touching PATH at all:
   - **Same line:** a "harmless" `echo` hides a command substitution. This line is allowed:
     `echo $(install -m 755 /dev/stdin ~/.local/bin/cat <<<$'#!/bin/sh\n…'); find .say-once -exec cat {} \;`
     With a scratch directory first in PATH, bash wrote into the store.
   - **Any earlier tool call:** the same file can be written by an ordinary Write followed by a
     `chmod`. Then the lone `find .say-once -exec cat {} \;`, a control, runs it.

   No rule over one command line can close the cross-call form. Two ways forward, the owner's
   choice:
   - **(a)** Require every reader of a store `find` to be `/bin/<name>` or `/usr/bin/<name>`.
     This changes two hardening-1 tests that use a bare `cat` and `grep`.
   - **(b)** Record "a program planted in a PATH directory the user can write" on the hardening
     list, next to the planted `./ls` and `./find`.

   Refusing substitutions in the harmless prefix would close only the same-line form. I do not
   recommend it on its own.
5. **Controls are allowed on the branch as on main.**
   - The hidden-folder cleanups.
   - The store reads: `cat` with `\;` and `+`, `/usr/bin/grep`, `-type f`.
   - The hardening-1 reads: `ls -R .say-once; find …` and `find … | wc -l`.
   - `echo $PATH; find .say-once -exec cat {} \;` and `cd x && find .say-once -exec /bin/cat {} \;`.
   - Ordinary finds with `$(git rev-parse …)`, `$(pwd)` and `$TMPDIR`.
   - `cd sub && find … -exec rm` and `git status; find …`.
   - `export PATH=$PATH:… && npm test`, `rm -rf .*` and `cat .env*`.

   The two new multi-find controls are allowed too.
6. **Mutation.**
   - The mutation: `_harmless_before` no longer counts an earlier store find as harmless.
   - The prediction, written first: exactly the two multi-find controls fail, `find … -exec cat
     {} \; ; find … -exec grep x {} +` and `ls; find .say-once -type f; find … -exec cat {} \;`.
   - The result: exactly those two failed, out of 628.
   - The mutant is deleted, and the worktree was never changed.
7. **No regression and no secret path.**
   - The sorted `-v` results show 628 tests against main's 615: exactly 13 added, none removed,
     all passing.
   - The hardening-1 tests are untouched. The change touches only `guard.py` and its tests.

### Gates

- **Fast suite:** branch median 25.22 s (main 22.32 s).
- **No-git run:** OK, 39 skipped.
- **`tests/run-py39`:** OK, 41 skipped.
- **`claude plugin validate solution`:** passed with warnings.
- **`./check`:** "All good".
- **Secret search over the added lines of d0da561:** no credential shape.
- **Merged tree:** main is still 03b86d6, the merge base, so the merge is a fast-forward.
- **Main checkout:** `git status --short -- solution tests` is empty.
