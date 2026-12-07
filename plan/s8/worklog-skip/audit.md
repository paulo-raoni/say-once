# Audit: worklog-skip

- Added `paths-ignore: ['.worklog/**']` under `on: pull_request:` in `.github/workflows/tests.yml`; push and workflow_dispatch unchanged.
- YAML check: python3 yaml parses the file (ruby is not installed).
- `./check`: all good.
- Not verifiable locally: that GitHub skips the run for a work-log-only push (only CI can confirm).
