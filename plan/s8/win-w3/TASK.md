# S8 lane "win-w3": tests start the wrapper the way Claude Code does on Windows (step W3)

Read this file first; it is the only source of truth. Planner: Opus 5.5.

Source: the owner's Windows plan answers of 2026-12-06; `plan/s8/windows/PLAN.md` on main, row W3
and "Rules of the attempt". Decision point Tuesday 12:00 CET; nothing of `feat/win-native` reaches
main before the Windows CI column is green and the owner's live check passes.

Why: on Windows, `subprocess.run([BIN, ...])` on the sh wrapper fails with WinError 193 (not a
Windows executable). Claude Code runs the hook line through Git Bash. W2 made the wrapper work
under Git Bash. The test helpers must start it the same way on Windows.

## Setup
Branch `feat/win-native`, worktree `.worktrees/win-native`, after W2's fix round (read the top of
`git log`). Audit `plan/s8/win-w3/audit.md`, committed, model recorded. Owns `tests/support.py` and
the test files that start `bin/say-once` directly (find them: `grep -ln "BIN\b\|bin/say-once"
tests/*.py`), only where they build the command line, plus `tests/test_packaging.py`'s
`dirname`/`uname` symlink setup. Not product code. Never `git stash`. Do not push.

## Change
1. One helper in `tests/support.py` that returns the argv to start the wrapper: `[BIN, ...]` on
   POSIX (unchanged, byte for byte), and on Windows `[<bash.exe>, BIN, ...]`, where bash.exe is
   Git Bash, found as Claude Code finds it (`CLAUDE_CODE_GIT_BASH_PATH` if set, then the Git for
   Windows install folders; never WSL's `C:\Windows\System32\bash.exe`; say in the audit what you
   checked). No Git Bash on Windows: the tests that need the wrapper skip with a clear reason.
2. Every direct start of the wrapper in the tests goes through that helper. No assertion changes.
3. Tests that build fake `dirname`/`uname` with symlinks: on Windows, where symlinks need a
   privilege, use small sh scripts or skip with a reason, without changing what is asserted on
   POSIX.
4. On POSIX the suite is unchanged: same count, same skips.

Windows side: the fast loop of `plan/s8/windows/PLAN.md` exactly as in W2's audit (a throwaway clone
under the Windows temp folder; `HOME`, `USERPROFILE` and `CLAUDE_PROJECT_DIR` inside the clone; PATH
set explicitly with no WindowsApps folder; never the owner's Claude files; never Claude Code; never a
WindowsApps `python3`). Record the Windows totals before and after, and group what is left by cause
for W4 and W5 (paths, encodings, symlinks, other), with counts. Delete the clone and every
`say-once-*` folder the run left in the Windows temp folder, and show them gone.

Mutation, prediction first: make the helper return `[BIN, ...]` on Windows too (predicted: no POSIX
test changes; state what CI's Windows column would show).

## Gates
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`
(`claude plugin validate` allowed). Conventional Commits (`test:`), no attribution, clean tree. Aim
for 3 hours.

---

## Revision 1 (author, after `plan/s8/win-w3/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/win-w3/critique.md` (main
checkout, read-only) and apply every finding as written there. In short: the helper passes the
wrapper path with forward slashes (`C:/...`); Git Bash is found by `CLAUDE_CODE_GIT_BASH_PATH`, then
`git` on PATH to `<Git>\bin\bash.exe`, then `%ProgramFiles%\Git\bin\bash.exe`, never
`shutil.which("bash")`; group today's Windows failures by cause first and predict the totals after;
unit tests of the argv the helper builds for Windows (platform injectable), which the mutation must
fail on Linux, and the mutation also run in the Windows loop; a missing Git Bash when `CI` is set is
an error, not a skip; the extra files the critique lists (the `/bin/sh` starts unchanged on POSIX,
the PATH test, `test_s8_status.NoPython`, `test_s8_wrapper_speed` skipping on Windows, the W2 skips
in `test_s8_win_wrapper` marked for W3); tool fakes as `exec /usr/bin/<tool>` scripts; MSYS path
rewriting grouped as its own cause for W4, never hidden with `MSYS_NO_PATHCONV`. W2's fix round is
committed (8639056 or later); check that first. The Windows loop also runs the suite the way CI
does (Windows Python from PowerShell, not inside Git Bash), once before and once after; record both.
