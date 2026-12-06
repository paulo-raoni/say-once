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
