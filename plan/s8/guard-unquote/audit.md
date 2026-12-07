# Audit: guard-unquote (executor model: Sonnet 5.5)

Branch `fix/s8-guard-unquote`, two commits: part 1 (`unquote`), part 2 (four escapes). Not pushed.
Tests: `tests/test_s8_guard_unquote.py` (28 tests).

## Part 1
`guard.unquote` walks the word by the shell's rules (single quotes literal; double quotes escape
only `$`, backquote, `"`, backslash, newline; unquoted backslash escapes the next character;
backslash-newline removed). An unclosed quote or a word ending in a lone backslash falls back to
the old strip (`_strip_quotes`). No `shlex`. Docstring states the rule.

## Part 2
- `Parsed(command, escapes=False)` and `Bash(..., escapes=False)`: a second tokenizer
  `_TOKENS_ESC` keeps a word whole at `\ `, `\<tab>`, `\'`, `\"`, `\\`. Operators after a backslash
  still split, as today.
- `on_PreToolUse` runs the old reading first (unchanged); when it allows and the command holds a
  backslash, it runs the same checks on the escapes reading (`_bash_verdict`, moved out of the
  function unchanged). A refusal of either stands, so the splitting side is strictly a union.
- `Bash.alias` also writes a command name that has a quote or backslash plainly (`c\p` -> `cp`),
  and replaces a word that is an instruction file whenever the raw text or the unquoted text does
  not show the plain name (`CLAUDE.m\d`); the old condition is a subset of the new one.
- backstop.py untouched (it gets the new `unquote` only).

## Tests watched failing first
Part 1: before the fix 13 of 19 failed (unit rules, all hook forms incl. `"it's.txt"`, `\cp`).
Part 2: before the fix 7 failed (four hook cases, the quoted/`CL"AUDE".md` case, two tokenizer
unit tests). The `\cp`, `/dev/null` regression tests pass after.
One correction: `cat x > '/dev/null'` is NOT read-only today (backstop's prefilter regex only
matches an unquoted target), so I did not pin it as read-only; the test pins `unquote` of the
quoted forms and that the plain `> /dev/null` stays read-only. `> "\/dev/null"` is not read-only.

## Mutations (reverted; tree clean after)
Predictions were stated in my plan before running.
- Part 1: strip backslashes in single quotes. Predicted fail: `'a\b'` unit, single-quoted hook,
  `\cp` unit, redirects/tee, `\cp 'a\b.txt'`. Predicted green: double-quoted, unquoted, `it's`.
  Result: exactly those 5 failed.
- Part 2: drop the escaped space from `_TOKENS_ESC`. Predicted fail: escaped-space hook and the
  tokenizer join unit test; the rest green. Result: exactly those 2 failed.

## Gates
`python3 -B tests/run_parallel.py`: 57 modules, 1298 tests, 0 failures. `SAY_ONCE_TEST_NO_GIT=1`:
same, 0 failures. `tests/run-py39`: 0 failures. `./check`: all good.

