# 0015. One fix round per slice; edge cases go to a hardening list

**Status:** Accepted, 2026-12-04, by the owner; extended 2026-12-05.

## Context

Every review of a guard finds another edge case. Without a stop rule, a slice never lands and the
calendar slips, while the edge cases found are mostly natural-language phrasings no scrubber will
ever finish.

## Decision

- At most one fix round after a slice's review.
- After it, a slice is reopened only for a regression (something that worked and broke) or a
  secret of a guaranteed class getting through (ADR 0005).
- Natural-language phrasings and other edge cases go into `plan/hardening.md`, handled in S7.
- A guard that needs more than two rounds stops and becomes a known limit (owner, S8, 2026-12-05).

## Alternatives considered

- Fix every finding before landing: no stop condition.

## Consequences

- `plan/hardening.md` is the public list of known gaps, and the README's known limits come from
  it.
- Extra rounds happened only under the stated exceptions and are recorded as such: the cleanup
  lane (a regression and a secret path), hardening-3 (regressions), and hardening-2, which ran nine
  rounds past the first (revisions 3 to 11 of `plan/s7/hardening-2/TASK.md`); the first of them is
  recorded in "Decided while Paulo was away" as outside the rule.

## Decided in

- `plan/slices.md`, "Owner decisions (2026-12-04)", "Fix rounds" (commit 8a33718, PR #1).
- `plan/hardening.md`, header (PR #1).
- `plan/slices.md`, "S8: the last feature phase", last lines (PR #31).
