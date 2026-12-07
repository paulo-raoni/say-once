# Audit: S8 W5, what the Windows run still finds

Executor model: Sonnet 5.5. Branch `feat/win-native`, on top of 25f0d37. Not pushed. Revision 1 and the critique
applied. Commit 166faae (code and tests), this audit in its own commit.
Windows environment of every run: Python 3.13.17, Git for Windows, `HOME` and `USERPROFILE` inside a throwaway
clone, PATH explicit (no WindowsApps), `CLAUDE_PROJECT_DIR` unset, no Claude files read, no Claude Code started.
Loop = serial `python -B -m unittest discover` under Git Bash; CI-style = `tests/run_parallel.py` from PowerShell
(PATH `Python313;Git\cmd;System32;Windows`). Halfway note: after the triage and the symlink and quoting fixes the
loop stood at 25 (from 35); the rest was the `\` target form of relative links, the product helpers and the audit.

## 1. Triage at 25f0d37 (loop: 1343 tests, 26 failures + 9 errors = 35 entries)
| class | n | what |
|---|---|---|
| test-only | 20 | folder symlinks 14 (redteam BL2 b1 x6 subtests, b2, b3, b4, b5, Backstop b6, b7, loops, Binary b); Bash with a native `C:\` path 1 (macos_links); text without encoding 1 (packaging); `os.utime(follow_symlinks=False)` 2 (hardening_1, store_redteam); `\r` argument 1 (said_by); parallel-runner stamp file 1 (see 2) |
| product, a Windows user could hit | 1 | `test_s8_redteam.BL3.test_link_target_outside_the_project`: `guard.unquote` deletes every backslash, even inside single quotes, so `cp 'C:\...\outside.txt' CLAUDE.md` names a path that does not exist and the pre-check sees no secret. Outside this lane's files (guard): left failing, listed. |
| owner question | 14 | 11 `test_s8_redact_b` (the data-folder gate); 2 file-mode 0600 asserts (backstop, cleanup); `store_redteam.FixRound.test_same_size_edit_with_mtime_put_back_is_rescanned` (store.py compares `st_ctime_ns`; on Windows Python's `st_ctime` is the creation time, which never changes on a write, so a same-size edit with the mtime put back is not seen. A real gap, small, adversarial; the fix is not a stat field) |
The CI-style run at 25f0d37: 27 failures, 2 errors, 10 failed modules (the W4 flake in blind_b did not show this time).
`make` (PLAN row W5): no `make` failure is left. No test shows one; `make` is only used as a word in rule texts.

## 2. What changed
Product (boundary: `paths.py`, `scope.py` `bash_touches`, the `cd` line of `enforce._segments`, the digest line of `main.py`):
- `paths.from_bash(word, flavour)`: `^/([A-Za-z])(?=/|$)` becomes `X:` (letter upper case), only when `flavour is ntpath`;
  `/cygdrive/c`, `/mnt/c`, `//srv`, `/tmp` untouched. Called on Bash words only: path words and redirect targets and
  the `cd`/`pushd` target in `scope.bash_touches`, the `cd` target in `enforce._segments`. Never inside `relpath_of`
  (a Read/Write/Edit `file_path` is native). In `bash_touches` a local was renamed (`paths` to `found`) so the module
  name is not shadowed.
- `paths.data_root(root, flavour)`: on ntpath, a lower-case drive letter becomes upper case; backslashes and folder case
  kept. `main.build_ctx` hashes `paths.data_root(root)`. `os.path.abspath` already turns `C:/proj` into `C:\proj`, so
  only `c:\proj` was split off; `C:\Proj` and `C:\proj` still differ (not folded). Every root with an upper-case drive
  keeps its digest. `_cli_data_dir` not touched: it returns None on Windows before it reads the digest, so #92's
  pairing does not run there. Whoever lifts that gate must pass the `SAY_ONCE_PROJECT != root` compare through
  `data_root` too.