## Weakening review (the one thing to read)
One place a check on a name the shell would not read is gone, by design: `cp 'a\b' CLAUDE.md`
used to check a file called `ab`; now it checks `a\b` (the shell's file). Same for `cat
s.txt\>CLAUDE.md`: still split at the operator in the old reading, so still checked. No case found
where a real file the shell reads stops being checked. Not covered: a backslash before a space in
the backstop's own splitting (`command_is_read_only` uses the old tokenizer; unchanged).

## Landing review

Reviewer: Opus 5.5, fresh context (C-04). Read TASK.md (Revision 1), the critique, this audit and
`git diff origin/main..HEAD`. Attacked through the real PreToolUse hook, main (exported with
`git archive`) against this branch, one fresh project per case, fake secret built at run time.
68 commands: quoting, escapes, backslash-newline, mixed quotes, `$'...'`, unclosed quotes,
trailing backslash, escaped command names, escaped operators, folders, `dd`.

### Verdict: fix round

One command main refuses and this branch allows, with a real copy of a secret into CLAUDE.md.
Everything else either got stricter or is the same on both sides.

### Findings

1. **Weakening: overlapping edits in `Bash.alias` corrupt the form (blocker).**
   `CL"AUDE".md;cp secret.txt CLAUDE.md` and `C''L''A''U''D''E.md; cp secret.txt CLAUDE.md`:
   main refuses, the branch allows, and the shell does copy `secret.txt` into CLAUDE.md (the first
   command just fails as "not found"). Cause: when the command name is itself a quoted instruction
   file name, the instruction-file edit and the new command-name edit cover the same span. Both are
   applied to the same offsets in turn, so the second one eats `len(raw) - 9` characters after it:
   the form becomes `CLAUDE.mdp secret.txt CLAUDE.md`, the raw-text rules no longer see `cp`, and
   `_copied_secret` returns None. Both passes share `alias`, so the second pass does not save it.
   Fix wanted: never apply two edits to the same or overlapping span (skip the command-name edit
   when an instruction edit starts at the same offset, or drop any edit that overlaps an earlier
   one), and add both commands above as hook tests that must be refused.
2. **The `'a\b'` note in this audit is right: not a real weakening.** `cp 'a\b.txt' CLAUDE.md`
   with only `ab.txt` present, and `cp "sec\ret.txt" CLAUDE.md` with only `secret.txt`, are refused
   on main and allowed here; bash passes `a\b.txt` and `sec\ret.txt` to cp, which do not exist,
   so nothing is copied. Main's refusal was a false positive. No fix wanted.
3. **Second pass: sound.** It runs whenever the command holds a backslash (otherwise both readings
   are the same), `_bash_verdict` returns only a refusal or None, so a refusal of either pass
   stands. `_TOKENS_ESC` does not backtrack badly: 10 KB of backslashes, escaped spaces or quotes
   parse in under 1 ms. No fix wanted.
4. **Performance: no noticeable cost.** Hook end to end, median of 7, about 8-10 KB commands full of
   escapes: 0.141 s main vs 0.144 s branch (echo form), 0.129 s vs 0.141 s (cp form), 0.128 s vs
   0.129 s with no backslash. No fix wanted.
5. **Holes present on main and on this branch alike (not regressions; for a follow-up slice, not
   this one).** All allowed on both: backslash-newline between words (`cp sec\<newline>ret.txt
   CLAUDE.md`, `cp secret.txt CLAU\<newline>DE.md`, which bash joins into the plain names);
   `$'...'` quoting (`cp $'secret.txt' CLAUDE.md`, `cp secret.txt $'CLAUDE.md'`); an escaped
   operator inside a file name (`cp a\;b.txt CLAUDE.md`, also `\|`, `\>`, `\&`, `\(`); and, not
   about quoting at all, any earlier copy into `.` hides the source of a later one:
   `cp -t . other.txt; cp secret.txt CLAUDE.md` is allowed (the `dest_dirs` skip in
   `Bash.sources` spans segments). Fix wanted: record them in `plan/status.md` for the author; the
   last one is the most serious.

### Mutation (a line the executor did not mutate)

Prediction, written before the change: drop `"` from the double-quote escape set in `unquote`
(`'$`"\\\n'` to `'$`\\\n'`); fail `UnquoteRules.test_double_quotes_escape_five_characters` only;
every other test in `test_s8_guard_unquote`, `test_guard` and `test_backstop` green.
Result: exactly that one test failed (81 run). Reverted with `git checkout`; `git status` and
`git diff` empty afterwards.

### Gate

`python3 -B tests/run_parallel.py`: 57 modules, 1298 tests, 0 failures, 0 errors, 2 skipped.

## Fix round

Finding 1 fixed. `Bash.alias` is now `Bash.aliases`: two edits never cover the same text. The
later edit is left out of the first form and goes into a further form, so each edit is checked on
its own; `_bash_verdict` runs the checks on every form and a refusal of any stands (`alias()`
stays, returning the first form). New test
`test_a_quoted_command_name_that_is_the_instruction_file_still_checks_the_copy` holds both
commands from the finding, fake secret built at run time. Watched allowed with the fix reverted
(`CL"AUDE".md;cp secret.txt CLAUDE.md` allowed), refused with it. Finding 3's holes are left for
the follow-up slice, as the task says.
Gates: see the commit; `tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39` and
`./check` run green after the fix.

## Re-review

Reviewer: Opus 5.5, fresh context (C-04). Read TASK.md (Revision 2), the landing review, the fix
round and `git diff dc79c05..HEAD`. Attacked through the real PreToolUse hook, main (da51259,
exported with `git archive`) against this branch, one fresh project per case, fake secret built at
run time, 41 commands.

### Verdict: land

Both commands of finding 1 are refused. No command was found that main refuses and this branch
allows. Every difference seen is the branch refusing more.

### Findings

1. **Finding 1 fixed.** `CL"AUDE".md;cp secret.txt CLAUDE.md` and
   `C''L''A''U''D''E.md; cp secret.txt CLAUDE.md` are refused on main and on the branch.
2. **The new forms: no weakening found.** Tried overlapping and adjacent edits (`CL"AUDE".md;`
   repeated, `|`, `&`, newline, `env`/`command` before the name, `c\p` and `t\ee` with a quoted
   instruction file name), several quoted names, an instruction file reached through a symlink
   whose plain name sorts before `CLAUDE.md` (`"A.md"`, so the command-name edit wins the first
   form and the instruction edit only reaches the second), and two such symlinks. Same or stricter
   everywhere. Only the command-name edit and the instruction edit of the same word can overlap,
   so there are at most two forms: 700 quoted names in an 8 KB command give 2 forms, `aliases()`
   under 15 ms.
3. **Cost: none noticeable.** Hook end to end, median of 5, 8-10 KB commands full of quoted
   instruction file names: 0.120 s main vs 0.125 s branch (700 quoted command names), 0.120 s vs
   0.128 s (800 quoted destinations), 0.122 s vs 0.122 s (mixed escapes).
4. **The second form has no test (not a blocker; for the follow-up slice).** Both commands of
   finding 1 give two identical edits, so the first form alone already refuses them. With the
   checks cut to the first form only, the whole suite stays green, while
   `"A.md" > out; echo <token> > out2` (`A.md` a symlink to CLAUDE.md), refused on main, would be
   allowed. A hook test with such a symlink as the quoted command name would hold the second form.
5. **Holes on main and the branch alike (not regressions).** Besides those in the landing review:
   `bash -c 'cp secret.txt CLAUDE.md'` and `sh -c "..."` are allowed by the guard on both, plain
   or quoted; and backslash-newline before a quoted or symlinked destination
   (`cp secret.txt \<newline>"A.md"`) is allowed on both. For the follow-up slice.

### Mutation (a line the executor did not mutate)

Prediction, written before the change: in `_bash_verdict`, `for form in bash.aliases():` to
`for form in bash.aliases()[:1]:`; `test_s8_guard_unquote`, `test_guard` and `test_backstop` all
stay green (nothing tests the second form); the hook case `"A.md" > out; echo <token> > out2` with
`A.md` a symlink to CLAUDE.md goes from refused to allowed. Result: exactly that, 82 tests OK, that
one case allowed, the finding-1 command still refused. Reverted with `git checkout`; `git status`
and `git diff` empty afterwards. This is finding 4.

### Gate

`python3 -B tests/run_parallel.py`: 57 modules, 1299 tests, 0 failures, 0 errors, 2 skipped.
