# Critique of plan/s8/refactor-e/TASK.md

Critic: Opus 5.5 (claude-opus-5-5). I did not write the task. I read it on main at 95cd181 and
changed nothing but this file. The evidence comes from reading the code, from one full suite run
and one run per module (both with TMPDIR set to a scratch folder, which I removed afterwards), and
from one in-process `own_text` comparison.

## Verdict: accept with changes

Most claims hold on 95cd181, and the leak and harness parts are well aimed. Point 1 has the wrong
function name for scope. It leaves open which failure path to use. It also cannot be done under the
task's own "never an assertion" rule, because three tests assert the tolerance itself. The
refactor-d lane (critiqued on the same base) owns scope.py, failures.py and guard.py, so the two
lanes must not run at the same time. Fix the findings below, then brief the executor.

## Findings

1. **Point 1: the name and line numbers are stale. The function is `scope.applies` (public), not
   `scope._applies`, and enforce uses it too.**
   Evidence: scope.py:392 `def applies(rule, ctx)` with `except Exception: return True` at :399.
   enforce.py:78 calls `scope.applies(r, ctx)`. main `_load`/`_modules` are at main.py:76/85, and
   `failures._applies` is at failures.py:560. verify.md's main.py:96/104, scope.py:323 and
   failures.py:531 are from d2cad04.
   Change: name `scope.applies` and say that enforce's active-rule list (enforce.py:78) goes through
   it, so it falls under the same new policy. enforce.py needs no edit and stays unowned.

