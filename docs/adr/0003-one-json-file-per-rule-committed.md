# 0003. One JSON file per rule, in `.say-once/`, committed

**Status:** Accepted, 2026-12-04. File layout by the author in the design; "committed in the
projects that use the plugin" by the owner.

## Context

Rules must survive sessions, machines and teammates, be readable in a diff, and be written
safely while hooks run in parallel. Plan v1 kept every rule in one `.claude/say-once/rules.json`.
The planning draft proposed one Markdown file per rule with YAML front matter.

## Decision

- Each rule is one file, `<project>/.say-once/rules/<id>.json`, pretty-printed JSON.
- `.say-once/` sits at the project root and is committed in the projects that use the plugin.
- Per-session state (shown sets, strike bookkeeping, failure signatures) lives in the plugin's
  data folder (`CLAUDE_PLUGIN_DATA`), holds only ids, hashes and scrubbed prefixes, and is never
  committed.
- Files are written atomically (temporary file, then rename).

## Alternatives considered

- **One `rules.json`** (plan v1): replaced by one file per rule, taken from the planning draft
  (plan section 7); the record gives no further reason.
- **Markdown with YAML front matter**: Python's stdlib has no YAML parser, and a hand-rolled one
  for globs, lists and quotes is a bug source in the module that guards secrets.
- **`.claude/say-once/`**: taken from the draft to use a visible root folder instead.

## Consequences

- Rules are shared through git and reviewable line by line; a secret slip would be committed too,
  which is why the store is re-scanned at every SessionStart (ADR 0005).
- The plugin treats `.say-once/` as its own: anything there that is not a rule file it wrote is
  deleted, and a symlinked `.say-once` is unlinked every session (decided while the owner was away,
  reversible). The README says so.
- Matches the code: `store.py` is the only writer of `.say-once/rules/<id>.json`; the plugin
  never adds `.say-once/` to `.gitignore`.

## Decided in

- `plan/plan.md`, section 2 "Store" and section 7 ("Rule files: one file per rule"), commit
  a70d716.
- `plan/slices.md`, "Owner decisions (2026-12-04)", first line (commit a70d716).
- `plan/slices.md`, "Decided while Paulo was away", "A symlinked `.say-once` is unlinked every
  session" (PR #18).
