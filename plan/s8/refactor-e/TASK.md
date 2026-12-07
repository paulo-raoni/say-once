# S8 lane "refactor-e": no tolerance for missing modules, no test-only hooks, no unused names, and the follow-ups of 4b and 4c

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 95cd181.

## Source

- `plan/slices.md`, S8 item 4, point e (owner, 2026-12-05): remove the tolerance for missing
  modules; remove the `expire.subprocess` test hook and patch `gitrun.subprocess` instead; remove
  `backstop._SESSION_KEYS`, `scope.READ_TOOLS` and `guard._FIND_ACTION_WORD`.
- The owner (2026-12-06): fix the leak of `say-once-test-*` folders in /tmp in a refactor lane.
- The author's follow-ups, recorded in `plan/hardening.md` (rows "S8 refactor-b review" and "S8
  refactor-c review").
- The basis is `/home/raoni/projects/say-once/plan/s8/code-review/verify.md` section e (written on
  d2cad04). Re-check it on 95cd181.

The rules of item 4 apply:
- no behaviour change for a working install;
- no weakened test: a test may change only its patch target or the name it calls, never an
  assertion;
- one PR.

## Setup

- **Branch and worktree:** branch `refactor/s8-dead-code`, in worktree `.worktrees/refactor-e`, made
  from main at 95cd181. This file is copied to the worktree root.
