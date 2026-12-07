# Audit: wrapper-speed (executor: Sonnet 5.5, claude-sonnet-5-5)

Branch perf/s8-wrapper-speed from main eb8e8b4. Task read with Revision 1 (wins).

## What changed
- `solution/bin/say-once`: `good()` (a Python launch) replaced by `usable()` (executable and not on the
  skip list). Exports `SAY_ONCE_INTERNAL_PY`, `SAY_ONCE_INTERNAL_WRAPPER` (absolute, from `$here`),
  `SAY_ONCE_INTERNAL_SKIP`, then `exec`s as before (`-s -E -B`, same command line).
- `solution/lib/say_once_run.py`: imports only `os`, `sys`; version check first; too old: appends
  `SAY_ONCE_INTERNAL_PY` to the skip list and `os.execv("/bin/sh", [sh, wrapper, *args])`; exits 0
  silently if the variables are missing, the path is already listed (loop bound), or `execv` fails;
  normal path pops the three variables before `from say_once.main import run`.
- ADR 0019 plus its README line; `docs/limits.md` (broken vs too-old Python) and `docs/storage.md`
  (the wrapper no longer runs `python3 -c`).
- `tests/test_s8_wrapper_speed.py`, 20 tests, every subprocess has a timeout.
Design is the one suggested in the task; no cache built or found better.

## Conflicts with the contract
None found. Behaviour change per Revision 1: an executable `python3` that crashes before the entry is
no longer skipped (pinned by `CrashesOnStart`, comment names the revision).

## Tests, on main versus now (new tests run against the old wrapper and entry)
Pass on main (pin today's behaviour): TooOldLinux (session start off, status off, other hook silent, no
leak), StdinReaches, DarwinCopy (all five), WrapperSyntax, TooOldLinux.test_started_once_then_off.
Fail on main (7): CrashesOnStart; LaunchCount x2 (normal path starts Python twice there); Entry
version-check-first, normal-path-removes-variables, no-variables-exit-quietly, no-loop. All pass now.

## Mutations (prediction written first, in the task run before the runs)
- M1 entry skips the check (`if False:`). Predicted: too-old Linux off tests, Darwin copy tests, Entry
  tests fail; launch-count green. Got 10 failures: 4 Darwin, 3 Entry, 3 TooOldLinux. Matches.
- M2 wrapper keeps a `-c` launch in `usable()`. Predicted: the two launch-count tests fail. Got those
  two plus `CrashesOnStart` and `test_started_once_then_off`, both of which also depend on the single
  launch / no probe: expected on reflection, my prediction was too narrow.
- M3 (reviewer's, also run by me) wrapper ignores the skip list. Predicted: Darwin and Linux too-old
  tests fail by timeout. Got 9 errors (timeouts), 180 s run, all others green. Matches.
All three reverted; `diff` against the saved copies empty, tree status shows only intended changes.

## Timings (14 cores, other lanes running; load average in the table)
Hook: `hook PreToolUse`, 50 calls, interleaved before/after, before = `git archive` of main in scratch.

| run | before ms/call (load) | after ms/call (load) |
|---|---|---|
| 1 | 103.9 (3.62) | 89.6 (3.49) |
| 2 | 107.7 (3.37) | 90.5 (3.26) |
| 3 | 107.7 (3.16) | 88.9 (3.07) |
| median | 107.7 | 89.6 (about 17 % less; measured under load, overstated, see Fix round) |

Serial suite, `python3 -B -m unittest discover -s tests`, interleaved, two series of three.
Series 1 after-runs failed one test, `test_no_bytecode_written`, because a `__pycache__` appeared in
`solution/lib/say_once` (first run: my new test spawned Python without `PYTHONDONTWRITEBYTECODE`,
fixed in the test; runs 2 and 3 of that series failed the same way and I could not explain why: no
single test module or full run recreated it afterwards). Timings are kept, the failure does not change them.

| series | before s (load) | after s (load) |
|---|---|---|
| 1 | 56.4 (1.9), 60.4 (3.0), 65.1 (5.3) | 52.2 (2.2), 54.9 (2.9), 66.1 (6.2); rc 1 |
| 2, clean | 61.3 (3.8), 54.8 (3.8), 62.3 (3.9) | 66.8 (4.8), 66.4 (5.6), 57.6 (4.3); rc 0, no pycache |

Suite medians: series 1 60.4 vs 54.9; series 2 61.3 vs 66.4. The suite saving (about 4 to 8 s expected)
is inside the load noise and not shown by these runs; after has 20 more tests than before. The hook
saving is clear and consistent.

## Gates
Suite green (1191 tests, skipped 2); `SAY_ONCE_TEST_NO_GIT=1` green (skipped 94); `tests/run-py39`
green in Docker (1191 tests); `claude plugin validate solution`: passes, one warning about `bin/` that
exists on main; `./check` all good; `sh -n` and `dash -n` ok (also a test); `git merge-tree` against
origin/main: clean.

## Not verified here
- macOS itself (the Darwin branch ran on a copy with stubs, on Linux); CI on macos-latest and
  windows-latest.
- The `execv`-failure branch (fail open) has no test: it needs `/bin/sh` missing.
- The suite speed-up (noise).

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), fresh context, did not write the task, the critique or the code.
Read TASK.md (Revision 1 wins), the critique, this audit, and `git diff origin/main..HEAD` myself.

