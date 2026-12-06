# Audit: S8 lane refactor-e (branch refactor/s8-dead-code)

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Base: main at 95cd181. One commit on top.

## What changed
1. Missing modules. `main._load` is now a plain `import_module`; the None branch and the
   `if mod is not None` skip are gone. `_modules` keeps `except Exception: err(name, e); continue`,
   so a missing module prints `say-once: <name>: ModuleNotFoundError` and the others still run
   (hooks and CLI). `scope.applies` and `failures._applies` are one plain call to
   `expire.applies(...) is not False`, with a top-level `from say_once import expire` in both.
   Rule-data errors are already tolerated in `expire.applies` (expire.py:435-441), so nothing is left
   to narrow to. The load set test (`test_s8_cli_and_cycles`) stays green with the top-level import.
2. `expire.subprocess` removed; test_expire.py and test_blind_b.py patch `gitrun.subprocess`
   (`gitrun.subprocess is` the same module object, so only the target name changed).
3. Deleted `backstop._SESSION_KEYS`, `scope.READ_TOOLS`, `guard._FIND_ACTION_WORD` (grep: no use).
   `own_text()` on main vs branch, compared with the checkout path normalised: the only difference is
   the two lower-cased strings `say_once.expire` and `applies` (from the removed lazy import), which
   appear twice each. Nothing from `_FIND_ACTION_WORD` (it was a regex, already excluded).
4. Aliases `scope._body`, `secrets._is_env_file`, `backstop._judge_file` removed with their comments;
   tests use the public names; `KEPT_PRIVATE` shrunk to the two splitters (only shrunk).
5. The ast test now also catches `s = secrets; s._x`, `say_once.secrets._x` after
   `import say_once.secrets`, and `m = importlib.import_module("say_once.x"); m._y`. Three planted
   tests added; run against the old analyser they all fail, against the new one they pass.
6. Cache test patches `writes` to the value captured after the first `common.rules(ctx)`.
7. /tmp leak, two causes: `ProjectCase.setUp` now registers `addCleanup(shutil.rmtree, self.tmp, True)`
   bound at setUp (test_hardening_2 re-enters setUp in a loop); test_s8_job6 now removes its mkdtemp.
8. `_harness.E2EScenario.setUp` writes `claudeMdExcludes` and the `.git/info/exclude` line after
   make-sample. The three exact copies (jobs23, tidy, skill_supersede) are removed; job6 dropped its
   two writes and keeps `mine`. Now-empty setUp overrides were deleted.

## Tests inverted (in scope per Revision 1) and their failure on main
Run with the branch tests against main's solution/ (scratch copy):
- `test_dispatcher.test_missing_modules_are_an_error` (was `_are_skipped`): fails on main.
- New `test_a_missing_module_is_named_on_stderr_and_the_others_still_run` and `..._by_the_cli`
  (patch `main.MODULES`, real `_load`): fail on main.
- `test_scope.test_expire_applies_hook` second half: errors on main (it patches `scope.expire`, which
  does not exist there). New assertion: `scope.applies` raises, and the hook shows no rule.
- `test_module_failing_to_import` unchanged and green.
Note: scope's own `on_PreToolUse` has a catch-all (`except Exception: return None`), so through the
hook a raising expire shows no rule and prints no stderr line; that is the handler's existing path
for any error in it. Before, the rule was shown. A working install is unaffected, since
`expire.applies` never raises. Fake-loader fixtures kept: None modules are inert through `getattr`
(`getattr(None, "on_X", None)` is None; `COMMANDS` falls back to `{}`).

## Gates
- `python3 -B -m unittest discover -s tests`: 970 tests OK, 40 s (skipped 1).
- `SAY_ONCE_TEST_NO_GIT=1 ...`: OK, 38 s.
- `tests/run-py39`: OK, 71 s.
- `claude plugin validate solution`: passed with warnings (as on main). `./check`: all PASS.
- /tmp count of `say-once-test-*` (real /tmp): before 885; after the full run 885; after the no-git run
  885. The suite adds 0. (Those 885 are older and left alone.)
- Byte for byte, PR #51 method: scratch harness (seeded git project, `.env` with short and long values,
  7 rules: path, command, forbid, keyword, expired, branch, fails). 94 blocks (24 hook events run both
  in one session sequence and fresh, 16 CLI cases with their final `.say-once/` tree, 11 stateful CLI
  steps and the final tree), stdout, stderr and exit code, run through `bin/say-once` on main@95cd181
  and on the branch: 0 differences (new ids and timestamps normalised); 41 had non-empty stdout.
- Mutation. Prediction written first: restoring the None branch in `main._load` and the skip in
  `_modules` fails exactly three tests in test_dispatcher (the missing-module one and the two stderr
  ones), and `test_module_failing_to_import` and the rest stay green. Result: exactly those three failed.
  Reverted. Second: `common._folder_stamp` replaced by a constant in `common.rules`: only the cache
  test fails; the old test (patching `writes` to 0) stayed green under it. Reverted; tree clean.
- Live, sonnet (resolved claude-sonnet-5-5), normal config: `test_s1_remember` run 1 OK, run 2 OK,
  run 3 OK (about 11 s each; it failed on main for language before the harness exclusion);
  `test_s8_jobs23` OK (5 tests, 45 s). Not run live: tidy, skill_supersede, job6 (harness change only).

## Notes
- Slip, repaired: a `git checkout` used to revert a mutation also reverted my uncommitted main.py
  edits once; I reapplied them and committed afterwards. The diff is the committed one.
- No conflict with CLAUDE.md found. Nothing blocked. Nothing pushed.
