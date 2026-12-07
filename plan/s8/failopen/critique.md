# Critique of plan/s8/failopen/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), fresh context, 2026-12-06. I did not write the task. Nothing in
the repository was changed except this file. Runs were made in a scratchpad with its own
`CLAUDE_PLUGIN_DATA`, Python with `-B`, and no Claude configuration was read.

## Verdict: accept with changes

The task's main claims about the code and the tools are true, and its scope is close to what the
slice needs. It is file-disjoint from the other two lanes. Three things need fixing before
dispatch. The guard test as written fails on the correct string (finding 3). The suggested mutation
survives every test the task asks for (finding 4). The "exit 2 case" does not exist on the hook
path, so exit-code pass-through goes untested unless the task names a stub (finding 2). Step 2 is
also beyond what the exit needs (finding 5).

## What I checked and found true

- The current `solution/hooks/hooks.json` has six events, each with a single
  `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook <Event>` command, and `test_hooks_json`
  (`tests/test_packaging.py` lines 75-84) asserts that exact string. No other non-plan file
  quotes the command string.
- The investigation `plan/s8/win-failopen/investigation.md` is tracked on main. The task's summary
  of it is faithful.
- I re-ran it myself with Windows PowerShell 5.1 through WSL interop, using
  `-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command`. Today's command fails to parse
  ("Unexpected token 'hook'"), exit 1. The polyglot plus Claude Code's suffix exits 0 with empty
  stdout.
- Under `sh` (dash), the polyglot with `CLAUDE_PLUGIN_ROOT=solution` printed the same SessionStart
  JSON as the plain wrapper, exit 0.
- Claude Code here is 2.1.337. Its binary contains `CLAUDE_CODE_GIT_BASH_PATH` and the text
  "blocking because Git Bash wasn't found".
- Every gate exists and can be run: `tests/run-py39`, `SAY_ONCE_TEST_NO_GIT` (`tests/support.py`
  line 34), `./check` (it runs `claude plugin validate solution`), `tests/e2e/test_s1_remember.py`,
  `tests/e2e/test_s4_enforce.py`, and `.worktrees/` is gitignored.
- The next ADR number is 0018, and the index is `docs/adr/README.md`. `plan/look.md` exists on
  main.
- File-disjoint: 8b-round2 owns `scope.py` (recommend and condition code) and
  `tests/test_s8_decisions.py`, plus one new test file. redact-middle owns `secrets.py`,
  `store.py`, maybe `tests/support.py`, and new test files. Neither mentions hooks.json,
  `test_packaging.py`, `docs/adr/` or `plan/look.md`. No shared registry file is written by two
  lanes. The only possible collision is a new test file name. Change wanted (minor): name the file,
  for example `tests/test_s8_failopen.py`.

## Findings

1. **The PowerShell test's lookup misses the machine's own PowerShell.**
   Evidence: on this WSL machine `command -v pwsh powershell` finds nothing. Only
   `/mnt/c/Windows/System32/WindowsPowerShell/v1.0/powershell.exe` is on PATH. A test that looks up
   `pwsh` or `powershell` therefore skips here. The task covers this with a separate one-off run
   recorded in the audit, but it does not say whether the test itself should also look for
   `powershell.exe`. Separately, GitHub's ubuntu and macOS runners ship `pwsh`, so this test will
   run in CI, which is good.
   Change wanted: say which names the test looks up: `pwsh`, `powershell` and `powershell.exe`.
   A call through interop took about 0.2 s here, so it fits the 60 s suite. Say that the test
   appends Claude Code's suffix, quoted in the investigation. Say that it rewrites the placeholder
   to `${env:CLAUDE_PLUGIN_ROOT}` as 2.1.337 does. Note that WSL does not pass Linux environment
   variables to Windows processes unless `WSLENV` lists them. That is harmless here, because the
   placeholder sits inside the block comment, but the audit should not claim the path was passed.

2. **No hook case exits 2, so the "wrapper exits 2" case is empty and exit codes go untested.**
   Evidence: `solution/lib/say_once/main.py` says an error in the dispatcher means "exit 0 and
   empty stdout", and the hook path returns 0. I ran `hook Bogus` and it exited 0. The only
   `return 2` is the unknown CLI command, which is not a hook. A deny is exit 0 plus JSON (lines
   142-143). With the real wrapper, the sh test only ever sees exit 0, so it cannot show that exit
   codes 1 and 2 pass through. That pass-through is the property that breaks if `exit 0` leaks into
   the sh part.
   Change wanted: keep the real-wrapper cases (SessionStart, and PreToolUse deny). Add a stub
   wrapper, the investigation's `{"stub":"<args>"}` that exits with `STUB_EXIT` 0, 1 or 2, under a
   temporary plugin root, including one with a space. Assert that stdout and the exit code are
   identical to the plain call for each value. Drop "if any exists".

