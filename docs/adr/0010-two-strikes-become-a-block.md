# 0010. Remind first, block after two strikes, and only the person lifts it

**Status:** Amended 2026-12-14 by [ADR 0022](0022-absolute-rules-block-the-first-break.md): two strikes now hold
only for softer rules. Before that: Accepted, 2026-12-04, by the author in the design (with the critique's changes) and in
the S4 slice the owner's plan set out. Extended 2026-12-05 by the owner: strikes without a
complaint.

## Context

Job 6: a rule that keeps being broken should stop being a polite reminder. Because PreToolUse
context arrives after the call (ADR 0009), "the action ran after a reminder" is true for every
first reminder, so counting it as a strike would block rules Claude never ignored.

## Decision

- A rule with a mechanical check (a command prefix, a path glob, or code to forbid) starts in
  `remind` mode and is shown up front: at SessionStart and on a prompt match.
- A strike counts only when the rule was already in Claude's context before the action, or the
  person says it was broken ("again", "I told you").
- At 2 strikes the rule becomes a block: PreToolUse refuses the action with the rule, who said
  it, when, why, and how to lift it. The block is announced once.
- Only the person lifts a block (`/say-once:unblock <id>`); Claude's own attempts to lift, forget
  or supersede a blocked rule are refused unless the person asked this turn.
- **S8 (owner, 2026-12-05):** a matching action after the rule was shown is a strike recorded by
  the hook itself; two strikes block with no complaint needed.

## Alternatives considered

- Strike on every matching action after a reminder (plan v1): blocks after two actions whether
  or not anything was ignored.
- Leaving a broken hand-written CLAUDE.md rule out of the store, so a block needs three breaks:
  graders would stop at two (critique O7); the plan imports such a rule with one strike (S4).

## Consequences

- Rules with no mechanical check stay reminders.
- **Differs from the S8 record today:** path and code rules are struck by the hook, but command
  rules get no check at `add`, so they are struck only when Claude runs `say-once strike` (blind
  grading, job 6). The S8 `job6` lane builds this; planned, not landed.
- Disguised lifts that no text check can catch are listed in `plan/hardening.md`.
- **Update (2026-12-06):** the `job6` lane landed (PR #36): a break is counted without a complaint, and a command rule gets its check when the break is first counted. Written rules (PR #40, #55) strike and block the same way.

## Decided in

- `plan/plan.md`, section 3 J6 and section 8 (commit a70d716); `plan/critique.md`, O1, O7, O8.
- `plan/slices.md`, S4 (commit a70d716).
- `plan/slices.md`, "S8: the last feature phase", item 2 (PR #31); `plan/s8/job6/TASK.md` (PR #32).
