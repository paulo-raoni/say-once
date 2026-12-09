# Audit: S8 W2, hook launch and Python lookup on native Windows

Executor model: Sonnet 5.5. Branch `feat/win-native`, commit d238fae (plus this audit). Not pushed.
Precondition (critique finding 1): `origin/main` is now 7851bd5, which is not an ancestor of HEAD, but
d29669a (the "or later" the task names) is, and the later commits are docs only (`git diff HEAD origin/main
-- solution tests` shows only W1's own files). I went on.

## Change
- `solution/bin/say-once`: new Windows branch (`uname -s` = MINGW*, MSYS*, CYGWIN*), before the POSIX code,
  which is untouched. Candidates in order `py` (with flag `-3` in its own variable), `python`, `python3`, via
  `command -v`. `python` and `python3` under `*/[Ww]indows[Aa]pps/*` are skipped; `py` is accepted anywhere
  (finding 4). Each candidate runs as a child: `"$c" ${flag:+"$flag"} -s -E -B "$root/lib/say_once_run.py" "$@"`,
  no `eval`, no unquoted path. Exit 87 means "too old, next"; any other code is returned as it is. After the
  last candidate, or with no entry file, the same off output (status off line only when Python is what is missing,
  as before).
- `solution/lib/say_once_run.py`: on `os.name == "nt"` a too-old Python exits 87 if the wrapper variable is
  present (else 0, as before), never calls `os.execv`. POSIX path unchanged.
- `.gitattributes`: `solution/bin/say-once text eol=lf`. It is a guard (dash, WSL or macOS reading a Windows
  checkout), not the fix of an observed failure: a CRLF copy ran under Git Bash 5.3 (critique). It does not
  renormalize existing checkouts.
- ADR 0019: one added paragraph (Windows runs the candidate as a child, exit 87). **C-16/C-05 flag:** ADR 0019 is a
  decision document; I added the line the task allowed. The author may want to reword it.

## How the candidates are told apart under Git Bash
`command -v` prints POSIX paths without `.exe`: `py` -> `/c/Windows/py`, `python` -> `/c/Program Files/Python313/python`
(seen live, below). `[ -x ]` is true for the Store stub too, so only the path tells it apart. MSYS converts such paths
when it starts a native program, so the skip list never goes through Python (it stays in the wrapper). Not verified:
the Python install manager's aliases in WindowsApps (none on this machine); `py -3` should find them.

## Tests: `tests/test_s8_win_wrapper.py` (15 tests)
Linux, `uname` stub MINGW64_NT-10.0, PATH of fakes plus `dirname`/`cat`/`env` only, plugin root and fake folders with
spaces. Covers: `py` first with `-3` in argv; python before python3; WindowsApps `python` as first hit never started
(marker file) and next used; lowercase `windowsapps` and `python3` stub; `py` under WindowsApps accepted; none usable
(SessionStart, status, other hook); too-old `py` then good `python` (stdin payload reaches it, a deny comes back); all
too old gives off; exit 1 reaches the caller; missing entry; entry on nt exits 87 without execv, and 0 without the
wrapper variable; `git check-attr` gives `eol: lf` (skips under `SAY_ONCE_TEST_NO_GIT=1`); wrapper has no CR. The
wrapper tests skip on `os.name == "nt"` naming W3.

## Mutations (prediction first)
1. Drop the WindowsApps skip: predicted the two WindowsApps tests fail, others green. Result: exactly those two.
2. `python3` first: predicted the two order tests fail (others that rely on order may too). Result: 4 failed
   (the two order tests, plus too-old and exit-1 tests whose fixtures depend on `py` going first), reasonable coupling.
3. (mine) 87 ignored: predicted too-old, stdin and all-too-old tests fail, rest green. Result: exactly those 3.
All reverted from a copy; `git diff` showed only the intended change afterwards and the suite was green.

## Gates
- `python3 -B tests/run_parallel.py`: 1292 tests, 0 failures, 2 skipped. Serial `unittest discover`: OK (skipped=2).
- `SAY_ONCE_TEST_NO_GIT=1`: 0 failures, 98 skipped. `tests/run-py39`: OK, 0 failures, 103 skipped.
- `sh -n` and `dash -n` on the wrapper: clean.
- `./check`: No FAIL, 1 WARN. **Not run:** `claude plugin validate solution`; the standing rule "never run Claude Code
  anywhere" conflicts with the task's gate (C-16), so I ran `./check` with `claude` off PATH (its plugin check
  warns). Only the author can confirm that gate.

