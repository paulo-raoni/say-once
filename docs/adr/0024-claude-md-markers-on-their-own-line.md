# 0024. The CLAUDE.md block is written only between well-formed markers

**Status:** Amended 2026-12-14 by [ADR 0026](0026-hooks-remind-claude-saves.md) (fences are read as CommonMark reads them; an unclosed fence or a marker indented by four spaces is never taken as the block). Before that: Accepted, 2026-12-14, by the owner (the review of branch `fix/capture-scope-tidy`,
finding 4). Amends [ADR 0020](0020-plugin-writes-its-claude-md-block.md).

## Context

ADR 0020 let say-once rewrite its block in the project's CLAUDE.md. The writer paired the first
start marker with the next end marker anywhere in the text. With the end marker deleted and a
section of the person's below it, the second `add` duplicated the block and the third deleted that
section; markers quoted inline in backticks got the block injected mid-sentence. CLAUDE.md is the
person's file and is versioned: losing a line of it is worse than not updating the block.

## Decision

- A marker counts only when it stands on a line of its own (spaces around it allowed) and outside a
  fenced code block. A marker quoted inline, in backticks or in a fence, is the person's text.
- The markers must pair up in order. An end marker with no start before it, a start marker inside
  an open block, or a start marker never closed is malformed: say-once does not write the file at
  all (it stays byte for byte), and every command and SessionStart that would have written it says
  so, names the marker and its line, and tells Claude to have the person repair it (put the
  missing marker back on a line of its own, or delete the stray one). Claude is told not to edit
  the file for them. The rules are still saved in `.say-once/` and still reach the session.
- Well-formed blocks are handled as in ADR 0020: the first is replaced in place, later copies are
  removed, and CRLF line endings are kept.

## Alternatives considered

- Guess the end of an unclosed block (the next heading, the end of the file): a guess that is
  wrong deletes the person's text, which is the failure the review found.
- Repair the markers automatically: same risk, and the person never learns the file was damaged.

## Consequences

- A malformed CLAUDE.md shows the old block until the person repairs it; the session is told the
  current rules at SessionStart in the meantime.
- `store.block_on_disk` returns no block while the markers are malformed, so every rule is recalled.
