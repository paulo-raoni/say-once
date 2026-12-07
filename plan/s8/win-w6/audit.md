# W6 audit: native Windows in the user docs

Branch `feat/win-native` after merging origin/main (0012adf); suite 64 modules, 1444 tests, 0
failures; `./check` all good. Docs only. Gates per critique.md: grep of the user docs finds no
"not supported" and the only `fcntl` is the accurate "fcntl on macOS and Linux, msvcrt on Windows"
(`docs/limits.md`); every relative link and anchor in the four changed files resolves (scripted
check, no output). ADRs untouched. The README test count (1,339) was not touched.
Windows column: CI run 47870722672 on 0d73f5b, green on 3.9 to 3.13 (read with `gh run view`). The
limits (redaction (b), mode 0600) were already written into `docs/limits.md` by W7 and are only
pointed to, not changed.

## Per sentence: file and line that makes it true
| Sentence (short) | Where it is true |
|---|---|
| Hooks run through Git Bash on Windows | Claude Code's hooks documentation, as noted in `plan/s8/windows/PLAN.md` lines 19-21; not in this repository, and the docs say so |
| Python found as `py -3`, `python`, `python3` on the PATH Git Bash sees | `solution/bin/say-once` lines 29, 57-64 (`for name in py python python3`, `command -v`, `flag=-3`) |
| A `python`/`python3` in a WindowsApps folder is skipped (Store stub) | `solution/bin/say-once` lines 30-31, 63 (`*/[Ww]indows[Aa]pps/*`) |
| `CLAUDE_CODE_GIT_BASH_PATH` points to `bash.exe`; Claude Code's setting | `plan/s8/windows/PLAN.md` line 21; the wrapper does not read it (grep of `solution/` finds nothing) |
| Without Git Bash every hook exits 0 and prints nothing | `solution/hooks/hooks.json` line 5 (`set x \`# <#\` ; ... #> ; exit 0`), ADR 0018; the README kept its "real PowerShell 5.1 and 7, not yet inside Claude Code" clause |
| The fast suite runs on Windows in CI, informational, does not block | `.github/workflows/tests.yml`: matrix has `windows-latest`, `continue-on-error: ${{ matrix.os == 'windows-latest' }}`; run 47870722672 green on 3.9-3.13 |
| ...and starts the wrapper through Git Bash | `tests/support.py` `find_git_bash`, `build_wrapper_argv`, `wrapper_argv` (lines 34-110) |
| Not checked: a live run inside Claude Code on Windows | the owner's live check (`plan/s8/windows/`) has not happened; nothing in the repo claims it |
| Files locked with `fcntl` on macOS/Linux, `msvcrt` on Windows | `solution/lib/say_once/state.py` lines 19-22, 75-88 |
| No digest, no 0600 on native Windows (README limits line, `docs/storage.md`) | `solution/lib/say_once/main.py` line 75 (no data folder when `os.name == "nt"`); `backstop.py` line 318 and `state.py` line 72 pass 0o600/0o700, which Windows does not apply; the wording matches the W7 lines `docs/limits.md` 212-220 |
| WSL2 keeps working | unchanged earlier claim (`docs/verified.md`, Linux in WSL2 live runs) |
| Wrapper not run under WSL's `bash.exe` (not verified) | no test does it; `plan/s8/windows/PLAN.md` lines 28-30 |

## The README paragraph as rendered text
> **Native Windows needs Git for Windows and Python 3.9 or later.** Claude Code runs a plugin's hooks
> through Git Bash on Windows (from Claude Code's hooks documentation), and say-once's wrapper then
> looks for Python as `py -3`, `python` or `python3` on the PATH that Git Bash sees; a `python` or
> `python3` inside a Microsoft Store `WindowsApps` folder is skipped, because it is the Store stub. If
> Git is installed somewhere unusual, Claude Code's own setting `CLAUDE_CODE_GIT_BASH_PATH` points to
> `bash.exe`. On native Windows without Git Bash, every hook exits 0 and prints nothing, so no tool call
> is blocked and say-once is off; this was run in real PowerShell 5.1 and 7, not yet inside Claude Code
> ([ADR 0018](docs/adr/0018-hooks-polyglot-line.md)). What was checked: the fast suite runs on Windows in
> CI (informational, it does not block a merge) and starts the wrapper through Git Bash. What was not: a
> live run inside Claude Code on native Windows. A few things differ there; see
> [Native Windows](docs/limits.md#known-limits). WSL2 keeps working as before.
> 
> Built for macOS and Linux and, under Git Bash, native Windows; the tests run on all three in CI, and
> live runs were on Linux (WSL2). It needs Python 3.9 or later; details and the other requirements are in
> [Troubleshooting](docs/limits.md#troubleshooting).
