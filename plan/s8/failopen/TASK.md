# S8 lane "failopen": say-once fails open on native Windows without Git Bash

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).

Source: the owner's answers of 2026-12-06. "Windows without Git Bash: yes, after the freeze ... Since
hooks.json changes for every OS, re-run the live tests on Linux and the CI (macOS) before landing,
and add a short comment or ADR explaining the polyglot line, so a reader of hooks.json isn't
puzzled. Write my live Windows check into plan/look.md." Order item 2 of 2026-12-06 about 21:00 UTC.

Investigation (`plan/s8/win-failopen/investigation.md` on main, Opus, real PowerShell 5.1 and 7.7 on
this machine), the facts this rests on:
- Today's command `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook <Event>` fails to parse in PowerShell
  ("Unexpected token 'hook'", exit 1). Without Git Bash Claude Code runs hooks under PowerShell, and a
  failing PreToolUse hook blocks the tool call.
- The polyglot `` set x `# <#` ; "${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook <Event> #> ; exit 0 ``
  exits 0 with empty output under both PowerShells (run as Claude Code 2.1.337 runs them, read from
  its binary: `-NoProfile -NonInteractive -ExecutionPolicy Bypass -Command`, plus its appended
  suffix; placeholder as `${env:CLAUDE_PLUGIN_ROOT}` and as a literal backslash path with spaces), and
  is byte-identical to today under dash, `bash --posix` and Git Bash, exit codes 0/1/2 included.
- `claude plugin validate` gives no new warning.
- `"onFailure": "continue"` (in the 2.1.337 binary; the block message suggests it) exempts a hook
  from the no-Git-Bash block, but alone it leaves a parse-error notice on every call and on the other
  events, and needs Claude Code 2.1.295+ (older versions unknown).

## Setup
Branch `fix/s8-failopen`, worktree `.worktrees/failopen`, from main. Audit
`plan/s8/failopen/audit.md`, committed, model recorded. Never `git stash`.
Owns: `solution/hooks/hooks.json`, `tests/test_packaging.py` (the hooks.json assertion only), one new
test file, one new ADR in `docs/adr/` (next number; and its line in the ADR index), `plan/look.md`
(one new step for the owner's Windows check). Not README.md (a later README lane carries it).

## Change
1. Every hook command in hooks.json becomes the polyglot, event name per hook. The hooks.json
   `description` (or the nearest place JSON allows) says in one line what the line does and points to
   the ADR.
2. `onFailure`: decide by test, not by docs. Add `"onFailure": "continue"` on the PreToolUse hook only
   if (a) `claude plugin validate solution` accepts it and (b) you can show from the docs or the
   binary that it does not change how a deliberate deny is honoured (say-once denies with JSON on
   exit 0). If either cannot be shown, leave it out and say so in the audit and the ADR.
3. The ADR: why a polyglot, how each shell reads it, what it costs (cryptic; the sh part must never
   contain `#>` or a backtick), what only a live Windows run confirms, and the date.
4. Tests:
   - `test_hooks_json` asserts the new exact string (as strict as before).
   - A new test runs each hooks.json command through `sh -c` (with CLAUDE_PLUGIN_ROOT set to the plugin
     and to a path with a space) and checks stdout and exit code equal the plain wrapper call, for
     SessionStart, PreToolUse with a deny case (exit 0 + deny JSON) and a case the wrapper exits 2 if
     any exists.
   - A guard test: the sh part of each command contains no `#>` and no backtick other than the
     leading one.
   - If `pwsh` or `powershell` is on PATH (skip otherwise, with the reason), run the command the way
     the investigation did and assert exit 0 and empty stdout. On this machine run it once with the
     Windows PowerShell through WSL interop and record the result in the audit.
5. `plan/look.md`: one step for the owner: on Windows without Git Bash (or with Git Bash hidden via
   `CLAUDE_CODE_GIT_BASH_PATH` pointing nowhere is not the same: say how to test honestly), install
   say-once in an empty folder, run a tool call, expect no "blocking because Git Bash wasn't found";
   then with Git Bash, expect say-once to work as on Linux.

Mutation: prediction written first; break the polyglot (for example drop `exit 0`), run, compare,
revert.

## Gates
The suite (timed, 60 s), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate solution`,
`./check`, `git merge-tree` against origin/main. Live, on Sonnet, one at a time (normal config, never
CLAUDE_CONFIG_DIR, never read credentials): `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m
unittest tests.e2e.test_s1_remember` and `tests.e2e.test_s4_enforce` (the hooks must still fire).
macOS CI runs after review, by the author. Conventional Commits, no attribution, clean tree, no push.
Aim for 3 hours.

---

## Revision 1 (author, after `plan/s8/failopen/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/failopen/critique.md` (main checkout,
read-only) in full; every finding's change applies, including finding 5: step 2 (`onFailure`) is
dropped from this lane and recorded in the ADR as deferred, with its reasons (it leaves a notice on
every call, needs Claude Code 2.1.295+, and its effect on a deliberate deny is unproven). The new test
file is `tests/test_s8_failopen.py`.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Apply the landing review's finding 6 and finding 7 (read `plan/s8/failopen/audit.md`, "## Landing
review"):
- `plan/look.md` step 2: with Git Bash on native Windows, expect only that tool calls are not
  blocked and say-once reports itself off (native Windows is not supported yet: `fcntl`); not "works
  as on Linux". Say the check needs the merged version, and to run
  `claude plugin marketplace update` first if say-once was installed before.
- The ADR: only `#>` ends the comment early in PowerShell; and the tests run the line with Claude
  Code's flags and the first two parts of its suffix, not the exit-127 check.
- The audit: correct "Git Bash is not installed here" (it is, 5.3.15; the review ran it).
README line 47 stays for the README lane. No code change. Re-run `./check`; commit; no push.
