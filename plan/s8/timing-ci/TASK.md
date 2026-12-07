# Timing test: 2.0 s on CI, 1.0 s locally (main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. One file; no
critique (C-74 exemption: one file, no outside tool, nothing else uses it).

Owner's answer (2026-12-07): "The flaky timing test: yes, 1.0 s locally, 2.0 s when CI is set."

In `tests/test_hardening_3.py`, `test_the_scan_costs_nothing_on_other_commands`: the limits stay
(0.5, 1.0, 1.0) when the environment has no `CI`; when `CI` is set (GitHub sets `CI=true`), each
limit is doubled (1.0, 2.0, 2.0). Nothing else in the test changes. Show it failing: run with a
`time.sleep` planted in the guard (prediction first, revert after, prove nothing remains) both with
and without `CI=true`. Gates: `python3 -B tests/run_parallel.py`, `./check`. Commit
`test: allow the guard timing test twice the time on CI` (body: the owner's answer and the CI times
seen: 1.01, 1.06, 1.11, 1.45 s against about 0.15 s locally). Audit `plan/s8/timing-ci/audit.md`.
Branch `test/s8-timing-ci`. Do not push.
