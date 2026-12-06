# macOS /var vs /private/var: does the plugin mix resolved and unresolved paths?

Investigator: a fresh read-only context, model Opus 5.5 (claude-opus-5-5). Repo at main `eb0ab8c`.
Reproduced on Linux with a scratch project `real/` (with `.git/`) and a link `link -> real`,
hooks fired through `solution/bin/say-once hook <Event>` with JSON on stdin, cwd and
`CLAUDE_PROJECT_DIR` set to the root under test, `CLAUDE_PLUGIN_DATA` and `HOME` in the scratchpad,
`CLAUDE_CONFIG_DIR` unset. Scratch files deleted afterwards.

## Verdict

**Both.** The 4 failing macOS tests are a tests-only problem: the plugin prints a correct, resolved
path, and the tests should compare against `os.path.realpath(...)`. But the investigation found one
real plugin gap that the same `/var` vs `/private/var` split can trigger: **scoped rules, their
code checks and their blocks are skipped when the project root arrives in its resolved form and the
tool's path arrives through a link** (findings 1 and 2). It is a known, recorded limit, and a test
asserts it, so changing it is the owner's decision (finding 3).

Not verified: which form Claude Code itself passes on macOS for `CLAUDE_PROJECT_DIR`, `cwd` and
`file_path`. `getcwd()` on macOS returns the resolved form (`/private/tmp/...`), so a resolved root
with a `/tmp/...` file path written by the model or the person is the plausible bad case. Only a
run on a Mac can confirm it.

## Findings

1. **Scope match is one-directional (plugin gap).** `scope._bases` (`solution/lib/say_once/scope.py:143-149`)
   compares the path against `root` and `realpath(root)`, but `relpath_of` (`scope.py:152-166`) never
   resolves the path itself. Root given as the link, path in either form: matches. Root given in
   real form, path through the link: `None`, so the rule is treated as out of scope.
   Command: a rule `add --path 'api/**' --forbid 'print('`, then `PreToolUse` `Read` with
   `file_path` = `link/api/users.py`, `real/api/users.py`, `api/users.py`, once with root=link and
   once with root=real. Result: the rule context came back in 5 of 6 cases; root=real with the
   link-form path returned nothing. The same for `Bash` `cat <link>/api/users.py` with root=real
   (`scope.py:300`, `scope.py:481`, `enforce.py:400` all go through `relpath_of`).

2. **Strikes and blocks are skipped the same way (plugin gap, the serious part).**
   `enforce._in_glob` (`enforce.py:454-460`) and `enforce._code_breaks` (`enforce.py:504`) use
   `scope.relpath_of`. Command: `Read` (to mark shown), then two `PostToolUse` `Edit`s adding
   `print(x)` with a `UserPromptSubmit` between, per combination. Result (strikes, mode):
   root=link/path=link 2 block; root=link/path=real 2 block; **root=real/path=link 0 remind**;
   root=real/path=real 2 block. With the rule blocked, `PreToolUse` `Edit` adding `print(x)`:
   real path is denied, **link path passes** (`[rc=0]`, no output).

3. **This limit is recorded and tested.** `plan/s2/critique.md:103-111` named the macOS
   `/tmp` vs `/private/tmp` case and proposed resolving the path too; `plan/s2/TASK.md:191` chose
   "compare against both `ctx.root` and `os.path.realpath(ctx.root)`" only; `plan/s2/audit.md:93`
   and `plan/hardening.md:18` record "a path through another symlink to the project does not
   match". `tests/test_scope.py:299-306` (`test_realpath_root`) asserts that a link-form path gives
   `{}`. A fix (resolve the path as a fallback) would flip that assertion, so it reverses a recorded
   decision: owner's call.

4. **Guard is consistent.** `guard.resolved`/`_paths` (`guard.py:95-108`) check the written path and
   its realpath; instruction files are matched by name or via realpath targets. Command: `PreToolUse`
   `Write` to `.say-once/rules/x.json`, `Edit` putting a `.env` value into `CLAUDE.md`, and `Read` of
   `.env`, each in link and real form under root=link and root=real. All 4 combinations gave the
   same answer (store write denied, secret into CLAUDE.md denied, `.env` read not refused).

