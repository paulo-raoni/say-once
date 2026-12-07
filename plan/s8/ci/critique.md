# Critique of plan/s8/ci/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only on the repo
apart from this file. Date: 2026-12-06.

## Verdict: accept with changes

The workflow is small and its security shape is right. One thing has to change before dispatch: the
task says the first run should hold "no surprise", but four tests will fail on macos-latest, and the
task does not say so. Two smaller claims in the task are also wrong: the git identity step and the
bash shell line.

## What I checked, and how

- I read `tests/support.py`, `tests/test_packaging.py`, `tests/run-py39`, `scripts/make-sample`,
  `solution/bin/say-once`, `solution/lib/say_once/gitrun.py`, and every test that runs git, make, sh
  or a wall-clock limit.
- I ran the exact command (`PYTHONDONTWRITEBYTECODE=1 python3 -B -m unittest discover -s tests`)
  locally on Linux/WSL2 with Python 3.14.4: 1055 tests, OK, 1 skipped
  (`test_written_rules.Strikes.test_without_git_the_lines_say_no_date`, "the no-git run only"),
  48.6 s.
- I ran it again with `TMPDIR` pointing at a symlink to a real folder. This reproduces how macOS
  works: `TMPDIR` is `/var/folders/...` and `/var` is a symlink to `/private/var`. 5 tests failed
  (see finding 1).
- I did not run anything on macOS, Windows or GitHub, and I did not check the setup-python version
  manifests over the network.

## Findings

1. **Four tests will fail on macos-latest (critical).** All four check a path that is reported "above
   the project". The hook prints the resolved path (`/private/var/...`), but each test expects the
   path as it was built from `tempfile.mkdtemp()` (`/var/folders/...`).
   - `tests/test_backstop.py:295` `Rules.test_above_the_project_after_bash_context_then_one_block`
   - `tests/test_cleanup.py:324` `NoBaseline.test_a_bash_call_without_a_baseline_does_not_record_what_is_above`
   - `tests/test_cleanup.py:330` `NoBaseline.test_an_edit_above_the_project_without_a_baseline_is_not_recorded`
   - `tests/test_cleanup.py:336` `NoBaseline.test_the_stop_hook_without_a_baseline_does_not_record_what_is_above`

   Evidence: the assertion at `tests/test_cleanup.py:316` (`self.above + " line 2"`, with
   `self.above` built at :301 from `self.tmp`) failed with the symlinked `TMPDIR`. The hook output named
   `.../real/say-once-test-.../CLAUDE.md line 2`, and the test expected `.../link/...`. When `HOME`
   sits under a symlink, the `~/CLAUDE.md line 2` check at :317 is also at risk, because the hook
   resolves the home folder too.

   The same run also failed `tests/test_packaging.py:126` `MakeSample.test_makes_a_repo`. That failure
   came from my test setup, not from macOS: my symlink lived under a `claude-1000/.../scratchpad` path,
   and `scripts/make-sample` refuses such paths on purpose. On a runner, `TMPDIR` does not match that
   pattern, so I do not expect this failure there.

   Change wanted: the task should say that macOS is expected to go red on these four tests on the
   first run. The executor lists them in the audit as "expected to fail: path resolved through the
   /var -> /private/var symlink". Under the owner's queue item 1 ("any macOS failure goes to the
   owner"), they go to the owner as one cause. Whether the code or the test is wrong is the owner's
   call, and it is not decided here. The task's "do not change the test" stays. The executor should
   also reproduce the failure locally with a symlinked `TMPDIR` that sits outside any path matching
   `*/claude*/*scratchpad*`, so the audit's claim comes from a run and not from my word.

2. **On macOS, the matrix Python does not run the CLI or the hooks.** `solution/bin/say-once` (the
   `uname -s = Darwin` branch) looks only at `/opt/homebrew/bin/python3`, `/usr/local/bin/python3`,
   and then `/usr/bin/python3` behind `xcode-select -p`. It never reads `PATH`, so it ignores what
   setup-python installed. Most tests start `BIN` as a subprocess (`support.ProjectCase.cli`/`hook`),
   so on macOS those tests run on whatever Python the image ships, in all five Python-version cells.
   Only the in-process tests use the matrix version. On ubuntu, the wrapper takes `command -v python3`
   from `PATH`, and setup-python puts its own version first, so the versions do line up there. I
   could not verify which `python3` the macos-latest image has at `/opt/homebrew/bin`. Change wanted:
   the task tells the executor to add a step on macOS that prints which Python the wrapper picks, for
   example `sh solution/bin/say-once --version` or a one-line probe of the same three paths. It also
   tells the README step that comes later not to claim "macOS x Python 3.9-3.13" for the CLI.

