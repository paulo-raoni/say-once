# S8 lane "refactor-c": Parser out of main.py; no cross-module private calls; no import cycles

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at c1ffa12.

## Source

`plan/slices.md`, S8 item 4 (owner, 2026-12-05), point c: "Move Parser out of main.py into cli.py;
make cross-module private calls public or move them; remove the import cycles." Item 4's rules:
verify each point first, no behaviour change, no weakened test, one PR each. The verification is
`plan/s8/code-review/verify.md`, section c, written on d2cad04; read it at
`/home/raoni/projects/say-once/plan/s8/code-review/verify.md`. Since then, PR #50 added `common.py`
and moved some helpers, so re-check everything on c1ffa12.

## Setup

- **Branch:** `refactor/s8-cli-and-cycles`, in worktree `.worktrees/refactor-c`, from main at
  c1ffa12. This file is copied to the worktree root.
- **Audit:** `plan/s8/refactor-c/audit.md`, committed. Record the model.
- **Scratch:** only `/tmp/claude-1000/s/210135349012/scratchpad/refactor-c-exec/`. Never use
  `git stash`.
- **Owns:** `solution/lib/say_once/*.py`, a new `cli.py`, and a new `tests/test_s8_cli_and_cycles.py`.
  No other lane is in flight.
- **Not this lane:** merging the splitters (4d); removing the tolerance for missing modules,
  `expire.subprocess` and the unused names (4e). Change no existing test's assertions. If an
  existing test reaches a private name this lane renames, keep the old name working only if the test
  needs it, and list it in the audit for 4e.

## What verify.md found (re-check on c1ffa12)

- `Parser` is defined in main.py. remember, enforce and tidy import it from the dispatcher.
- **Cycle 1:** main loads remember, enforce and tidy at run time (`main._load`); each of them
  imports main at the top for `Parser`.
- **Cycle 2:** enforce imports remember at the top; remember imports enforce inside three functions
  ("lazy: enforce imports this module"). tidy reaches it through remember.
- **Cross-module private calls**, 16 names, listed in verify.md: backstop to guard and secrets,
  enforce to remember and scope, remember to enforce, tidy to remember, usage to state. PR #44 and
  PR #50 may have added or removed some. Re-list them with a grep (`\b[a-z_]+\._[a-z]` across
  modules), and include guard's `_Bash`, `_Parsed` and `_unquote` used by backstop since PR #44.
- `secrets.own_text` reads whatever `say_once.*` modules are loaded: a hidden coupling. Say whether
  this lane changes which modules are loaded at that point; it must not change the result.

## What to build

1. **`cli.py`** holds `Parser` (and anything only the CLI uses with it). main.py, remember, enforce
   and tidy import it from there. No module imports main.
2. **No import cycle.** Find every cycle on c1ffa12, top-level and lazy, with a small script that
   reads each module's imports (stdlib `ast`). Put the script's output in the audit, before and
   after. Remove each cycle by moving the shared piece to the module both can import. That can be
   `common.py`, or a function moved to the module it belongs to. Keep no lazy-import workaround
   whose only purpose was the cycle. The dispatcher's run-time loading of modules by name
   (`main._load`) is 4e's question: leave its tolerance as it is.
3. **No cross-module private call.** For each name: make it public (drop the underscore and give it
   a docstring) when it is a real interface, or move it to the module that uses it. Say which, per
   name, in the audit. guard.py may be edited only for renames. Its heuristics are out of scope (the
   owner's "not now").
4. **Tests:**
   - one test that parses every module with `ast` and fails on any import of `main` from another
     module, on any cycle, and on any `module._private` reference across modules;
   - watch it fail on main;
   - the whole existing suite passes unchanged.
5. **Mutation:** write a prediction first. Add back one cross-module private call, run the new
   test, then revert and show it is clean.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s.
- `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests` green.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- **Byte-for-byte check:** the same hook payloads and CLI commands give identical output on main and
  on the branch. Reuse the method of PR #50's review (plan/s8/refactor-b/audit.md, "Landing
  review"), and record the count.
- **Live**, normal config (never set CLAUDE_CONFIG_DIR, and never read credentials): run
  `test_s1_remember`, `test_s4_enforce` and `test_s6_tidy` on sonnet, one at a time, in the
  foreground.
- Conventional Commits, with no attribution lines. Clean tree, and no process left.

---

## Revision 1 (author, after `plan/s8/refactor-c/critique.md`, verdict rework; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/refactor-c/critique.md` (main
checkout, read-only). Its inventory of 8 cycles and 31 private names is the inventory. The author's
decisions follow.