5. **Anchors are consistent.** `remember.auto_anchors` (`remember.py:47-55`) and
   `expire.path_token` (`expire.py:897-903`) resolve both sides; `expire._rel_exists`
   (`expire.py:449-452`) and `_anchors` (`expire.py:759-772`) only join a relative anchor to the root.
   Command: `auto_anchors` called in Python with root link/real and an absolute token in link/real
   form: all four gave `['api/users.py']`.

6. **Backstop walk and judge are consistent; what it prints is resolved.** `Found.add`
   (`backstop.py:65-77`) stores realpaths, `_scan` and `_inside` compare against `realpath(root)`
   (`backstop.py:382`, `441-444`, `651`), `_touched` resolves (`backstop.py:541`). `_shown`
   (`backstop.py:456-466`) prints a path inside the project relative to the resolved root, and a path
   outside it as its absolute realpath. Command: root given as `lp/proj` with `lp -> par`, a token
   written to `par/CLAUDE.md` after SessionStart, then `PostToolUse` `Bash` `cp a ../CLAUDE.md`.
   Output: `say-once: <scratch>/par/CLAUDE.md line 2`, the resolved form. This is exactly the macOS
   test failure.

7. **`~` shortening compares resolved against unresolved (cosmetic plugin inconsistency).**
   `backstop.py:461-463`: `path` is a realpath, `home = os.path.expanduser("~")` is not resolved.
   Command: `HOME` = a link to `hreal/`, a token written to `hreal/.claude/CLAUDE.md`, then
   `PostToolUse` `Bash`. Output: the full `<scratch>/hreal/.claude/CLAUDE.md line 2`, not
   `~/.claude/CLAUDE.md line 2`. On a real Mac `HOME` is `/Users/<name>`, not a link, so people are not
   affected; the `test_cleanup.NoBaseline` tests are, because they set `HOME` under mkdtemp
   (`tests/test_cleanup.py:298`, assertion at `:317`).

8. **written.py and enforce's line guard are consistent.** `written._candidates`
   (`written.py:60-74`) and `enforce._line_guard`/`_real` (`enforce.py:728-767`) resolve both sides
   before comparing. Read, not run.

9. **Project root and data dir.** `main.project_root` (`main.py:41-56`) uses `abspath`, never
   resolves, so the root keeps whatever form it was given; `build_ctx` hashes that string for the
   data dir (`main.py:63-64`). The same project reached as link and as real gets two data dirs (two
   sets of session state). Harmless unless Claude Code changes the form between hooks of one session;
   noted, not reproduced.

10. **Tidy/cleanup baseline.** The backstop's book keys (`Book.digest`) and `bs_base` are built from
    the realpaths in finding 6, so the baseline is consistent; `tidy.py` holds no path comparison
    against the root (grep for `realpath|abspath|relpath|startswith(root`). Read, not run.

## The 4 failing tests: acceptable output, tests need fixing

The printed `/private/var/folders/.../CLAUDE.md` is the same file, a valid absolute path the person
and Claude can open; it is not a wrong answer. The tests built their expectation from the mkdtemp
string. Fix in the tests: compare with `os.path.realpath(self.tmp)`-based paths
(`tests/test_backstop.py:297` `above`, `tests/test_cleanup.py:301` `self.above`). For the `~/CLAUDE.md`
assertion in `NoBaseline` (`tests/test_cleanup.py:317`) either the plugin learns to shorten against
`realpath(home)` too (finding 7, `backstop.py:461`), or the test sets `HOME` to
`os.path.realpath(...)`. The first is the cleaner fix and needs no owner decision.

## Files a fix would touch

Tests only (the 4 macOS failures):
- `tests/test_backstop.py` (line 297)
- `tests/test_cleanup.py` (lines 298-301; and 317 unless `backstop.py` is fixed)

Plugin, cosmetic `~` (finding 7), no decision needed:
- `solution/lib/say_once/backstop.py` (`_shown`, lines 456-466)

Plugin, scope gap (findings 1-2), only if the owner reverses the recorded limit (finding 3):
- `solution/lib/say_once/scope.py` (`relpath_of`, lines 152-166: also try `realpath(path)` as a fallback)
- `tests/test_scope.py` (`test_realpath_root`, lines 299-306: its first assertion would flip)
- a new regression test for strike/block with a real root and a link-form path, e.g. in
  `tests/test_code_check.py` or `tests/test_enforce.py`
- `plan/hardening.md:18` (the known-limit line), by the plan's author
`enforce.py` needs no change: it reaches the paths only through `scope.relpath_of`.