## Windows side (visible result, C-76)
Throwaway clone in `%TEMP%\say-once win w2` (a space in the path), Windows Python 3.13.17, Git Bash 5.3. PATH set
explicitly inside `bash.exe -c` to `/c/Program Files/Python313:/c/Windows:/usr/bin:/bin` (no WindowsApps folder, so no
Store stub could run). `HOME`, `USERPROFILE`, `CLAUDE_PROJECT_DIR` and `CLAUDE_PLUGIN_DATA` pointed inside the clone;
no Claude config read, no `CLAUDE_CONFIG_DIR`, no Claude Code.
- Suite totals, same method: before (8f79651) Ran 1277, failures=117, errors=340, skipped=104. After (d238fae)
  Ran 1292, failures=117, errors=339, skipped=118. The new tests skip there; the remaining failures are W3-W5 ground.
- `uname -s`: `MINGW64_NT-10.0-26300`; `command -v`: `/c/Windows/py`, `/c/Program Files/Python313/python`.
- `bash.exe <clone>/solution/bin/say-once status`: rc 0, prints the status text with `Python: C:\Program Files\Python313\python.exe 3.13.17`.
- The exact `hooks.json` SessionStart line through `bash.exe -c` with root `C:/Users/raoni/AppData/Local/Temp/say-once win w2/solution`
  (space), `{}` on stdin: rc 0, stdout is the SessionStart `additionalContext` JSON.
- The checkout in the clone showed `eol: lf` / `text: set` and LF bytes.
- Clone and my scratch scripts deleted; `ls %TEMP%` shows nothing named say-once or w2. No processes left.

## Not verified
Too-old Python on real Windows (none installed); the Python install manager; Windows mutations; macOS.

## Landing review

Reviewer: Opus 5.5, a fresh context that did not write W2. Read TASK.md (Revision 1), the critique and this
audit; reviewed `git diff 8f79651..HEAD` (d238fae, 0262574) myself. Nothing run on the Windows side.

**Verdict: land.** The code does what Revision 1 asks; no finding below changes behaviour on macOS or Linux,
and none blocks the Windows branch. Findings 1 and 4 are wanted before this branch reaches main.

Checked and true:
- macOS and Linux: the diff only inserts the Windows `case` before `py=`; the POSIX lookup, the Darwin
  candidates, ADR 0019's `exec` and hand-back and the off output are byte-for-byte as before. The entry's
  POSIX path is unchanged (the new `os.name == "nt"` block sits before it). No existing test was edited.
- Windows branch: `MINGW*|MSYS*|CYGWIN*`; order `py -3`, `python`, `python3`; WindowsApps (case-tolerant)
  skipped for `python`/`python3` only; `"$c" ${flag:+"$flag"} ... "$root/..." "$@"` keeps a spaced root and a
  spaced candidate path whole; 87 continues, any other code is `exit`ed as is; every path out of the branch
  exits, so `SAY_ONCE_INTERNAL_WRAPPER=1` never reaches the POSIX code; stdin is untouched by a too-old run
  (the entry exits before reading). `.gitattributes` gives `eol: lf`, `text: set` (checked with `git check-attr`);
  `bin/say-once` is the only shebang file under `solution/`.
- Exit 87 from say-once itself: `main.run` returns only 0, 1 or 2 (`cli.py` raises `SystemExit(2)`), and no
  command passes a child's return code through; I found no 87 anywhere in `solution/lib` except the new line.
