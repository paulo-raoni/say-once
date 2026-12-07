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
