# Critique of plan/s8/win-w3/TASK.md (C-74)

Critic model: Opus 5.5. Fresh context, did not write the task. Read: TASK.md, plan/s8/windows/PLAN.md,
the `feat/win-native` worktree at 5446397 read-only (tests/support.py, test_packaging.py, test_s8_status.py,
test_s8_win_wrapper.py, test_s8_wrapper_speed.py, test_s8_failopen.py, test_cli.py, solution/bin/say-once,
hooks.json, .github/workflows/tests.yml, plan/s8/win-w1/audit.md, plan/s8/win-w2/audit.md), the first CI
analysis (`plan/s8/ci/first-run.md` at 07ce344), code.claude.com/docs/en/setup, and the Windows disk
read-only (listings only). Nothing run on Windows.

## Verdict: accept with changes

The direction is right and small: one argv helper, Git Bash on Windows, POSIX unchanged. But as written the
helper would start the wrapper with a backslash path that the wrapper cannot resolve (finding 1), the
mutation cannot fail anywhere the gates run (finding 5), a missing Git Bash could turn the Windows column
green by skipping (finding 4), and the file list leaves out starts that will error or that W2 handed to W3
(finding 6). All are fixable in the task text.

## Findings

1. **Backslash path breaks the wrapper (blocking).** `BIN` on Windows is `C:\...\solution\bin\say-once`.
   The wrapper resolves its folder with `case "$0" in */*)`; a path with no `/` falls to the
   `command -v -- "$0"` branch, which fails, so `here=.`, `root` becomes the parent of the test's cwd,
   `lib/say_once_run.py` is not found and the Windows branch calls `win_off`: exit 0, no output. The 193
   errors would turn into silent failures, not passes. Read from `solution/bin/say-once` lines 9-14 and the
   `no_root` check; not run on Windows. Claude Code substitutes `${CLAUDE_PLUGIN_ROOT}` with forward slashes
   (PLAN.md, docs check). **Change:** the helper passes the wrapper path as `C:/...`
   (`path.replace("\\", "/")`) on Windows, and the task says why.

2. **How Claude Code finds Git Bash is only half documented.** The docs name `CLAUDE_CODE_GIT_BASH_PATH`
   (setup page: "If Claude Code can't find Git Bash, set the path"), nothing about install folders or order.
   "Found as Claude Code finds it ... then the Git for Windows install folders" claims more than is known.
   WSL's launcher is real and present here: `C:\Windows\System32\bash.exe` (86 KB, beside `wsl.exe`); Git's
   is `C:\Program Files\Git\bin\bash.exe` (also `usr\bin\bash.exe`); no `Program Files (x86)\Git`, no
   per-user `AppData\Local\Programs\Git` on this machine. `shutil.which("bash")` on Windows usually hits
   System32 first. **Change:** spell the order: `CLAUDE_CODE_GIT_BASH_PATH` if it names an existing file;
   else `git` on PATH (`shutil.which("git")`, `<Git>\cmd\git.exe` or `<Git>\bin\git.exe`) to `<Git>\bin\bash.exe`;
   else `%ProgramFiles%\Git\bin\bash.exe`; never `shutil.which("bash")`, never anything under
   `%SystemRoot%`. The audit calls it "modeled on the documented variable and Git's layout", not "as Claude
   Code does".

3. **WinError 193 as the main cause: true for the first CI run, unproven for today.** first-run.md counts
   98 WinError 193 errors of 139 when 220 tests ran (37 modules did not import). Since W1/W2, 1292 tests run
   on Windows with failures=117, errors=339 (W2 audit), never grouped by cause. **Change:** the executor
   first groups the "before" run by cause (count of `WinError 193`, `/bin/sh` not found, symlink privilege,
   other), writes the expected after-totals as a prediction, then runs. The "why" line says "the first CI
   run showed 98"; it does not claim the share of the 339.

4. **A skip can fake the Done criterion.** "No Git Bash on Windows: the tests that need the wrapper skip"
   means a broken lookup skips several hundred tests and the Windows column goes green. **Change:** when
   `GITHUB_ACTIONS` (or `CI`) is set, a missing Git Bash is an error, not a skip; the audit reports the
   skip count before and after on Windows and on Linux.

5. **The mutation cannot fail on the gates (C-27).** Returning `[BIN, ...]` on Windows leaves the POSIX
   branch untouched, so every gate stays green by construction; only Windows could show it. **Change:**
   (a) make the helper a pure function with the platform and bash path injectable (or test it with
   `os.name` patched) and add a few tests of the argv it builds for nt (`[bash, "C:/.../say-once", ...]`,
   forward slashes, CI-error on missing bash); the mutation must fail those on Linux; (b) also run the
   mutation on the Windows fast loop, predicted: the WinError 193 count comes back to the "before" number.
   Item 4 becomes "same count plus the helper's new tests, same skips".

