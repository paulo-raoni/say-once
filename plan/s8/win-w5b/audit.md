# Audit: win-w5b (model: Sonnet 5.5)

Both causes read from the CI logs of run 47760200109 (windows-latest py3.10).

## 1. test_packaging.MakeSample (4 errors: test_makes_a_repo and 3 test_refusals subtests)
Cause: the test started `scripts/make-sample`, a `#!/bin/sh` file, directly; on Windows
`CreateProcess` answers WinError 193. Test-only. Fix: on Windows `run_it` runs it through Git Bash
(`support._git_bash()`), with `cwd` set to the test's temp folder (so a script that wrongly accepts a
path cannot write into the checkout).
Found on the way, a product bug a Windows user could hit: given a native path (`C:\x`) the script
answered "the parent folder does not exist" (shown with a bare bash call). Fix: the script maps a
drive-letter argument with `cygpath -u` when `cygpath` exists; POSIX path unchanged.

## 2. test_backstop.Rules.test_above_the_project_after_bash_context_then_one_block
Cause: the harness sets `HOME` for the hook, but Python's `expanduser("~")` on Windows reads
`USERPROFILE` first. On the runner the temp folder sits under the real profile, so the product
(correctly) shows the path from `~`, and the test expected the full path. The local loop hid it
because W5 puts both variables in the clone. Test-only. Fix: the harness also sets `USERPROFILE`.

## Evidence
- Windows (Python 3.13, Git Bash, PATH explicit, HOME inside the clone, no Claude files):
  test_refusals ok. test_makes_a_repo reaches `make`, which this machine lacks (CI has it); the
  MakeSample class is skipped here without make, so I ran the two tests with the skip lifted.
- Backstop with USERPROFILE = the real profile (as CI): fixed ok; mutation (the USERPROFILE line
  removed), predicted fail: fails; reverted.
- make-sample mutation (cygpath line removed), predicted: test_refusals stays green (the script
  refuses with 2 for another reason) and a real make fails. Result: refusals stayed green,
  confirmed; a direct run on `C:\...\app` returned rc 2 without the line and rc 0 with it, `.env`
  made. Reverted. So only test_makes_a_repo (CI, has make) pins the mapping; not run on Windows here.
- Gates: run_parallel 1359 tests 0 fail; SAY_ONCE_TEST_NO_GIT=1 0 fail; run-py39 0 fail; ./check all good.
- Cleanup: the Windows clone and every say-once-* folder in its temp are deleted and a listing finds none.

## Still failing (unchanged)
The 14 owner questions of win-w5 (for instance the 0o600 mode test) are untouched.
