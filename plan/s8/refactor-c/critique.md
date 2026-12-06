# Critique of plan/s8/refactor-c/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Checked on main
at c1ffa12, read-only. Scripts were run from the scratchpad, never from the repo.

## Verdict: rework

The task's own frame is sound: Parser into cli.py, nobody imports main, an ast test, a mutation,
byte-for-byte gates. But its inventory is that of d2cad04. On c1ffa12 there are 8 import cycles,
not 2, and 31 cross-module private names, not 16 + 3. Its one strategy line ("keep no lazy-import
workaround") would, applied to the new cycles, change which modules a CLI command loads, and so
change what `secrets.own_text` returns. That is a behaviour change the task forbids. Deciding how
to break each cycle is the planner's call, not the executor's, so the cycle section needs
rewriting rather than a patch.

## Findings

1. **Parser: the claim holds.** `class Parser` is at main.py:39 (verify.md says :40). It is
   imported at remember.py:17, enforce.py:27 and tidy.py:17, and main.py itself never uses it.
   Nothing in tests/ imports `Parser` or `say_once.main.Parser`. Many tests import
   `main.Ctx`, `main.dispatch`, `main.run_cli` and `main._load`, so those stay in main.
   *Change:* none, apart from the line number.

2. **There are 8 cycles on c1ffa12, not 2.** I ran an ast script over every
   `from say_once import x` and `from say_once.x import ...`, top-level and inside functions, plus
   `importlib.import_module("say_once.<literal>")`:
   - `common -> secrets -> common` and `common -> store -> secrets -> common`. PR #50 added these:
     common.py:39, 48, 78 and 104 import secrets and store inside functions, and secrets and store
     import common at the top.
   - `backstop -> guard -> backstop`. guard.py:157 and 1153 import backstop lazily, with the
     comment "backstop imports guard".
   - `enforce -> remember -> enforce`. remember.py:214, 248, 275 and 313 (4 sites, not 3).
   - `enforce -> written -> enforce`. enforce.py:106 imports written lazily, and written.py:46
     loads enforce through `importlib.import_module` ("it imports this module").
   - `remember -> written -> tidy -> remember`, `enforce -> remember -> written -> enforce` and
     `enforce -> written -> tidy -> remember -> enforce`. written.py:50 loads tidy by importlib.
   - On top of these come main's three, through `"say_once." + name` (main.py:98), which no
     literal-based script sees.

   *Change:* replace the "What verify.md found" cycle bullets with this list. For each cycle, say
   which piece moves where, or say explicitly that the lazy import stays and why. Two of them
   (common's lazy imports, enforce.py:106) exist partly for load cost: its docstring says "a
   hook that never reads a CLAUDE.md line does not pay for it". If the owner's point c does not
   cover PR #50's own cycles, say so and narrow the test to match.

3. **There are 31 cross-module private names, not 16 + 3.** I counted ast `Attribute` nodes on a
   module name. A grep also matches comments (common.py:11 `enforce._SCAN_SKIP`, guard.py:23
   `remember._split_segments`), and those are not uses. Beyond verify.md's 16 and guard's
   `_Bash`, `_Parsed` and `_unquote`, the new names are:
   - backstop to `guard._instruction_targets`;
   - enforce to `written._read_file`;
   - guard to `backstop._judge_file` and `secrets._is_env_file`;
   - written to enforce's `_BACKTICKED`, `_BANNED_AFTER`, `_CLAUSE_END`, `_CMD_TAIL`,
     `_CMD_WORD`, `_NEGATIONS`, `_TOOLS`, `_forbids_command`, `_holds_secret` and
     `_plain_words`. Here `enforce` is a local variable bound by `_enforce()`.
   - written to `state._locked`.

   Private attributes on objects (`ctx._say_once_rules` in common, `ctx._expire_cache` in
   expire) are not module references.
   *Change:* put the full list in the task, and state whether the `ctx._x` attributes are in
   scope. My view is that they are not, because point c says "calls".

4. **Trap: `written._read_file` is patched by a test.** tests/test_written_rules.py:690 does
   `mock.patch.object(written, "_read_file", counting)` and counts the calls made from inside
   written (written.py:265). Suppose `_read_file` is renamed and an alias `_read_file = read_file`
   is kept. The patch then replaces only the alias, written.py:265 calls the unpatched
   `read_file`, and `assertEqual(len(calls), 1)` fails. An alias does not keep this test working.
   *Change:* tell the executor to keep the name that written calls internally equal to the name
   the test patches. For example, keep `_read_file` and add a public wrapper for enforce.py:746,
   or keep the definition under the old name. Changing the test is not allowed.

5. **Other tests that reach renamed names.** These call the name directly, so an alias works:
   - `backstop._judge_file` (test_backstop.py:374);
   - `secrets._is_env_file` (test_s8_redteam.py:485, 488);
   - `scope._body` (test_s8_shared_helpers.py:40);
   - `main._load` (test_dispatcher.py, which patches it too, but main._load is not renamed).

   No test imports a private name with `from ... import _x`.
   *Change:* list these four in the task as the known aliases for 4e.

6. **Trap: `secrets.own_text` depends on which modules a command loads.** `run_cli`
   (main.py:247-261) stops at the first module that owns the command. So `say-once list` loads
   guard, expire, remember and their imports, but not enforce, written, tidy or backstop.
   `output_env_values` (secrets.py:546) drops any .env value of 24 characters or fewer that
   appears in `own_text()`. So:
   - Moving Parser is safe only because cli.py would be imported by remember, and remember is
     the first module with COMMANDS (hooks load every module). To make this independent of that
     order, have main.py import cli at the top, since main held Parser's strings in every
     process before.
   - Moving a private function into an earlier-loaded module changes the result for `list`,
     `why`, `forget`, `block` and `add` (without --forbid). Examples: enforce's `_holds_secret`
     or written's constants into secrets or common.
   - Promoting a lazy import to the top does the same. Examples: remember to enforce or written,
     guard to backstop, common to secrets or store.

   *Change:* add a rule that, per CLI command, the set of `say_once.*` modules loaded may differ
   from main only by `say_once.cli`. Add a gate that records it, sorted `sys.modules` after each
   command, on main and on the branch. Add a byte-for-byte case with a short .env value that
   equals one of the plugin's words, run through an early-returning command such as `list`. The
   80-output method of PR #50 has no such case.

7. **tests/test_s8_job6.py globs `lib/say_once/*.py`** (line 340). It checks each module's strings
   and each module's strings joined together. A new cli.py is picked up automatically. Moving
   strings between modules changes the "(joined)" texts, which could in theory create or remove
   a match across string boundaries.
   *Change:* none beyond the existing "suite passes unchanged". Mention it, so that a failure
   there is read as a signal, not edited away.

8. **Entry point: unaffected.** bin/say-once runs `lib/say_once_run.py`, which does
   `from say_once.main import run`. As long as `main.run` stays, nothing changes there.
   *Change:* none.

9. **The ast test's spec is not precise enough.** It should state that the test:
   - resolves `from say_once import x`, `from say_once.x import y` and `import say_once.x`, plus
     relative forms (`from . import x`, `from .x import y`; none exist today), as edges;
   - counts imports inside functions (lazy) as edges, and `importlib.import_module` with a
     string literal (written.py:46, 50; scope.py:396; failures.py:564) as edges;
   - states how main's computed `"say_once." + name` loading is treated. Excluding main as a
     source is consistent with "4e's question", but say so;
   - finds private references as ast `Attribute` nodes, never by regex, so comments do not
     count. It covers a module name and any local alias bound to a module (`store as store_mod`,
     written's `enforce = _enforce()`) and a `from say_once.x import _y`;
   - exempts same-module use, dunders, `self` and `cls`, and object attributes such as
     `ctx._x` (or explicitly includes them, per finding 3);
   - reads only `solution/lib/say_once/*.py`, with tests/ exempt;
   - prints the offending edges and names when it fails, so the "watch it fail on main" step
     shows the inventory.

   *Change:* write these points into "What to build" 4. Also add a planted-violation check per
   kind (an import of main, a cycle and a private reference), not only the private-call mutation
   in step 5.

10. **The scope edges with 4d and 4e.**
    - `remember._split_segments` and `enforce`'s use of `scope._split_redirects` are splitters.
      Point 4d merges the splitters, so renaming or moving them here creates churn that 4d
      redoes. Say whether to rename them now or leave them to 4d. If they are left, the new
      test needs a named, temporary exemption list, which 4d removes.
    - guard.py "may be edited only for renames", but breaking `backstop -> guard -> backstop`
      means moving code out of guard or backstop. Say which, or exempt that cycle.

    *Change:* settle both in the task.

11. **Time.** With 8 cycles and 31 names, this is a larger lane than the task implies. Consider
    splitting it: (a) cli.py, no module imports main, and private names made public in place, all
    of which keeps the load set unchanged; (b) the remaining cycles, each with its decision.
    Both stay within point c.
    *Change:* the planner's call. Note it in the task either way.
