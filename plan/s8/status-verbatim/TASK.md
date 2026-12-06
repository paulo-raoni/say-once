# S8 lane "status-verbatim": show the status screen as it is

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: the status-cmd landing review, finding 7 (`plan/s8/status-cmd/audit.md`, PR #69). A live
`claude -p "/say-once:status"` rewrote the screen as bullets and dropped two lines, because
`solution/commands/status.md` says to show it "as it is, a few short lines". The critique is spared
under C-74: this lane changes one file and uses no outside tool. The code review still applies.

## Setup
- Branch `fix/s8-status-verbatim`, in worktree `.worktrees/status-verbatim`, from main. Audit:
  `plan/s8/status-verbatim/audit.md`, committed, with the model recorded.
- Owns: `solution/commands/status.md` only. Never `git stash`.

## Change
- Tell Claude to show the command's output exactly, in a code block, with no rewording and nothing
  added or dropped. It may add one short line after it only if the output reports a problem.
- Keep the frontmatter, and keep `allowed-tools` unchanged.

## Gates
- `claude plugin validate solution`, `./check`, and the test that checks the slash command's grant
  in `tests/test_s8_status.py`.
- One live run, alone: `claude -p "/say-once:status"` on Sonnet in a throwaway project, with the
  plugin from this worktree (`--plugin-dir`). Never set CLAUDE_CONFIG_DIR, and never read a
  credentials file. The output must hold every line of the screen. Paste it into the audit.
- Conventional Commit, no attribution, a clean tree, and no push.
