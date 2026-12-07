# 0001. No model calls and no network calls

**Status:** Accepted, 2026-12-04, by the author (the planning session) in the design. The owner
kept it as a public promise in the S8 README item ("no network" badge, recorded with the owner decisions of 2026-12-05).

## Context

The plugin has to understand language (spot a decision, its reason and its scope) and also do
exact work (match paths, time reminders, block calls, scrub secrets). A plugin that calls a model
of its own needs an API key, sends project text over the network and adds to the person's bill.

## Decision

The plugin makes no model call and no network call of its own. The Claude already in the session
does the language work, told what to do by hook context and the skill; the hooks do the
deterministic work.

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
- Matches the code: the only program the plugin runs is `git`, through `gitrun.py`, for read-only calls.
- **Differs from the critique's cut:** since S6, `tidy.py` points out possible contradictions with a word
  heuristic (`contradicts`), for Claude to judge; the script never decides that two rules
  contradict.
- **Update (2026-12-06):** git calls now include `blame` and `cat-file`, all read-only and local, through `gitrun.py`; the shared helpers (PR #50 to #52) did not change this.

## Decided in

- `plan/plan.md`, section 1 "Shape" (commit a70d716, PR #1).
- `plan/critique.md`, Q2 (cut the similarity and contradiction detectors).
- `plan/slices.md`, "S8: the last feature phase", item 6 (PR #31).
