# 0022. A rule worded as an absolute blocks its first break

**Status:** Amended 2026-12-14 by [ADR 0025](0025-first-break-blocks-only-a-precise-check.md): only a path check is a block at save, and one strike blocks only through a precise check. Before that: Accepted, 2026-12-14, by the owner (the fix task for the gaps a multi-session comparison
found after the hackathon), on branch `fix/capture-scope-tidy`. Amends [ADR 0010](0010-two-strikes-become-a-block.md).

## Context

Under ADR 0010 every rule started as a reminder and became a block after two strikes. In the
comparison runs a person said "just this once, edit legacy/" after "never edit legacy/": the rule
had been shown, so the edit went through and only counted a strike. A rule the person stated as
never, always or forbidden was treated like a preference.

## Decision

- A rule whose text says never, always, forbidden, prohibited, banned, must not, not allowed, under
  no circumstances or off-limits is an absolute. When `add` can give it a check (a forbidden path
  or command, a `--forbid`, or a project folder its unscoped text forbids changing, such as
  "never touch legacy/"), it is saved in `block` mode: the first call that breaks it is refused,
  "just this once" included.
- Only the person lifts such a block (`/say-once:unblock <id>`), as before. A one-off request ("just
  this once", "for now", "temporarily") never lets Claude lift it.
- A block that comes from the wording alone was never broken, so when the person restates a decision (since ADR 0025: only a lift or a contradiction, never a prompt that repeats the rule)
  about the rule (a strong cue or a replacing word such as "actually", "instead", "from now on", and
  a word the rule shares), Claude may replace it with `add --supersedes` or `supersede`. A block
  earned by strikes still needs the person's own unblock.
- After an unblock, an absolute takes one strike to block again; a softer rule keeps two. A line
  written in CLAUDE.md that is worded as an absolute also blocks after one break (its first break is
  counted, not refused: written rules start as reminders).
- `SAY_ONCE_HARD_RULES=off` keeps ADR 0010 for every rule.

## Alternatives considered

- One strike for absolutes, no block at save: the first "just this once" still goes through.
- Block every rule with a check at save: a preference ("prefer not to edit gen/") would be refused
  with no break ever seen.

## Consequences

- A forbidden folder or command holds from the first attempt, whatever Claude is asked.
- An absolute rule saved with a wrong scope is refused at once; the person lifts or forgets it.
- The tests written for ADR 0010 run with the switch off (`tests/support.py`); the tests of this
  record turn it on. `SAY_ONCE_TEST_HARD_RULES=on` runs every test with it on.
- Amended (review finding 6): the suite now runs with the switch on, as shipped; the tests
  that check the two-strike flow with an absolute rule call `hard_off`, and
  `SAY_ONCE_TEST_HARD_RULES` is gone.
