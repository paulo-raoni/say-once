# 0012. The plugin never rewrites CLAUDE.md itself

**Status:** Superseded on 2026-12-14 by [ADR 0020](0020-plugin-writes-its-claude-md-block.md), except
the S8 rule that nothing writes `~/.claude/CLAUDE.md`, which still holds. Before that: Accepted, 2026-12-04, by the author in the design; confirmed by the owner on
2026-12-05 ("it reports, and the person accepts the fix, as built"). Extended by the owner the
same night: nothing leads Claude to write into the person's global `~/.claude/CLAUDE.md`.

## Context

Job 5 is about keeping instructions clean, and CLAUDE.md belongs to the person: much of it is
hand-written. A tool that rewrites it silently can lose text or plant a secret the person never
saw.

## Decision

- The CLI prints the managed block (between `<!-- say-once:start -->` and
  `<!-- say-once:end -->`) as it should be, built from active, global, unscoped rules, within a
  line budget. Claude applies it with the Edit or Write tool, so the person sees and accepts each
  change, and the guard scrubs it on the way in (ADR 0004).
- Hand-written lines that repeat or contradict a rule are reported for Claude to propose an edit;
  the plugin never edits them.
- Rules already in the block are not injected again at SessionStart.
- **S8 (owner, 2026-12-05):** the plugin never leads Claude to write into `~/.claude/CLAUDE.md`;
  everything it keeps goes into the project.

## Alternatives considered

- The CLI writes the block into CLAUDE.md directly: no review by the person (plan section 3 J5).
- The plugin replaces a secret's line in CLAUDE.md itself: offered to the owner on 2026-12-05
  (`plan/waiting-for-paulo.md` at e884967); the owner kept "it reports, and the person accepts
  the fix".
- Injecting global rules at every SessionStart with no block: graders counting duplicates would
  see each rule twice once a block exists (critique O5).

## Consequences

- A block Claude never applied leaves the store and CLAUDE.md out of step; SessionStart says the
  block "differs" and recalls the rules.
- Matches the code: no module writes CLAUDE.md; `remember.py` prints apply instructions.
- **S8 wording not yet changed:** `remember.py` still says "This rule is global, so it belongs in
  CLAUDE.md", where "global" means "no scope" but can read as the person's global file. The S8
  `job6` lane fixes it; planned, not landed.
- **Update (2026-12-06):** the wording was fixed (PR #36): `say-once add` now says the rule belongs in the project's own CLAUDE.md, never in `~/.claude/CLAUDE.md`.

## Decided in

- `plan/plan.md`, section 3 J5 (commit a70d716); `plan/critique.md`, O5.
- `plan/slices.md`, "Owner decisions (2026-12-05, about 23:50 UTC)", "The plugin never rewrites
  CLAUDE.md itself" (PR #31); "S8: the last feature phase", item 2 (PR #31).
- `plan/s8/job6/TASK.md` (PR #32).
