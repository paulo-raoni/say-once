# S8 lane "macos": green on macOS, and close the link-path scope hole

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).
Sources: the owner's answer of 2026-12-06 (about 18:05 UTC), quoted: "macOS: fix now. Before the
fix, check one thing on the plugin side: 4 failures come from /var resolving to /private/var (same
for /tmp). Confirm the plugin itself never compares a resolved path with an unresolved one ... If it
does, that's a real macOS bug: fix it in the plugin with a test, not only in the tests." And: "The
no-Python tests: the test setting for the wrapper's search paths, nothing skipped. Name it clearly
as test-only and say so in a comment in the wrapper."

The investigation (`plan/s8/macos/investigation.md`, Opus, read-only; inlined below because a
worktree is a clean checkout) found that it does:
- `scope.relpath_of` (scope.py:152) compares the path with the root and the root's realpath, but
  never resolves the path. With the root already resolved (`/private/var/...`, what `getcwd()` gives
  on macOS) and a tool path through the link (`/var/...`), the path counts as outside the project:
  scoped rules are not shown, strikes are not counted (enforce.py:457, :504), and a blocked rule is
  bypassed (a blocked `print(` edit was allowed with the link path, denied with the real path).
- This was a recorded S2 limit (`plan/s2/TASK.md:191`, `plan/hardening.md:18`), asserted by
  `tests/test_scope.py:299-306` (`test_realpath_root`, a link path gives `{}`). The owner's answer
  above reverses it: a file path that reaches the project through a link counts as inside. Flipping
  that one assertion is therefore in scope and is not a weakening (it makes the check stricter).
- `backstop._shown` (backstop.py:456-466) shortens to `~` by comparing a resolved path with an
  unresolved `HOME`; with `HOME` behind a link it prints the full path (cosmetic; breaks
  tests/test_cleanup.py:317).
- Guard, anchors, written rules and the CLAUDE.md line guard behave the same in every form. The
  root is never resolved (main.py:41-56); leave that as is.
- The 4 failing tests (test_backstop.py:297; test_cleanup.py NoBaseline, 298-301 and 317) expect the
  mkdtemp path where the plugin correctly prints the resolved one.
- The 2 no-Python tests (test_packaging `Wrapper.test_no_python_session_start`,
  `test_no_python_everything_else_silent`) fail on macOS because the wrapper (bin/say-once:25) also
  tries `/opt/homebrew/bin/python3` and `/usr/local/bin/python3` and finds the runner's Python.

## Setup
- Branch `fix/s8-macos`, worktree `.worktrees/macos`, from main. Audit `plan/s8/macos/audit.md`,
  committed, model recorded. Never `git stash`.
- Owns: `solution/lib/say_once/scope.py` (`relpath_of` and `_bases` only),
  `solution/lib/say_once/backstop.py` (`_shown` only), `solution/bin/say-once` (the fixed-path
  lookup only), `tests/test_scope.py`, `tests/test_backstop.py`, `tests/test_cleanup.py`,
  `tests/test_packaging.py`, one new test file. Nothing else.

## Change
1. `relpath_of`: when the path is not under the root or its realpath, try `os.path.realpath(path)`
   (normalized the same way) against the same bases, and return that relative path. The direct
   compare keeps priority, so a link inside the project keeps its own name. Flip the first assertion
   of `test_realpath_root` and say why in the test (the owner's answer, dated).
   New tests, fail-first on main: resolved root + link file path gives the scoped rule's context;
   strikes are counted (two strikes become a block); a blocked rule denies the edit through the link
   path. And the reverse combination still works. Use a symlinked parent folder, as macOS's `/var`.
2. `backstop._shown`: also shorten when the path is under `realpath(HOME)`. A test with `HOME` as a
   link.
3. The 4 tests build their expected paths from `os.path.realpath(...)`. No assertion is loosened:
   the expected text stays exact.
4. The wrapper: one environment variable, test-only, named so (for example
   `SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1`), which skips the fixed macOS paths; a comment in the
   wrapper says it exists only for the test suite. The two no-Python tests set it. Nothing skipped.
5. A Linux stand-in for macOS: run the 4 failing tests (and the new ones) with `TMPDIR` pointing at a
   symlink to a real folder in your scratchpad: they must fail on main for the path reason and pass
   on the branch. Record both runs. (A whole-suite run with a scratch TMPDIR breaks
   `test_packaging.MakeSample`, which wants the Claude scratchpad; do not count that one.)

Mutation: prediction written to a file first, then drop the realpath fallback in `relpath_of`, run,
compare, revert.

## Gates
The suite (timed, budget 60 s), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate
solution`, `./check`, `git merge-tree` against `origin/main` clean. The real macOS proof is the CI
column, which the author runs after review. Conventional Commits (one for the plugin fix, one for the
tests and wrapper is fine), no attribution, clean tree, no push. Aim for 60 minutes.

---

## Revision 1 (author, after `plan/s8/macos/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/macos/critique.md` (main checkout,
read-only) in full; every finding's change applies. In particular:
- The test-only switch also skips `/usr/bin/python3` (bin/say-once lines 28-31): CI's Mac runners
  have the Command Line Tools, so that Python is found by full path whatever PATH says. Name the
  variable for what it does (it skips every fixed macOS path, keeping only PATH).
- The realpath fallback resolves the path only after it is joined to the hook's `cwd` (or root),
  never a relative path against the process's own folder.

---

## Revision 2: the fix round (author, after the macOS CI run; this section wins)

The lane was merged into `ci/s8-actions` and CI ran (run 47692022653, 2026-12-06 19:32 UTC). Ubuntu
3.9-3.13 are green. Every macOS version fails the same 7 of 1146 (log lines quoted, the random folder
name shortened to `<rnd>`):

1. The 4 path tests still fail, for a cause nobody predicted: the plugin's secret scrubber redacts the
   random macOS temp folder name. Expected `/private/var/folders/q2/<rnd>/T/say-once-test-.../CLAUDE.md
   line 2`, got `say-once: /private/var/folders/q2/[secret]/T/say-once-test-.../CLAUDE.md line 2 ...`.
   The `/private` part and the `~/CLAUDE.md` part are now right (your fix worked).
2. `test_s8_status.Screen.test_the_whole_screen` (test_s8_status.py:102): `Project root:
   /var/folders/q2/[secret]/T/say-once-test-.../proj` against the unredacted path. Same cause.
3. `test_s8_status.NoPython.test_other_calls_stay_silent` and `test_status_says_python_is_missing`:
   the wrapper found `/opt/homebrew/opt/python@3.15/bin/python3.15`. These status tests (PR #69) need
   the same test-only switch as the two packaging tests.

Fix, tests only, owning additionally `tests/test_s8_status.py` and `tests/support.py`:
- Keep exact assertions. Build each expected path the way the plugin shows it: the realpath, then
  passed through the plugin's own scrubber, the same call the hook uses for that output (find it;
  name it in the audit). Do not loosen to a substring of the tail, and do not skip.
- A Linux stand-in for this cause: make the symlinked TMPDIR target a folder whose name looks random
  enough to be scrubbed (for example a 32-character lowercase-and-digit name like macOS's), and show
  the 7 tests failing before your change and passing after.
- Set the test-only switch in the two status NoPython tests.
- Do not change the scrubber. Whether a random-looking folder name in a shown path should be redacted
  is a question for the owner; note it in the audit.
Run the gates again, append "## Fix round" to the audit, commit, do not push. This is the one fix
round. Aim for 30 minutes.
