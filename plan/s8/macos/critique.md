# Critique of plan/s8/macos/TASK.md

Critic: a fresh context that did not write the task, model Opus 5.5 (claude-opus-5-5). Repo at main
`eb0ab8c`, read-only apart from this file. Time box 10 minutes.

## Verdict

**Accept with changes.** The claims about the code are true, the fix is the right size, and the
Linux stand-in does reproduce the 4 failures. Two changes are needed before dispatch: the wrapper
switch must also skip `/usr/bin/python3` (finding 1), and the fallback must resolve the path after it
is joined to the hook's `cwd`, never a raw relative path (finding 2).

## Claims checked

- `scope._bases` (scope.py:143-149) and `relpath_of` (scope.py:152-166): as described. The path is
  joined to `cwd or root` and normalised lexically, then compared with `root` and `realpath(root)`;
  the path itself is never resolved. True.
- Callers: scope.py:300, 427, 438, 441, 481 and enforce.py:457, 504 are exactly the callers (grep).
  enforce.py:400, named in the investigation, is a `cd` tracker, not a caller. True.
- `backstop._shown` (backstop.py:456-466): `path` is compared with `realpath(ctx.root)`, then with an
  unresolved `expanduser("~")`. True.
- bin/say-once: the Darwin branch tries `/opt/homebrew/bin/python3` and `/usr/local/bin/python3`
  (line 25), then `/usr/bin/python3` when `/usr/bin/xcode-select -p` succeeds (lines 28-31). True,
  but the task names only the first two (finding 1).
- Tests: `test_realpath_root` at tests/test_scope.py:299-306, first assertion `{}` for the link path:
  true. test_backstop `above` at :296, test_cleanup `self.above` at :301 and the `~/CLAUDE.md`
  assertion at :317: true (line numbers off by one at most). `Wrapper.test_no_python_*` at
  tests/test_packaging.py:42 and :49, run with `env={"PATH": self.bin}` only: true.
- Linux stand-in: I ran `tests/test_backstop` and `tests/test_cleanup` on main with `TMPDIR` set to a
  symlink to a scratch folder. Exactly the 4 named tests fail (Rules.test_above_..., and the three
  NoBaseline tests), 63 run. `tempfile` keeps the link form (`abspath`, not `realpath`), so the
  stand-in reproduces the macOS path split. Scratch removed.

## Findings

1. **The wrapper switch must also skip `/usr/bin/python3` (change needed).** On a macOS runner the
   Command Line Tools are installed, so `/usr/bin/xcode-select -p` succeeds and `/usr/bin/python3` is
   found by absolute path; PATH does not hide it. A switch that skips only the Homebrew and
   `/usr/local` paths leaves both no-Python tests failing on CI. The task should say: the switch
   skips every fixed path of the Darwin branch, including the `/usr/bin/python3` fallback, so on a Mac with the
   switch set no Python is found. Investigation.md also names only the two
   paths, so the gap comes from there.

2. **Resolve the joined absolute path, not the raw input (change needed).** `os.path.realpath` on a
   relative path resolves against the hook process's working folder, not the payload's `cwd` (which
   the Bash `cd` tracking at scope.py:478 and enforce.py:398 moves). The task says "try
   `os.path.realpath(path)` (normalized the same way)", which can be read either way. Spell out the
   order: expanduser, `_clean`, join to `cwd or root`, then realpath on that absolute string, then
   `\` to `/`, then the same base loop. A relative path with a `cwd` in link form (cwd `/var/...`,
   root `/private/var/...`) is then also covered; add that as one of the new cases.

3. **The fallback does not wrongly pull in paths in the cases asked about.**
   - Link inside the project pointing outside (`proj/vendor -> /elsewhere`): the direct compare wins
     first, so it keeps `vendor/...` as today. Unchanged.
   - Path outside whose realpath lands inside (`/tmp/l -> proj`, or a single file symlinked into the
     project): now inside. That is the owner's reversal, and correct: the write lands on the project
     file.
   - `..`: the direct compare is lexical (`normpath`) and keeps priority; the fallback is physical.
     It only adds matches where the OS would really land inside the project. Applying realpath to the
     joined path before `normpath` is the more faithful order; either is acceptable, but say which.
   - Nonexistent path (a `Write` of a new file through the link): `realpath` resolves the existing
     prefix and keeps the rest, so it works. Add one new test that writes a not-yet-existing file
     through the link, since `Write` creating a file is the common case.
   - Windows-style input: `_clean` already maps `\` to `/`; a drive-letter path is not absolute on
     POSIX and is joined to `cwd`, as today. No new behaviour. The future Windows lane will touch the
     same function; the fallback should reuse the same normalisation so that lane changes one place.
   - Exotic: `/proc/self/cwd/...` now resolves through the hook's own working folder. Not worth
     guarding; noted only.

4. **Other callers change only in the intended direction; one is not named.** All seven callers get
   more matches, never fewer, because the fallback runs only where the answer was `None`. Bash
   (scope.py:300) and Glob/Grep (438, 441) will now show scoped rules for paths through a link, and
   enforce.py:457 counts Bash writes through a link as strikes. scope.py:481 (`say-once` with a
   redirect target) now records a write through the link as a write. None of these is covered by the
   new tests, which name only Read/Edit-style calls. Suggest one Bash case (`cat <link>/api/x` gives
   the rule context with root resolved), as investigation finding 1 already reproduced it. No caller
   relies on `None` as a safety property (the guard in guard.py resolves on its own).

5. **The test-only switch: low abuse risk, keep it, tighten it.** Setting it can only make the
   wrapper find no Python, which turns say-once off and prints "say-once is off: Python 3.9+ not
   found" at SessionStart, so it is not a silent bypass; a project could disable the plugin as easily
   by other means. Suggest: honour it only when it is exactly `1`, and keep the suggested name
   (`SAY_ONCE_TEST_ONLY_...` says what it is). On Linux the switch is a no-op, so the two tests cannot
   fail first locally (a fake `uname` printing Darwin does not help either, since the runner has none
   of the macOS paths). The audit must say the switch is proven only by the macOS CI column.

6. **Stand-in scope is right, with one note.** The stand-in reproduces the 4 backstop/cleanup
   failures (checked above) but not the scope gap: in the suite the root arrives in the same form as
   mkdtemp, so it matches. The new scope tests must build the resolved-root/link-path split
   themselves, as the task already says ("a symlinked parent folder"); they then fail on main on any
   platform, which is the fail-first needed. Running them under the stand-in adds nothing, harmless.

7. **The flip of `test_realpath_root` overlaps the first new test.** With root `self.proj` (already
   real on Linux) and a link path, the flipped assertion is exactly "resolved root plus link path gives
   the context". Fine to keep both, but the new tests should add what the flip does not: strikes to a
   block, a denied edit through the link, and the reverse combination.

8. **The recorded limit needs its line edited, by the planner.** `plan/hardening.md:18` says "Paths
   through other worktrees or symlinks never match". After this lane, symlinks match; other worktrees
   still do not (a separate checkout does not resolve into the root). The lane does not own that file,
   correctly; the planner should edit it when landing.

9. **Nothing beyond what is asked.** The owned scope (two functions, one wrapper lookup, four test
   files and one new file) matches the change; no root resolution, no data-dir change (investigation
   finding 9 is correctly left alone). The mutation (drop the fallback) and its predicted failures are
   adequate; the prediction should list the new tests plus the flipped `test_realpath_root` as the
   ones that must fail, and the 4 path-expectation tests as staying green.
