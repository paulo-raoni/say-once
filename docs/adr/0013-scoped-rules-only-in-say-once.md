# 0013. Scoped rules live only in `.say-once/`, never in `.claude/rules`

**Status:** Accepted, 2026-12-04. Decided by the author in the design after the critique;
recorded as an owner decision the same day.

## Context

Job 3 wants a rule to come back only in its folder, task or moment. Claude Code has native
path-scoped rules (`.claude/rules/*.md` with `paths:`). An early probe saw them never load; the
critique showed that was a false negative (Claude Code loads no CLAUDE.md or rules from a session
scratchpad) and that they do load on reading a matching file.

## Decision

Path-scoped rules stay in `.say-once/` and are brought in by the plugin's own hooks: on Read,
Glob, Grep, NotebookEdit and paths inside Bash commands (path globs), on prompt submit (keywords),
and before a first write or command in scope (ADR 0009). The plugin never writes `.claude/rules`
files.

## Alternatives considered

- **Native `.claude/rules`:** they load with the Read result, so they share the timing problem;
  they cover paths only, not commands or keywords; and they would be a second copy of each rule
  in a second place.

## Consequences

- One source for every rule, and the same hook covers paths, commands and keywords.
- The plugin owns its matching: its own `**` glob matcher for Python 3.9, a shell-command parser,
  and the known limits listed in `plan/hardening.md` (paths through symlinks or other worktrees
  never match; Bash commands are parsed, not run).
- `.claude/rules/` is still guarded: edits that would put a secret there are refused, and S8 plans
  to read rules a person already wrote there as remind-only rules (S8 item 2b), without writing
  any.
- Matches the code: no module writes under `.claude/rules`.
- **Update (2026-12-06):** the plugin now reads rules a person wrote in CLAUDE.md, CLAUDE.local.md and `.claude/rules/*.md` (PR #40, `written.py`). They are struck and blocked like saved rules, not remind-only, and are never written back.
- **Update (2026-12-14, branch `fix/capture-scope-tidy`):** the scope Claude passes to `add` is
  checked. A `--command` that is a bare tool name of a known group (npm, pnpm, yarn, bun; pip, uv,
  poetry; ...) on a text that picks a tool ("use pnpm, not npm") is dropped: scoped to `npm`, the
  rule only came back once npm was already running, and never at SessionStart. The rule is saved
  unscoped and keeps the command as its check, so a call to it still counts as a break. A
  scoped rule that replaces another is listed at SessionStart, because the rule it replaced may
  have been the visible one. Reason: a multi-session comparison against two other plugins saw a pnpm rule saved with
  `--command npm` never shown in a later session.

- **Update (2026-12-14, review of branch `fix/capture-scope-tidy`, finding 8):** PreToolUse still
  runs for Read, Glob and Grep, because this record needs them, but the entry returns before
  say-once's modules load when the project has no active rule scoped to a path
  (`say_once/fastpath.py`): measured on the review container, a Read with no such rule went from a
  median of 85 ms to 31 ms (40 runs each); with a path rule the full hook runs as before. The Post
  hooks run for every tool except the read-only ones the backstop skips, so an unknown tool that
  is not an MCP tool is followed by the backstop's tree scan again, as on main.

## Decided in

- `plan/plan.md`, section 8, last paragraph ("Decided here"), commit a70d716.
- `plan/critique.md`, Q1 item 5.
- `plan/slices.md`, "Owner decisions (2026-12-04)", "Scoped rules live only in `.say-once/`"
  (commit a70d716); "Three additions", item 2b (PR #34).
