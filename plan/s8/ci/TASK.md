# S8 lane "ci": GitHub Actions running the fast suite

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Source: `plan/slices.md`, "Queue additions" (owner, 2026-12-06 about 17:00 UTC), items 1 and 2.

## Setup
- Branch `ci/s8-actions`, worktree `.worktrees/ci`, from main. This file is copied to the worktree
  root. Audit: `plan/s8/ci/audit.md`, committed, with the model recorded.
- Owns: a new `.github/workflows/tests.yml`. Nothing else in this first step: no code, no test, no
  README (the badge and "Verified and not verified" come after the first green run, as a second
  step the author orders). Never `git stash`. Do not push: the author pushes the branch and opens
  the pull request, which is what runs the workflow.

## The workflow
- Triggers: `pull_request` and `push` to `main`. Plus `workflow_dispatch`.
- `permissions: contents: read` at the top. No secrets, no tokens, no `env` that names one, no
  third-party action besides `actions/checkout` and `actions/setup-python` (major-version tags).
- Matrix: `os: [ubuntu-latest, macos-latest, windows-latest]` x `python: ["3.9", "3.10", "3.11",
  "3.12", "3.13"]`, `fail-fast: false`. Windows jobs are informational: `continue-on-error: true`
  only when `matrix.os == 'windows-latest'`. If a Python version is not available for an OS image,
  do not guess: leave it in, and the first run tells us; say so in the audit.
- Steps: checkout (full history if any test needs it: check `tests/` for `git log`/`git show`
  needs and decide; record why), setup-python, `git config --global user.name/user.email` to
  neutral test values if the tests make commits (check), then
  `python -B -m unittest discover -s tests` with `PYTHONDONTWRITEBYTECODE=1`. No live tests: the
  e2e tests run only with `SAY_ONCE_E2E=1`; never set it. A job timeout of 15 minutes.
- Bash is the shell on ubuntu and macOS; on Windows use the default and do not add workarounds:
  the owner wants the raw Windows failures.
- Before writing, read the test suite's environment needs: `tests/support.py`, `tests/test_packaging.py`
  (scratchpad checks, `make`, `docker`), anything that shells out to `sh`, `make`, `git` or `claude`.
  List in the audit each test that will skip or fail on a plain runner and why, so the first run
  holds no surprise. If a test needs a tool the runner lacks and does not skip, report it; do not
  change the test.

## Gates
- The YAML parses (`python3 -c "import yaml"` if available, otherwise a careful read; say which).
- `./check` all PASS (the secret scan reads the workflow).
- Run the exact test command the workflow runs, locally, once, and record the time.
- Conventional Commit (`ci: ...`), no attribution, clean tree.

The visible result is the first run on GitHub; the author pushes and records its link and the per-job
results in the audit's next section.

---

## Revision 1 (author, after `plan/s8/ci/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/ci/critique.md` (main checkout,
read-only) in full. Every finding's "Change wanted" applies. In particular:
- Do not change any test or code for the predicted macOS failures. That covers the `/var` versus
  `/private/var` tests, the wrapper ignoring PATH on macOS, and the timing tests. The owner wants
  them reported from the real run, and they are fixed later, by the owner's decision.
- Instead, list each predicted failure in the audit, with its cause, so the first run can be
  checked against the list.
- Drop the git identity step and use the default (shallow) checkout. Add no `shell:` setting.
- Add a `concurrency` group that cancels superseded runs on the same ref. Pin both actions by
  commit SHA, with the tag in a comment, only if you can read the SHA from a source you trust
  without guessing. Otherwise keep the major tags and say why.
