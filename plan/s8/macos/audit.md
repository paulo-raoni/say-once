# Audit: S8 lane macos

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch fix/s8-macos from main eb0ab8c.

## Changes
- scope.relpath_of: direct compare first, then realpath of the joined absolute path (cwd or root), same bases. test_realpath_root flipped (owner's answer 2026-12-06); its second read now uses a second rule because the first rule was shown by the link read.
- backstop._shown: also shortens under realpath(HOME).
- bin/say-once: SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1 (exactly 1) skips the whole Darwin fixed-path branch, including /usr/bin/python3, falling to the PATH lookup; comment says test-only. The two no-Python tests set it.
- 4 path tests build expected paths from realpath; text stays exact.
- New tests/test_s8_macos_links.py (15 tests): relpath cases (new file, relative with link cwd, not resolved against process folder, link inside keeps name, outside link stays outside, link into project, reverse), hooks (Read, Write new file, Bash, reverse, relative), strikes to block and deny through the link, HOME behind a link.

## Evidence
- Fail-first on main: the 4 old tests fail under TMPDIR=symlink (path reason); new file 10 of 15 fail on main (the 5 others are negative or reverse cases that pass by design); Shown fails on main. All pass on the branch, also under the stand-in.
- Mutation: prediction in plan/s8/macos/mutation-prediction.md, written before. Dropping the realpath form: 9 new tests + test_realpath_root fail, 4 path tests, Shown, packaging stay green. As predicted. Reverted (diff shows the fallback present).
- Gates: suite 1146 tests 48 s, with SAY_ONCE_TEST_NO_GIT=1 46 s; claude plugin validate passes with warnings; ./check all good.

## Not verified
- The wrapper switch is a no-op on Linux; proven only by the macOS CI column. Real macOS run not done.
- Conflict noted: plan/hardening.md:18 still says symlinks never match; the planner edits it (not owned).

## Landing review

Reviewer: a fresh context that did not write the lane, Opus 5.5 (claude-opus-5-5). Diff read against
main eb0ab8c; commits 4e11f17 and c669b96.

### Findings
1. **The bypass is real on main and fixed on the branch.** Scratch project, root resolved, a
   blocked-by-strikes rule on `web/legacy/**`, the file named through a symlinked parent folder:
   on main the Read brings no context, no strike 2 is counted and the Edit through the link is
   allowed (no decision) while the real path is denied; on the branch the context shows, strike 2
   of 2 fires and the Edit through the link is denied, as the real path is.
2. **The scope attacks hold.** Link inside pointing outside keeps `vendor/x.py`, and the outside
   target's own files stay None. Outside link into the project counts as inside (owner's reversal).
   `..`: lexical inside stays as on main, `proj/../outside/...` and `<link>/proj/../outside/...` stay
   None, `<outside link>/../x` resolves physically to inside (only where the OS lands inside).
   Nonexistent deep path through the link is inside; a relative path is joined to the hook's cwd
   (link form works, an outside cwd stays None). A link loop inside or outside returns without error
   (in-project name, or None). Every case is equal to main or newly inside; none went from inside to
   None. Guard, backstop and written rules resolve on their own and are untouched; a protected
   CLAUDE.md edited through the folder link and through an outside file link gets the same answer on
   main and the branch. No refusal lost.
3. **Minor, not blocking: `realpath` is computed eagerly and can raise.** The tuple
   `(normpath(path), realpath(path))` resolves even when the direct compare would answer. On Python
   3.13+ (3.14 here) a path with a NUL character now raises ValueError from `relpath_of` (main
   returned a string or None); the module then fails open for that call. Two hook probes (Edit and
   Bash with a NUL path under a blocked glob) gave no decision on main either, and the OS cannot act
   on such a path, so no refusal was seen lost. Follow-up suggestion: resolve only when the direct
   compare misses, and treat OSError/ValueError as no match.
4. **Priority of the direct compare is unguarded, and it hides a hole that predates the lane.**
   Reviewer mutation (prediction in writing first): swap the two forms so realpath wins. Predicted 0
   failures; got 0 of 1146. The "keeps its own name" test uses a link pointing outside, where the
   order makes no difference. The order only matters for a link inside the project pointing inside,
   and there the direct-first answer keeps the alias name: with `proj/alias -> proj/web/legacy`, an
   Edit of `alias/page.html` under a blocked `web/legacy/**` rule is allowed on main and on the
   branch alike. Not a regression and outside this lane's task (which mandated direct-first); for
   the planner to decide whether scope should also match the resolved name.
5. **Test changes are sound.** The flipped `test_realpath_root` now asserts the link path gives the
   context (stricter); its second rule keeps the real-path assertion as strong as before (a rule is
   shown once, so a fresh rule is needed to see the real path match). The 4 path tests change only
   how the expected path is built; the asserted text stays exact.
6. **Wrapper switch is as asked.** Named test-only, commented, honoured only for exactly `1`, and it
   skips the whole Darwin fixed-path branch including `/usr/bin/python3`. A real user is affected
   only by setting it; on a Mac it then falls to the PATH lookup, which could find the
   `/usr/bin/python3` shim and, without the Command Line Tools, open the install dialog. Acceptable
   for a variable named TEST_ONLY. On Linux it is a no-op; the macOS CI column is its only proof.
   Style nit: tests/test_packaging.py:40 is 141 characters (no linter enforces a limit).