3. **The git identity step is unnecessary.** I checked every test that makes a commit:
   - `test_expire.ExpireCase.git` (:51-57) passes `-c user.name/user.email`, and `test_blind_b` and
     `test_hardening_1` inherit it.
   - `test_cli.py:184` sets `GIT_AUTHOR_*`/`GIT_COMMITTER_*`.
   - `test_blind_a.py:323`, `test_written_rules.py:72` and `test_s8_decisions.py:269` pass `-c`.
   - `test_s8_job6.py:244` sets a local config.
   - `test_packaging.MakeSample` passes env, and `scripts/make-sample` falls back to `-c`.

   Also, `support.clean_env` sets `GIT_CONFIG_GLOBAL=os.devnull`, so subprocess tests never read a
   global config at all. Some in-process code reads `git config user.name` through `os.environ`, so a
   global identity could only leak a name into a test that expects none. Change wanted: tell the
   executor not to add the `git config --global` step, and give the reason above.

4. **Full history is not needed.** No test runs git against the repo itself: every git call works on
   a temp repo. The only file the suite reads from the repo is `CLAUDE.md`
   (`tests/test_backstop.py:377`), which a shallow checkout includes. Change wanted: state that the
   default `fetch-depth: 1` is enough, so the executor does not have to decide it again.

5. **The shell line contradicts itself.** "Bash is the shell on ubuntu and macOS; on Windows use the
   default" can only be done with `defaults.run.shell`, which applies to every OS, or with a
   per-step expression. Bash is already the default `run` shell on ubuntu and macOS runners. Change
   wanted: "set no `shell:`; the defaults are bash on ubuntu/macOS and pwsh on Windows".

6. **Two wall-clock limits may be flaky on hosted runners.**
   - `tests/test_hardening_3.py:289-298`: the guard must finish in under 0.5 s / 1.0 s.
   - `tests/test_s8_redteam.py:596-608`: a project of 500 folders must finish in under 0.5 s.

   Both run in-process and pass locally, but shared macOS runners are slow and noisy. Change wanted:
   the audit names both as possible flakes. If one fails, the run's result goes to the owner, and the
   limits are not loosened (C-67).

7. **Python availability on runners is not verified (reported, not guessed).**
   - Without network access, I cannot confirm that setup-python still serves 3.9 for macos-latest
     (arm64). Python 3.9 reached end of life in October 2025, and early arm64 images lacked some
     3.9 builds.
   - I also cannot confirm which image macos-latest points to in December 2026.

   The task's "leave it in, the first run tells us" is the right handling. Change wanted: the
   executor writes `python-version: ${{ matrix.python }}` with the versions quoted as strings, so
   "3.10" is not read as 3.1. The task already quotes them, but the executor should keep it that way.

8. **The e2e note can be stated more precisely.** `tests/e2e/` has no `__init__.py`, so
   `discover -s tests` never collects it. The only path into it is `tests/test_s8_job6.py:491`, which
   loads an e2e module by file path for its helpers. "Never set SAY_ONCE_E2E" is still right. The
   audit can say that the e2e folder is not discovered at all.

9. **Windows will fail almost everywhere, as intended.**
   - `solution/lib/say_once/state.py:11` imports `fcntl`, which does not exist on Windows.
   - Every `subprocess.run([BIN, ...])` starts a `#!/bin/sh` file directly, which Windows cannot do.
   - `tests/test_packaging.py:32` symlinks `dirname`/`uname`.

   Expect import errors and OSErrors across most modules. This is consistent with "informational, no
   workarounds". Change wanted: none, except that the audit groups the Windows failures by these
   causes so the owner gets queue item 2's material directly.

10. **Security is sound, with two optional hardenings.**
    - `permissions: contents: read`, no secrets, and only the first-party actions.
    - `pull_request` (not `pull_request_target`) gives runs from forks a read-only token and no
      secrets.
    - Optional: `concurrency: { group: tests-${{ github.ref }}, cancel-in-progress: true }`, so a
      second push cancels the first run's 15 jobs.
    - Optional: pin both actions by commit SHA. Leave this to the author, since the task chose major
      tags on purpose.

11. **The local gate's timing.** The suite takes about 50 s here. The 15-minute job timeout is ample.
    The task should accept any local `python3`, and the audit records the version used, because the
    local Python here is 3.14, which is not in the matrix.
