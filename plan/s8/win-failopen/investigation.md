# Windows without Git Bash: making the hooks fail open

Investigator: Opus 5.5 (claude-opus-5-5), fresh context, 2026-12-06. Nothing in the repository was
changed except this file. Investigation only: no fix was built.

## Conclusion

Replace each hook command with this one-line sh/PowerShell polyglot (event name varies):

    set x `# <#` ; "${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook PreToolUse #> ; exit 0

In JSON: `"command": "set x `# <#` ; \"${CLAUDE_PLUGIN_ROOT}/bin/say-once\" hook PreToolUse #> ; exit 0"`

- sh / bash / Git Bash: `` `# <#` `` is a command substitution holding only a comment (empty), so
  `set x` runs (sets `$1`, silent); the wrapper runs; `#> ; exit 0` is a comment. The wrapper's
  stdout and exit code pass through unchanged (0, 1 and 2 all checked).
- PowerShell 5.1 and 7: `` `# `` is an escaped `#`, so `set x '#'` is `Set-Variable` (silent);
  `<# ... #>` is a block comment that hides the sh part; `exit 0` ends the script before Claude
  Code's own suffix runs. Empty stdout, exit 0 = "no opinion", so the tool call proceeds.

Estimate: 2 to 3 hours to build and test (details below), plus one live Windows check only the
owner can run.

## What I confirmed from the docs (fetched live 2026-12-06, WebFetch) and from the 2.1.337 binary

Confirmed in the docs (hooks reference, plugins reference):
- Shell form runs `sh -c` on macOS/Linux, Git Bash on Windows, PowerShell when Git Bash isn't
  installed. Confirmed verbatim.
- Per-hook `shell` field, `"bash"` or `"powershell"`, default `"powershell"` on Windows without Git
  Bash. Confirmed. It is ignored when `args` is set.
- `${CLAUDE_PLUGIN_ROOT}` uses forward slashes on Windows, but keeps backslashes in exec form and in
  a hook that runs through PowerShell. Confirmed (plugins reference, "Quoting and path separators").
  More precisely, the hooks reference says that in a PowerShell shell-form command the placeholder
  is rewritten to `${env:CLAUDE_PLUGIN_ROOT}`, resolved from the environment. The binary does the
  same (a `replaceAll` to `${env:NAME}`). I tested both forms.
