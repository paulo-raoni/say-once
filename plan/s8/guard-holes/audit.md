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

## Landing review (reviewer model: Opus 5.5, fresh context)

Verdict: **fix round** (two small holes in the forms this slice covers; everything else holds).

What I checked myself, on a `git archive` of origin/main next to this branch, one fresh project per
command, a fake token built at run time, the real `bin/say-once hook PreToolUse`, then the same
command in a real `bash -c` to see whether the token reached CLAUDE.md:
- All seven cases (32 commands, the critique's table included) are refused on the branch, allowed on
  main, and each one really leaks in bash, so no refusal is a false positive. Case 5 is refused on
  both and writes nothing, as its docstring says.
- No command found that main refuses and the branch allows (tried `$$'a\'; cp ...`,
  `x\$'a\'; cp ...` against the new `$'...'` token, wrappers, `bash -o pipefail -c`, `/bin/bash -c`).
- The `$'...'` decoder matches bash byte for byte on 26 escape forms, out of range ones included;
  only `\cX` and bytes above 0x7F differ, and those are the ones marked unreadable.
- Mutation (a different line from the executor's): drop `or bash.writes_instruction()` from the
  `_copied_secret` gate. Predicted in writing first: exactly the three case 4 attack tests fail,
  everything else in the new file, test_guard, test_backstop and test_s8_guard_unquote stays green.
  Result: exactly those three failed (116 run). Reverted with `git checkout`; `git status` and
  `git diff HEAD` empty afterwards.
- `python3 -B tests/run_parallel.py`: 1333 tests, 0 failures, 2 skipped.

Findings:
1. **Hole, case 3: an unreadable `$'...'` in the destination is not refused.** With `é.md` a symlink
   to CLAUDE.md, `cp secret.txt $'é.md'`, `cp secret.txt $'\xc3\xa9.md'` and
   `cat secret.txt >> $'é.md'` are allowed and leak in bash. `self.unread` is only set from
   source words. Fix wanted: decode the escapes above 0x7F exactly instead of marking them unread
   (`\u`/`\U` as the character, `\x`/octal as bytes, the whole word through `os.fsdecode`), which
   also removes the false positive of finding 3; or, at least, refuse when a destination word is
   unreadable and a source holds a secret. A hook test for the symlink form, POSIX-only.
2. **Hole, case 6: `bash -c -- 'cp secret.txt CLAUDE.md'` is allowed and leaks.** `_nested_commands`
   takes the word after `-c`, which is `--`. Fix wanted: skip a `--` after the `-c` option; a hook
   test and its benign twin.
3. **The 0x7F rule: keep it only until finding 1 is fixed.** Newly refused benign commands, of all I
   tried: `cp $'café.txt' CLAUDE.md` and `cat $'café.txt' >> CLAUDE.md` (clean file), and
   by design `echo safe > notes.txt; cp notes.txt CLAUDE.md` when notes.txt held a secret before.
   Still allowed: appending a dated line (refused on main already, by the `$(...)` rule, unchanged),
   `printf`/`echo $'— ...' >> CLAUDE.md`, template rule copies with globs, `bash -c 'npm test'`,
   `bash -lc`, `sh -c 'echo ... >> CLAUDE.md'`, `eval "$(ssh-agent -s)"`, `eval "$(pyenv init -)"`,
   continued lines and `'a;b'` names with clean files. The cost is small, but exact decoding (finding
   1) makes the rule unnecessary. Audit correction (C-13): the audit says the literal
   `cp $'café.txt' CLAUDE.md` is refused; it is allowed, only the escaped `é` form is refused.
4. **`test_backstop.test_b1_glob_forms` is an author question, not a fix here.** It asserts that the
   backstop catches `cat .e* | sed ... >> CLAUDE.md` after the write, and that the guard let at least
   two of its three glob forms through (`seen_allowed >= 2`). That second assertion is a precondition
   of a backstop test, not a policy, but it pins a real prevention hole: setUp writes a `.env` with a
   token, so the command really leaks. Expanding globs for readers would refuse it correctly and
   fail that line. Wanted from the author: decide whether the test may get forms the guard cannot
   read (keeping the backstop assertions), then a slice for `cat secr*.txt >> CLAUDE.md`.
5. **Timing: one worst case is slower.** 10 KB, main vs branch: `$'...'` words 124/157 ms, `bash -c`
   three deep 117/166, continued lines 155/194, escaped operators 161/182, segments 175/186; 1100
   glob words over a folder of 300 files 140/534 ms. Fix wanted (small): expand each distinct glob
   text once per command, or cap the glob work, not only the words read.
6. **Audit corrections and follow-ups to record in plan/status.md (not this slice).** "Real shells
   were not run" is now done (above). Still allowed on both main and branch, each leaks in bash: a
   `#` comment holding a quote that hides the next line (`# it's`+newline+`cp secret.txt CLAUDE.md # '`),
   `echo '...' | sh`, `bash <<< '...'`, a heredoc fed to `bash`, `find ... -exec cp {} CLAUDE.md \;`,
   `timeout 5 bash -c '...'`, `bash -c` nested four deep (past the cap, nothing refused), a glob in
   the destination (`CLAUDE.m?`). The backstop still reports these after the write.

## Fix round

- Case 3: `$'...'` is now decoded exactly: `\x` and octal as bytes, `\u`/`\U` as the character, the
  whole body through `os.fsdecode`. The "above 0x7F is refused" rule is gone; only `\cX` (and a `\U`
  past the last character) is still unreadable. A source word that is unreadable refuses, as before.
  A destination word that is unreadable is treated as an instruction file, so its sources are judged
  for secrets and only a secret refuses (a clean source stays allowed). Tests: `cp secret.txt $'é.md'`
  with `é.md` a symlink to CLAUDE.md, in the literal, `\xc3\xa9`, `\u00e9` and `>>` forms, refused;
  `cp $'café.txt' CLAUDE.md` with a clean file allowed; decoder checks for four escape forms.
- Audit correction (C-13): the earlier sentence that the literal `cp $'café.txt' CLAUDE.md` is
  refused was wrong; it is allowed, and is now tested as allowed. The one earlier assertion that
  `cp $'\u00e9.txt' CLAUDE.md` is refused was dropped with the rule it pinned (the file does not
  exist, and a secret in an existing one is refused); the `\c` assertion beside it stays.
- Case 6: `bash -c -- '...'` and `sh -c -- '...'` skip the `--`. Tests: refused, and a benign twin.
- Timing: each distinct glob text is expanded once per command (cached per base). A test counts
  `glob.glob` calls. Worst case of many glob words over 300 files: 82 ms before, 26 ms after
  (average of three, my own measurement, a 1100-word command of seven distinct globs).
- Not done, as instructed: `test_b1_glob_forms` is unchanged; the remaining holes (finding 6) are
  for `plan/status.md`.
- Gates: `tests/run_parallel.py` 1339 tests, 0 failures; `./check` all good.

## Re-review (reviewer model: Opus 5.5, fresh context)

Verdict: **land**. The three fixes hold, nothing main refuses is allowed here, gates green.

What I checked myself (`git archive` of origin/main beside the branch, a fresh project per command
with a run-time fake token and `é.md` a symlink to CLAUDE.md, the real `bin/say-once hook
PreToolUse`, then the command in a real `bash -c` under C.UTF-8):
- Finding 1: `cp secret.txt $'é.md'`, the `\xc3\xa9`, `\303\251`, `é`, `\U000000e9`,
  `$'\xc3'$'\xa9.md'` forms, `>>`, `>`, `| tee`: allowed on main, refused here, and each really
  leaks in bash. Clean twins (`cp other.txt $'\xc3\xa9.md'`, `cp $'café.txt' CLAUDE.md`) allowed.
- Finding 2: `bash -c -- '...'`, `sh -c -- '...'`, `bash -e -c --`, `bash -ec --`, `-c "--"`:
  allowed on main, refused here, each leaks; `bash -c -- 'cp other.txt CLAUDE.md'` allowed.
- Decoder against real bash, 85 escape forms (`\u`/`\U` in and out of range, surrogates
  `\ud800`/`\udfff`/`\udc80`, `\x` 0-2 digits, invalid UTF-8 `\xff`/`\xc3` alone, octal up to `\777`,
  NUL, unknown escapes, `\c` with ten followers): byte-identical except 13 forms, all marked
  unreadable (`\cX`, and `\U` past 0x10FFFF, where bash writes extended or no bytes).
- The `\c` destination rule: a secret into `$'\cA'` (cp, or a pipe into `>`) refused; clean
  sources, `echo`, `git log`, `$(date)` into it allowed.
- The dropped assertion (`cp $'é.txt' CLAUDE.md` refused) lived only in
  `tests/test_s8_guard_holes.py`, added by this slice's 02d79b4; the file is not on main.
- Glob cache: keyed by glob text and bases inside one `Bash` object, made per hook call, and the hook
  never runs a segment, so files a segment creates or removes are seen neither with nor without the
  cache (`cp secret.txt sx.txt; cp sx*.txt CLAUDE.md` is allowed on both main and branch and leaks;
  `rm secret.txt; cp secr*.txt CLAUDE.md` refused, does not leak). The cached list is only read.
  Timing, 300 files: 1100 words of 7 globs 119/139 ms main/branch; 1100 distinct globs 115/115;
  300 segments 133/173.
- No command main refuses and this branch allows: 600 sampled commands (8 shapes x 11 source x 18
  destination `$'...'` forms) plus 60 hand-written; main-deny/branch-allow count is 0.
- Mutation (a different line from the executor's): `hit = True` for an unreadable destination in
  `Bash.sources` made `pass`. Predicted in writing first: only
  `test_a_destination_that_cannot_be_read_is_judged_as_an_instruction_file` fails; the rest of the
  new file, test_guard, test_backstop, test_s8_guard_unquote green. Result: exactly that one (122
  run). Reverted with `git checkout`; `git status` and `git diff HEAD` empty.
- `python3 -B tests/run_parallel.py`: 1339 tests, 0 failures. `tests/run-py39`: 0 failures.

Findings (none blocks; for `plan/status.md`):
1. Options after `-c` other than `--` still hide the command: `bash -c -e '...'`, `-x`, `+e`,
   `-o pipefail`, `bash -c - '...'` are allowed on main and branch and leak.
2. The decoder assumes a UTF-8 locale: under `LC_ALL=C` bash writes `$'é'` as the literal text
   `é`, so a file of that literal name linked to CLAUDE.md is missed (main misses it too).
3. A glob source in a redirect or pipe (`cat secr*.txt >> $'\xc3\xa9.md'`, `| tee`) stays allowed
   and leaks on both: the `test_b1_glob_forms` question already with the author.
4. `bash -- -c '...'` is refused here and allowed on main; bash reads `-c` there as a script name,
   so it writes nothing. A harmless false positive.
