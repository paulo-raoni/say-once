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

## Decided in

- `plan/plan.md`, section 8, last paragraph ("Decided here"), commit a70d716.
- `plan/critique.md`, Q1 item 5.
- `plan/slices.md`, "Owner decisions (2026-12-04)", "Scoped rules live only in `.say-once/`"
  (commit a70d716); "Three additions", item 2b (PR #34).
