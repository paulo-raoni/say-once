# Critique of plan/s8/wrapper-speed/TASK.md (C-74)

Critic: Opus 5.5 (claude-opus-5-5), fresh context, did not write the task. Read on main at eb8e8b4.

## Verdict: accept with changes

The goal and most of the design are sound and small. Two points must be settled before dispatch:
one listed invariant cannot be kept by any one-launch design (finding 1, a question for the owner),
and one listed test cannot be written against the hard-coded macOS paths (finding 4). The rest are
precision edits.

## What I checked and found true

- `solution/bin/say-once` (52 lines): `good()` (lines 17-19) launches the candidate with `-c` to test
  `sys.version_info >= (3, 9)`; then line 52 `exec`s the same interpreter on `lib/say_once_run.py`
  with `-s -E -B`. Two launches on every normal call: true.
- Candidate rules (lines 25-37), the off path (lines 39-48, SessionStart line, `status` line only when
  Python is what is missing, exit 0), `PYTHONDONTWRITEBYTECODE=1` (lines 6-7): as the task states.
- `solution/lib/say_once_run.py` (8 lines) imports `say_once.main` at module level; the version check
  would be new. The file today has a docstring and nothing an old Python 3 cannot parse.
- The suite numbers (409 wrapper calls, 84 to 110 ms per call, 10 to 25 ms for the extra launch) match
  `plan/s8/suite-speed/critique.md` lines 9, 31, 50-53.
- My own measurement in a scratch copy, load average 2.2 to 5.3: the `good()` launch alone is 8 to 19
  ms; one `hook PreToolUse` call through the wrapper is 139 to 172 ms. The saving is about 6 to 12 %
  of a hook call, and the run-to-run noise at this load (about 35 ms) is larger than the saving.
- `/bin/sh` here is dash. A failed `exec` in dash exits the shell with 127 (`exec: not found`); it
  never falls through to the next line. A candidate that is executed and exits 1 before reaching the
  entry gives exit 1 to the caller.
- A fake `python3` that patches `sys.version_info` to `(3, 8, 0, 'final', 0)` for the `-c` form makes
  today's wrapper print the off line, exit 0. So the "reports 3.8" fake is writable and passes on main.
- `hooks/hooks.json`: every hook command is `set x ... ; "${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook X
  #> ; exit 0`, run by Claude Code with `sh -c` (ADR 0018, line 8).
- CI (`.github/workflows`) runs the suite on ubuntu-latest, macos-latest and windows-latest.

## Findings

1. **The suggested design does not keep "a candidate that ... does not run is skipped".** Today
   `good()` skips any candidate whose `-c` run fails for any reason (crashes at start-up, missing
   library after a Homebrew or macOS upgrade, a non-Python binary). With one launch, the wrapper `exec`s
   the candidate and is gone: if that candidate dies before running the entry, nothing can hand back.
   The caller gets the crash's exit code and stderr; SessionStart gets no "off" line; `status` prints an
   error instead of the "off" sentence. On Linux the effect is "broken python3: error" instead of "off";
   on macOS it also loses the fall-through to the next candidate. No one-launch design keeps this: the
   wrapper cannot tell "the interpreter did not start" from "say-once exited non-zero" without a second
   launch or an out-of-band signal (a pipe or fifo the entry writes to first, which means the wrapper
   must stay alive as a parent, which breaks the `exec` point and costs more than it saves). The hook
   exit code is unaffected in practice because every hook line ends in `; exit 0`; the visible change is
   stderr, the missing SessionStart line, and `status`. The task's own test list contradicts the
   design: a fake that "prints nothing and exits 1" gives exit 1 and no "off" output under it.
   Change wanted: put one plain question to the owner before dispatch: "Faster start means that a
   python3 that is present but broken (crashes on start) shows an error instead of 'say-once is off'
   and, on a Mac, is no longer skipped for the next Python; a too-old Python still behaves as today.
   Accept?" Then rewrite the invariant to "too old (< 3.9) is skipped; not executable is skipped;
   executable but crashing before the entry is [as the owner rules]", and drop or move the "exits 1"
   fake accordingly (keep it, if the owner accepts, as a test that pins the new behaviour).

