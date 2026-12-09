# Audit: quality-doc

Placed in docs/design.md, "How it is built" (line 24), right after the unit-test sentence: the only section that describes how tests are run. README's Measured table was not used because its CI row is a dated measurement, not a description.

Line added: "In CI, the same tests run on Ubuntu, macOS and Windows (Windows may fail without failing the run) with Python 3.9 to 3.13, and a lint job runs ruff on `solution` and `tests` and mypy on the ten modules listed in `pyproject.toml`."

Claims and proof:
- same tests run in CI: .github/workflows/tests.yml:44 (`python -B tests/run_parallel.py`).
- Ubuntu, macOS, Windows; Python 3.9 to 3.13: tests.yml:27-33 (3.9 runs on ubuntu-24.04 instead of ubuntu-latest).
- Windows may fail without failing the run: tests.yml:23 (`continue-on-error` for windows-latest).
- ruff on solution and tests: tests.yml:62.
- mypy on ten modules listed in pyproject.toml: tests.yml:64; pyproject.toml `[tool.mypy] files` lists ten.
- ./check is deliberately not mentioned: it runs no tests, ruff or mypy (it validates the plugin, README, worklog, etc.).

README.md:72 (CI row, 15 jobs, PR #120): left unchanged. `gh run list --branch main --limit 3` showed the run for PR #125 (48079408866) as queued, not completed, so it cannot be cited; the row still says 15 jobs and does not name the lint job. It needs updating once that run finishes successfully.
No other place states a job count (grep of README.md and docs/design.md).
