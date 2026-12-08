# Audit: release 1.0.0

## CHANGELOG lines and sources
- Six jobs: README.md "The six jobs" table (lines 37-46 region).
- Secrets scrubbed, no network, no model calls: README.md:72; docs/secrets.md (scrubber, first bullets).
- Extensions (five): README.md:60-64.
- Native Windows with Git for Windows, WSL2 also works: README.md:26.
- Shell installs 2.1.336/2.1.337, in-session 2.1.339; live tests Sonnet 5.5/Opus 5.5; two blind gradings; CI matrix: docs/verified.md:8-11 and the Blind gradings section.
- Native Windows by hand (jobs 1, 2, 5, 6, secrets; 3 and 4 CI only): docs/verified.md:11.
- Compaction recovery checked by running hooks, not live: README.md:64.
- Video not mentioned. Date left as YYYY-MM-DD.

## Version search (grep 0.1.0 and "version")
- solution/.claude-plugin/plugin.json:3 -> changed to 1.0.0.
- solution/.claude-plugin/marketplace.json (repo root .claude-plugin): no version field; unchanged.
- tests/e2e/test_s8_jobs23.py:165: "version": "1.0.0" belongs to a fixture project; unrelated, unchanged.
- README, docs, other tests: no plugin version stated.

## Root Markdown limits
- ./check only tests README.md and CLAUDE.md at the root; tests/test_packaging.py has no Markdown file list. Nothing limits CHANGELOG.md (see gates for the check result).
