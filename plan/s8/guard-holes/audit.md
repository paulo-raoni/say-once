# Audit: guard-holes (executor model: Sonnet 5.5)

Base: main at 2e1d0d6 (PR #96 merged). Halfway note: cases 1 to 4, 6 and the glob case were done
together in one pass; no case needed more time than planned.

## Result
All attack cases are refused through the real PreToolUse hook, each seen allowed first (23 of the 34
new tests failed before the fix; the rest are benign twins and case 5, which already held).
Changes are in `solution/lib/say_once/guard.py` and `tests/test_s8_guard_holes.py`.

| Case | Function changed | Fix |
|---|---|---|
| 1 | `Bash.sources` | `targets` and `dest_dirs` kept per segment (all three orders and the later-write forms) |
| 2 | `on_PreToolUse` (new `_reading_verdict`) | a further reading with each backslash-newline joined; union with the old reading |
| 3 | `unquote` (new `_ansi_c`, `unquote_checked`), `_TOKENS*` | `$'...'` and `$"..."` decoded; `$'a\'b'` kept as one word |
| 4 | `_copied_secret` gate, new `Bash.writes_instruction`, `_TOKENS_ALL` | gate also passes when a parsed destination is an instruction file; third reading where a backslash keeps an operator in the word |
| 5 | test only | docstring says it holds the second alias form, not a real write |
| 6 | `_nested_commands`, `_reading_verdict` | `bash/sh/zsh/dash/ksh -c` (also `-lc`, `-ec`) and `eval`, depth cap 3, a refusal at any level stands |
| 7 (globs) | `Bash._glob`, `Bash.sources` | glob in a copier source expanded in the project (cap 200) |

Closed "not read with confidence" list: inside `$'...'`, `\cX` and any escape giving a character
above 0x7F (`\u`, `\U`, `\x`, octal). A write into an instruction file from such a word is refused,
reason says "could not be read" (test shows it). Everything else in `$'...'` is decoded exactly.

## Benign twins (each stays allowed, tested)
`cp -t . other.txt; cp other.txt CLAUDE.md`; `cp CLAUDE.md CLAUDE.md.bak; cp other.txt CLAUDE.md`;
continued lines and `$'...'`/`$"..."` with a clean file; `cp 'a;b.txt' CLAUDE.md` and the escaped and
`&` forms with a clean file; `bash -c`, `sh -c`, `eval` of a clean copy; clean globs including
`cp templates/rules/*.md .claude/rules/`; a glob matching nothing.

## Stricter only
Every new reading is a union with the old ones; no existing verdict path was removed. No existing
assertion changed. One new refusal is wider than the cases: with sources now checked per segment, a
file that an earlier segment overwrites is read for a secret in a later copy (a rare false positive,
by design in the task).
Backstop regression: `cat x > $'/dev/null'`, `cat $'x'`, a continued `cat a \`+newline+`b` and
`bash -c 'cp a CLAUDE.md'` stay not read-only (test class BackstopStaysReadOnlyAware).

## Findings and decisions for the author
1. Globs are expanded only for copiers (cp, mv, install, rsync, ln). `tests/test_backstop.py`
   `test_b1_glob_forms` pins that `cat .e* | sed ... >> CLAUDE.md` is allowed by the guard and left
   to the backstop; expanding globs for every reader made that test fail, and it may not be loosened.
   So `cat secr*.txt >> CLAUDE.md` is still a prevention hole (the backstop reports it after). Needs
   an author decision on that test.
2. Not in scope, still open: a glob in the destination (`cp secret.txt CLAUDE.m?`) and a brace
   source (`cp {secret,x}.txt CLAUDE.md`) are not read.
3. The 0x7F rule also refuses a benign `cp $'café.txt' CLAUDE.md` to an instruction file.
   That is the cost of the closed list.

## Mutation (case 1)
Prediction (made before running, from the code: sets shared across segments again): the five case 1
attack tests fail; the case 1 benign twins, every other test in the new file, `test_guard`,
`test_backstop` and `test_s8_guard_unquote` stay green. Result: exactly the five failed, 29 of the new
file and the other three modules passed. Reverted; the file is identical to the committed fix.

## Gates and timing
`python3 -B tests/run_parallel.py`: 1333 tests, 0 failures. With `SAY_ONCE_TEST_NO_GIT=1`: 0
failures. `tests/run-py39`: 0 failures. `./check`: all good.
10 KB commands, main versus now (per verdict): plain copy 13 ms and 13 ms; 900 `$'...'` words 11 and
36 ms; `bash -c` nested three deep 8 and 30 ms; 1500 continued lines 28 and 62 ms; 700 escaped
operators 20 and 34 ms. No noticeable slowdown.

## Not verified
Real shells were not run against each form; the decoder follows bash's documented `$'...'` rules
and the critique's reproductions. Only the owner can confirm behaviour on macOS.
