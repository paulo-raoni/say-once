# PowerShell fail-open investigation: a polyglot command, 2-3 h; brought to the owner

**Their words:** none since the last entry.

**What I did:** The Opus investigator reported, with real PowerShell 5.1 and 7.7 on this machine:
- today's hook command fails to parse under PowerShell and exits 1, so it would block every tool call;
- a one-line sh/PowerShell polyglot (``set x `# <#` ; "${CLAUDE_PLUGIN_ROOT}/bin/say-once" hook <Event> #> ; exit 0``) exits 0 with empty output under both PowerShells, and is byte-identical to today under dash, bash --posix and Git Bash, exit codes 0, 1 and 2 included.

It ran the commands the way Claude Code 2.1.337 does, as read from its binary. It also checked `claude plugin validate`, which is unchanged. It said `onFailure: "continue"`, read from the binary, could be a second layer but is weaker alone. Its estimate is 2-3 h, plus a live check on Windows without Git Bash that only the owner can do. One test assertion (test_hooks_json) must take the new string. The owner said to bring it before building, so I have not started it.

**Files changed:** none by me. The investigator wrote plan/s8/win-failopen/investigation.md.

**Where it stands:** waiting for the owner on the fail-open build, the redaction fix scope and the README limit line. Running: the timing-baseline review.
