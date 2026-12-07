# Critique of plan/s8/win-w2/TASK.md (C-74)

Critic: a fresh context that did not write the task, Opus 5.5 (claude-opus-5-5), 2026-12-07.
Read: the task, `plan/s8/windows/PLAN.md`, `solution/bin/say-once` and `solution/lib/say_once_run.py`
on main (671163a), ADR 0019, ADR 0018 and `solution/hooks/hooks.json`, the W1 audit on
`origin/feat/win-native`, `tests/test_s8_wrapper_speed.py`, `.claude-plugin/marketplace.json`.
Probed on this machine's Windows side from WSL (Git Bash 5.3.15 at `C:\Program Files\Git\bin\bash.exe`,
Python 3.13.17, `C:\Windows\py.exe`), in a scratch folder under the Windows %TEMP%, deleted afterwards
and shown gone. No Claude config read, Claude Code not run, CLAUDE_CONFIG_DIR not set.

## Verdict: accept with changes

The direction is right and small: the sh wrapper can stay the Windows entry under Git Bash (verified
below), and the lookup order is right. But the task leaves its one real design question open with a
hint that does not work as written (finding 3), misses an MSYS behaviour that breaks ADR 0019's
protocol on Windows (finding 2), states a precondition that is not yet true (finding 1), and its
Windows-side run would read the owner's Windows Claude config (finding 5). All are fixable in the
task text; none needs a new design.

## What was checked and is true

- `uname -s` under Git Bash: `MINGW64_NT-10.0-26300` (`uname -o`: `Msys`). A prefix match on
  `MINGW*|MSYS*|CYGWIN*` is right; the stub `MINGW64_NT-10.0` is a fair stand-in.
- `command -v` under Git Bash prints POSIX paths **without `.exe`**:
  `py -> /c/Windows/py`, `python -> /c/Program Files/Python313/python`,
  `python3 -> /c/Users/<user>/AppData/Local/Microsoft/WindowsApps/python3`. The python.org install
  ships no `python3.exe`, so on a normal python.org machine `python3` **is** the Store stub (the
  WindowsApps folder sits on PATH after Python313). `type -a python` also lists a second stub under
  WindowsApps; `command -v` only returns the first.
- `[ -x ]` is true for the stub (`.../WindowsApps/python3` and `python3.exe`), so `usable` cannot
  tell it apart: only the path can. `[ -x /c/Windows/py ]` is true.
- The hook shape works today: running `"C:/Users/.../x y/bin/say-once" hook SessionStart` as a
  command in Git Bash (forward-slash root with a space, as hooks.json substitutes it) found the entry
  and passed stdin through; a backslash root `C:\...\x y\bin\say-once` also worked. `exec` of a native
  Python from Git Bash returns its exit code to the caller (checked with exit 7).
- `os.execv` on native Windows is not POSIX: `os.execv(sys.executable, [...])` returned exit 0 to
  bash at once while the child ran on detached (and its argv was split on the space in
  `C:\Program Files`). `os.execv("/bin/sh", ...)` raises `FileNotFoundError`. So on Windows today a
  too-old Python exits 0 silently: no next candidate, no off line.
