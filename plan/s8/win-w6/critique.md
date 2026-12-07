# Critique of W6 (native Windows in the user docs)

Critic: a fresh context, Opus 5.5, 2026-12-07. Read on branch `feat/win-native` at 4e6446f
(worktree `.worktrees/win-native`): `solution/bin/say-once`, `solution/hooks/hooks.json`, ADR 0018,
`.github/workflows/tests.yml`, `tests/support.py`, `solution/lib/say_once/{main,state}.py`,
`solution/lib/say_once_run.py`, `plan/status.md` ("Decided while Paulo was away"),
`plan/waiting-for-paulo.md` (branch and main checkout), `plan/s8/windows/PLAN.md`, the README,
`docs/limits.md`, `docs/verified.md`, `./check`, and the latest Windows CI run (47763581422).

## Verdict: accept with changes

The facts about the wrapper are right. The facts about CI and the Windows-only limits are not
settled yet, the "W2 and W4 limits" pointer leads to the wrong lines, and the second gate does not
check what the task says it checks.

## Findings

1. **True as written: the interpreter lookup.** `bin/say-once` lines 25-74: under
   `MINGW*|MSYS*|CYGWIN*` the order is `py -3`, then `python`, then `python3`, each found with
   `command -v` on the PATH Git Bash sees. `python` and `python3` under a `WindowsApps` folder are
   skipped (the Store stubs); `py` is accepted anywhere. A too-old Python exits 87 and the next one
   is tried (`say_once_run.py` lines 11-19). Without any of them the hooks exit 0, and SessionStart
   tells Claude "say-once is off". The task's wording is accurate. The executor should cite these
   lines, and add one fact the task leaves out: Python has to be on the PATH that Git Bash sees.

2. **True as written: without Git Bash.** `hooks.json` and ADR 0018 match "every hook exits 0 and
   prints nothing, say-once is off". This was checked in real PowerShell, not inside Claude Code.
   The ADR also says there is no "say-once is off" line in this case, so it is silently off. Keep
   the "not yet seen inside Claude Code" clause that the README has today.

3. **Only half true: "the test suite on Windows in CI, through Git Bash".** `tests.yml` runs
   `python -B tests/run_parallel.py` in the runner's default shell, which is PowerShell on Windows,
   not Git Bash. It is the tests that start `bin/say-once` through Git Bash's `bash.exe`
   (`tests/support.py` lines 34-110; in CI they fail rather than skip when Git Bash is missing). The
   accurate sentence is "the fast suite runs on Windows in CI, and it starts the wrapper through Git
   Bash". The claim that the hooks run through Git Bash comes from the Claude Code docs
   (`plan/s8/windows/PLAN.md`), not from this repository, so the audit should cite it as such.

4. **The Windows CI column is not green.** Run 47763581422 is "success" only because of
   `continue-on-error`. Every Windows job failed. On py3.12: 1,389 tests, 10 failures, 1 error,
   61 skipped, in 6 modules: redact_b, backstop (key privacy), cleanup (mode 0600), hardening_1
   (link time), said_by (CR), and store_redteam (ctime). That run is on 16fe867. HEAD 4e6446f (the
   merge of main) has not been run yet. So nobody can verify "passes on Windows" today. The task
   says every claim is checked against CI, but it does not say what to write while CI is red. The
   change: the Verified sentence and `docs/verified.md` say "runs", never "passes", and Windows is
   not added to the "passes in CI on Ubuntu and macOS" list. Either this step waits until the owner
   has answered the parked Windows questions and a run on the final SHA is green (my
   recommendation: the branch cannot land before then anyway, so waiting costs nothing), or the
   task names the landing session's re-check of the Windows column before merge, plus who then
   changes "runs" to "passes".

5. **Wrong pointer: "Windows-only limits ... lines starting W2 and W4".** Neither is a limit. W2
   makes the too-old-Python skip work the same as on Linux and macOS. W4 applies redaction rule
   (a) to `\` paths. Both are features that now work alike on every system. The real Windows-only
   differences in the branch's code are these:
   - (a) Redaction (b) is off: `main.py` line 75 returns no data folder when `os.name == "nt"`, so
     a moved folder's path is still redacted.
   - (b) Mode bits: files are not made owner-only. Privacy rests on the profile's access lists.
   Both are parked owner questions in `plan/waiting-for-paulo.md` ("Redaction (b) on native
   Windows", "File permissions on native Windows"). Writing them into `docs/limits.md` now commits
   to the recommended answer before the owner gives it (O-05). The task should name them, and
   either wait for the answers (see finding 4) or state them as the branch's current behaviour,
   with the parked question cited. The main checkout's copy of `waiting-for-paulo.md` has three
   more parked Windows items (no ctime, link times, CR splits an argument). These are test-only and
   not user-visible, so the docs need no lines for them, but the task should say so.

6. **Missed by the grep in item 4.** `docs/storage.md` lines 53 and 63 say files are "mode 0600".
   That is untrue on Windows, and `grep -i "windows\|fcntl"` does not find it. Add `0600` to the
   grep, or name `docs/storage.md`. Also name `docs/limits.md` line 220 ("Needs: macOS or Linux (it
   uses `fcntl`)") and README line 44 ("Built for macOS and Linux"). The fcntl claim is now false:
   `state.py` lines 19-22 and 75-88 take the `msvcrt` path on Windows.

7. **Missing: `CLAUDE_CODE_GIT_BASH_PATH`.** One troubleshooting line is worth adding: Git
   installed somewhere other than the usual place is found through Claude Code's own setting. Cite
   it as Claude Code's documented variable (`PLAN.md`); the wrapper does not read it. Leave the WSL
   `bash.exe` pick out of the README: it comes from community reports that are not verified, and
   the wrapper's behaviour under WSL bash with a `C:/` plugin root was never run. At most it gets
   one "not verified" cell in `docs/verified.md`.

8. **The second gate is not real.** "Docs tests check links and wording" is false: no test reads
   `README.md`, `docs/limits.md` or `docs/verified.md`, and `./check` only checks that the README
   exists and is not the brief. Both gates pass whatever the text says. Replace or add:
   - (a) a grep of the user docs that finds no `fcntl` and no "Windows ... not supported";
   - (b) a check that every relative link and `#anchor` in the changed lines resolves;
   - (c) the per-sentence file:line table in the audit, which is the real check, reviewed against
     the code.
   Keep `./check` (it runs `claude plugin validate`, which is not a session).

9. **Not beyond the step's need.** Scope is tight: docs only, no `plan/look.md`, ADRs left alone.
   One thing to state outright: the README's test count ("1,171 tests") is stale (now 1,389), but
   fixing it is outside this step unless the Verified sentence is rewritten anyway.
