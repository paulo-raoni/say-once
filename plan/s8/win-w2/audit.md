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
