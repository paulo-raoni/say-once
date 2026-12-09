# Audit: S8 W3, tests start the wrapper the way Claude Code does on Windows

Executor model: Sonnet 5.5. Branch `feat/win-native`, on top of 8639056 (W2's fix round, checked first).
Not pushed. Revision 1 and the critique applied.

## Change (tests only, no product code)
- `tests/support.py`: `find_git_bash` (order: `CLAUDE_CODE_GIT_BASH_PATH` if it names a file; `git` on PATH to
  `<Git>\bin\bash.exe`, from `cmd`, `bin` or `mingw64\bin`; `%ProgramFiles%\Git\bin\bash.exe`; never
  `which("bash")`, never anything under `%SystemRoot%`; called "modeled on the documented variable and Git's layout",
  not Claude Code's own lookup). `build_wrapper_argv(wrapper, args, os_name, bash, sh)` is pure: POSIX
  `[sh,] wrapper, args` unchanged; nt `[bash.exe, "C:/..." (forward slashes), args]`; no bash gives a skip, or a
  RuntimeError when `CI` or `GITHUB_ACTIONS` is set. `wrapper_argv`, `command_argv` (a hook-style `bash -c` line),
  `fake_tool` (POSIX symlink; nt a `#!/bin/sh` + `exec /usr/bin/<tool>` script, or `exec <native program>`).
  bash is looked up once per process. No `MSYS_NO_PATHCONV`; no `shell=True`.
- Direct starts moved to the helper: `ProjectCase.cli`/`hook`, test_cli, test_s8_redact_b (2), test_s8_perf,
  test_s8_status (status call), test_packaging (`/bin/sh` starts keep `sh="/bin/sh"` on POSIX; `--help`; the PATH test
  runs `bash -c "say-once --help"` on nt, same assertion). The `dirname`/`uname` symlinks of test_packaging.Wrapper
  and test_s8_status.NoPython use `fake_tool`; NoPython's `python3` link uses `sys.executable` on nt.
- test_s8_wrapper_speed: class-level `skipIf(nt)` with a reason naming test_s8_win_wrapper (a module-level skip made
  run_parallel fail the module as "ran zero tests", seen on Windows). test_s8_win_wrapper: the W2 skip reasons now
  name W5 (shebang fakes on a colon PATH under /bin/sh); not made to run on Windows in W3.
- New `tests/test_s8_win_argv.py` (14 tests): the nt argv, forward slashes, POSIX byte for byte, CI error vs skip,
  lookup order, WSL's System32 `bash.exe` never chosen. No existing assertion changed or loosened; only `skipIf`s.
- Left alone: tests/e2e (live), test_s8_failopen (skipped on nt; note for W5: it is the truest copy of the hook line
  and could run through Git Bash).

## Gates (Linux)
`python3 -B tests/run_parallel.py`: 1308 tests (1294 + 14 new), 0 failures, 2 skipped (same as before).
`SAY_ONCE_TEST_NO_GIT=1`: 0 failures, 98 skipped (same). `tests/run-py39`: 0 failures, 103 skipped (+1 only in the
serial summary). `./check`: all good, incl. `claude plugin validate`.

## Mutation (prediction first)
Prediction: `build_wrapper_argv` returns `[sh,] wrapper, args` on nt too. Linux: exactly 4 failures in
test_s8_win_argv (forward-slash argv, shell kept out, the two no-bash tests that expect an error), all else green.
Windows: the WinError 193 count returns near the before number (228 before). Result: Linux 4 failures, only that
module; Windows loop 223 with 193 (before 228), totals failures=62 errors=241. Reverted from a backup copy; clone
mutation lived only in the throwaway clone. Tree clean of it.

## Windows (throwaway clone in the Windows temp folder, deleted, shown gone)
Python 3.13.17, Git Bash 5.3, `HOME`/`USERPROFILE` inside the clone, PATH explicit (no WindowsApps), no Claude
files, no Claude Code. **Deviation:** `CLAUDE_PROJECT_DIR` not set: with it set to the clone, the in-process CLI tests
wrote rules into the clone (the first runs showed 82 false "rule file not found" failures); CI does not set it.
Loop = serial `unittest discover` inside `bash.exe`. CI-style = `python -B tests/run_parallel.py` from PowerShell,
PATH `Python313;Git\cmd;System32;Windows` (no Git `usr\bin`).

| run | before (8639056) | after |
|---|---|---|
| loop, totals | 1294 tests, failures=58, errors=258, skipped=120 (316) | 1288 tests, failures=97, errors=20, skipped=121 (117) |
| CI-style, totals | 1294 tests, 64 failures, 212 errors, 35 failed modules | 1308 tests, 105 failures, 3 errors, 26 failed modules (108) |

Prediction written before the first run: 193 group vanishes, total about 100-130. Observed 117 (loop).
Grouping of the 316 before (by message): WinError 193 228, `/bin/sh` not found 15, symlink privilege 2,
encoding 1, other 70. After (117): WinError 193 0, `/bin/sh` 0, wrapper-start causes 0; symlink 3, encoding 1,
rest 113 are product/test path behaviour. The failures grew from 58 to 97 because tests hidden behind 193 now run.
Remaining 117 by module, approximate (classified by module and message, not each read): paths for W4 about 90
(hook payload paths, drive letters/backslashes in scope, enforce, code_check, hardening_2, redteam 15, auto_anchor,
backstop, expire/retire/cleanup, macos_links 12 hook parts, dispatcher `/x` expectation, status `Python: /...`
regex); scrubbing of Windows temp-folder names, test_s8_redact_b 22 and redact_paths 2, W4/W5; symlinks for W5:
store_redteam 2, redact_b symlink tests, 3 by message; encodings 1 (redact_b `\ufffd` name); MSYS path conversion
0 observed (none of the tests passes a `/...` argument); the dependence on the in-process CLI reading
`CLAUDE_PROJECT_DIR` over `SAY_ONCE_PROJECT` is the same on POSIX, not a Windows cause.

## Not verified
CI's Windows column (only a push shows it); macOS; Python 3.9 on Windows (only 3.13); a Git for Windows without
`cmd` on PATH. Skips on Windows without Git Bash (not exercised: Git Bash was present).

## Landing review

Reviewer: Opus 5.5, independent context (did not write the task, the critique or the code). Read TASK.md
(Revision 1), the critique, this audit, and `git diff 8639056..HEAD` (commit daf9b86) in full. Nothing run on
Windows; the Windows numbers above are the executor's claim and were not re-checked.

**Verdict: land on the branch.** No blocking finding.

Checked:
- POSIX argv byte for byte: `wrapper_argv(*args)` gives `[BIN, *args]`, `sh="/bin/sh"` gives
  `["/bin/sh", wrapper, *args]`, `command_argv("say-once --help")` gives `["say-once", "--help"]`,
  `fake_tool` on POSIX is the same `os.symlink(shutil.which(name), ...)` (and `which("python3")` for
  NoPython). Every changed start was read; only the nt branch differs.
- Count without running: loader count 1294 at 8639056, 1308 at HEAD (+14, the new module only).
  `python3 -B tests/run_parallel.py` here: 58 modules, 1308 tests, 0 failures, 0 errors, 2 skipped.
  The added `skipIf`s are all `os.name == "nt"`, so Linux skips cannot move.
- No assertion changed or loosened: every touched test file diffed; the edits are argv construction,
  fixture setup and `skipIf` reasons/decorators only. test_s8_win_wrapper's W2 skips now name W5 (a choice the
  critique allowed). The class-level skip in test_s8_wrapper_speed is inherited by Base's subclasses; the
  remaining `[BIN]`/`/bin/sh` starts there are POSIX by construction (ADR 0019), as the critique asked.
- Skips cannot green the Windows column: with `CI` or `GITHUB_ACTIONS` set, a missing Git Bash raises
  RuntimeError, which `_git_bash` does not catch, so the test errors; tested on Linux with the env injected.
- Lookup: never `which("bash")`; anything under `%SystemRoot%` is refused, also when named by
  `CLAUDE_CODE_GIT_BASH_PATH`; `git` on PATH maps only from `cmd`, `bin` or `mingw64\bin`.
- Forward slashes: `wrapper.replace("\\", "/")` on nt only, tested with a path holding a space.
- Helpers hide no product bug: they only start the wrapper; no `MSYS_NO_PATHCONV`, no `shell=True`, no
  environment change beyond what each test already set.
- Commit: `test:` subject, a why-body, no trailer.

Mutation (a different line from the executor's): in `find_git_bash.usable`, the `%SystemRoot%` guard removed
(`return isfile(path)`). Prediction written first: exactly one failure on Linux,
`FindGitBash.test_wsl_launcher_is_never_chosen` (first assertion), the other 13 tests of the module green, no
other module affected (`find_git_bash` is reached on POSIX only from test_s8_win_argv). Result: exactly that one
failure (`'C:\\Windows\\System32\\bash.exe' is not None`), 13 green. Reverted with `git checkout -- tests/support.py`;
the file is byte-identical to a copy taken before (`cmp`), `git status` clean, module green again.

Findings (none blocks landing on the branch):
1. The CLAUDE_PROJECT_DIR deviation is sound (CI does not set it; HOME and USERPROFILE were still inside the
   clone, per this audit) but exposes a pre-existing isolation hole: `main.project_root` prefers
   `CLAUDE_PROJECT_DIR` over `SAY_ONCE_PROJECT`, and the in-process tests do not clear an outer
   `CLAUDE_PROJECT_DIR`, so a suite run with it set writes rules into that folder. Fix wanted: the author
   removes `CLAUDE_PROJECT_DIR` from the fast loop in `plan/s8/windows/PLAN.md`, and a later slice (not W3) makes
   the in-process test setup pop it, as `clean_env` already does for subprocesses.
2. The audit does not say in so many words that the CI-style PowerShell run also had HOME and USERPROFILE inside
   the clone. Fix wanted: one line in the W4 audit's Windows section stating the environment of each run.
3. "tests/run-py39: 103 skipped (+1 only in the serial summary)" is unclear: give the skip count before and after
   under Python 3.9 and say where any difference comes from (the new module adds no skip on POSIX). Not re-run here.
4. `test_wsl_launcher_is_never_chosen`'s second assertion (`git` in System32) passes on the folder-name check,
   not on the `%SystemRoot%` guard, so the guard is covered only for the variable. Fix wanted (W4 or later, small):
   one case with `ProgramFiles` pointing under `%SystemRoot%`, or a `git` at `C:\Windows\Git\cmd\git.exe`.
5. Not verified by anyone yet: the Windows CI column (needs a push), Git Bash missing on Windows, Python 3.9 on
   Windows. These stay open for the owner's decision point.
