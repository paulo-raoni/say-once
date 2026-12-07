Critic: Opus 5.5 (fresh context, C-74). Task: `plan/s8/guard-unquote/TASK.md` on main.

# Verdict: accept with changes

The diagnosis, the line numbers, the quoting rules and the attack cases are right, and the change
makes the secret check stricter, not weaker. The changes below tighten the fallback rule, add two
attack cases, and fix small wording issues. None of them changes the design.

## What I checked, and how

- Line numbers: `unquote` is at guard.py:871-873. The callers are at guard.py 949, 959, 1016, 1019,
  1120 and 1128 (1128 calls it twice), and at backstop.py 616 and 620. The list is complete:
  `names_env_file` (guard.py:839) has its own strip regex and does not call `unquote`.
- The splitter keeps quotes and backslashes in the word. `Parsed` uses `_TOKENS` (guard.py:860),
  which takes a word as `'...'`, `"..."` (with `\.` escapes) or single unquoted characters other
  than whitespace, `|;&<>()` and backquote. A backslash is an ordinary word character there. So
  `unquote` sees the raw word as written.
- Shell rules: the rules in "Why" are the POSIX rules, and bash follows them. Inside double quotes a
  backslash escapes only `$`, backquote, `"`, `\` and newline. I ran every case-1 example through
  `bash -c 'printf "%s|" WORD'`, and each gives the stated result.
- A candidate `unquote` that walks the word: single quotes keep everything literal; double quotes
  apply the five escapes; outside quotes `\x` gives `x` and backslash-newline gives nothing; an
  unclosed quote or a trailing lone backslash falls back to today's strip. With it, the copied repo
  passed the whole suite unchanged: `run_parallel`, 56 modules, 1270 tests, 0 failures.
- Attack case 2, through the real hook (`ProjectCase.hook("PreToolUse", ...)`), with a file
  `a\b.txt` holding `support.gh_token()`:
  - Today, all of these are allowed: `cp 'a\b.txt' CLAUDE.md`, `cp "a\b.txt" CLAUDE.md`,
    `cp a\\b.txt CLAUDE.md`, `cat 'a\b.txt' > CLAUDE.md`, `>>`, `\cp 'a\b.txt' CLAUDE.md` and
    `cat 'a\b.txt' | tee CLAUDE.md`.
  - With the candidate, every one of them is refused.
- Weakening review: no case is refused today and allowed after the change.
  - Command names: `\rm` and `r\m` still give `rm`. `_command_words` still strips a leading
    backslash, so `'\cp'` still gives `cp`. Inside quotes, `"r\m"` now gives `r\m`, which is what
    the shell runs (no such command), so nothing a real `rm` or `cp` does goes unseen.
  - `/dev/null` (guard.py:1016, backstop.py:616): `'/dev/null'` and `"/dev/null"` behave as today.
    `"\/dev/null"` now stays `\/dev/null`, which is not `/dev/null`, so the check gets stricter.
  - `_WRITERS`: same reasoning as the command names.
  - backstop.py:620 (read-only programs): `'ca\t'` used to count as the read-only `cat`. It now
    gives `ca\t` and is not read-only, so the backstop runs. Stricter.
  - The `dest_name` match at 1128: `_parts` splits on `\` as well as `/`, so `'x\.claude'` now ends
    in `.claude`. Before, it gave `x.claude`. Stricter.
  - `_UNRESOLVED` and `$'...'`: both before and after, the word still holds a `$` and is skipped.
    No change.
  - Windows: the shell keeps `'C:\Users\x'` as written, and native Python's `realpath` treats `\`
    as a separator. The guard and the shell now name the same file.

## Findings

1. **The fallback rule must also cover a trailing lone backslash (attack case 4).** `_TOKENS` does
   not know unquoted escapes, so it ends a word with a lone `\` whenever the shell would have
   escaped a separator: `a\ b.txt`, `x\;y`, `file\>CLAUDE.md`. An unclosed quote is not the only
   word the shell would read differently. If the new `unquote` keeps that `\`, then
   `cat secret.txt\>CLAUDE.md` stops checking `secret.txt`, which today is checked (strictly, as a
   false positive). Change wanted: case 4 reads "an unclosed quote, or a word ending in an unquoted
   lone backslash, falls back to today's behaviour", with one test for each.
2. **State that all three forms in case 2 fail today.** Only the single-quoted form says "(today:
   missed)". The double-quoted and the unquoted-escaped (`a\\b`) forms are also allowed today (I
   ran all three), so the executor watches all three fail before the fix. Add one case: a file
   named `it's.txt`, copied as `cp "it's.txt" CLAUDE.md`. Today it is allowed, because the `'`
   inside the double quotes is stripped to `its.txt`. With the fix it is refused. Of all the cases,
   only this one tests the quote half of the fix rather than the backslash half.
3. **Add regression cases to the new test file, so that "stricter only" is tested and not just
   claimed.**
   - `\cp 'a\b.txt' CLAUDE.md` is refused: the escaped command name still counts as `cp`.
   - `cat x > '/dev/null'` stays read-only for `backstop.command_is_read_only`.
   - `cat x > "\/dev/null"` is not read-only.

   Today's tests do not pin the first two through `unquote`.
4. **Do not build `unquote` on `shlex`.** Inside double quotes, POSIX `shlex` only escapes `"` and
   `\`. It leaves `\$` and an escaped backquote as written, which is not what the shell does. A
   short character walk (about 20 lines, as the candidate above) is enough. Add this to "Change",
   and say that the docstring is rewritten to state the rule.
5. **Make the rule in "Why" complete.** Outside quotes, backslash-newline is removed, not kept as a
   newline. Add one case-1 example: `"a\` + newline + `b"` gives `ab`.
6. **The source cite points to a file that is not on main.** `plan/s8/win-w5/audit.md` exists only
   on `feat/win-native` (commit 93420a2), so a worktree made from main does not have it (C-48). The
   "Why" already inlines what is needed. Change wanted: say that the file is on that branch, so the
   executor does not go looking for it.
7. **Name the test file and spell out the second gate.** Name it, e.g.
   `tests/test_s8_guard_unquote.py`. Write the second gate as
   `SAY_ONCE_TEST_NO_GIT=1 python3 -B tests/run_parallel.py`; today it reads as a bare variable.
8. **Out of scope, for a follow-up slice: holes this slice does not touch, present today and after.**
   Each was checked through the hook with a secret file, and each is allowed both before and after
   the candidate:
   - `cp a\ b.txt CLAUDE.md` and `cp it\'s.txt CLAUDE.md`: `_TOKENS` splits at an escaped space or
     quote.
   - `c\p ab.txt CLAUDE.md`: the raw-text gate `bash_writes_instruction` does not see an escape in
     the middle of a command name.
   - `cp ab.txt CLAUDE.m\d`: `alias()` rewrites only words whose unquoted path does not already
     match `_NAMES_INSTRUCTIONS`, so the raw form never shows `CLAUDE.md`.

   They are secret-copy misses of the same family. Record them in `plan/status.md`, or start a
   slice for them. Do not widen this one.

## Mutation in the task

The planned mutation discriminates: strip backslashes inside single quotes again. Prediction to write
first:
- Must fail: case 1 `'a\b'`, the single-quoted hook case from case 2, and `'it'"'"'s'` only if the
  mutation also touches quotes (it should not).
- Must stay green: the double-quoted, unquoted and `"it's.txt"` cases.
