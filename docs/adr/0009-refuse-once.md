# 0009. Refuse once, narrowly

**Status:** Accepted, 2026-12-04, by the owner. Amended 2026-12-05 by the owner for a rule's own
recommended command.

## Context

PreToolUse context reaches Claude only beside the tool's result, after the call ran (verified by
the design critique). A reminder cannot stop a first write in a rule's folder or a first run of a
known-bad command. Refusing too often makes the plugin a nuisance.

## Decision

- A scoped rule is shown when Claude reads or searches a file in its scope.
- A write or command in a rule's scope is refused once, and only if that rule has not been shown
  yet this session.
- A command known to fail is refused once with its lesson.
- Every refusal gives the rule and its why; the retry goes through.
- **Amendment (2026-12-05):** a "use X, not Y" rule allows X on first use, with the rule shown as
  context; rules such as "npm publish requires approval" still refuse once.

## Alternatives considered

- Reminders only (plan v1): arrive too late for the first action.
- Refuse every matching action: that is a block, kept for broken rules (ADR 0010).

## Consequences

- One extra round trip the first time Claude acts in a rule's scope; never twice per session.
  The shown set resets on compaction.
- Parallel tool calls can race between "shown" and "mark shown" (`plan/hardening.md`).
- **Amendment not built yet:** on main a command that already follows the rule is refused once
  (blind grading finding 5). The S8 `decisions` lane (item A) builds the narrower match; planned,
  not landed, when this ADR was written.
- **Update (2026-12-06):** the amendment is built (PR #41, `scope.recommends`): a longer command the rule's own text recommends runs on first use. A rule's exact own command is still refused once. A read that only discards errors with `2>/dev/null` counts as a read (PR #53).
- **Update (2026-12-07):** a scoped rule counts as already shown in the session that saved it, so
  its first use there is not refused; any other session is refused once as before, and a compaction
  brings the refusal back. Reason: Claude was told the rule in that session moments earlier (blind
  grading 4, finding 10; `plan/s8/grading-4-triage.md`). A check-backed rule broken right after its
  save gets a strike instead of the refusal.

## Decided in

- `plan/critique.md`, Q1 item 2 and "Other" O2, O3; `plan/plan.md`, section 8 (commit a70d716).
- `plan/slices.md`, "Owner decisions (2026-12-04)", "Refuse once, narrowly" (commit a70d716).
- `plan/slices.md`, "Owner decisions (2026-12-05, about 23:50 UTC)", "A rule's own command"
  (PR #31), from `plan/s7/hardening-1/critique.md`, finding 6.