6. **The file list is incomplete and partly wrong.** The task's grep also hits files that only mention the
   wrapper in strings (test_enforce, test_scope, test_s8_permissions, test_s8_job6). The real starts, and
   what each needs:
   - `support.ProjectCase.cli`/`hook`: helper (most of the 98).
   - Direct `[BIN, ...]`: test_cli.py:256, test_s8_redact_b.py:97 and :288, test_s8_perf.py:73,
     test_s8_status.py:115, test_packaging.py:69: helper.
   - `["/bin/sh", BIN]`: test_packaging.Wrapper.run_without_python and test_s8_status.NoPython.run_wrapper.
     On POSIX they must keep `/bin/sh` byte for byte, so the helper needs a form that keeps it (say
     `wrapper_argv(path, *args, sh="/bin/sh")`) or the task says these use Git Bash only on nt.
   - test_packaging.test_runs_from_path_without_plugin_root runs `"say-once"` found on PATH; the helper does
     not cover it. Say what to do on nt: `[bash, "-c", "say-once --help"]` with that PATH (same assertion),
     or skip with a reason.
   - test_s8_status.NoPython has the same `dirname`/`uname` symlink fixture as test_packaging.Wrapper (its
     docstring says so) and is not in the Setup's ownership; add it. It also symlinks
     `shutil.which("python3")`, which on Windows can be the WindowsApps stub (an owner rule): on nt use
     `sys.executable` in an sh script.
   - test_s8_wrapper_speed.py starts the wrapper with `/bin/sh` and `[BIN]`, `PATH=...:/usr/bin:/bin`, and
     tests the POSIX execv hand-back (ADR 0019): POSIX by construction, no helper; `skipIf(os.name == "nt")`
     with a reason naming the Windows coverage (test_s8_win_wrapper).
   - test_s8_win_wrapper.py: W2 left `skipIf(os.name == "nt", "... made to pass on Windows in W3")` and
     "shebang fakes need W3". The task is silent. Decide: W3 takes them (run through Git Bash on nt) or W3
     rewrites the reasons to name W5. W2's fix round is editing this file now (uncommitted in the worktree),
     so W3 starts only after that is committed (C-49).
   - test_s8_failopen: skipped on nt (`SH is None`); leave it, note for W5 that it is the truest copy of
     the hook line and could run through Git Bash.
   - tests/e2e/*: live tests, out of scope; say so.
   Also say that adding a `skipIf` is allowed and is not an assertion change.

7. **The fast loop is not CI's environment.** W2 ran the Windows suite inside `bash.exe -c` with Git's
   `/usr/bin` on PATH; CI runs `python -B tests/run_parallel.py` under the default Windows shell (pwsh),
   where Git's `usr\bin` is probably not on PATH (not verified). A fixture that relies on
   `shutil.which("dirname")` would pass the loop and fail CI. **Change:** the fakes do not look tools up
   on the Windows PATH (finding 9), and the after-total is taken once with Python started outside Git Bash
   (from WSL with an explicit Windows PATH, as PLAN.md's loop says), or the audit names the gap.

8. **MSYS conversion is a new cause, do not hide it.** Starting the wrapper through bash means arguments
   and PATH-like variables that look like POSIX paths are converted when bash starts native Python. Claude
   Code's Bash tool does the same, so the helper must not set `MSYS_NO_PATHCONV`/`MSYS2_ARG_CONV_EXCL`.
   No `self.cli(... "/...")` argument exists today (grep), but group any such failure as its own cause for
   W4.

9. **"Small sh scripts" needs one line of how.** Copying `dirname.exe` into the fake bin does not work
   (it needs `msys-2.0.dll` from `usr\bin`, not on that PATH). The scripts are `#!/bin/sh` +
   `exec /usr/bin/dirname "$@"` (MSYS paths, resolved by Git Bash), written only on nt; POSIX keeps the
   symlinks. Name it in the task so the executor does not discover it.

10. **Minor.** Resolve the bash path once per process; Python 3.9 syntax (run-py39 gate); no `shell=True`.

## Scope W3 vs W4/W5
Right as cut, with finding 6: W3 is "the wrapper starts on Windows as Claude Code starts it"; paths,
encodings, other symlink tests and `make` stay W4/W5. Grouping the remainder for W4/W5 is useful; add
"MSYS conversion" to the cause list.

## Assertions
Nothing in the task changes an assertion if findings 1 and 6 are applied (the `say-once` on PATH case is
the only one where the start itself changes; its assertion stays).
