# Audit: release 1.0.0 (rechecked after Revision 2)

## CHANGELOG lines and sources
- Six jobs: README.md:62-72 (The six jobs table).
- Secrets scrubbed, no network, no model calls: README.md:114; docs/secrets.md:5-12.
- Extensions (five): README.md:75-85.
- Native Windows with Git for Windows, WSL2 also works: README.md:41; docs/verified.md:11.
- Own calls approved without a prompt (#126): docs/limits.md:9-14; Windows caveat docs/limits.md:15-18.
- Bytecode cache (#134): docs/storage.md:12 and :120-128; README.md:94 and :111 (104 / 51 / 208 ms).
- Guard vs forged hook call and self-lift (#132): docs/limits.md:28-33 (disguised lift not caught), :231 onward (forged hook calls).
- .env BOM / UTF-16 (#131, #133): docs/limits.md:177.
- Verified: shell installs 2.1.336/2.1.337, in-session 2.1.339: docs/verified.md:8; live tests on both models and three blind gradings: docs/verified.md:9; CI matrix: docs/verified.md:10,12; Windows by hand, jobs 3 and 4 CI only: docs/verified.md:11.
- Compaction (corrected in Revision 2): docs/verified.md:31 and README.md:85.
- Video not mentioned. Date left as YYYY-MM-DD.

## Version search
- solution/.claude-plugin/plugin.json:3 changed to 1.0.0.
- marketplace.json: no version field; unchanged.
- tests/e2e/test_s8_jobs23.py:165: fixture project version, unrelated.
- README, docs, other tests: no plugin version stated.

## Root Markdown limits
- ./check tests only README.md and CLAUDE.md at the root; tests/test_packaging.py has no Markdown file list. Nothing limits CHANGELOG.md.

## Gates
- ./check and python3 -B tests/run_parallel.py green after Revision 1 (1653 tests, 0 failures); ./check green after Revision 2.

## Revision 3
- CHANGELOG dated 2026-12-09; final live run (Opus 15/15, Sonnet 14/15, test_s3_failures) added to CHANGELOG Verified and docs/verified.md:53-55; demo video line added at the end. Wording is from the task, not checked against a run log by me. Gate: ./check.