- The substitution of `CLAUDE_PLUGIN_ROOT` as `C:/...` comes from PLAN.md's docs check of
  2026-12-06; not re-fetched here. The wrapper works with both `C:/` and `C:\` forms (above), so the
  design does not hang on it.
- Marketplace `source` is `./solution` inside this repo, so a root `.gitattributes` with
  `solution/bin/say-once text eol=lf` applies at clone time. `bin/say-once` is the only file with a
  shebang under `solution/`.

## Findings

1. **Precondition not met.** The task says `feat/win-native` already holds current main, merged in
   by the author. It does not: local and `origin/feat/win-native` are at 7b0eab7 and
   `git merge-base --is-ancestor main feat/win-native` is false; the branch still has the
   two-launch wrapper. Change: the author merges (the owner's words of 2026-12-07 say merge; note
   that C-41 would say rebase, so the owner's words are what decide) before dispatch, and the task's
   first step is "check that `main` is an ancestor of HEAD; if not, stop and report".

2. **MSYS rewrites the hand-back variables before Python sees them.** Git Bash converts environment
   values that look like POSIX paths when it starts a native program. Measured:
   `/c/Program Files/Python313/python` arrives as `C:/Program Files/Python313/python`, and a
   colon list `/c/Windows/py:/c/Program Files/Python313/python` arrives as
   `C:\Windows\py;C:\Program Files\Python313\python`. The entry's `_skip.split(":")` and the
   `_py not in ...` bound therefore mean nothing on Windows (drive letters contain colons). Change:
   say in the task that on Windows the skip list must never round-trip through Python; it stays in
   the wrapper (see 3). Add to the audit's "how told apart" section that `command -v` paths have no
   `.exe` and are converted on the way to Python.

3. **The too-old hand-back on Windows: prescribe the answer.** "Off path" is not cheap as worded:
   with `exec` the wrapper is gone, so a too-old Python can only reach the off output by printing it
   itself (the two-language duplicate ADR 0019 rejected). The cheap way that keeps "too old is
   skipped, as today" and the same off output:
   - In the Windows branch only, the wrapper does **not** `exec`: it loops over the candidates,
     runs each as `"$py" $flag -s -E -B "$root/lib/say_once_run.py" "$@"`, and if the exit code is
     one reserved value (pick one that is not 0, 1, 2, nor 49, the low byte of the stub's 9009) it
     tries the next candidate; after the last, the existing off output. Any other code is returned
     as is (ADR 0019's "crash reaches the caller" stays). stdin is intact for the next candidate
     because the entry exits before reading it.
   - In the entry, on `os.name == "nt"` with the wrapper variables present, a too-old Python exits
     with that reserved code and **never calls `os.execv`** (a stray `C:\bin\sh.exe` would start
     detached). POSIX code unchanged.
   - Cost: none worth counting. On Windows the shell stays as the parent anyway (Cygwin's `exec` of
     a native program keeps a waiting stub; known Cygwin behaviour, not measured here), so the
     process tree is the same. ADR 0019 gets the one added line: "On Windows (Git Bash) the wrapper
     runs the candidate as a child and a too-old Python exits with code N, because native
     `os.execv` does not replace the process and MSYS rewrites the variables."
   - Tests (Linux, uname stub): a fake `py` that exits N, then a working `python`: the hook output
     comes from `python`; all fakes exit N: SessionStart and status off output, exit 0; a fake that
     exits 1: exit 1 reaches the caller. An entry test with a fake that sets `version_info` to 3.8
     and `os.name` to `"nt"` (as FAKE_38 does for the version): exits N and starts nothing.
   Note for the owner, not the executor: ADR 0019 is a decision document (C-05); the task lets the
   executor add its line. The executor should name that in the audit (C-16), or the author adds it.

4. **The Store stub, `py`, and the Python install manager.** "Never a path under WindowsApps" is right
   for `python` and `python3`, but too broad for `py`. Microsoft's stub aliases are `python.exe` and
   `python3.exe` (only those two are in this machine's WindowsApps); there is no `py` stub. The
   Python install manager (python.org's installer from 3.14 on) puts its real `py`, `python` and
   `python3` as aliases in the same WindowsApps folder. Change: skip WindowsApps for `python` and
   `python3` only; accept `py` wherever it is. Users whose only Python is the install manager's are
   then still found through `py -3`. (Not verified here: no install manager on this machine; record
   as unverified in the audit.) Match the folder case-insensitively (`*/[Ww]indows[Aa]pps/*` at
   least). Also observed: the stub run **with arguments** printed "Python was not found; run without
   arguments to install from the Microsoft Store ..." and exited 9009 (49 in bash); it did not claim
   to open the Store. The real harm today is a hook error on every call, not a Store window. See
   "Disclosure" below.

5. **The Windows-side run would read the owner's Windows Claude config.** `hook SessionStart` and
   `status` run the real product, and `backstop._config_dir()` reads `~/.claude/CLAUDE.md`
   (`CLAUDE_CONFIG_DIR`, else `expanduser("~")`). Change: the fast loop sets `HOME` and
   `USERPROFILE` to a folder inside the throwaway clone and `CLAUDE_PROJECT_DIR` to a scratch project
   inside it, as W1 did; never sets `CLAUDE_CONFIG_DIR`. Put the clone under a folder whose name has
   a space, so the space case is seen live, not only in the Linux test.

6. **Show the real launch, not only `bash.exe say-once`.** W2's step is "how hooks are launched".
   `bash.exe <clone>/solution/bin/say-once status` skips the part that matters. Change: also run the
   exact `SessionStart` line from `hooks.json`, with `${CLAUDE_PLUGIN_ROOT}` replaced by the clone's
   `C:/...` root, through `bash.exe -c`, `{}` on stdin, and record stdout and the exit code. That is
   the visible result (C-76).

7. **The two-word candidate.** Prescribe the shape so nobody reaches for `eval` or unquoted `$py`:
   the path in `py`, the flag in its own variable (`-3` or empty), and
   `"$py" ${flag:+"$flag"} -s -E -B "$root/lib/say_once_run.py" "$@"`. The skip key is the path.
   Under Git Bash the path itself has spaces (`/c/Program Files/Python313/python`), so the test with a
   space must put a space in a **candidate's** folder too, not only in the plugin root.

8. **Tests must be able to fail, and the mutations must bite.**
   - `SYSTEM` in the existing tests is `/usr/bin:/bin`, which holds a real `python3` on Linux; under
     the Windows branch `command -v python3` would find it and the "none usable" test would pass for
     the wrong reason or fail. The Windows tests need a PATH of only the fakes plus the sh tools
     they use (a `uname` stub, `dirname`), as the Darwin tests build.
   - Each fake logs its name and argv. Then: "drop the WindowsApps skip" must fail a test where the
     WindowsApps `python` is the **first** hit (no `py`) and the marker file must not exist and the
     next real candidate is used; "python3 first" must fail a test with `py` and a non-WindowsApps
     `python3` both present that asserts `py` ran with `-3` first in its argv. Add the reviewer's
     choice of a third (C-32), for example the reserved code in 3 ignored.
   - The new tests start `/bin/sh` and use symlinks/stubs; on the Windows CI column they would add to
     the WinError failures W3 is meant to clear. Skip them on `os.name == "nt"` with a reason naming W3.
   - The `git check-attr` test skips under `SAY_ONCE_TEST_NO_GIT=1` and outside a git checkout, and
     asserts `eol: lf` (not only `text: set`).

9. **CRLF: keep it, but do not overclaim.** A CRLF copy of the wrapper ran correctly under Git Bash
   5.3 here, so the attribute is a guard (dash, WSL or macOS reading a Windows checkout, older shells),
   not the fix of an observed Git Bash failure. The audit should say so. Existing checkouts are not
   renormalized by adding the attribute; nothing to do, but say it.

10. **Scope is right otherwise.** Nothing in the task goes beyond W2's exit except the Windows suite
    totals, which are cheap and useful; take the "before" on the merged branch (after finding 1), not
    W1's figure. `hooks.json`, `tests/support.py` and the Darwin branch stay untouched, as stated.

## Disclosure (C-06/O-06)

While checking whether the wrapper on main runs under Git Bash with a `C:/` root, my first two probes
did not override PATH correctly, so main's wrapper picked `python3` (the WindowsApps stub) and ran it
**with arguments**, three times in total. Each printed the "Python was not found" line and exited 49.
I cannot see the Windows desktop, so whether the Store opened a window is not verified; the stub's
message says it installs only when run without arguments. Nothing else on Windows was run, and the
scratch folder `%TEMP%\critic-w2-scratch` was deleted and shown gone.