- **Audit:** `plan/s8/refactor-e/audit.md`, committed, with the model recorded in it.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/refactor-e-exec/`. Never use
  `git stash`.
- **Files owned:**
  - `solution/lib/say_once/{main,expire,scope,failures,backstop,guard,secrets,gitrun}.py`;
  - `tests/` (only the changes listed below);
  - `tests/e2e/_harness.py`.
- **Off limits:** `remember.py` and the splitters (another lane may follow). guard.py may be
  touched only to delete `_FIND_ACTION_WORD`.

## What to build

1. **Tolerance for missing modules.** verify.md lists three places with three policies:
   - `main._load` and `main._modules` skip a module that is missing or fails to import;
   - `scope._applies` treats any exception as "applies";
   - `failures._applies` tolerates only a missing `expire`.

   Make a missing or broken module an error that surfaces, through the same path any other hook
   exception takes today. Read main.py to find what a hook does on an exception (for example the
   error line or the exit code), and keep exactly that. `scope._applies` must still treat
   exceptions raised by the rule's own data the same way as before, if any exist. Narrow it to
   them, and say which in the audit. Tests: a missing or broken module now makes the
   dispatch error visibly. Watch each test fail on main.
2. **`expire.subprocess`.** Remove the import and its comment. `tests/test_expire.py` and
   `tests/test_blind_b.py` patch `gitrun.subprocess` instead. Only the patch target changes.
3. **Unused names.** Delete `backstop._SESSION_KEYS`, `scope.READ_TOOLS` and
   `guard._FIND_ACTION_WORD`. Grep the repo first. Deleting `_FIND_ACTION_WORD` removes one regex
   from `secrets._module_strings`' exclusion set: say in the audit whether `own_text` changes, by
   comparing it on main and the branch.
4. **The aliases of 4c:** `scope._body`, `secrets._is_env_file` and `backstop._judge_file`.
   - Point the tests that use them at the public names, remove the aliases, and shrink the
     `KEPT_PRIVATE` set and the expected list in `tests/test_s8_cli_and_cycles.py` to match.
   - Shrink only; never add.
   - `written._read_file` stays (a test patches it).
5. **The ast test (4c review)** must also catch a plain local alias of a module (`s = secrets;
   s._x`) and a dotted reference after `import say_once.x` (`say_once.secrets._x`). Plant each
   once, watch it fail, revert.
6. **The cache test (4b review).**
   `tests/test_s8_shared_helpers.py::test_a_file_replaced_outside_the_store_is_seen_by_the_folder_stamp`
   patches the write counter to 0, so it does not test the folder stamp. Patch it to its current
   value instead, and then check that removing the stat makes it fail. This tightens a test, which
   is allowed.
7. **The /tmp leak.**
   - Find which tests leave `say-once-test-*` folders behind; read the temp-dir helpers in tests/.
   - Make every one clean up (addCleanup or a context manager), and fix the cause, not a sweep.
   - Prove it: count the matching folders in /tmp before and after a full suite run, and after a
     no-git run. The suite must add 0. Do not delete folders the suite did not create in this run.
8. **The e2e harness and the owner's global CLAUDE.md.** Every live test excludes it, the way
   `tests/e2e/test_s8_jobs23.py:59-64` does (`.claude/settings.local.json` `claudeMdExcludes` and a
   `.git/info/exclude` line). Do it once, in `_harness.py`'s project setup, so every e2e module
   gets it. Then remove the per-test copies only if they become exact duplicates. Live check,
   normal config (never set CLAUDE_CONFIG_DIR, never read credentials):
   - run `tests.e2e.test_s1_remember` on sonnet 3 times and record each result;
   - run `test_s8_jobs23` once on sonnet.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- **Byte for byte:** hooks and CLI give the same output on main and on the branch for a working
  install, using the method of PR #51's review (plan/s8/refactor-c/audit.md, Landing review).
  Record the count.
- **Mutation:** write a prediction first, then restore one tolerance line, run the tests, revert,
  and show the tree is clean.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.

---

## Revision 1 (author, after `plan/s8/refactor-e/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/refactor-e/critique.md` (on the
main checkout, read-only). Every finding's "Change" applies, with the author's decisions below.

- **The failure path (finding 2), an author decision.** A missing module takes the per-module path:
  - delete `_load`'s None branch and the `if mod is not None` skip;
  - keep `_modules`' `except Exception: err(name, e); continue`;
  - a missing module then prints `say-once: <name>: ModuleNotFoundError`, and the other modules
    still run.

  This keeps the fail-open promise ("a hook must never fail the session"). The broken-import catch
  stays.
- **The tolerance tests (finding 3).** The owner's point e replaces the behaviour that
  `test_missing_modules_are_skipped` and the second half of `test_scope.py`'s
  `test_expire_applies_hook` assert with its inverse.
  - Inverting those two assertions is in scope, and it is not a weakening.
  - Show each new assertion failing on main.
  - `test_module_failing_to_import` stays unchanged.
- **`scope.applies` and `failures._applies` (finding 4)** become a plain call, with no fallback.
  Rule-data errors are already tolerated in `expire.applies` (expire.py:435-441).
  - Use a top-level import of expire only if `test_s8_cli_and_cycles` and the load-set comparison
    stay green.
  - Watch the load set: a top-level `from say_once import expire` in scope or failures must not add
    a module to any CLI command's loaded set. expire is already loaded by every command, but check
    it.
  - Otherwise keep the lazy import.
- **The fake-loader fixtures (finding 5):** keep them, and record that None modules are inert
  through `getattr`.
- **Point 4 (finding 9):** only `KEPT_PRIVATE` shrinks.
- **Point 5 (finding 10):** add the third shape too, `m = importlib.import_module("say_once.x");
  m._y`.
- **Point 6 (finding 11):** capture `n = store_mod.writes()` after the first `common.rules(ctx)`,
  then patch `writes` to `lambda: n`. The mutation is `common._folder_stamp` patched to a constant.
- **Point 7 (finding 12)** has two causes:
  - The root fix: `ProjectCase.setUp` registers `addCleanup(shutil.rmtree, path, True)`, with the
    path bound at setUp.
  - job6 gets the same.
  - Prove it with a before and after count of `/tmp/say-once-test-*` around a full run and a no-git
    run. The suite must add 0. Use the real /tmp, not a scratch TMPDIR.
- **Point 8 (finding 13):** all four e2e modules. Remove the three exact copies. job6 drops its two
  writes and keeps `mine`.
- **Order (finding 14):** this lane runs alone, and the splitter lane (4d), if it runs, starts from
  this lane's merge. `gitrun.py` is read-only.