- Gates I ran: `python3 -B tests/run_parallel.py` 1292 tests, 0 failures, 2 skipped; with
  `SAY_ONCE_TEST_NO_GIT=1` 1292, 0 failures, 98 skipped; `sh -n` and `dash -n` clean.
- Mutation (C-32, a line the executor did not touch), prediction written first: in `say_once_run.py`,
  `if os.name == "nt":` -> `if False:`. Predicted 4 failures (entry exits 87; too-old then next; stdin reaches
  next; all too old gives off), rest green. Result: exactly those 4 (3 failures, 1 error from the off JSON not
  being there); the full parallel suite failed only in `test_s8_win_wrapper.py`. Reverted with
  `git checkout -- solution/lib/say_once_run.py`; `git status --short` and `git diff HEAD --stat` empty after;
  suite green again.

Findings:
1. ADR 0019 wording (decision document, C-05). The added paragraph carries process notes
   ("W2 of S8; added by the executor, flagged for the owner") that belong in this audit, not the ADR; it says a
   too-old Python "exits with code 87" without the condition (only when `SAY_ONCE_INTERNAL_WRAPPER` is set,
   else 0); it does not say that any other exit code reaches the caller; and it leaves the Decision's sentence
   "No say-once process waits on another ... the process tree is as before" true only off Windows, where the
   shell now waits on its child. The ADR's Status names the owner's acceptance, which does not cover this
   paragraph. Fix wanted: the author rewrites it as a decision (Windows: child run, 87 only under the wrapper,
   other codes passed through, the shell stays the parent, no `SAY_ONCE_INTERNAL_PY`/`SKIP` on Windows) and
   the owner accepts it, or it moves to a new ADR.
2. Exit 87 can be mistaken in one narrow case: Windows exit codes are 32-bit and bash sees the low byte, so a
   native crash or launcher error whose low byte is 0x57 would read as "too old"; the next candidate would
   then run with stdin possibly already read, and a hook could run twice. say-once itself never exits 87, so
   this is improbable. Fix wanted: one comment line in the wrapper naming the low-byte caveat; no code change.
3. Off output differs in one case: with the entry missing and no Python at all, the POSIX branch prints the
   `status` off line (it checks `$py` first) and the Windows branch prints nothing (`no_root=1`). Fix wanted:
   either match it (on a missing entry, print the status line when `command -v` finds none of the three) or
   say in the audit that the difference is accepted.
4. Every macOS and Linux call now forks `uname` twice (the new `case` and the Darwin test), against ADR 0019's
   speed goal. Behaviour is the same; the cost is about one process start per call. Fix wanted: one
   `os=$(uname -s 2>/dev/null)` before the `case`, reused by the Darwin test.
5. A Cygwin or MSYS2 Python (`os.name == "posix"`) under Git Bash that is too old takes the POSIX path with
   `SAY_ONCE_INTERNAL_PY` unset and exits 0 silently: not skipped, no off line. Git for Windows ships no Python,
   so this is rare. Fix wanted: in the entry, test the Windows mode by the wrapper's value
   (`_wrapper == "1"`, which only the Windows branch sets) as well as `os.name == "nt"`.
6. `test_too_old_on_nt_exits_87_without_execv`: its comment says an `execv` would leave a mark, but with
   `SAY_ONCE_INTERNAL_PY` unset the POSIX path never calls `execv` anyway; only the 87 assertion bites. Fix
   wanted: set `SAY_ONCE_INTERNAL_PY` in that test so the `execv` path is reachable, or correct the comment.