- POSIX: both helpers return their input at the first `if`.
Known gap, not built: `guard._word_path` and `backstop.command_is_read_only` do not map `/c/...`, so guard's pre-check
does not see a Bash write to `/c/.../CLAUDE.md` (the backstop catches it after). Quoted native `'C:\...'` words:
`scope._path_words` drops a word without `/` that does not exist, so a quoted new file `'C:\proj\new.py'` is not seen.
Tests (no assertion removed, loosened, skipped; every changed expected value is the POSIX one byte for byte):
- redteam: `link` helper and the direct folder links pass `target_is_directory=True`; relative targets are written with
  `os.sep` (a `/` in a Windows link target cannot be opened: `WinError 123`, seen by a probe) and `os.path.join`;
  `test_link_target_outside_the_project` quotes the path with `shlex.quote`; `test_loops_and_skipped_folders` asks
  `endswith(os.path.join("docs", "a.md"))` (the same on POSIX). The critique's relative-target point (finding 9) was
  right and then some: the flag alone was not enough.
- macos_links `test_bash_through_the_link...`: `shlex.quote` of the path (finding 1: the product agrees with the shell).
- packaging `test_python39_syntax`: `open(path, encoding="utf-8")`.
- store_redteam `age`: `follow_symlinks=not os.path.islink(path)`, same call as before for a link on POSIX.
- run_parallel test: one stamp file per fixture module (two processes appending to one file on Windows gave a blank line:
  an error in the loop; cause inferred, the failure went away).
- `TIMED_MODULES` gets `test_blind_b.py` (wall-clock `assertLess(spent, 0.5)`); cost: blind_b runs alone, at the end, on every OS.
- New in `test_s8_win_paths.py`: `FromBash` (ntpath and posixpath tables), `BashWordsOnPosix` (a real folder
  `<tmp>/c/proj`: `/c/proj/...` is not a drive; `cd` into it as before), `BashWordsOnWindows` and `BashHookOnWindows`
  (nt-only: read, redirect, `cd`, the `enforce._segments` cwd, other forms stay outside, a hook `cat /c/...` shows the
  rule), `DataRoot` (ntpath table, posixpath unchanged, a pin that a POSIX root keeps `sha256(raw)[:16]`, an nt-only test
  that `c:\proj` and `C:\proj` share one data folder). `test_s8_said_by`: `SaidByInProcess` calls `remember.cmd_add`
  with `"Marta\rX"`, `\n`, ESC, tab and checks refusal on every OS.
- `\r` in `--said-by`: what arrives through the test's route (Python `subprocess` to `bash.exe`, then `sh`, then Python):
  `['--said-by', 'Marta', 'X']` for `"Marta\rX"` (and `a\nb` split in two as well). MSYS splits the command line at CR/LF,
  so the injection cannot arrive as one argument on that route; the existing subtest `[cr]` stays unchanged and failing,
  its route never changed. Not verified: a CR inside a quoted word of a real Claude Code `-c` string.
- `os.utime`: product does not call it. The hardening_1 case sets a link's own time, impossible on Windows
  (`NotImplementedError`); dropping the call would leave the link fresh and loosen the test, so it stays failing.

## 3. Gates (Linux)
`python3 -B tests/run_parallel.py`: 59 modules, 1359 tests (+16), 0 failures, 19 skipped. `SAY_ONCE_TEST_NO_GIT=1`: 0
failures, 115 skipped. `tests/run-py39`: 0 failures, 120 skipped (one earlier run failed `test_hardening_3` while the
Windows loop ran on the same machine, a timing assertion; green alone). `./check`: all good, incl. `claude plugin validate`.

