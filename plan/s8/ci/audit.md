# Audit: lane ci (S8), first step

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Branch `ci/s8-actions`, origin/main merged in (no rebase).
Files: `.github/workflows/tests.yml` (new), this audit. No code, no test, no README changed.

## The workflow
- Triggers: `pull_request`, `push` to `main`, `workflow_dispatch`. `permissions: contents: read`. No secrets, no env that names one.
- `concurrency: tests-${{ github.ref }}`, cancel-in-progress.
- Matrix ubuntu/macos/windows-latest x "3.9".."3.13" (quoted), `fail-fast: false`, 15-minute timeout.
  `continue-on-error: ${{ matrix.os == 'windows-latest' }}`.
- Steps: checkout (default shallow, enough: no test runs git on the repo itself, only reads CLAUDE.md), setup-python,
  `python -B -m unittest discover -s tests`, with `PYTHONDONTWRITEBYTECODE=1` as job env. No git identity step
  (tests pass identity themselves; `support.clean_env` sets `GIT_CONFIG_GLOBAL=os.devnull`). No `shell:` set.
  `SAY_ONCE_E2E` is never set; `tests/e2e/` has no `__init__.py`, so discover never collects it.
- Pins: both actions pinned by commit SHA, read with `gh api` from the actions' own repos (release tag, then the
  major tag ref, which is a lightweight tag pointing at a commit): checkout v7 = 3d3c42e5..., setup-python v7 = 6d4fd22b....
  The comment next to each names the tag. These were not checked against anything beyond GitHub's API.
- Python availability per OS image (3.9 on macos arm64 in particular) is not verified; left in, the first run tells.

## Predicted failures (check the first run against this list)
macOS:
1. Path resolved through `/var` -> `/private/var` (hook prints the resolved path, tests expect the `mkdtemp` path), 4 tests:
   `test_backstop.Rules.test_above_the_project_after_bash_context_then_one_block`,
   `test_cleanup.NoBaseline.test_a_bash_call_without_a_baseline_does_not_record_what_is_above`,
   `test_cleanup.NoBaseline.test_an_edit_above_the_project_without_a_baseline_is_not_recorded`,
   `test_cleanup.NoBaseline.test_the_stop_hook_without_a_baseline_does_not_record_what_is_above`.
   Reproduced locally: `TMPDIR` pointing to a symlink to a real folder (outside any `*/claude*/*scratchpad*` path),
   full suite: exactly these 4 FAIL, 1078 run. Likely in all five Python cells.
2. `solution/bin/say-once` on Darwin ignores PATH (looks at /opt/homebrew/bin, /usr/local/bin, /usr/bin behind xcode-select),
   so subprocess-based tests run on the image's Python, not the matrix one, in every cell. Not a failure by itself, but
   the README step must not claim "macOS x 3.9-3.13" for the CLI. Not probed (no macOS here; no probe step added, per Revision 1).
3. Possible flakes (wall-clock, in-process): `test_hardening_3.py:289-298` (0.5 s / 1.0 s) and `test_s8_redteam.py:596-608`
   (500 folders under 0.5 s). If red, report to the owner; do not loosen.
Windows (informational, expected red almost everywhere):
- `solution/lib/say_once/state.py:11` imports `fcntl` (ImportError at import time).
- `subprocess.run([BIN, ...])` starts a `#!/bin/sh` file directly (OSError/WinError).
- `tests/test_packaging.py:32` symlinks `dirname`/`uname`; `make`/`sh` use in packaging tests.
Ubuntu: expected all green; one skip (`test_written_rules.Strikes.test_without_git_the_lines_say_no_date`, "the no-git run only").
Possible extra Ubuntu/macOS skips or failures from `docker`/`make` in `test_packaging.py` were not found to be unguarded; the first run confirms.

## Gates
- YAML parse: PyYAML `safe_load` run. First attempt failed (a colon inside a step name); fixed, then parsed:
  triggers pull_request/push/workflow_dispatch, continue-on-error expression and matrix as intended.
- `./check`: all PASS (secret scan included, workflow present).
- Exact command run locally once, Python 3.14.4 (not in the matrix): 1078 tests, OK, 1 skipped, 53.6 s.
- Conflict with the contract: none found. Commit `ci: ...`, no attribution. Tree clean after commit.

## First run on GitHub
To be filled by the author after pushing: link and per-job results.
