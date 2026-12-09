# skill-scope: data conventions are saved unscoped; --by names --said-by (main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. Source: blind
grading 3, triaged in `/home/raoni/projects/say-once/plan/s8/grading-3-triage.md` (read-only; read "Slice C").
Branch `fix/s8-skill-scope`, worktree `.worktrees/skill-scope`, from main.

What: 1) `solution/skills/**/SKILL.md`: one or two plain sentences telling Claude that a project-wide
data convention (time zones such as UTC, units, money in cents, naming) is saved without a folder
scope, so it comes up for any related change (the B1 miss: an `updated_at` field got no UTC rule).
No other skill text changes. 2) `cli.py`: `say-once add --by <name>` (a wrong value) says in its
error that a third person's name goes in `--said-by`. Read `tests/test_s8_skill_quote.py` and any
SKILL.md tests first; keep them green.
Exit (visible result): the changed SKILL.md lines and the new error text, pasted in the audit; only
a live run shows whether models follow it (say so).
Tests: the error text (watched failing on main); a test that SKILL.md carries the convention
sentence. Gates: `python3 -B tests/run_parallel.py`, `./check`. Commit
`fix(skill): save data conventions unscoped, point --by to --said-by`; audit
`plan/s8/skill-scope/audit.md` committed; clean tree; no push. Scratch only in
`/tmp/claude-1000/s/210135349012/scratchpad/skill-scope/`.

---

## Revision 1 (author, after `/home/raoni/projects/say-once/plan/s8/grading-3-critique.md`, "skill-scope": accept with changes; this section wins)

Apply every skill-scope finding in the critique: the `--said-by` hint only for `say-once add`
(`supersede --by` takes a rule id and is untouched); the convention text goes into the existing
SKILL.md line, with the triage's keyword sentence; the hint is worded only with words the plugin
already uses, so `secrets.own_text` does not grow (check it: a test that `own_text` is unchanged).
