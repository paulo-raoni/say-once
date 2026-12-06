# Audit: timing-baseline

Executor model: Sonnet 5.5.

Change: `Linear.test_chains` in `tests/test_s8_fix_secret_nested.py` now compares each shape at 100 and
200 KB with the same shape at 50 KB (best of 3, measured in the same run). Limit is 3 x (kb / 50) x
that baseline (baseline floored at 2 ms). A fixed absolute backstop of 5 s x kb / 50 stays (about 20x a local run).

Prediction (written first): with an extra O(n^2) pass planted in `clean` (monkeypatch in a scratch
script, not in the repo), 100 KB stays under the limit (4x against a limit of 6x), 200 KB goes over
(16x against 12x); only Linear.test_chains red.

Result: planted run failed at 200 KB ("token=[secret]..." 1.14 s against limit 0.90 s), as predicted.
It stopped at the first failure, so the 100 KB behaviour was not seen separately. Plant was in the
scratch dir only; nothing to revert in the repo.

10 local runs of the test: all green, worst ratio to linear growth 1.57 (limit 3).
Gates: full suite 1146 tests OK (2 skipped) in 52 s; ./check All good.
Not verified: macOS CI behaviour.
