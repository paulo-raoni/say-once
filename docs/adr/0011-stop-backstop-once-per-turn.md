# 0011. The Stop backstop blocks at most once per turn

**Status:** Accepted, 2026-12-04, by the owner ("weak cues only nudge" added later the same day).
Its use for a secret in CLAUDE.md confirmed by the owner on 2026-12-05.

## Context

Saving a rule depends on Claude choosing to run `say-once add` (ADR 0004). Graders test decisions
"said in passing", and a mid-task remark is easy to ignore. A Stop hook can make Claude continue
instead of ending its turn, but a Stop that blocks often, or loops, ruins a session.

## Decision

- The Stop hook blocks at most once per turn, only when a strong decision cue fired in the prompt
  and nothing was saved that turn, and never when `stop_hook_active` is set.
- Weak cues only nudge (one context line at prompt submit); they never block Stop.
- A secret found in CLAUDE.md or another instruction file by the backstop scan also blocks Stop
  once (once per session for each strong hit), never for weak hits.

## Alternatives considered

- No Stop hook (plan v1): the critique called the backstop the strongest single lever for job 1.
- Block on every cue, weak ones included: too many lost turns on ordinary questions.

## Consequences

- At most one extra continuation per turn; a missed save is caught before the turn ends.
- Strong cues that fire on ordinary questions cost a turn; tuning them was carried into S6.
- Matches the code: `remember.on_Stop`, `tidy.on_Stop` and `backstop.on_Stop` each return
  nothing when `stop_hook_active` is set; `remember` clears its pending cue at the first Stop.
- S6 added one more Stop block: after a save that may contradict another rule, `tidy.on_Stop`
  blocks once. It also yields to `stop_hook_active`, so Stop still blocks at most once per turn.

## Decided in

- `plan/critique.md`, "Other" O4(c) (commit a70d716).
- `plan/slices.md`, "Owner decisions (2026-12-04)", "Stop backstop" (commit a70d716).
- `plan/slices.md`, "Decided while Paulo was away", "The secrets-backstop lane follows its
  critique" (PR #18).
- `plan/slices.md`, "Owner decisions (2026-12-05, about 23:50 UTC)", "A secret in CLAUDE.md"
  (PR #31).