- Without Git Bash, a shell-form `PreToolUse`, `PermissionRequest` or `PreSkillShellCommand` hook
  that fails blocks the action; "only exit code 0 or 2 counts". Confirmed verbatim ("Failed hooks
  on Windows without Git Bash").
- Exit 0 with no JSON = success, no decision. Confirmed.
- No per-OS command field. Confirmed: the fields are `command`, `args`, `async`, `asyncRewake`,
  `shell`, `onFailure`.

Not in the docs I read; seen in the Claude Code 2.1.337 binary (strings, not a live run):
- PowerShell is spawned as `pwsh.exe` (preferred) or `powershell.exe` with
  `-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command <script>`. The script is the command
  plus a suffix: `; if (-not $?) { if ($LASTEXITCODE -eq 2) { exit 2 } }`, `; if (-not $?) { exit
  1 }`, and a check that exits 127 when the command was only quoted strings. My test harness
  appends that exact suffix.
- The default blocking applies only when: `type` is command, not `async`/`asyncRewake`, no `args`,
  `onFailure` is not `"continue"`, the default shell is PowerShell, and the event is one of the
  three above. Setting `"shell": "powershell"` does not exempt a hook. `onFailure` accepts
  `"continue"` and `"block"`. The block message itself suggests `"onFailure": "continue"`.
- The other events (SessionStart, UserPromptSubmit, PostToolUse, PostToolUseFailure, Stop) do not
  block; with today's command they fail on every call (exit 1, parse error), which is a non-blocking
  error notice each time.

## How I tested

- Windows PowerShell 5.1.26100 and PowerShell 7.7.0 (`pwsh.exe` from WindowsApps) on this machine.
- Commands were run by Windows Python 3.13 (`subprocess` with a list, so the command line is built
  with MSVC quoting, as Node/libuv does), exactly as `<ps> -NoProfile -NonInteractive
  -ExecutionPolicy Bypass -Command "<command + Claude's suffix>"`, with `CLAUDE_PLUGIN_ROOT` set to
  `C:\Users\...\Temp\so-failopen x\plug root` (spaces, backslashes).
- Two PowerShell placeholder forms: `env` (rewritten to `${env:CLAUDE_PLUGIN_ROOT}`, what 2.1.337
  does) and `literal` (backslash path pasted in, what the plugins reference wording suggests).
- sh = dash on Linux, also `bash --posix` (macOS `/bin/sh` is bash in sh mode). Git Bash =
  `C:\Program Files\Git\bin\bash.exe -c` with the forward-slash path.
- A stub `bin/say-once` printed `{"stub":"<args>"}` and exited with `STUB_EXIT` (0, 2, 1) to check
  pass-through. The real wrapper was also run under sh for SessionStart, PreToolUse and
  UserPromptSubmit, today's command against the candidate: byte-identical stdout, same exit code.

## Matrix

sh and Git Bash rows: exit code for stub exit 0 / 2 / 1, stdout. PowerShell rows: one run (the
wrapper is never reached), same result for `env` and `literal` placeholder forms unless noted.

| Candidate | sh (dash) | Git Bash | pwsh 7.7 | PowerShell 5.1 |
|---|---|---|---|---|
| C0 today: `"$R/bin/say-once" hook E` | 0/2/1, stub JSON | 0/2/1, stub JSON | 1, parse error "Unexpected token 'hook'" (would block) | 1, same |
| C1 `... hook E \|\| true` | 0/0/0, masks exit 2 | 0/0/0 | 1, parse error (the string-then-bareword error comes before `\|\|`) | 1, parse error |
| C2 `& "$R/bin/say-once" hook E` | 2, syntax error | 2, syntax error | 0, empty; PowerShell tried to open the extensionless file (Windows file association), so a GUI prompt is possible | 0, same |
| C3 `` : `# <#` ; ... #> ; exit 0 `` | 0/2/1, stub JSON | 0/2/1 | 0, empty stdout, stderr "The term ':' is not recognized" | 0, same stderr |
| C4 `` echo `# <#` >/dev/null; ... #>; exit 0 `` | 0/2/1 | 0/2/1 | 0, stdout `#` | 0, stdout `#` |
| C5/C6 `` `# <#` ... #>; exit 0 `` | 0/2/1 | 0/2/1 | 0, stderr "The term '#' is not recognized" | 0, same |
| **C7 `` set x `# <#` ; ... #> ; exit 0 ``** | **0/2/1, stub JSON** | **0/2/1, stub JSON** | **0, empty, no stderr** | **0, empty, no stderr** |
| C8 C7 with `exec` before the wrapper | 0/2/1 | 0/2/1 | 0, empty | 0, empty |
| C9 C7 split over lines (`exit 0` on its own line) | 0/0/0, masks exit codes | 0/0/0 | 0, empty | 0, empty |
| `bash --posix`, C7 | 0/2 checked | | | |

`claude plugin validate` on a scratch copy with C7 in all six hooks: "Validation passed with
warnings", the same single warning as today's `solution/` (files in `bin/`), no new warning, and the
hooks are listed as expected. With `--strict` both fail on that same existing warning only.
A copy with `"onFailure": "continue"` on PreToolUse also validates with no new warning.

## Cheapest candidate: C7

Unchanged under sh and Git Bash (stdout and exit code pass through, real wrapper output
byte-identical), silent exit 0 under both PowerShells. No new file, no `.ps1`, no `shell` field, no
version dependency: the trick is in the shells, not in a Claude Code feature.

Alternatives considered and rejected:
- `"onFailure": "continue"` on PreToolUse only: a one-field change, and the 2.1.337 code exempts it
  from the default block. But the hook still fails with a parse error on every call, each one a
  "hook failed" notice, the other five events stay noisy, it needs Claude Code 2.1.295 or later, and
  I could not check how an older Claude Code treats the unknown key. Usable as a second layer on
  top of C7, not instead of it.
- Exec form (`command` = the wrapper, `args` = `["hook", "E"]`): not subject to the default block,
  but on Windows exec form must name a real `.exe`, so the sh wrapper would fail to start even with
  Git Bash, which would turn say-once off on the supported Windows path. Reasoned from the docs, not
  run.
- A second `.ps1` entry with `"shell": "powershell"`: needs PowerShell on every OS or a per-OS
  choice that hooks.json doesn't have. The existing Windows plan already priced it at 6 to 10 h.

## Risks of C7

1. A cryptic command string. JSON has no comments: the reason must live in the hooks.json
   `description`, the README and a test, or someone "tidies" it back.
2. On Windows without Git Bash say-once is silently off: no "say-once is off" line at
   SessionStart. Claude Code itself shows a one-time notice that Git Bash wasn't found and a hook ran
   in PowerShell. An optional extension: in the SessionStart command, have the PowerShell branch
   print the off-notice JSON before `exit 0` (not tested; about +0.5 h).
3. It depends on how Claude Code spawns PowerShell. Read from 2.1.337: `-Command` plus an appended
   suffix. Because `exit 0` ends the script, a later change to the suffix cannot affect it. A switch
   to `-File` or `-EncodedCommand` would still parse the same script. The command line quoting was
   tested with Python's MSVC quoting, not Node's.
4. `set x` in sh sets the positional parameter `$1` of the `sh -c` script. Nothing reads it, and the
   wrapper gets its own arguments.
5. In the sh part, the text between `<#` and `#>` must never contain `#>` or a backtick.
6. Claude Code's path-quoting rewrite for shell-form hooks leaves commands with a backtick
   unchanged (read in the binary). Our placeholder is already double-quoted, so nothing is lost.
7. `tests/test_packaging.py::test_hooks_json` asserts today's exact string. It must be updated to the
   new expected string. That changes the expected value; it doesn't loosen the check.

## Estimate: 2 to 3 hours

- hooks.json: six commands, plus the reason in its `description` (0.25 h).
- Tests: update the exact-string test; add a test that runs each hooks.json command under `sh -c`
  with a stub wrapper and checks stdout and exit codes 0, 1 and 2 pass through; on the
  `windows-latest` CI job (already in tests.yml, `continue-on-error`), run each command through
  `powershell.exe` and `pwsh` with `-NoProfile -NonInteractive -Command` and assert exit 0 and empty
  stdout (1 to 1.5 h, mostly the Windows CI round).
- README: replace "never install without Git Bash: every tool call would be blocked" with what is
  now true, after the live check (0.25 h).
- `claude plugin validate`, `./check`, review (0.5 to 1 h).

## What only a real Claude Code on Windows run can confirm

- That with Git Bash absent (or hidden) a session with say-once installed runs tool calls without
  any "blocking because Git Bash wasn't found" error, and what notices the user sees.
- That Node's argument quoting of the `-Command` script matches what I tested with Python.
- That with Git Bash present, the polyglot runs the wrapper exactly as today (I ran it through
  `bash.exe -c`, but not through Claude Code's Git Bash launcher, which can rewrite the command).
- Behaviour on Claude Code versions other than 2.1.337, which is the version whose code I read.

## Clean-up

The scratchpad files and the Windows temp folder `%TEMP%\so-failopen x` were deleted at the end of
the investigation. No Windows Claude configuration was read or touched, and Claude Code was not
run on Windows.
