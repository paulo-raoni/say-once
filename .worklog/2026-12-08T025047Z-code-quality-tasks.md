**Their words:**
[pasted: the owner's note, drafted by a planning session and agreed by them, about 18 lines.
On code quality as a judge would see it: there is no linter, formatter or type checker configured or in CI, and 0 of 656 functions have type hints. After the overnight checks, never while one runs:
1. Fix lane: ruff's real findings in solution/, and only those (B023, checked for a real bug; two B904; F401; F841; B007), with no line reflow.
2. Separate branch feat/code-quality, landing only if the full suite and CI pass everywhere:
   - ruff config in pyproject.toml (py39; E, F, W, B, UP; a line length the code meets, or exclusions with reasons) and a CI lint step;
   - type hints on public interfaces (store, main, each job module's hook entry points) with `from __future__ import annotations`;
   - mypy in CI, non-strict.
   No behaviour change, no splits or refactors. If it isn't green by Tuesday 18:00 BRT, it doesn't land.
3. One true line in the README or docs/design.md on how code quality is checked.]

**What I did:**
- Checked the ground:
  - ruff and mypy are not installed, and there is no pyproject.toml;
  - one CI workflow;
  - the hook entry points are in eight modules.
- Wrote plan/s8/ruff-findings/TASK.md (fix lane) and plan/s8/code-quality/TASK.md (the feature branch, from main after the fix lands; lands only if green by 21:00 UTC Tuesday). ruff and mypy come from PyPI into a scratch venv only; I read the owner's ask as covering that.
- Started a fresh Opus critique of both tasks (reading only, no installs or heavy runs). No executor runs until the overnight checks finish.
- Item 3 waits until the lanes land, so the line is true for what is merged.
- Found a gitignored solution/lib/say_once/__pycache__ in the main checkout, dated 22:34 local (01:34 UTC). I cannot show I made it, so I left it.

**Files changed:** plan/s8/ruff-findings/TASK.md and plan/s8/code-quality/TASK.md (main checkout, untracked).

**Where it stands:** Not finished. The critique is running; the overnight checks start at 03:01 UTC; the code-quality lanes start after them.
