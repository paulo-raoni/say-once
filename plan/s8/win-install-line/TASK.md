# S8 lane "win-install-line": warn native Windows users before they install

Read this file first; it is the only source of truth. Planner: Opus 5.5. Spared the critique under
C-74 (one file, README.md); the review still applies. Must land before 22:00 UTC.

Source, the owner's answer of 2026-12-06 (about 20:05 UTC), quoted: "on Windows without Git Bash
the hooks run under PowerShell, and a PreToolUse hook that can't start blocks the action. So today a
Windows user without Git Bash who installs say-once would have every tool call blocked. Now, on main:
a clear line in the README's Install section ('native Windows: not yet; on Windows use WSL2; never
install it in Claude Code on Windows without Git Bash')."

Docs facts (code.claude.com hooks reference, checked 2026-12-06): a hook command runs under Git Bash
on Windows, or PowerShell when Git Bash isn't installed; without Git Bash, a PreToolUse hook that
fails blocks the action.

## Setup
Branch `docs/s8-win-install-line`, worktree `.worktrees/win-install-line`, from main. Owns
`README.md` only, plus the audit `plan/s8/win-install-line/audit.md` (model recorded, committed).
Never `git stash`. Do not push.

## Change
In the Install section, near the line that says it is built for macOS and Linux (about line 47), one
clear, visible line (bold lead or a short callout) with the owner's three points: native Windows is
not supported yet; on Windows use WSL2; never install it in Claude Code on native Windows without Git
Bash, because every tool call would then be blocked. Keep it short and plain. If the README's
Troubleshooting or "Verified and not verified" already says something that contradicts it, align
that sentence too (and only that). `./check` green, a short claim table, Conventional Commit, no
attribution, clean tree. Aim for 10 minutes.

---

## Revision 1: the fix round (author, after the landing review; this section wins)

Change "the hooks would not start" to "the hooks would fail" in the new line. Nothing else. `./check`,
one line in the audit, commit, no push.
