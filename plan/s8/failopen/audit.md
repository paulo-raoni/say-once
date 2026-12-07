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
- Git Bash was not run by me (I wrongly wrote it is not installed here; it is, 5.3.15, and the landing review ran it).
- macOS CI (author, after review).
- Other Claude Code versions' PowerShell spawn.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), fresh context, 2026-12-06. Did not write the lane. Runs in a
scratchpad (own `CLAUDE_PLUGIN_DATA`, `python3 -B`), a Windows `%TEMP%` folder deleted at the end,
no Claude configuration read.

### Verdict: fix (plan/look.md only)

hooks.json, the tests and the ADR can land as they are. The owner's look step promises something
that cannot happen on native Windows (finding 6); the task asked for that wording, so the repair is
the author's. Findings 7 and 8 are optional wording.

### Findings

1. **POSIX is byte for byte the same.** Real wrapper and real rules (a `--forbid` rule on `api/**`
   and a `--keyword` rule), a 13-event stateful sequence replayed from the same saved state with
   the old and the new commands: SessionStart output, UserPromptSubmit context, PreToolUse context,
   a secret deny, two strikes then a rule deny, a rule deny with 3 MB of stdin, stdin with quotes,
   newlines, tabs, `$HOME`, backticks, `#>`, `<#` and non-ASCII. Under dash, bash and `bash --posix`,
   with `CLAUDE_PLUGIN_ROOT` plain, with a space, with `$HOME`, with a single quote, and with
   `'a' $b` plus backticks: 15 of 15 replays identical (stdout and exit code at every step). A stub
   wrapper (prints its args, `$#`, a hash of stdin, an env var, `$1`; writes stderr; exits
   `STUB_EXIT`): 288 comparisons of stdout, stderr and exit code (0, 1, 2, 7; stdin empty, quoted,
   5 MB, all 256 byte values) identical. `set x` sets `$1` of the outer `sh -c` shell only; the
   wrapper gets its own argv (`hook <Event>`, `$#` 2), so it clobbers nothing that matters.
2. **Real Git Bash on this machine (5.3.15, `C:\Program Files\Git\bin\bash.exe`) is the same.**
   18 comparisons (SessionStart, PreToolUse, UserPromptSubmit; exit 0, 1, 2; root as `C:\...` and
   `C:/...`, with a space and `$x`): stdout, exit code and 16 kB of stdin identical to the plain
   call. The audit's "Git Bash (not installed here)" is wrong: it is installed; this run covers it.
3. **PowerShell 5.1.26100 and 7.7.0 exit 0 with empty output.** All six events, placeholder as
   `${env:CLAUDE_PLUGIN_ROOT}` and as a literal backslash path with a space and `$x`, with and
   without the suffix, stdin piped: exit 0, empty stdout and stderr. Control: the old command exits
   1 with a parse error in both.
4. **Suite time.** Back to back, other lanes' suites running (load 2.7 to 4.6): branch 59.5 s and
   61.4 s (1150 tests); main 59.9 s and 59.3 s (1146 tests). Main itself sits at the 60 s budget
   under this load, so the overrun is the machine, not the lane. The new file alone: 2.7 s, of which
   the PowerShell test 1.6 s (six calls through WSL interop; it skips where no PowerShell exists)
   and the real-wrapper test 1.0 s; the 36 stub cases 0.2 s, the guard 0.1 s.
5. **Mutation (a different line from the executor's `#>`).** Prediction written first: drop the
   first backtick (`` set x # <#` ``), which turns the whole line into a comment in both shells, so
   say-once goes silently off everywhere. Predicted 47 failures: `test_hooks_json` 1, Guard 6,
   real wrapper 4, stub pass-through 36; PowerShell test green. Result in a copy of the branch:
   exactly that (1 + 6 + 4 + 36, PowerShell ok). The copy was deleted; the worktree never held the
   mutation.
6. **plan/look.md step 2.2 expects what native Windows cannot do (fix).** "Expect: say-once works
   as on Linux" contradicts README lines 47 and 448 (native Windows not supported: `state.py`
   imports `fcntl`, which `main.py` loads on every call). On this machine, the real wrapper under
   Git Bash printed "say-once is off: Python 3.9+ not found" (`python3` is the Store alias); with a
   real Python the `fcntl` import would fail. What step 2.2 can honestly expect: the tool call is
   not blocked, and say-once is off or errors until native support lands. The step should also say
   it needs the landed version (the marketplace serves main), and `claude plugin marketplace
   update` if say-once was installed before. The task asked for "work as on Linux", so this is the
   author's to repair (C-11).
7. **ADR wording (optional).** "`#>`, `<#` or a backtick ... would end the comment early in
   PowerShell": only `#>` ends it; a backtick breaks sh (command substitution), `<#` is harmless
   but guarded for clarity. "The tests run the line that way": the test's suffix leaves out the 127
   check, as the audit says. Otherwise the ADR matches what I ran.
8. **README line 47 is now out of date** ("the hooks would fail, and every tool call would be
   blocked"). Outside this lane's boundary (a later README lane carries it); reported, not changed.
9. **Gates.** `claude plugin validate solution`: passed, with the two warnings main already has
   (files in `bin/`, no icon). `./check`: all good. `git merge-tree` against origin/main (97ffd23):
   clean. Live e2e and macOS CI were not re-run by me.
10. **A slip of mine, repaired.** I ran `git checkout --detach origin/main` in this worktree by
    mistake at 21:46:14 -03 and moved it back to `fix/s8-failopen` (7625cbc) at 21:46:18 (reflog).
    No process was running in the worktree then (the branch's second timed run ended 21:45:31);
    tree clean.

Not verified by anyone: Claude Code itself on Windows without Git Bash (look.md step 2), macOS CI.
