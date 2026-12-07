# Final README pass (main), step 1: an independent audit

Author: the planning and landing session, Opus 5.5, 2026-12-07. Auditor: a fresh Opus 5.5 that
wrote none of the README. Owner's ask (2026-12-07): "a final README pass against current main."

Step 1 (this file): read `README.md` on main sentence by sentence and check each claim against the
code (`solution/`), the tests, `docs/verified.md`, `docs/limits.md` and CI. Write
`plan/s8/readme-final/audit-findings.md`: per finding, the README line, what is wrong (untrue,
stale, missing, unclear for a first-time reader, broken link or anchor), the evidence (file:line),
and the change wanted. Also: anything landed since the README restructure (PR #89: redaction (a)
and (b), the wrapper speed-up, skill quoting, the Bash-check fixes #96 and #97) that a user would
need and that is missing. Do not edit README.md. Native Windows lines are out of scope (they change
on `feat/win-native`). The author writes step 2 (the edit task) from the findings; the findings
serve as the design critique for it.