### The scope is narrowed (finding 11, author decision)

This lane does three things, and each keeps the set of modules every CLI command and hook loads
unchanged, apart from adding `say_once.cli`:

1. **Parser moves to `cli.py`.** main.py imports cli at the top (finding 6), so Parser's strings
   stay loaded in every process as before. No module imports main. That removes main's three
   cycles.
2. **The cross-module private names are made public where they are defined, without moving
   them.** Drop the underscore and add a one-line docstring where it is a function. The callers
   use the public name.
   - **Exceptions:** the splitter names (`remember._split_segments`, `scope._split_redirects`, and
     any other splitter) stay as they are. 4d merges them.
   - **Not in scope:** attributes on objects (`ctx._x`) are not calls (finding 3).
   - **Tests that reach an old name** (finding 5): `backstop._judge_file`, `secrets._is_env_file`
     and `scope._body` keep the old name as an alias, and the audit lists them for 4e.
     `written._read_file` (finding 4) keeps its name as the definition that written calls
     internally. Add a public `read_file` wrapper for enforce's call, so the patching test still
     counts.
3. **The other seven cycles stay, each documented.**
   - Which cycles: common with secrets and store, backstop with guard, enforce with remember,
     enforce with written, and the remember, written and tidy chains.
   - Why they stay: each is a lazy import or an importlib load. Breaking any of them changes which
     modules a command loads, and so what `secrets.own_text` returns, which is a behaviour change
     the owner's item 4 forbids. Some are also there for load cost (the enforce.py:106 docstring).
   - Give each one a short comment at the lazy import that says why it stays.
   - The author reports this narrowing to the owner. No guard.py edit beyond the renames.

### The load-set gate (finding 6)

- For each CLI command (`list`, `why`, `forget`, `block`, `add`, `add --forbid`, `check`, `tidy`,
  `strike`, `unblock`) and each hook event, record the sorted `say_once.*` modules in `sys.modules`
  at the end, on main and on the branch. The two may differ only by `say_once.cli`. Put both lists
  in the audit.
- Add a byte-for-byte case with a short `.env` value that equals a word of the plugin's own text,
  run through `list`.

### The ast test (finding 9), in `tests/test_s8_cli_and_cycles.py`

- **Edges:** every `say_once` import form (absolute and relative, top-level and inside functions,
  and `importlib.import_module` with a literal), as the critique lists.
- **Main's computed loading** (`"say_once." + name`) is excluded as a source. Say so in a comment.
- **Assertions:**
  - no module imports main;
  - the set of cycles equals a named, commented exemption list of exactly the seven above (so a new
    cycle fails);
  - no cross-module private reference, found as ast `Attribute` nodes on a module name or a local
    alias of one, and `from say_once.x import _y`, apart from a named exemption list holding only
    the splitter names and the aliases of item 2.
- Same-module use, dunders, `self` and `cls`, and `ctx._x` attributes are exempt. tests/ is exempt.
- On failure, it prints the offending edges and names.
- **Planted violations:** one per kind (an import of main, a new cycle, a private reference). Watch
  each make the test fail, then revert each.

### Notes

- tests/test_s8_job6.py:340 scans module strings (finding 7). A failure there is a signal. Do not
  edit it away.
- The entry point is unaffected (finding 8): `main.run` stays.