7. **Gates (run by me).** Suite 1146 OK, 48.3 s; `SAY_ONCE_TEST_NO_GIT=1` 1146 OK, 45.8 s;
   `tests/run-py39` 1146 OK; stand-in (TMPDIR a symlink): branch test_backstop, test_cleanup and the
   new file 78 OK; main the 4 named failures (plus one ERROR in `Noise.test_this_repos_own_claude_md`
   that comes from my archive copy lacking the repo's own CLAUDE.md, not from the path). `./check`
   all good; `git merge-tree` against origin/main eb0ab8c clean; no secret-shaped additions in the
   diff. Mutation reverted; `git status` clean before this entry.
8. **Not verified:** a real macOS run (CI column, the author's), and `plan/hardening.md:18` still
   needs the planner's edit.

### Verdict
**Land.** Findings 3 and 4 are follow-ups for the planner, not blockers.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5). Tests only; the scrubber and the plugin are unchanged.

- Cause: the plugin scrubs printed paths, and a random-looking temp folder name (macOS `/var/folders/xx/<32 chars>/T`) is redacted as `[secret]`. Expected paths now pass through the plugin's own scrubber: new helper `scrubbed()` in tests/support.py calls `secrets.scrub`, the call behind `backstop._shown` (with `max_len=120`) and `remember.say` (status lines). Used in test_backstop (above-the-project line), test_cleanup (`self.above`), test_s8_status (`Project root` and `Rules folder` lines, the latter also hit by the same cause). Assertions stay exact; nothing loosened or skipped.
- Status NoPython tests: the wrapper env now sets SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1.
- Stand-in: TMPDIR = `<scratch>/<symlink>/<32 lowercase+digit name>/T` (a link above a random-looking folder, as `/var/folders/..`). On the lane head, 5 tests failed: the 4 path tests and `Screen.test_the_whole_screen`. After the change all pass under the stand-in. The 2 status NoPython tests cannot fail on Linux (switch is a no-op there): proven only by the macOS CI column.
- Gates: suite 1146 OK 48 s; NO_GIT 1146 OK 46 s; run-py39 1146 OK; ./check all good; merge-tree clean.
- For the owner: whether a random-looking folder name inside a shown path should be redacted at all is a question for the owner; not changed.

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5), the same landing reviewer; diff 6fb9cc9..92b7021 (tests only:
tests/support.py, test_backstop, test_cleanup, test_s8_status, the audit).

### Findings
1. **The assertions are still exact, and the transformation is the one the plugin applies.**
   `scrubbed()` calls `secrets.scrub(text, [], max_len)`. The plugin runs the same function on
   these lines: `backstop._shown` (max_len 120) and then the dispatcher's scrub of every answer
   (main.py:99-119), and `remember.say` for the status lines. The only difference is the env-values
   argument (`[]` here, the project's .env values there); the test projects hold no .env value equal
   to a path, so the result is the same. The audit names `_shown` as "the call behind" the output.
   That is true, but not the only call: with `_shown`'s own scrub removed (scratch copy), the path is
   still redacted by the dispatcher, and the tests stay green. Both layers give the same text.
2. **Could it hide a real mismatch? Only inside the redacted span.** Everything the plugin decides
   (the `/private` prefix, realpath against link form, `~` shortening, the file name, " line 2") stays
   outside the redacted folder name and is still compared exactly. On a normal Linux path
   `scrubbed()` is the identity (checked: `/tmp/say-once-test-abc123/CLAUDE.md` unchanged). A wrong
   value inside the 32-character span would match, but the person sees only `[secret]` there anyway.
3. **The scrub step is load-bearing (my check).** With `scrubbed()` made the identity in a scratch
   copy, under the stand-in, exactly the 5 tests fail (the 4 path tests and
   `Screen.test_the_whole_screen`). Reverted in the scratch copy, which is deleted.
4. **Nothing skipped or loosened.** No skip, no removed assertion, no substring loosening; the two
   status NoPython tests only gain the test-only switch in their env, as the packaging tests did.
   Those two cannot fail on Linux (the switch does nothing there); the macOS CI run is their only
   proof.
5. **Stand-in with a random-looking folder.** TMPDIR = `<scratch>/link/k3j9x2m7q8w1z5v4b6n0c2l8p4r7t9y1/T`
   with `link` a symlink to a real folder. Before (6fb9cc9): the 4 path tests and
   `Screen.test_the_whole_screen` fail. After (92b7021): they pass. The 5 test_packaging errors seen
   in both runs come from my archive copy and the scratch TMPDIR (Files manifests, MakeSample, known
   from the task), not from this change; the full suite in the worktree passes.
6. **Gates (run by me).** Suite 1146 OK, 49.5 s; `./check` all good; `git merge-tree` against
   origin/main clean; no secret-shaped additions. Style nit: test_s8_status.py lines 102 and 174 are
   past 100 characters (no linter enforces it).
7. **For the owner (unchanged, as Revision 2 says):** whether a random-looking folder name inside a
   shown path should be redacted at all.

### Verdict
**Land**, subject to the macOS CI run the coordinator is doing.