3. **The guard test as worded fails on the correct string.**
   Evidence: the polyglot is `` set x `# <#` ; ... #> ; exit 0 ``. It has two backticks, the
   escape before `#` and the closing one after `<#`, and it ends in a `#>`. "The sh part contains
   no `#>` and no backtick other than the leading one" is false for it unless "sh part" is defined.
   Change wanted: define the sh part as the text between `` <#` ; `` and the final ` #> ; exit 0`.
   Assert that it holds no `#>`, no `<#` and no backtick, and that the command starts with
   `` set x `# <#` ; `` and ends with ` #> ; exit 0`. Alternatively, build the expected string in
   `test_hooks_json` from one template and drop the guard. With the exact-string test, the guard
   only adds value if a later event is added from the template.

4. **The suggested mutation survives every test the task asks for.**
   Evidence: I ran the polyglot without `exit 0` under powershell.exe, both with Claude Code's
   suffix and without it: exit 0, empty stdout. Under sh, `exit 0` sits after `#`, so it was never
   run there anyway. Dropping `exit 0` therefore turns no test red. Under C-27 and C-28 that is a
   mutation that proves nothing. (`exit 0` still has a purpose: it guards against the suffix's 127
   check and against future changes to the suffix. The ADR should say so.)
   Change wanted: suggest a mutation the tests catch, such as deleting the `#>`. The prediction
   would then be: under sh, `; exit 0` becomes live, so the stub's exit 1 and 2 are masked to 0 and
   the stub pass-through test fails. Under PowerShell, the block comment is left unterminated, a
   parse error, so the PowerShell test fails where it runs. `test_hooks_json` and the guard also
   fail. The deny and SessionStart output cases stay green under sh.

5. **Step 2 (`onFailure`) is beyond what the slice's exit needs.**
   Evidence: the owner's quoted words ask for the polyglot, the re-runs, an ADR or comment, and the
   look.md step. They do not ask for `onFailure`. The investigation rejects `onFailure` as the fix
   and offers it only as an optional second layer. It requires Claude Code 2.1.295 or later, and
   it is unknown how older versions treat the key. The polyglot alone makes PreToolUse exit 0
   without Git Bash, so the block does not apply, and the extra field changes nothing on the
   tested path. Proving condition (b) means reading the binary, which costs time for a field that
   has no effect when C7 works.
   Change wanted: drop step 2. Record `onFailure` in the ADR as a rejected or deferred
   alternative, with the investigation's reasons, and leave it to the owner. If the planner keeps
   it, the task must say what "show from the binary" means and accept that no live test covers it.

6. **The look.md step leaves the honest test method to the executor.**
   Evidence: step 5 says "say how to test honestly" without giving the method. In the binary,
   `CLAUDE_CODE_GIT_BASH_PATH` is a pointer to bash.exe. Where it points to nothing, Claude Code
   may fall back to its own discovery or give a configuration error, not run the real no-Git-Bash
   path. The executor cannot run Windows Claude Code to find out (C-11: what the author leaves
   out does not happen).
   Change wanted: name the method. Either a Windows user account or VM without Git for Windows,
   or temporarily renaming the Git install folder and opening a new terminal with `git` and
   `bash` no longer on PATH, then undoing it. Name the expected notice ("Git Bash wasn't found, so
   a ... hook ran in PowerShell", seen in the binary) and the text that must not appear
   ("blocking because Git Bash wasn't found"). Tell the executor to write the step as unverified
   by any agent.

7. **The sh test on the Windows CI job (minor).**
   Evidence: `.github/workflows/tests.yml` runs the whole suite on `windows-latest` (informational,
   `continue-on-error`). There the new sh test depends on an `sh` on PATH and on the wrapper
   running under it.
   Change wanted: skip the sh test, with the reason, when `shutil.which("sh")` is None, as the
   PowerShell test skips. No other change.

8. **Name the new test file and its gate output (minor).**
   Evidence: "one new test file" is unnamed, while both concurrent lanes also add "new test
   files" (see the file-disjoint note above).
   Change wanted: name it `tests/test_s8_failopen.py` in Owns. Ask the audit for the before and
   after suite time, since the 60 s budget now includes PowerShell calls where PowerShell exists.
