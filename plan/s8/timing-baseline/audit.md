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

## Landing review

Reviewer: Opus 5.5, fresh context. Verdict: **fix**.

Scope: only `tests/test_s8_fix_secret_nested.py` and this audit differ from main. Suite 1146 OK
(2 skipped) in 51 s; `./check` All good; tree clean apart from the ignored TASK.md.

Measurement as built: 50 KB is best of 3, 100 and 200 KB are best of 2 (not 3). The 50 KB
baselines are 2-8 ms each, so the 2 ms floor rarely applies.

1. Flakiness under contention. A probe imported the test module and recorded every ratio
   (took / (kb/50 x base)). Uncontended: worst 1.24. One busy loop pinned to the test's core:
   4 runs green, worst 2.70 against 3. Three busy loops pinned to the test's core: 10 of 10 runs
   red, 11-17 failing asserts each, worst ratio 5.47. Cause: a 2-3 ms baseline fits inside one
   scheduler slice and is timed unpreempted, while a 15-50 ms large call always spans slices and
   pays the full share. The two sides do not scale together, which is the premise of the design.
   A shared CI runner with steal time is milder than three pinned loops, but the margin at one
   loop (2.7 against 3) is thin.
2. Teeth. Planted O(n^2) (extra loop per call): 20 asserts red, worst ratio 4.47, caught. O(n^2)
   on the first tenth of the text: 2 red (ratios 3.34, 3.07), barely caught. O(n^1.5): green,
   worst 1.85, not caught. The old fixed limits catch any growth that pushes absolute time past
   0.25 s per 50 KB, including a uniform constant-factor slowdown, which the relative form only
   sees past the 5 s backstop; neither form catches n^1.5 at these sizes.

Fix: compare equal-length measurements, interleaved. For each shape and size, take 3 rounds of
(k = kb/50 back-to-back `clean` calls on the 50 KB text, then one call on the large text); assert
min(large) < 2.5 x min(k small calls); keep the 5 s x kb/50 backstop. Tried in a scratch copy:
uncontended worst 1.24; three pinned busy loops 4 of 5 runs green (one run had one ratio at 5.9),
so 5 rounds rather than 3 is advisable; full O(n^2) plant all 22 shapes red at 200 KB (ratio
about 4.3); partial plant 4 shapes over 2.5. 100 KB only checks for gross blow-ups (a quadratic
is 2x there), which the comment should say.

## Fix round

Executor: Sonnet 5.5. Built the reviewer's design: per shape, for 100 and 200 KB, rounds of k = kb/50
back-to-back calls on the 50 KB text then one large call; assert min(large) < 2.5 x min(small sum);
stop at the first round under the limit, up to 5; 5 s x kb/50 backstop kept. The comment says 100 KB
guards only against gross blow-ups and n^1.5 is not caught. Prediction written first (scratch file).

- Full O(n^2) plant (monkeypatched in a scratch script, never in the repo): red, as predicted.
  The run stops at the first failure; worst ratio seen 2.87. My plant is lighter than the reviewer's,
  so its ratios are lower than his 4.3.
- Partial plant (quadratic on about a tenth of the text): red, worst ratio seen 2.85 (marginal, as predicted).
- 10 quiet runs: all green, worst ratio 1.55 (typically 1.2-1.3), about 3.7 s per run.
- 5 runs with one busy loop pinned to the same core (taskset, killed by PID, verified gone): all green,
  worst ratio 1.67.
- Suite: 1146 tests OK (2 skipped) in 49.4 s, under the 60 s budget; ./check All good. The planted checks left nothing in the repo.

## Re-review after the fix round

Reviewer: Opus 5.5, the same reviewer as the landing review. Verdict: **land**.

The diff since be3ce18 changes only the test file and this audit. It matches Revision 1: interleaved
rounds of k small calls and one large call, limit 2.5x, stop early once under the limit, up to
5 rounds, 5 s backstop kept, and the comment states the 100 KB and n^1.5 limits. Stopping early
only ends rounds that pass, so it cannot hide a regression that stays over the limit.

- Harsh load (three busy loops pinned to the test's core, 5 runs, loops killed by PID and
  confirmed gone): 4 runs green; 1 run red on one shape at 100 KB, ratio 6.66 after all 5 rounds.
  The other runs had worst ratios of 1.36-2.05. Before the fix, the same load turned all 10 of 10
  runs red with 11-17 failures each. This load (four processes on one core) is far beyond a CI
  runner. The executor's one-loop runs reached at most 1.67.
- Full O(n^2) plant at my strength (an extra n x n/400 loop per call): 22 of 22 shapes red,
  worst ratio 4.35. Partial plant (quadratic on the first tenth of the text): 4 red, worst 3.26.
  The executor's 2.87 came from a lighter plant, so the two results agree.
- Time: the Linear test takes 3.8 s (about 4.8 s before the fix round). Suite 1146 OK (2 skipped)
  in 49.7 s, under 60 s. `./check` All good. Tree clean apart from the ignored TASK.md.
- Residual risk: a sustained heavy oversubscription across all 5 rounds can still fail one shape.
  A single transient pause like the original macOS failure is absorbed by the retry rounds.