2. **The `exec` invariant is misstated.** "The process that Claude Code started ends up being the
   Python process" is not true today: Claude Code starts `sh -c '...; wrapper hook X ; exit 0'`; that
   shell forks the wrapper (it is not the last command, so it is not exec'd), and the wrapper `exec`s
   Python. Python is a child of the hook shell, not the process Claude Code started. Whether a hook
   timeout reaches Python depends on whether Claude Code kills the process group; the 2.1.337 binary
   contains process-group kills (`process.kill(-pid, ...)`) but I could not tie one to hook timeouts.
   Change wanted: restate as "the wrapper replaces itself with Python (`exec`), and the hand-back
   replaces Python with the wrapper (`os.execv`/`os.execve`), so no say-once process ever waits on
   another and the process tree is the same as today; stdin is never read before the final Python".
   That is what can be kept and tested.

3. **The hand-back must not name the interpreter by `sys.executable`.** On macOS `sys.executable` is
   often not the candidate path (the CLT shim `/usr/bin/python3` runs
   `/Library/Developer/CommandLineTools/usr/bin/python3`; pyenv and Homebrew links resolve elsewhere).
   If the entry reports `sys.executable` as the rejected one, the wrapper does not recognise it, picks
   the same candidate again, and loops `exec` forever. Change wanted: the wrapper exports the candidate
   path it chose (for example `SAY_ONCE_INTERNAL_PY=$py`) and the rejected list (for example
   `SAY_ONCE_INTERNAL_SKIP`, colon-joined, because on macOS two candidates can be too old in a row); the
   entry appends the chosen path to the skip list and `execve`s `/bin/sh` on the wrapper path the wrapper
   exported (not one derived with `realpath(__file__)`, which leaves a test copy for the real wrapper);
   the wrapper skips every listed path. Add a loop bound: if the wrapper is handed back a path it would
   choose again, it takes the off path. On the normal path the entry removes both variables before
   importing say-once, so git and other children do not inherit them. If `execve` itself fails, the entry
   exits 0 silently (fail open). Name the variables `SAY_ONCE_INTERNAL_*` so nobody sets them by habit.

4. **The fake-Darwin fall-through test cannot be written as specified.** The Darwin candidates are
   absolute paths (`/opt/homebrew/bin/python3`, `/usr/local/bin/python3`, `/usr/bin/python3`,
   `/usr/bin/xcode-select`); a `uname` stub on Linux cannot place fakes there without root, and on the
   macos-latest CI runner the real Homebrew Python sits there. Setting
   `SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1` skips the Darwin branch entirely. Change wanted: tell
   the executor to test the Darwin branch on a test-only copy of the wrapper whose text has the four
   absolute paths replaced by temp paths (a string replace in the test; `lib/` beside the copy as a
   symlink to the real `lib/`), with a `uname` stub on PATH. No new test seam in shipped code. In that
   copy: first candidate a 3.8 fake, second a launch-logging real Python; assert the hook runs normally,
   stdin reaches it unchanged across the hand-back, and the logs show the order. Also one case with both
   fixed candidates too old and no xcode-select: off output. Give every such test a subprocess timeout,
   because a broken skip is an `exec` loop, not a failure.

5. **The fakes need spelling out.** Under the new design the 3.8 fake must handle the script form
   (`-s -E -B <entry> args`), not only `-c`: it should run the real Python with `sys.version_info`
   patched and then run the entry with `runpy.run_path(..., run_name="__main__")` and the original argv,
   so the entry's own check is what rejects it. A fake that handles only `-c` would make the new code
   pass for the wrong reason (exit code of the fake). The launch-counting shim must be on PATH with
   `SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1` set, or on macOS CI the wrapper uses Homebrew and the
   shim counts zero. Change wanted: state both in the task, and state which new tests are expected to
   pass on main (too-old off output, stdin, Darwin fall-through: they pin today's behaviour) and which
   must fail on main (launch count = 1).

6. **Entry syntax: gate it, and not with `feature_version`.** The check must come first after the
   docstring, import only `sys` and `os`, and the module-level `from say_once.main import run` must move
   below it. A later edit that adds an f-string, walrus or annotation to the entry would silently break
   the too-old path, and the 3.9 suite would not notice. Note: `ast.parse(..., feature_version=(3, 5))`
   on Python 3.14 still accepts an f-string (I checked), so it is not a usable gate. Change wanted: a
   test that walks the entry's AST and fails on `JoinedStr`, `NamedExpr`, `AnnAssign`, any argument or
   return annotation, `AsyncFunctionDef`/`Await`, and `MatchStmt`; plus a test that the first executable
   statements are the version check (no other import before it).

7. **Measurement: the saving is inside the noise.** The saving is about 10 to 20 ms on a 140 to 170 ms
   call, and the suite saving is about 4 to 8 s on about 60 s; at the load average I saw, run-to-run
   spread is larger than that. Change wanted: interleave before and after (A, B, A, B, A, B) in one
   sitting, record the load average at each run, and report the median; "before" is a second worktree or
   a scratch `git archive` of main, not a stash. Without that the table can show anything.

8. **Mutations: add the one the design hinges on.** The two named mutations are good and both can fail
   (skipping the check makes the 3.8 fake run normally; keeping `good()` makes the launch count 2). The
   riskiest line is the skip in the wrapper. Change wanted: name a third, for the reviewer to use (C-32):
   make the wrapper ignore the skip list; prediction: the Darwin-copy fall-through test and the Linux
   too-old test fail by timeout (exec loop), all else green.

9. **Scope is right; one trim.** Nothing is built beyond the exit except possibly the ADR, which the
   owner's answer does not ask for but which records a behaviour change (finding 1), so keep it short.
   The "if you find a cache ... stop and write why" clause is fine. No other doc lines change unless the
   owner's answer to finding 1 changes what `docs/` says about a missing or broken Python; say so.

10. **Simpler designs considered.** (a) Entry prints the off output itself when too old: duplicates two
    byte-exact strings in two languages and still needs a hand-back on macOS; worse. (b) Keep `good()`
    on macOS only and `exec` directly elsewhere: keeps finding 1 on macOS only, but Linux still changes,
    and two code paths; not simpler. (c) Wrapper runs Python as a child and falls through on a reserved
    exit code: breaks the `exec` shape and cannot detect a crash before the entry either. The suggested
    `exec` plus hand-back is the simplest that keeps the too-old behaviour; keep it, with finding 3.