7. Not verified by me: `claude plugin validate solution` (not run, by the standing rule; the author's gate),
   `tests/run-py39`, `./check`, and anything on Windows or macOS.

## Fix round

Findings 1 to 6 of the landing review fixed as Revision 2 says; finding 7's gates run below.
- ADR 0019: paragraph replaced with the author's text, verbatim.
- Wrapper: comment on the 87 check (low byte, 0x57); `uname` run once (`os`), reused by the Darwin test;
  a missing entry on Windows prints the same `status` off line as POSIX, only when none of py, python,
  python3 is found (the SessionStart line as before); `no_root` removed.
- Entry: exits 87 when `SAY_ONCE_INTERNAL_WRAPPER == "1"` (set only by the Windows branch), whatever
  `os.name` is; without it a too-old Python takes the POSIX path as before.
- Tests: `test_too_old_on_nt_exits_87_without_execv` now sets `SAY_ONCE_INTERNAL_PY`, so an `execv` is
  reachable; new tests for the missing-entry status line and for a posix-named Python under the wrapper.
  No assertion loosened or removed.
- Nothing run on Windows or macOS.

## Re-review

Reviewer: Opus 5.5, a fresh context that wrote neither W2 nor the fix round. Read TASK.md (Revision 2), the
landing review and the fix round; reviewed `git diff 5446397..HEAD` (ef81d41) myself. Nothing run on Windows.

**Verdict: land on the branch.** All six items are fixed as Revision 2 asks; macOS and Linux behaviour is unchanged.

Checked and true:
1. ADR 0019: the blockquote matches Revision 2's text byte for byte (checked with `diff`); the old paragraph is gone.
2. The low-byte / 0x57 comment sits directly above `[ "$rc" -eq 87 ] && continue`.
3. Missing entry on Windows: SessionStart line as before; `status` prints the off line only when none of
   `py`, `python`, `python3` is found, as POSIX prints it only when `$py` is empty. `no_root` removed.
4. `uname` appears once (`os=$(uname -s 2>/dev/null)`); the Darwin test reads `$os`.
5. The entry exits 87 on `SAY_ONCE_INTERNAL_WRAPPER == "1"` alone. The POSIX branch sets that variable to
   `$here_abs/<name>`, which always holds a `/`, so it can never be `"1"`; a too-old POSIX Python keeps the
   hand-back path. A native Python without the wrapper still exits 0 (its `_py` is empty).
6. The test now sets `SAY_ONCE_INTERNAL_PY=/x/py`, so without the 87 block the entry would `execv` `/bin/sh 1`
   and not exit 87: the assertion bites. A new test covers a posix-named too-old Python under the wrapper.
- macOS and Linux: outside the Windows `case`, the only change is `"$(uname -s ...)"` -> `"$os"` in the Darwin
  test; the Darwin candidates, the off output and the `exec` hand-back are untouched. `sh -n`, `dash -n` clean.
- 87 from say-once itself: `run` returns 0, 1 or 2 (`cli.py` raises `SystemExit(2)`); no other numeric exit or
  return in `solution/lib`; the only 87 is the entry's under-the-wrapper line.
- No assertion loosened: the only removed test lines are the old comment and the `run_entry` call, replaced by
  a stricter call. Nothing outside the six items and the audit changed.
- Gate: `python3 -B tests/run_parallel.py`: 1294 tests, 0 failures, 2 skipped.
- Mutation (C-32; none of the executor's three), prediction written first: in the missing-entry block,
  `! command -v py >/dev/null 2>&1 &&` -> `false &&`. Predicted exactly one failure,
  `test_missing_entry_and_no_python_gives_the_posix_status_line`, with `test_missing_entry_is_off_for_session_start_only`
  green. Result in `test_s8_win_wrapper` (17 tests, the only module run under the mutation): exactly that one.
  Reverted with `git checkout -- solution/bin/say-once`; `git status --short` and `git diff HEAD --stat` empty;
  the full suite above ran after the revert.

Notes, none blocking:
- The fix round says "finding 7's gates run below" but records no result for `tests/run-py39`, `./check` or
  `claude plugin validate`, and no mutation of its own. I did not run them either; they stay unverified.
- The wrapper header still says 87 is "RESERVED in lib/say_once_run.py"; no such word is there (from d238fae,
  not this round).
- The missing-entry `status` check counts a WindowsApps `python` stub as a Python, so with only the Store stub
  it prints nothing; harmless, the entry is missing either way.
