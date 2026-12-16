# 0004. Hooks notice, Claude writes, through one guarded write path

**Status:** Accepted again 2026-12-14 by [ADR 0026](0026-hooks-remind-claude-saves.md), which superseded the amendment by [ADR 0021](0021-hooks-capture-unsaved-rules.md)
(a rule Claude left unsaved was saved from the person's words at the next SessionStart). Before that: Accepted, 2026-12-04, by the author (the planning session) in the design, with the
changes the design critique required.

## Context

Hooks see every prompt and tool call but cannot understand language. Claude understands language
but forgets, paraphrases and can be led to copy a secret. Commands Claude runs through Bash do not
get `CLAUDE_PROJECT_DIR` or the plugin's variables. Any write that bypasses one checkpoint is a
place a secret can land.

## Decision

- **Hooks notice.** One dispatcher, `bin/say-once hook <Event>`, is registered once in
  `hooks/hooks.json` for SessionStart, UserPromptSubmit, PreToolUse, PostToolUse,
  PostToolUseFailure and Stop; it routes each event to the job modules and merges their answers.
  Hooks match, time, remind, refuse and scrub; they never decide what a rule says.
- **Claude writes.** Claude records, supersedes and retires rules by running the `say-once` CLI
  (one skill tells it how). The person has slash commands to see and steer the store.
- **One guarded write path.** The CLI's store is the only writer of `.say-once/`, and every
  field and the whole record pass the scrubber before a write. A PreToolUse guard refuses direct
  edits of `.say-once/`, and scrubs-and-refuses edits of CLAUDE.md, CLAUDE.local.md and
  `.claude/rules/`. Every hook fails open on an internal error.
- SessionStart writes `SAY_ONCE_PROJECT` to `$CLAUDE_ENV_FILE` so the CLI finds the project.

## Alternatives considered

- Hooks write rules themselves from prompt text: they cannot tell a decision from chatter.
- Claude edits the store files directly: no single place to scrub, and a blocked rule could be
  rewritten. The guard exists to stop exactly that.
- Several hooks.json entries per module: rejected for one dispatcher so lanes stay file-disjoint.

## Consequences

- Secrets are checked in one place, but the guard has to read shell commands, which is where the
  hardening rounds went (ADR 0014).
- Saving depends on Claude acting on a nudge; the Stop backstop covers a missed save (ADR 0011).
- Matches the code: `main.py` runs the modules in a fixed order with `guard` first and `expire`
  second; `store.py` is the one writer.

## Decided in

- `plan/plan.md`, section 1 "Shape" ("One store, one writer") and section 7 (one dispatcher),
  section 8 (CLI env, guard on instruction files), commit a70d716.
- `plan/critique.md`, Q1 item 4 and Q3 S2.
- `plan/slices.md`, S1, and "Decided while Paulo was away" (module order: `expire` after
  `guard`, PR #1).
