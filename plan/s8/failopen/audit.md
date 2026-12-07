# Audit: failopen lane

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `fix/s8-failopen`. Read TASK.md with Revision 1 and
`plan/s8/failopen/critique.md`.

## Done
- `solution/hooks/hooks.json`: all six commands are the polyglot (event name varies); `description`
  says in one line what it does and points to ADR 0018.
- `onFailure`: dropped per Revision 1; recorded as deferred in the ADR with its reasons.
- `tests/test_packaging.py::test_hooks_json`: new exact string, same strictness.
- `tests/test_s8_failopen.py` (new): Guard (sh part has no `#>`, `<#` or backtick; command starts with
  the head and ends with the tail); ThroughSh (skipped without `sh` or on native Windows): real wrapper
  SessionStart and PreToolUse deny (exit 0 plus deny JSON) equal to the plain call, plain root and a
  root with a space; stub wrapper, six events x exit 0/1/2 x two roots (one with a space), stdout and
  exit code equal to the plain call; ThroughPowerShell (looks up pwsh, powershell, powershell.exe):
  Claude Code's flags, `${env:CLAUDE_PLUGIN_ROOT}` rewrite and suffix, asserts exit 0, empty stdout and
  stderr.
- `docs/adr/0018-hooks-polyglot-line.md` and its index line; `plan/look.md` step 2 (unverified by any
  agent; honest method named; expected and forbidden notice texts from the 2.1.337 binary).

## Fail-first
Old hooks.json with the new tests: 13 failures: `test_hooks_json`, all six Guard events, all six
PowerShell events (real Windows PowerShell 5.1 through interop). The sh tests stay green by design
(they compare with the plain call, which the old string also satisfies).

## PowerShell run
Windows PowerShell 5.1.26100 through WSL interop (the test found `powershell.exe`): green, six events,
exit 0, empty stdout and stderr. Also run once by hand with pwsh.exe 7 (WindowsApps): same for all six.
Linux env vars are not passed to Windows processes (no WSLENV), harmless: the placeholder sits inside
the block comment. I did not use a Windows temp folder; cwd was a Linux temp folder.
Not exact: I appended only the first two parts of Claude Code's suffix (the 127 check text was not
reproduced); `exit 0` ends the script before any suffix.

## Mutation
Prediction (written first, `prediction.txt` in the scratchpad): delete `#>` from all six commands.
Fail: test_hooks_json, Guard, stub exit codes 1 and 2 (not 0), PowerShell. Green: real-wrapper test.
Result: exactly that, 37 failures (24 stub pass-through, 6 Guard, 6 PowerShell, 1 packaging); real
wrapper tests and stub code 0 green. Reverted; diff shows only the intended change.

## Gates
- Suite: 1150 tests, 57.9 s (before: 1146 tests, 52.4 s; the new tests add about 3 s), OK, 2 skipped.
- `SAY_ONCE_TEST_NO_GIT=1`: 56.0 s, OK. `tests/run-py39` (docker): 100 s, OK (skipped=99).
- `claude plugin validate solution`: passed with the one existing warning, nothing new.
- `./check`: all good. `git merge-tree` against origin/main: clean.
- Live, Sonnet, normal config: `tests.e2e.test_s1_remember` OK (12 s); `tests.e2e.test_s4_enforce` OK
  (11 s), but it printed "block refusal seen live: False", so that part of the test did not exercise a
  live refusal; the hooks fired for the rest.

## Not verified
- Inside Claude Code on Windows without Git Bash (owner's look.md step 2).
- Git Bash (not installed here; only dash and the investigation's earlier run).
- macOS CI (author, after review).
- Other Claude Code versions' PowerShell spawn.
