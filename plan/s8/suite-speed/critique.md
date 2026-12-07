# Critique: S8 lane "suite-speed"

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read against main at
d216744. All runs were made on a `git archive` copy of the branch in a scratchpad folder that has since been removed, using `python3 -B`.

## Verdict: rework

The diagnosis is right: the suite is at the budget, and #88 pushes it over. But the time is not where
the task's suggested levers point. Two thirds of the suite is 409 launches of the
`solution/bin/say-once` wrapper, each about 90 ms, and nearly every one of them is a checked case.
The four suggested techniques together save about 1 s. The 45 s target needs about 12 to 15 s cut.
With test-only changes and no weakening, that cut is not shown to be reachable. Getting it needs
either a product-side speed-up of the wrapper or start-up path, or test changes that
`plan/testing.md` forbids. Both of those are outside what the task allows, so the task has to be
re-cut, not just edited.

## Timing (this machine, 14 cores, WSL2, load average about 1)

| Run | Wall | Load avg (1 min, before → after) |
|---|---|---|
| `python3 -B -m unittest discover -s tests`, plain | 59.6 s (59.9 s with `time`), 1171 tests, OK, 2 skipped | 1.04 → 1.78 |
| same, under a per-test timing runner | 56.2 s | about 1.6 |
| same, under a subprocess-cost runner | 54.4 s | 0.89 |
| #88's `test_s8_redact_paths` alone | 2.6 s | |
| win-native's `test_s8_win_lock` alone | 0.4 s | |

Where the 54.4 s goes (time from each launch until it was waited on, wrapped around `subprocess.Popen`):

| What | Launches | Time |
|---|---|---|
| `say-once` wrapper | 409 | 36.7 s |
| in-process test code (wall minus subprocesses) | | 11.1 s |
| `git` | 2335 | 2.6 s |
| `python3` (direct) | 20 | 2.0 s |
| `powershell.exe` (WSL only) | 6 | 1.4 s |
| `sh` | 51 | 0.5 s |

Per-module time (sum of test times), top 12: test_cli 7.3, test_s8_fix_secret_nested 6.9, test_hooks 4.3,
test_cleanup 4.3, test_hardening_3 3.7, test_hardening_2 3.2, test_s8_failopen 2.4, test_cli_scrub 2.2,
test_failures 2.1, test_s8_said_by 2.0, test_s8_cli_and_cycles 1.9, test_s8_redteam 1.7. Of the 56 s,
setUpClass and module fixtures account for 0.1 s.

Slowest methods: `test_s8_fix_secret_nested.Linear.test_chains` 4.1 s (in-process timing test);
`test_s8_failopen.ThroughPowerShell.test_exits_zero_with_no_output` 1.5 s;
`test_cli.AddAttacks.test_attack1_each_token_shape_in_text` 1.4 s;
`test_hardening_2.Item4...test_enforce_block_lift_and_maybe` 1.3 s;
`test_cleanup.RecallScrub.test_the_reason_is_not_read_...` 1.2 s; then a long flat tail of 0.4 to 1.0 s
tests. On average a test costs about 48 ms, and the cost is spread thin.

One wrapper call costs 84 to 110 ms. A direct `python3 say_once_run.py list` costs 77 ms, of which
26 ms is imports (`say_once.secrets` takes 13 ms of that). An empty `python3 -c pass` costs 8 ms.
The wrapper adds a `sh` process and one more Python launch for its version check
(`good()`), which comes to about 10 to 25 ms on every call.

## Findings

1. **The claims in "Why" hold.** I measured 59.6 s idle against main's 58.1 s under load. #88 adds
   2.6 s (task: "about 3 s"), and win-native adds another 0.4 s. Once both land, the suite is about 62 s:
   over budget, not just near it. Change wanted: none, but say in the task that the two in-flight
   lanes add about 3 s together, so the target is measured after them (see finding 7).

2. **The 45 s target is not shown to be reachable without weakening, and the levers named do not get
   there.** Evidence is in the tables. Cutting 12 to 15 s means removing about 130 to 170 of the 409
   wrapper launches, or the same time somewhere else. Change wanted: before the lane is dispatched,
   the planner either (a) brings the owner one line: "the suite can only get well under 60 s if the
   wrapper or start-up code gets faster; that is product code; may this lane touch it?", or (b) keeps
   the lane test-only and sets the target to what the measured, non-weakening levers can reach
   (estimate 50 to 54 s, after finding 5). The budget may not be raised (C-67), so (b) leaves almost
   no margin.

3. **Three of the four suggested techniques save next to nothing, so they should be dropped or
   corrected.**
   - "smaller sleeps": no test under `tests/*.py` calls `sleep` at all (grep found none).
   - "cached git repos copied with `shutil.copytree`": `git init` costs about 1 ms (50 runs took
     0.06 s), and `ProjectCase.setUp` (tests/support.py:82-94) runs it once. Copying a tree is no
     faster.
   - "`setUpClass` for an expensive read-only setup": all setUp and fixture time together is 0.1 s.
     The expensive work is in the test bodies.
   Change wanted: delete these three, so the executor does not spend its two hours on them.

