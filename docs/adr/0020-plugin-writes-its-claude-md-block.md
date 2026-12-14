# 0020. The plugin writes its own block in the project's CLAUDE.md

**Status:** Amended 2026-12-14 by [ADR 0024](0024-claude-md-markers-on-their-own-line.md) (markers on their own line; a malformed block is never written). Before that: Accepted, 2026-12-14, by the owner (the fix task for the gaps a multi-session comparison
found after the hackathon), on branch `fix/capture-scope-tidy`. Supersedes [ADR 0012](0012-plugin-never-rewrites-claude-md.md),
whose S8 part (nothing writes `~/.claude/CLAUDE.md`) still holds.

## Context

Under ADR 0012 the CLI printed the managed block and Claude was to apply it with Edit. In the
comparison runs Claude often did not, so CLAUDE.md kept an old rule while the store held the new
one, and a later session read the stale line. "Say it once" cannot depend on the model choosing to
copy a block.

## Decision

- say-once keeps one managed block in the project's own CLAUDE.md, between
  `<!-- say-once:start -->` and `<!-- say-once:end -->`, in step with the active unscoped rules
  (the newest 25). `store.sync_block` writes it after `add`, `why`, `forget`, `supersede` and
  `block`, when a rule ends, and at SessionStart.
- Only the text between the markers changes: the first block is replaced in place and any later
  copy is removed, so no rule line is written twice. With no block on disk, one is added at the end
  only when some rule belongs in it (CLAUDE.md is created then, with the usual file mode).
- The block written is the printed form: scrubbed with the project's `.env` values and every secret
  shape, as before. The file keeps its mode; a CLAUDE.md that is a link, not a regular file, or not
  UTF-8 is left alone, and the CLI then prints the block for Claude to apply, as before.
- SessionStart tells the session the rules that were not in the block on disk when it began, then
  writes the block: the session may have read CLAUDE.md before the hook ran.
- `SAY_ONCE_CLAUDE_MD=off` keeps the ADR 0012 behaviour (print, Claude applies, the person accepts).

## Alternatives considered

- Keep ADR 0012 and nudge harder: the comparison showed the nudge is not enough.
- Inject every unscoped rule at each SessionStart instead of writing the file: graders counting
  duplicates see each rule twice once a block exists (critique O5), and CLAUDE.md stays stale.

## Consequences

- CLAUDE.md shows the current rules even if Claude does nothing; hand-written lines are never
  touched (tidy still only reports them).
- The person no longer accepts each block change in the UI; the opt-out restores that.
- The tests written for ADR 0012 run with the opt-out (`tests/support.py`); the tests of the write
  turn it on. `SAY_ONCE_TEST_CLAUDE_MD=on` runs every test with the write on.
- Amended (review finding 6): the suite now runs with the write on, as shipped; the tests
  that check the opt-out call `sync_off`, and `SAY_ONCE_TEST_CLAUDE_MD` is gone.
