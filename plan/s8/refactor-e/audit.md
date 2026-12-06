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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Read the diff
`95cd181..e12b87f`, TASK.md with its Revision 1, and the critique.

### What I ran
- Diff read in full. `solution/lib/`: the three tolerance sites, `expire.subprocess`, the three unused
  names and the three aliases, nothing else. `git diff 95cd181 -- tests/`, every hunk: patch targets
  (`gitrun.subprocess`, `scope.expire`), called names (`judge_file`, `is_env_file`, `body`), cleanups
  (ProjectCase, job6), the two inversions Revision 1 allows, the tightened cache test, the ast analyser
  and its three planted tests, two new dispatcher tests, one comment. No assertion removed or loosened.
- Byte for byte, my own harness (scratchpad), main from `git archive 95cd181` against the branch: a git
  project with a branch, CLAUDE.md, `.env` short values `applies`, `say_once.expire`, `rule`, `once`
  plus a long one; 7 adds (path with `--forbid`, command, keyword, expired date, branch, fails, one
  holding secrets) and a bad one, every CLI command, 18 hook events in sequence (Read/Edit/Write/Bash
  refusals, `cat .env`, `find -delete`, a failure three times, Stop, an unknown event), bad JSON,
  why/strike x2/unblock/supersede/forget, and the final `.say-once/` tree and CLAUDE.md. Run two ways:
  through a wrapper calling `say_once_run.py` with fixed rule ids that also records each process's
  loaded `say_once.*` set: 51 blocks, 0 differences (load sets identical in all 49 invocations);
  through `bin/say-once`: 50 blocks, 0 differences apart from the order of same-day rules, which
  follows the random ids.
- Missing-module case: `expire.py` deleted from a copy of each tree. Main: silent, everything runs.
  Branch: a hook prints `say-once: expire: ModuleNotFoundError` and `scope`, `failures`, `enforce:
  ImportError`, exit 0, other modules still answer; `list` works with the one line; `add` of a path
  rule exits 1 with `say-once: remember: ImportError` (remember imports enforce lazily).
- Inverted assertions on main (branch tests over a `git archive 95cd181` tree): the three dispatcher
  tests fail; `test_expire_applies_hook` errors on the patch target, so I ran its inverted assertion
  on main with the old `sys.modules` patch: it fails (the rule is shown).
- Gates: unit suite 970 OK, 40.6 s wall; `SAY_ONCE_TEST_NO_GIT=1` 970 OK, 38.5 s; `tests/run-py39`
  970 OK, 71.4 s; `claude plugin validate solution` passed with warnings; `./check` all PASS;
  `git fetch`, `git merge-tree --write-tree origin/main HEAD`: clean (origin/main is 95cd181).
- `/tmp/say-once-test-*` (real /tmp): 885 before, 885 after the full run, 885 after the no-git run.
- Mutation (not the executor's): prediction written first (scratchpad `prediction.txt`): deleting
  ProjectCase's `addCleanup` keeps every test green and adds exactly 12 folders (test_hardening_2's
  three loop tests re-enter setUp 4 times; their `addCleanup(self.tearDown)` reads `self.tmp` late).
  Result: 970 OK, 12 new folders, all 12 holding that test's rules. Reverted by copying the saved file
  back; `git diff --quiet HEAD` clean; the 12 folders this run made were removed, 885 left.
- Live, foreground, normal config: `test_s6_tidy` on sonnet OK (15 s); `test_s1_remember` on opus OK
  (resolved claude-opus-5-5).
- Secret search of the diff: nothing; hits are module names only.

### Findings
1. Info, point (a). No effect. For every load prefix of MODULES (each command's possible load set),
   every line of main's `own_text` is still a substring of the branch's: `applies` and
   `say_once.expire` occur in other strings. `.env` values `applies` and `say_once.expire` give the
   same output on both ("This rule applies across this project" stays unredacted). Nothing to fix.
2. Info, point (b). `expire.applies` catches `Exception` itself (expire.py:436-440), and main's
   `scope.applies` caught only `Exception` too, so nothing a working install can raise reaches the new
   path; only a patched `applies` does. Not a working-install change.
3. Info, point (c). The committed diff covers all eight points and Revision 1; the tree is clean, and
   the diff agrees with the audit.
4. Low. No test guards the /tmp leak: with the root fix removed all 970 tests stay green and only the
   count catches it. The task asked for proof by count; a guard is a candidate for `plan/hardening.md`.
5. Info. A missing `expire` now also stops `say-once add` of a path rule (exit 1, one stderr line),
   where main saved silently. That is the surfacing point e asks for; hooks still exit 0.
6. Info. The audit says "One commit on top"; there are two (code, then audit).

### Verdict
Land.