4. **The fourth technique, "fewer subprocess launches where a test runs the same wrapper call many
   times in a loop that proves nothing more after the first few", weakens tests as written.** It also
   contradicts the task's own line "every case that was checked is still checked". Every loop I looked at
   runs a different case on each pass. `test_cli.AddAttacks.test_attack1_each_token_shape_in_text`
   runs one secret shape per call, and `test_attack2_secret_in_every_argument` runs one flag per call.
   `test_s8_said_by.test_with_by_claude_is_refused_even_when_empty` runs two values. Dropping
   iterations removes checked cases (C-67). Batching several shapes into one call is weakening too:
   one shape's scrub can hide whether another was caught. Change wanted: remove the technique, or
   limit it to loops that repeat a byte-identical call, and require the audit to quote each one.

5. **The one lever that may be legitimate is not named: setup work done through the wrapper.**
   Examples are a `say-once add` launch used only to put a rule in place before the hook under test
   (`test_s8_said_by.add_by` feeding `hook(...)`), or a repeated `list` used only to read state that
   `read_rule` and `rule_files` already read. If the add path is checked elsewhere, and the setup is
   swapped for writing the same rule file, every assertion on the behaviour under test stays. The
   add-to-hook chain stops being exercised in those tests, though, so the executor must name, for each
   swap, the test that still covers add-to-store-to-hook end to end. Change wanted: name this lever and
   its condition. Explicitly forbid replacing the wrapper call that is the behaviour under test with
   an in-process `main()` call. `plan/testing.md` (Level 1) requires the hook-contract tests to send
   "real hook JSON on stdin to `solution/bin/say-once`", "one subprocess per behaviour". That is a
   recorded contract, and only the owner can relax it (O-05, C-56).

6. **Name the tests that may not be touched for speed.** `Linear.test_chains` (4.1 s) is a timing
   guard that adapts its rounds. Its own comment says the 200 KB size is the one that catches a
   quadratic pass, and on a quiet machine it already stops after one round. A smaller size or fewer
   rounds is a lowered threshold. The `ThroughPowerShell` and `ThroughSh` fail-open tests (2.4 s) launch
   real shells on purpose. Change wanted: list these as off limits.

7. **Disjointness: the files are disjoint, but there is a meaning-level coupling.** fix/s8-redact-middle
   changes `secrets.py` and `tests/test_s8_redact_paths.py`. feat/win-native changes `state.py` and
   `tests/test_s8_win_lock.py`. Neither changes `tests/support.py` or any test file on main, so a lane
   that owns test files other than those two does not collide on any file. But both new test files
   import from `support` (`UUID, ProjectCase, gh_token, needs_git` and `LIB`). If this lane changes
   `support.py`, for example by moving setup into `setUpClass` or renaming a helper, it can break their
   tests after merge with no file conflict. Also, `secrets.py` is the module the slow
   `test_s8_fix_secret_nested` and attack tests guard, so mutations made in this lane must not be
   committed next to #88's changes to that file. Change wanted: (a) `support.py` keeps every public
   name and behaviour it has today; (b) add a gate that checks this lane's branch out together with
   the test files from both other branches (`git checkout fix/s8-redact-middle --
   tests/test_s8_redact_paths.py` and the win-native file, in a scratch copy) and runs the suite.
   `git merge-tree` alone shows text conflicts only.

8. **The gates are runnable but under-specified.**
   - `SAY_ONCE_TEST_NO_GIT=1` names an environment variable, not a command. Write it as
     `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`. The variable exists
     (tests/support.py:34).
   - `tests/run-py39`: docker is up on this machine, so it runs.
   - `git merge-tree` against origin/main: origin/main = main = d216744, so this is trivially clean
     today. Give the form (`git merge-tree --write-tree origin/main HEAD`) and also run it against
     `fix/s8-redact-middle` and `feat/win-native`.
   - "at most 45 s on this machine when idle": define "idle" (for example, 1-minute load average
     under 1.5 with no other lane's suite running). Other lanes run at the same time, so the three runs
     could otherwise never qualify.
   - "one mutation per changed module": many test modules guard the same product module, so say
     whether that means one per changed test module or one per guarded product module. Mutations to
     `secrets.py` must be reverted in this lane's worktree only, and never touch the redact-middle
     worktree.

9. **Small points.**
   - The audit path `plan/s8/suite-speed/audit.md`, committed, matches this repository's
     `plan/workflow.md` (it overrides the generic C-07), so it is fine.
   - The worktree `.worktrees/suite-speed` and branch `test/s8-suite-speed` already exist at
     d216744. The task should say "use the existing", not "create".
   - "Aim for 2 hours" fits the test-only scope. It does not fit if the owner allows product changes.

## Not checked

I did not try any speed-up, so the 50 to 54 s estimate in finding 2 is arithmetic from the table, not
a measurement. I did not count exactly how many wrapper launches are setup only (finding 5).
