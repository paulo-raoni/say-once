# 0018. Every hook command is one line that sh and PowerShell both read

**Status:** Accepted, 2026-12-06, by the owner ("Windows without Git Bash: yes, after the freeze").
Not yet confirmed on a live Windows machine without Git Bash: see Consequences.

## Context

Claude Code runs a hook command with `sh -c` on macOS and Linux, with Git Bash on Windows, and with
PowerShell on Windows when Git Bash is not installed. Our old command,
`"${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook PreToolUse`, does not parse in PowerShell ("Unexpected
token 'hook'", exit 1). Without Git Bash a failing PreToolUse hook blocks the tool call, so say-once
would have stopped Claude from working at all. The other five events would have shown an error
notice on every call. The investigation is `plan/s8/win-failopen/investigation.md` (real Windows
PowerShell 5.1 and PowerShell 7.7, Claude Code 2.1.337).

## Decision

Every command in `solution/hooks/hooks.json` is this line, with the event name changed:

    set x `# <#` ; "${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook PreToolUse #> ; exit 0

How each shell reads it:
- sh, bash, Git Bash: `` `# <#` `` is a command substitution that holds only a comment, so it is
  empty. `set x` sets `$1`, silently. The wrapper runs and its stdout and exit code pass through
  unchanged (0, 1 and 2 all checked). Everything from `#>` on is a comment, so `exit 0` never runs
  here.
- PowerShell: `` `# `` is an escaped `#`, so `set x '#'` is `Set-Variable`, silent. `<# ... #>` is a
  block comment that hides the sh part, and `exit 0` ends the script before Claude Code's own suffix
  runs. Stdout is empty and the exit code is 0, which means "no opinion", so the tool call goes on.
  say-once is simply off on that machine, and Claude Code itself shows a notice that Git Bash was not
  found.

JSON has no comments, so the reason lives in the `description` of `hooks.json`, in this ADR, and in
two tests (`tests/test_packaging.py::test_hooks_json` for the exact string, `tests/test_s8_failopen.py`
for the behaviour). `exit 0` still matters although the test suite shows the block comment alone is
enough today: it guards against the suffix Claude Code appends (an exit 1 or 127 check) and against
a later change to that suffix.

## Alternatives considered

- `"onFailure": "continue"` on PreToolUse, deferred and left for the owner. It exempts a hook from the
  no-Git-Bash block, but alone the hook still fails with a parse error on every call, the other five
  events stay noisy, it needs Claude Code 2.1.295 or later (older versions unknown), and its effect
  on a deliberate deny (say-once denies with JSON on exit 0) was not proven. It could be a second
  layer on top of the polyglot, not a replacement.
- Exec form (`command` plus `args`): on Windows it must name a real `.exe`, so the sh wrapper would
  not start even with Git Bash.
- A second `.ps1` hook with `"shell": "powershell"`: needs PowerShell on every OS or a per-OS choice
  that hooks.json does not have; priced at 6 to 10 hours.
- `... || true`, a leading `&`, or `:` in place of `set x`: each fails in one shell (parse error, a
  syntax error in sh, or text on stderr or stdout). Measured in the investigation.

## Consequences

- The line is cryptic. Do not tidy it. In the part sh runs (between `` <#` ; `` and ` #> ; exit 0`)
  there must never be `#>` (it would end the PowerShell comment early), nor a backtick (a command
  substitution in sh); `<#` is harmless but kept out for clarity. A test checks all three.
- The line must stay on one line: split over lines, `exit 0` runs in sh and masks the wrapper's
  exit codes.
- On Windows without Git Bash say-once is silently off (no "say-once is off" line at SessionStart).
- It depends on how Claude Code starts PowerShell (`-NoProfile -NonInteractive -ExecutionPolicy
  Bypass -Command` plus a suffix, read from the 2.1.337 binary). The tests run the line with those
  flags and the first two parts of that suffix, not its exit-127 check.
- Only a live run on Windows can confirm it in Claude Code itself: step 2 of `plan/look.md` (the
  owner's check, not yet run by anyone). The tests ran it in real PowerShell 5.1 and 7 on one
  machine, not inside Claude Code.

## Decided in

- The owner's answer of 2026-12-06 ("Windows without Git Bash: yes, after the freeze"), and the
  request for a comment or ADR that explains the polyglot line.
- `plan/s8/win-failopen/investigation.md` and `plan/s8/failopen/critique.md`.