2. **Point 1: "the same path any other hook exception takes" has two meanings. Pick one.**
   Evidence: a handler exception goes to `err(name, e)` and the other modules still run
   (main.py:194-197). A dispatcher exception goes to `err("dispatcher", e)`, exit 0, empty stdout,
   so every module's output is lost (main.py:204-206). A broken import already takes the first path
   today (main.py:87-91, and `test_module_failing_to_import` asserts this). Only a missing module is
   silent (`_load` returns None, main.py:79-81). If `_load` simply raised out of the `_modules`
   generator, the `for` in `_dispatch` (main.py:190) is not inside a try. The error would reach the
   dispatcher path, and one broken `tidy` would then also drop guard's denials.
   Change: say explicitly that the missing module takes the per-module path. Delete the None branch
   of `_load` (or `_load` itself) and the `if mod is not None` skip. Keep `_modules`' `except
   Exception: err(name, e); continue`: a missing module then prints `say-once: <name>:
   ModuleNotFoundError` and the other modules still run. This keeps the fail-open promise in main.py's
   docstring and in bin/say-once ("A hook must never fail the session"). If the owner meant the
   broken-import catch to go too, that is a direction question for the owner, not an executor fork.

3. **Point 1: three existing tests assert the tolerance, so "never an assertion" blocks the
   lane.**
   Evidence:
   - `tests/test_dispatcher.py:189-191` `test_missing_modules_are_skipped` asserts
     `main._load("no_such_module")` is None.
   - `tests/test_scope.py:260-264`, the second half of `test_expire_applies_hook`, asserts that a
     raising `expire.applies` still shows the rule. That only holds through scope's broad except.
   - `tests/test_dispatcher.py:179-187` `test_module_failing_to_import` stays valid under finding
     2's reading. It would break under the dispatcher-path reading.

   With those tests unchanged, the executor must either weaken nothing and fail the gate, or change
   an assertion against the task. Under C-16/C-56 it would then report the lane as blocked.
   Change: name these tests in the task. State that the owner's point e replaces their asserted
   behaviour with the inverse, so the inversion is in scope and is not a weakening. Ask for each
   replaced test to be shown failing on main.

4. **Point 1: there are no "exceptions raised by the rule's own data" left for `scope.applies` to
   tolerate.**
   Evidence: `expire.applies` (expire.py:435-441) already wraps `_evaluate` in `except Exception:
   return True`. So scope's except only catches a missing or broken `say_once.expire` import, a
   missing `applies` attribute (`fn is None`), or an `applies` that raises. Only the mock in
   test_scope.py:262 does the last. `failures._applies` (failures.py:560-572) also tolerates a
   missing `applies` attribute (`if not callable(applies): return True`).
   Change: the narrowed set is empty. Tell the executor to make both a plain call: `return
   mod.applies(rule, ctx) is not False`, with no `getattr`/`callable` fallback. The audit should
   cite expire.py:435-441 as the place where rule-data errors are tolerated. On the import: expire
   imports common, gitrun, secrets, state and store, and none of them imports scope or failures, so
   a top-level `from say_once import expire` looks cycle-free. Allow it only if
   `test_s8_cli_and_cycles` stays green. Otherwise keep the lazy import. Either way, drop
   `importlib` where it becomes unused.

5. **Point 1: the dispatcher fixtures depend on `_load` returning None for absent modules.**
   Evidence: `test_dispatcher.py:41-45` (`run_with`), :201 and :214 patch `main._load` with
   `modules.get`, which returns None for every module not in the dict. That only works because
   `_modules` skips None. If the skip goes, every fake-loader test hits `getattr(None, ...)`. That
   happens to be harmless (`getattr(None, "on_X", None)` is None, and `COMMANDS` falls back to `{}`),
   but it keeps a None path alive for tests only.
   Change: either keep the fixtures as they are and record that None modules are inert through
   `getattr`, or also patch `main.MODULES` to the dict's keys. That is a patch-target change, which
   item 4 allows. Say which.

6. **Point 1: a working install sees no change. Confirmed, with the path that proves it.**
   Evidence: every name in `main.MODULES` (main.py:19) exists in lib/, so `_load` never returns None
   on a working install. bin/say-once picks Python 3.9+ before anything imports, and exits 0 without
   one. hooks.json runs every event through bin/say-once, and `run_hook` always returns 0. The CLI
   (`_usage`, `run_cli`) also goes through `_modules`, so a missing module there would now print one
   stderr line and keep working.
   Change: none. Add the CLI to the "visible error" tests (`say-once --help` with one module
   missing).

7. **Point 2: confirmed.**
   Evidence: `expire.subprocess is gitrun.subprocess` prints True. The patch sites are
   test_expire.py:192, :195 and test_blind_b.py:227-262 (including `expire.subprocess.TimeoutExpired`
   at :256). Neither test file imports gitrun today.
   Change: none. Note that `TimeoutExpired` moves to `gitrun.subprocess` (or plain `subprocess`) as
   well.

8. **Point 3: confirmed. `own_text` is unchanged for guard.**
   Evidence: the only references are the definitions, at backstop.py:43, scope.py:19 and guard.py:42
   (grep of all .py outside .worktrees). For guard, `secrets._module_strings(guard)` gives 141
   strings both before and after deleting `_FIND_ACTION_WORD`, and the lists are equal.
   Change: none. The executor still compares the full `own_text()` on main and the branch, as the
   task asks.

9. **Point 4: the "expected list" has nothing to shrink.**
   Evidence: test_s8_cli_and_cycles.py:209 already expects `["_split_redirects",
   "_split_segments"]`. Only `KEPT_PRIVATE` (:42-45) holds `_body`, `_is_env_file` and `_judge_file`.
   The alias users are test_s8_shared_helpers.py:40, test_s8_redteam.py:485/488 and
   test_backstop.py:374, plus a comment at test_s8_shared_helpers.py:31. The aliases are at
   scope.py:531, secrets.py:466 and backstop.py:291.
   Change: drop "and the expected list". Name the three test sites and the comment.

10. **Point 5: both gaps are real, and there is a third of the same kind.**
    Evidence: `analyse` fills `alias` only from imports and from `x = <getter>()` assignments. A
    plain `s = secrets` is never recorded. `import say_once.secrets` sets `alias["say_once"]` to
    None (:88), and `module_of` handles only `Name` and getter `Call`, never `say_once.secrets` as an
    `Attribute`. Also, `m = importlib.import_module("say_once.x"); m._y` is not tracked, because only
    a getter function's return is followed. This is the exact shape of scope.applies and
    failures._applies.
    Change: add the third shape (direct `import_module` assignment) as a planted case, or say why it
    is left out.

11. **Point 6: the diagnosis is confirmed. The fix needs the captured value.**
    Evidence: test_s8_shared_helpers.py:195-204 patches `store_mod.writes` to `lambda: 0`, so the
    cache key (common.py:116, `(store_mod.writes(), _folder_stamp(root))`) changes whatever the
    folder does. The `assertEqual(self.reads, 1)` at :202 runs with no `rules()` call before it, so
    it checks nothing.
    Change: tell the executor to capture `n = store_mod.writes()` after the first
    `common.rules(ctx)` and patch to `lambda: n`. The mutation is to patch `common._folder_stamp` to
    a constant, as `only_the_counter` does (:119-123). Leave the vacuous `reads` assertion alone,
    since tightening it is not asked for.

12. **Point 7: the leak has two exact causes, and neither is in `support.ProjectCase`'s ordinary
    path.**
    Evidence: a full run with a scratch TMPDIR left 13 `say-once-test-*` folders. Running one module
    at a time found 12 in `test_hardening_2` and 1 in `test_s8_job6`. Every other module left 0.
    - `test_hardening_2.py:231-235` (`Item4ReasonSurvivesTheProsePass.test_scope_refusal_and_reminder`)
      calls `self.setUp(); self.addCleanup(self.tearDown)` in a loop. `ProjectCase.tearDown`
      (support.py:86-87) reads `self.tmp` when it runs, so each cleanup removes only the last folder
      and every earlier one leaks.
    - `test_s8_job6.py:369` calls `tempfile.mkdtemp(prefix="say-once-test-")` and never removes it.

    Change: state both causes. The root fix is for `ProjectCase.setUp` to register
    `self.addCleanup(shutil.rmtree, self.tmp, True)` with the path bound at setUp, so a re-entered
    setUp still cleans each folder. support.py is under `tests/`, so it is in scope. job6 gets a
    `TemporaryDirectory` or an addCleanup. Note also that /tmp already holds 885 such folders from
    earlier runs, so the before and after counts must be compared, not judged absolute. A scratch
    TMPDIR is not a usable proof method: it makes `test_packaging.MakeSample.test_makes_a_repo` fail
    ("not in a Claude scratchpad").

13. **Point 8: harness-level setup is possible. There are four copies, not two.**
    Evidence: test_s8_jobs23.py:59-64, test_s6_tidy.py:72-77 and test_s8_skill_supersede.py:40-44
    are byte-identical. test_s8_job6.py:70-75 writes the same `claudeMdExcludes` and differs only by
    a leading `"\n"` in the exclude line. It also keeps `mine` for `watch_list` (:76). No e2e test
    needs a different settings.local.json: a grep for `settings`, `.claude/` and `porcelain` in
    tests/e2e finds only these four. `_harness.E2EScenario.setUp` runs make-sample last (:119-121),
    so the new writes must come after it, which matches the subclasses (they run after
    `super().setUp()`). `--setting-sources project,local` (:138) is already passed. The repo's
    recorded observation (hardening.md, row "S8 refactor-c review") is that the global CLAUDE.md
    still reaches `test_s1_remember` with it. I did not verify that live.
    Change: name all four modules. Remove the three exact copies. For job6, drop its two writes but
    keep `mine`. The extra blank line in .git/info/exclude is harmless, so call it equivalent, or keep
    job6's copy and say why.

14. **Overlap with refactor-d, and scope creep.**
    Evidence: plan/s8/refactor-d/TASK.md "Owns:" lists remember, scope, failures, enforce, guard,
    common and cli. refactor-e owns scope, failures and guard. Both are cut from 95cd181. C-49 forbids
    concurrent lanes on the same files. "Off limits: remember.py and the splitters" does not stop the
    scope.py and failures.py overlap. Separately, `gitrun.py` is in the owned list, but no point
    changes it, and nothing goes beyond point e and the listed follow-ups.
    Change: state the order (e before d, or d before e) and say that the second lane rebases on the
    first one's merge. Drop `gitrun.py` from the owned list, or say it is read-only.