### Mutation predictions (written before any mutation)
The executor mutated the version check, the probe launch and the skip list (M3, the one the critique
reserved for the reviewer), so I take two other lines.
- R1, `solution/lib/say_once_run.py`: the normal-path loop that removes the three
  `SAY_ONCE_INTERNAL_*` variables does nothing (`pass` instead of `os.environ.pop`). Prediction, full
  suite: exactly one failure, `Entry.test_normal_path_removes_the_variables`; everything else green
  (no other test looks at the environment say-once's children get).
- R2, planted violation for the syntax gate (C-68): one line `_x = f"{1}"` added after the version
  check. Prediction, `tests/test_s8_wrapper_speed.py` only: exactly one failure,
  `Entry.test_syntax_any_python_3_parses`; the rest green (Python 3.14 runs the f-string fine).

### Mutation results
- R1: full suite, 1191 tests, exactly `Entry.test_normal_path_removes_the_variables` failed. Matches.
- R2: new test file, 20 tests, exactly `Entry.test_syntax_any_python_3_parses` failed. Matches.
- Both reverted from a saved copy; `git diff --stat -- solution` empty and `git status --short` shows
  only this audit afterwards; no `__pycache__` in the tree.

### What I checked and found true
- Off output byte-exact: the two `printf` lines and the off branch are untouched in the diff. Run end
  to end with a real Python 3.5.10 (Docker `python:3.5-slim`, `/bin/sh` is dash, solution mounted
  read-only): the entry parses, hands back, and `hook SessionStart` prints the SessionStart line,
  `status` the status line, `hook PreToolUse` nothing, all exit 0. The `hooks.json` polyglot line for
  SessionStart, run with `sh -c` in the same container, prints the same line, exit 0.
- Darwin order and the xcode-select rule: unchanged except `good` became `usable`; the
  `/usr/bin/python3` shim is still reached only after `[ -x /usr/bin/xcode-select ]` and
  `xcode-select -p` succeed. The test-only variable is unchanged. `-s -E -B`, script form and
  `PYTHONDONTWRITEBYTECODE=1` are unchanged; `sh -n` and `dash -n` pass.
- Loop: the wrapper never picks a listed path and the candidate list is finite, so the hand-back
  ends; the entry also refuses to hand back a path already listed. `execv` failure exits 0.
- `SAY_ONCE_INTERNAL_*` set by hand cannot make say-once exec another script: the wrapper always
  overwrites `SAY_ONCE_INTERNAL_PY` and `SAY_ONCE_INTERNAL_WRAPPER` before `exec`. Tried with
  `SAY_ONCE_INTERNAL_WRAPPER` naming a script that writes a marker and a 3.8 fake on PATH: off line,
  no marker. Running the entry directly with a too-old Python and a chosen variable would exec that
  script, but whoever can do that already controls the command. A fake `git` first on PATH, logging
  its environment, was called three times by SessionStart and UserPromptSubmit hooks with the
  variables set by hand: none reached it.
- Suite: 1191 tests, OK (skipped 2), 50.5 s. `SAY_ONCE_TEST_NO_GIT=1`: OK (skipped 94), 47.5 s. No
  `__pycache__` after either. `git merge-tree` against origin/main: clean. I did not run
  `tests/run-py39`, `claude plugin validate` or `./check`.

### The `__pycache__` in the executor's after-runs
Explained and reproduced; it is the test, not the product. In a scratch copy of HEAD I removed
`PYTHONDONTWRITEBYTECODE` from the `run()` helper of the new test file (the executor's first version):
`Entry.test_normal_path_removes_the_variables` runs `python3 -c` (no `-B`) that imports
`say_once.main` from `solution/lib`, which writes `solution/lib/say_once/__pycache__`. The directory
then stays, so every later run fails `test_no_bytecode_written` until it is deleted by hand: that is
runs 2 and 3 of series 1. The product path writes none: the real wrapper (normal path, and hand-back
from a 3.8 fake) on a scratch copy with `PYTHONDONTWRITEBYTECODE` unset left no `__pycache__`; the
wrapper sets the variable itself and passes `-B` on both rounds.

### Timing (interleaved, 50 `hook PreToolUse` calls, before = `git archive` of origin/main eb8e8b4)

| run | before ms/call (load) | after ms/call (load) |
|---|---|---|
| 1 | 100.6 (1.04) | 92.7 (1.04) |
| 2 | 100.9 (1.03) | 93.5 (1.03) |
| 3 | 101.6 (1.03) | 94.3 (1.03) |
| median | 100.9 | 93.5 (7.4 ms, about 7 % less) |

On a quiet machine the saving is about 7 ms a call, within the critique's 8 to 19 ms for the probe
launch; the audit's 17 % was measured at load 3 to 3.6 and overstates it.

### Verdict: fix round (test-only, small; the product change can land as it is)

1. The syntax gate misses syntax an old Python 3 cannot parse: positional-only parameters (`def
   f(a, /)`, and annotations on them, since `posonlyargs` is not walked), `except*` (`TryStar`),
   `type X = ...` (`TypeAlias`), generic parameters (`type_params`), and parenthesised context
   managers. Checked by running the test's own logic on each snippet: none is caught. Fix wanted: add
   `TryStar`, `TypeAlias` and non-empty `type_params` to the rejected nodes, walk `posonlyargs` and
   reject it when non-empty; parenthesised `with` has no node of its own, so state that limit in the
   test's docstring.
2. `Entry.test_normal_path_removes_the_variables` keeps the tree clean only through the environment
   dict; the same mistake that made the executor's `__pycache__` comes back with one dropped key. Fix
   wanted: pass `-B` in its argv (`[sys.executable, "-B", "-c", code]`). No change to
   `test_no_bytecode_written` or the product.
3. The audit's hook saving (17 %) is overstated; quiet-machine median above is about 7 %. Fix wanted:
   none in code; the ADR's "8 to 19 ms" stands. Quote this review's table if the number is reused.
4. Not a defect, recorded: `SAY_ONCE_INTERNAL_SKIP` set by hand is honoured, so it can skip a
   candidate or turn say-once off. Only someone who already controls the environment can do that.
   Fix wanted: none.

## Fix round

- Finding 1: the syntax test now also rejects positional-only parameters (and annotations on them),
  `TryStar`, `TypeAlias` and non-empty `type_params`, all through `getattr`/`hasattr` so it runs on
  Python 3.9. Its docstring says a bracketed `with` cannot be caught by an AST walk.
- Finding 2: `Entry.test_normal_path_removes_the_variables` passes `-B` in its argv.
- Hook saving corrected to the reviewer's interleaved figure on a quiet machine: about 7 %, 100.9 ms
  to 93.5 ms per `hook PreToolUse` call. The 17 % above (107.7 to 89.6 ms) was measured under load and
  overstates it.
