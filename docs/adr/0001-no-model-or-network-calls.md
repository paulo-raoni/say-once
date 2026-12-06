# 0001. No model calls and no network calls

**Status:** Accepted, 2026-12-04, by the author (the planning session) in the design. The owner
kept it as a public promise in the S8 README item ("no network" badge, 2026-12-06 in the record).

## Context

The plugin has to understand language (spot a decision, its reason and its scope) and also do
exact work (match paths, time reminders, block calls, scrub secrets). A plugin that calls a model
of its own needs an API key, sends project text over the network and adds to the person's bill.

## Decision

The plugin makes no model call and no network call of its own. The Claude already in the session
does the language work, told what to do by hook context and the skill; the hooks do the
deterministic work. The code runs only local, read-only `git` commands.

## Alternatives considered

- A plugin-owned model call to extract rules from prompts. Not taken: an API key to manage, a
  network call to explain, and extra cost.
- A deterministic similarity or contradiction detector in the CLI. Cut by the critique: it misses
  exactly the "npm vs pnpm" case and pretends to do semantics. Claude judges instead.

## Consequences

- No key, no outbound traffic, nothing to configure. The README's "Network" section states it.
- Whether a rule is saved depends on Claude choosing to run `say-once add`. That is why the
  prompt nudge and the Stop backstop exist (ADR 0011).
- Matches the code today: no networking module is imported under `solution/lib/`; `urllib.parse`
  is used only to build URL-quoted forms of `.env` values for matching.

## Decided in

- `plan/plan.md`, section 1 "Shape" (commit a70d716, before the first pull request).
- `plan/critique.md`, Q2 (cut the similarity and contradiction detectors).
- `plan/slices.md`, "S8: the last feature phase", item 6 and "Three additions" (PR #31, PR #34).
