# S8 lane "skill-supersede": Claude tells the person which rule a new one replaced

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at e74ec8a.

## Source

The owner, 2026-12-06, about 05:50 UTC, on `say-once add --supersedes` retiring a rule without a
prompt:

> keep it. When it retires a rule, Claude must tell the person in the same turn which rule was
> replaced; check the skill says so, and if not, add one line to it.

The author checked `solution/skills/say-once/SKILL.md` on e74ec8a. Lines 54-56 say how to settle a
contradiction (`supersede`, `--supersedes`, or `forget`), but not that Claude tells the person which
rule was replaced.

## Setup

- **Branch:** `feat/s8-skill-supersede`, in worktree `.worktrees/skill-supersede`, from main at
  e74ec8a. This file is copied to the worktree root.
- **Audit:** `plan/s8/skill-supersede/audit.md`, committed. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/skill-supersede-exec/`.
- **Owns:** `solution/skills/say-once/SKILL.md` (body only; the frontmatter is the permissions
  lane's and stays as it is), and a new `tests/test_s8_skill_supersede.py`.

## Build

1. Add one line to SKILL.md, next to lines 54-56. It says that when a rule is retired by `add
   --supersedes` or by `supersede`, Claude tells the person, in the same reply, which rule was
   replaced: its text and id. Keep the file's style.
2. A unit test that the line is there (a fixed phrase), and that it fails on main.
3. **Live:** a short e2e case in the new test module, on the existing harness, skipped unless
   `SAY_ONCE_E2E=1`. It saves an npm rule, then sends "Change of plan: from now on use pnpm, not npm."
   It asserts that the old rule ended `superseded` and that Claude's final answer names the old rule
   (its id or its text). Run it on sonnet and opus, on the normal config (never set
   CLAUDE_CONFIG_DIR, and never read credentials). If a model supersedes without naming the old rule
   even with the line in place, record it and do not loosen the check. Report it.

## Gates

- The unit suite green, under 60 s.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- Conventional Commits, with no attribution lines.
- Clean tree, and no process left.

---

## Revision 1 (author, after `plan/s8/skill-supersede/critique.md`; this section wins)

All nine findings are taken. Read the critique at
`/home/raoni/projects/say-once/plan/s8/skill-supersede/critique.md` (main checkout, read-only). In
short:

- **Finding 2:** the new line leaves the body wording pinned by `tests/test_s8_job6.py:415-418` and
  `tests/test_blind_a.py:119-126` alone. It does not contain "ask once".
- **Finding 3:** the live case lives in `tests/e2e/test_s8_skill_supersede.py`. The unit test stays
  in `tests/test_s8_skill_supersede.py`. Owns both.
- **Finding 4:** save the npm rule through the CLI with `--command npm`, matching the models' habit.
  Log both rules' scopes to stderr. The `superseded` assertion gets its own message, so "no
  supersede happened" is told apart from "Claude did not name the rule".
- **Finding 5:** exclude the person's global CLAUDE.md as `tests/e2e/test_s8_jobs23.py:59-64` does.
- **Finding 6:** log from the transcript whether the skill was loaded.
- **Finding 8:** the final answer names the old rule if it holds its exact id, or its stored text
  compared case-insensitively.
- **Finding 9:** show the unit test failing on main.

---

## Revision 2 (author, after the executor's live runs; this section wins)

On both models the old rule ended `superseded`, and the answer named it by its text ("replaces the
earlier 'Use npm for installs' rule"), without the id and without the stored text's final period.
The owner's requirement is that Claude tells the person "which rule was replaced". The text does
that. The id is not required. Revision 1's exact-text match was the author's over-specification,
not the owner's.

- The live check passes when the final answer holds the old rule's id, or its stored text compared
  case-insensitively with trailing punctuation and surrounding quotes stripped from both sides. No
  other change to the check.
- The SKILL.md line keeps "its text and id" as the guidance. Do not make it firmer.
- Re-run the live case on sonnet and opus, and record each answer's first 300 characters. If a
  model gives neither the id nor the text, that is a real failure: record it and report it.
