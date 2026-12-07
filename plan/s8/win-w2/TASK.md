# S8 lane "win-w2": the hook launch and Python lookup on native Windows (step W2)

Read this file first; it is the only source of truth. Planner: Opus 5.5.

Source: the owner's answers of 2026-12-06 ("Windows plan yes, Git for Windows required"; order:
locking, then hook launching, entry point, Python lookup and paths) and of 2026-12-07 ("the Windows
branch merges main afterwards and W2 builds on it", after the faster wrapper). The plan is
`plan/s8/windows/PLAN.md` on main: read "Rules of the attempt", "What the docs say about hooks on
Windows" and row W2. Decision point Tuesday 12:00 CET; nothing of this branch is merged to main
before the Windows CI column is green and the owner's live check passes.

State: `feat/win-native` holds W1 (locking, `state.py`) and, merged in by the author before this
lane, current main, including the one-launch wrapper (PR #91, ADR 0019: the wrapper `exec`s the
candidate; the entry checks the version and hands back to `/bin/sh` on the wrapper with
`SAY_ONCE_INTERNAL_*` variables when too old). W1's Windows run: 1158 tests ran, 63 failures and
205 errors, not triaged; most are W3 (tests start `bin/say-once` directly: WinError 193).

## Setup
Branch `feat/win-native`, worktree `.worktrees/win-native`. Audit `plan/s8/win-w2/audit.md`,
committed, model recorded. Owns `solution/bin/say-once`, `solution/lib/say_once_run.py`, a new
`.gitattributes` (or a line in it), and new test files. Not `tests/support.py` (W3), not
`hooks.json` (#86's polyglot line stays as it is). Never `git stash`. Do not push (the author pushes
the branch for the CI's Windows column).

## Change
Under Git Bash on Windows (`uname -s` starts with `MINGW`, `MSYS` or `CYGWIN`), the wrapper finds a
Python 3.9+ and runs the entry, with the same off output and exit codes as elsewhere:
- Lookup order: `py -3` (the launcher), then `python`, then `python3`, never a path under
  `.../Microsoft/WindowsApps/` (the Store stub that opens the Store). Say in the audit how each is
  told apart under Git Bash (`command -v` output there).
- The candidate may be two words (`py -3`): the `exec` line and the hand-back must handle that
  without word-splitting the plugin root (which can contain spaces: `C:/Users/First Last/...`).
- The hand-back on a too-old interpreter (ADR 0019) on Windows: native Python's `os.execv` does
  not replace the process the POSIX way and `/bin/sh` is not a Windows path. Choose what keeps the
  rule "too old is skipped, as today" on Windows, or, if it cannot be kept cheaply, make a too-old
  Python on Windows take the off path, and say which in the audit and ADR 0019 (one added line).
- CRLF: a checkout with `core.autocrlf=true` must still give the wrapper LF endings
  (`.gitattributes`: `solution/bin/say-once text eol=lf`, and any other sh file the plugin runs);
  test that the attribute is set (`git check-attr`).
- The plugin root as `C:/...` with forward slashes, as Claude Code substitutes it; spaces in it.
- macOS and Linux behaviour unchanged: every existing wrapper test stays green unchanged.

Tests: the Windows lookup as unit tests of the wrapper on Linux, with a `uname` stub reporting
`MINGW64_NT-10.0` and fake `py`, `python`, `python3` on PATH (one fake under a `WindowsApps` folder
that must never be run: it writes a marker file if started); the off output when none is usable; a
plugin root with a space. On the Windows side, the fast loop of `plan/s8/windows/PLAN.md` (a
throwaway clone under the Windows temp folder, Windows Python and Git Bash at
`C:\Program Files\Git\bin\bash.exe`, run from WSL; deleted afterwards): run
`bash.exe <clone>/solution/bin/say-once status` and one `hook SessionStart` with `{}` on stdin, and
record the output. Never the owner's Windows Claude config; never run Claude Code on Windows. Record
the Windows suite totals before and after.

Mutations, prediction first: drop the WindowsApps skip; make the lookup try `python3` first.

## Gates
The suite through `python3 -B tests/run_parallel.py` and the serial command once,
`SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate solution`, `./check`, `sh -n`
and `dash -n` on the wrapper. Conventional Commits, no attribution, clean tree. Aim for 4 hours.

---

## Revision 1 (author, after `plan/s8/win-w2/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/win-w2/critique.md` (main
checkout, read-only) and apply every finding as written there, with these notes:
- Finding 1 is done: the author merged origin/main into `feat/win-native` (8f79651, suite green) after
  the critique began. Still, first step: check `git merge-base --is-ancestor origin/main HEAD`
  (main at d29669a or later) and stop if it fails.
- Finding 2, the author's decision (recorded in `plan/status.md`): take the critique's design. On
  Windows only (Git Bash `uname`), the wrapper runs each candidate as a child, not `exec`; the
  entry, on `os.name == "nt"`, exits with one reserved code when too old and never calls `execv`;
  that code means "try the next candidate", then the same off output; any other exit code reaches
  the caller unchanged. Elsewhere, ADR 0019 stays as it is. One added line in ADR 0019, flagged in
  the audit.
- Finding 3: the WindowsApps skip applies to `python` and `python3` only, never to `py`.
- Finding 4: the Windows-side run sets `HOME`, `USERPROFILE` and `CLAUDE_PROJECT_DIR` inside the
  throwaway clone, so nothing reads the owner's Windows Claude files, and it runs the exact
  `hooks.json` line through `bash.exe -c` with a `C:/` root that contains a space. Never run any
  `python3` under `WindowsApps` on the Windows side (it may open the Store): the Windows-side PATH is
  set explicitly, and the audit says how.
- Finding 5 and the rest as written.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/win-w2/audit.md`, "## Landing review". Fix:
1. ADR 0019: replace the added paragraph with exactly this text (author's wording, C-05):

   > **On Windows (Git Bash), added in S8 step W2.** Native Windows Python cannot hand back the
   > POSIX way: `os.execv` does not replace the process, and Git Bash rewrites the `SAY_ONCE_INTERNAL_*`
   > values on the way in. So on Windows only, the wrapper runs each candidate as a child process and
   > waits for it. When the wrapper started it, a too-old Python exits with code 87, and the wrapper
   > tries the next candidate, then gives the same off output as elsewhere. Any other exit code is
   > passed to the caller unchanged. On Windows, then, the wrapper process stays alive while say-once
   > runs; on macOS and Linux nothing changes.

2. A one-line comment at the 87 check: Bash sees only the low byte of a Windows exit code, so a crash
   whose code ends in 0x57 is taken as too old (rare; the next candidate then runs).
3. With the entry missing and no Python, Windows prints the same `status` off line as POSIX.
4. `uname` is run once per call.
5. The entry exits 87 only when it was started by the wrapper's Windows branch (the wrapper variable
   set), so a too-old Cygwin or MSYS Python (`os.name == "posix"`) behaves as on POSIX.
6. Fix the comment of `test_too_old_on_nt_exits_87_without_execv`, or make it detect `execv` (set
   `SAY_ONCE_INTERNAL_PY`).
Add "## Fix round" to the audit. Gates as before, plus `tests/run-py39` and `./check` (with `claude`
on PATH: `claude plugin validate` is a validator, not a Claude Code session, and is allowed). One fix
round: commit, clean tree.