## 4. Mutations (prediction written before each run)
1. Windows side, `from_bash` made not to map (`if True: return word`). Predicted fail: `FromBash.test_on_windows_a_one_letter_first_folder_is_a_drive`
   and `test_the_mapped_word_is_inside_the_root`, `BashWordsOnWindows` read/redirect and `cd` tests, `BashHookOnWindows`;
   green: `test_other_forms_stay_outside`, test_scope, macos_links (they use `C:\`, not `/c/`). Result: exactly those, 10
   entries (7 of them subtests of the first), test_scope 46 and macos_links 15 green. Reverted by a fresh sync; the branch never held it.
2. Linux, `data_root` ignores the flavour (the nt rule on every OS). Predicted: `DataRoot.test_off_windows_the_root_comes_back_as_it_came`
   (subtest `c:\proj`) and `test_off_windows_a_root_that_looks_like_a_drive_keeps_its_raw_digest`, nothing else.
   Result: those two. (The task's "make the normaliser run on POSIX" cannot fail on an absolute POSIX root, as the critique said.)
3. Linux, `from_bash` ignores the flavour. Predicted: `FromBash.test_off_windows_nothing_is_mapped` and
   `BashWordsOnPosix.test_a_folder_named_c_is_not_a_drive`. Result: those, 5 entries. Both Linux mutations restored from a copy, `cmp` equal.

## 5. Windows totals
| run | before (25f0d37) | after |
|---|---|---|
| loop (serial, Git Bash) | 1343 tests, failures=26 errors=9 (35), skipped 47 | 1359 tests, failures=11 errors=6 (17), skipped 50 |
| CI-style (PowerShell) | 1343 tests, 27 failures, 2 errors, 10 failed modules | 1359 tests, 11 failures, 1 error, 7 failed modules |
Deleted: the clone and every `say-once-*` and `runner-fixture-*` entry in the Windows temp folder; a listing finds none;
no python or bash process left on Windows, none on Linux. One failure of my own mid-run (`test_no_bytecode_written`) was a
`__pycache__` my probe script left in the clone; removed, not a finding.

## 6. Still failing on Windows (17, by name, with cause)
- Owner, 11 `test_s8_redact_b`: `Flow.test_a_digest_file_from_another_project_trusts_nothing`, `Flow.test_entries_of_rules_that_no_longer_exist_are_dropped_when_it_is_written`,
  `Flow.test_no_digest_and_no_path_bytes_in_the_rule_file_and_hashes_only_in_the_digest_file`, `Flow.test_no_digest_file_everything_is_scrubbed_as_today`,
  `Flow.test_the_digest_file_is_never_pruned_by_session_start`, `Flow.test_a_folder_gone_at_a_rescan_is_kept_when_say_once_wrote_the_path`,
  `Flow.test_a_rule_that_matches_a_read_after_the_folder_moved_back_and_forth`, `Flow.test_a_token_pasted_beside_a_trusted_path_in_the_same_field_is_redacted`,
  `Flow.test_every_path_field_is_kept`, `Flow.test_the_twin_a_folder_gone_and_the_digest_does_not_match_is_redacted`,
  `GitFlow.test_the_rule_goes_stale_then_comes_back_with_its_anchor_intact` (the nt gate of `_cli_data_dir`).
- Owner, 2 mode asserts: `test_backstop.Rules.test_nothing_stored_but_hashes_and_key_is_private`, `test_cleanup.AtomicWrite.test_it_writes_with_mode_0600_and_leaves_no_temp_file` (Windows has no 0600).
- Owner (new question), `test_store_redteam.FixRound.test_same_size_edit_with_mtime_put_back_is_rescanned`: no change time in Windows `stat`.
- Product, `test_s8_redteam.BL3.test_link_target_outside_the_project`: `guard.unquote` removes backslashes in quoted native paths (guard is outside this lane).
- Test, cannot be fixed without loosening: `test_hardening_1.H9PruneSessionFiles.test_session_start_prunes_old_files_only` (a link's own mtime cannot be set on Windows);
  `test_s8_said_by.SaidBy.test_non_printable_characters_are_refused` subtest `[cr]` (MSYS splits the argument at CR before Python sees it).
