# S8 lane "no-bytecode": nothing that loads the plugin writes __pycache__ into the checkout

Read this file first; it is the only source of truth. Planner: Opus 5.5. Spared the critique under
C-74 (helper scripts only, no product behaviour); the review still applies. Must land before 22:00
UTC.

Source, the owner's answer of 2026-12-06 (about 20:40 UTC), quoted: "The stray __pycache__: fix the
cause, not the test. Every helper, tool and test runner that loads the plugin runs with -B or
PYTHONDONTWRITEBYTECODE=1 in its environment. Small commit."

Facts: twice on 2026-12-06 a `solution/lib/say_once/__pycache__/__init__.cpython-314.pyc` appeared in
the main checkout and failed `tests/test_packaging.py` `test_no_bytecode_written` until removed.
Already covered: `solution/bin/say-once` exports PYTHONDONTWRITEBYTECODE=1 and runs `-B`;
`tests/support.py:14` and `tests/e2e/_harness.py:25` set `sys.dont_write_bytecode = True`;
`tests/run-py39` passes both. Suspected gaps (find and confirm each by reproducing on a clean tree):
- `python3 -m unittest discover -s tests` without `-B`: a test module that imports `say_once` before
  importing `support` writes bytecode (order of discovery);
- `./check`, `./try-plugin` and any other script in the repo root, `tests/`, `solution/` or `.github/`
  that runs Python or imports the plugin;
- the CI workflow already runs `python -B`; confirm.

## Setup
Branch `fix/s8-no-bytecode`, worktree `.worktrees/no-bytecode`, from main. Owns the repo's helper
scripts and test runners (not product code under `solution/lib/` and not `solution/bin/say-once`),
plus the audit `plan/s8/no-bytecode/audit.md` (model recorded, committed). Never `git stash`.

## Change
Make every helper, tool and test runner set `-B` or `PYTHONDONTWRITEBYTECODE=1`. For test discovery
without `-B`, the simplest sound fix may be a tiny `tests/__init__`-free hook such as setting
`sys.dont_write_bytecode` before any `say_once` import in every test module that imports it first
(or one shared import); choose the smallest change that makes `python3 -m unittest discover -s tests`
without `-B` leave no `__pycache__` under `solution/`, and say why. Do not change
`test_no_bytecode_written`. Proof: on a clean tree, run each entry point without `-B` and show
`find solution -name __pycache__` empty after; show it non-empty on main for the cases you fixed.
Gates: the suite (timed), `./check`. Conventional Commit, no attribution, clean tree, no push. Aim
for 25 minutes.
