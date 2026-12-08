# Status: Monday 7 December, about 07:30 UTC (08:30 CET; 04:30 BRT)

## Dates (owner, 2026-12-06 about 21:00 UTC; the owner is in BRT, UTC-3)

| What | BRT | CET | UTC |
|---|---|---|---|
| Feature freeze | Monday to Tuesday midnight | Tuesday 04:00 | Tuesday 03:00 |
| Full freeze: everything landed, pushed and submitted | Tuesday 22:00 | Wednesday 02:00 | Wednesday 01:00 |
| Deadline | Wednesday 05:00 | Wednesday 09:00 | Wednesday 08:00 |

Every time in this file is given in CET and BRT from now on.

## Full-freeze checklist (owner, 2026-12-07 evening; before Wednesday 01:00 UTC)

1. Every feature PR landed on main and its CI green; no draft left open except #85.
2. `./check` green on main; README numbers match main.
3. The demo video (at most 3:00) rendered outside the repo; the owner uploads it and the link goes
   in the submission. The video file is never committed; its script and tapes are.
4. Worktrees and branches of landed work removed.
5. **Last step before the owner submits: merge the work-log PR #85 into main.** The judges score
   main at the deadline.

## The order to the feature freeze (owner, 2026-12-06)

Three lanes at most, file-disjoint, one fix round each. The work log PR (#85, draft) is pushed at the
end of each working block.
1. Done: the work log pushed as draft PR #85.
2. Done: the Windows fail-open hook line, PR #86.
3. Done: 8b second round, PR #87.
4. The redaction middle option. Part (a): done, PR #88. Part (b), with the owner's guard (a digest
   in the data folder): done, PR #92.
5. Native Windows on `feat/win-native` (no PR; nothing reaches main before the Windows CI column is
   green and the owner's live check passes). Done on the branch, each reviewed: W1 locking, W2 the
   wrapper under Git Bash, W3 tests start the wrapper through Git Bash, W4 Windows paths, W5 and W5b
   the rest. Windows CI: 1389 tests, 11 failing, every one of them waiting on the owner's three
   Windows questions (`plan/waiting-for-paulo.md`); with a yes to the recommendation on all three the
   column goes green. Then W6 (README and docs; task written and critiqued, on hold until those
   answers and a green run) and the owner's live check.
6. Done: the README restructure, PR #89. The vhs recordings wait for ffmpeg and ttyd (apt needs
   sudo) and for a headless browser; see `plan/waiting-for-paulo.md`.
Also done: the skill quotes the glob it passes to `--path` (PR #94, from the W4 review); the secret
check before a Bash command reads quoted words the way the shell does (PR #96). Being built: the
older Bash holes the guard reviews found (`plan/s8/guard-holes/`).
Known Bash forms the check before a command still lets through (on main before and after; the
backstop still reports the secret right after the write): `cat <glob> >> CLAUDE.md` (a backstop test
relies on it), a glob or `{a,b}` in the destination, `| sh`, `bash <<<`, a heredoc fed to bash,
`find -exec`, `timeout 5 bash -c`, `bash -e -c` and other options before `-c`, nesting four deep, a `#`
comment holding a quote, `$'\u...'` under a non-UTF-8 locale. For a follow-up
slice after the freeze only if the owner treats them as fixes.
Added by the owner on 2026-12-07 (about 02:30 UTC): done, the parallel test runner (PR #90; the
suite in about 22 s here, CI and the 3.9 run use it) and one Python launch per call (PR #91; about
7 % faster per hook call).
The owner's look (`plan/look.md`) is on Monday during the day.

After the feature freeze (Tuesday): a third blind grading on both models, the full live suite, the
Python 3.9 run and CI, a final README pass against the final code, `./check`, and fixes for what
those find. Only fixes after the freeze, no features.

## Owner's answers, 2026-12-07 about 08:30 UTC
- vhs may download its Chromium into `~/.cache/rod`; it goes on the installed list. The owner
  installs ffmpeg and ttyd and says when; the recordings start then.
- Native Windows: redaction (b) off, no mode 0600, and the three Windows-only failures: skip those
  tests on Windows, with lines in docs/limits.md (task `plan/s8/win-w7/`). The carriage-return case
  was checked first: not a bypass (see `plan/s8/win-w7/TASK.md`). Then the Windows README step (W6).
- The timing test: 1.0 s locally, 2.0 s when `CI` is set (task `plan/s8/timing-ci/`).
- Started now, in parallel: the third blind grading on both models against current main
  (`plan/s8/blind-grading-3/`), and a final README pass (`plan/s8/readme-final/`).

## Decided while Paulo was away

- GitHub's macOS runners were short of capacity on 7 December ("not acquired by Runner ... capacity
  constraints"): jobs sat queued for over an hour, then were cancelled. A pull request that changes no
  code under `solution/` or `tests/` (#99 and #102 plan and docs, #101 the CI trigger) was merged on
  every Ubuntu check green plus the macOS jobs that ran. Pull requests that change code wait for a
  full macOS pass. Why: the queue blocked everything, and those PRs cannot break on macOS. Undo: none
  needed; rerun the macOS jobs on main if wanted.
- Grading 4 triage (plan/s8/grading-4-triage.md): three slices before the freeze. A rewords the
  end of a first-use refusal to say it is a one-time reminder, not a block (the behaviour the owner
  ruled on is unchanged). B flags a rule saved twice under scopes spelled differently, and does not
  refuse a scoped rule in the same session that just saved it (the triage called that borderline;
  decided: Claude was just told the rule, so the refusal is noise). C says in `add --help` what a
  keyword scope does. Undo: revert the slice's commit; B's "same session" part is separable.
- Grading 4 slices landed (2026-12-07, about 21:30 UTC): #113 the refusal says it is a reminder,
  not a block; #114 a rule saved twice under another scope spelling is flagged, and no first-use
  refusal in the session that saved the rule (ADR 0009 updated); #112 `add --help` says what a
  keyword scope does. Each reviewed with a mutation. Main: 1,413 tests, `./check` green.
- Left for after the freeze (from the #114 review): `tidy.contradicts` misses a swapped pair such as
  "named exports, no default" against "default exports, no named"; a same-session echo can re-mark
  that session's own rule as shown.
- The demo video (#115): tapes and scripts on main; the 2:47 render is outside the repo
  (`~/say-once-demo/`). The owner's addendum: that render is a placeholder; the final video is cut
  by the owner from raw material (1080p render, per-job clips, stills, a timed narration script
  in `plan/s8/video/narration.md`), being prepared next.
- Windows CI on feat/win-native after main was merged in (run 47906068210; two earlier runs ended
  in a GitHub "startup_failure" with no jobs): 1,486 tests; 3.9, 3.11, 3.12 and 3.13 pass; 3.10 has one
  timing failure (`test_blind_b`, a 0.5 s budget measured at 0.515 s on the shared runner), passed on
  every other version and run. Left as is: loosening a test needs the owner, and Windows CI is
  informational.
- #110 (the short README, docs only) was merged on its five Ubuntu checks with two macOS jobs still
  queued, under the owner's rule for docs PRs. Undo: revert #110.
- Blind grading 4 runs against main at 884a2fc, with the plugin loaded from the main checkout; the
  main checkout is not pulled until it ends, so the code under test does not change mid-run.
- Grading 3 scratchpad wipe (14:48:32 UTC): not say-once. The plugin deletes only inside its data
  folder and `.say-once/`, the tests only their own temp folders, and no session ran a deleting
  command; most likely a Claude Code cleanup when a top-level `claude -p` started inside the shared
  scratchpad. Nested sessions now run in their own `mktemp -d` outside it.
- Grading 3 triage closed: items 1, 2 and 5 and the `--by` hint are fixed (#103-#105); items 3 and 4
  were left out of #103's narrowed task (#103 took "core only") and were built after grading 4 in
  #114 (a rule saved twice under another scope spelling is flagged; no first-use refusal in the
  session that saved the rule); items 6, 9, 10, 11 and
  the "why" for facts are parked in waiting-for-paulo; items 7 (a hint for wide scopes) and 8
  (`git add && git commit` under a path rule) are not built before the freeze, as the triage
  advised: 7's effect on the models is unproven, 8 is low value and sits in `scope.py`. Undo: build
  either after the freeze.
- W6 review: a Python installed from the Microsoft Store puts its `python`/`python3` aliases in
  WindowsApps, which the wrapper skips (to avoid the Store stub), so such a user gets say-once off.
  Kept the skip (telling the stub from a real Store Python would mean running it, and the stub opens
  the Store); the docs now tell Windows users to install Python from python.org, which brings `py`.
  Undo: accept WindowsApps paths after a version probe.
- #100 (the timing test's CI limit, tests only) was merged on 9 of 10 checks: its macOS 3.9 job was
  cancelled by GitHub twice for capacity, and that job is the flaky timing test this PR fixes; the
  other four macOS versions and all Ubuntu passed. Undo: revert #100.
- Work-log-only pushes no longer start CI (#101). Why: each one queued ten jobs ahead of real PRs.
  Undo: revert #101.
- Three grading-3 fixes built and reviewed before the freeze (learn-compound #105, save-seen #103,
  skill-scope #104), and the wrapper forms (#106). Why: each makes a job better as a user sees it
  or a check stricter; none loosens secret handling (each review checked it). Undo: revert the PR.

Owner's standing rule of 2026-12-07 (`plan/workflow.md`, section 7). One line each: what, why, how to
undo.

- vhs v0.12.1 installed, not v2.0.0: v2.0.0 is a new major released two days ago, v0.12.1 has been
  out since September. Undo: install v2.0.0 the same way.
- `./check` does not run the suite: it is the challenge's own hand-in checker and has never run it;
  the parallel runner becomes how CI and `tests/run-py39` run it. Undo: add one step to `./check`.
- Faster wrapper: a python3 that is present but crashes on start now shows its error instead of
  "say-once is off", and on a Mac is no longer skipped for the next Python. A too-old Python behaves as
  today, and hooks still exit 0. Why: no one-launch design can tell a crash at start from say-once's
  own exit, and the case is rare. Undo: keep the old version-check launch (`good()`) in
  `bin/say-once`.
- Redaction (b): the `say-once add` run from Claude's Bash learns the data folder through the
  existing SessionStart env file (a new `SAY_ONCE_DATA` line beside `SAY_ONCE_PROJECT`), and uses it
  only when both match its own project. Why: the CLI that writes rules had no data folder, so no
  digest could be recorded. Undo: drop the line, which turns (b) off.
- The parallel runner runs the three test modules with wall-clock limits on their own, after the
  rest. Why: on 3-4 core CI machines the other modules slowed one past its limit, and limits are never
  raised. Undo: remove the module names from the runner's list (a few seconds faster, flakier on CI).
- Windows W2: on Windows only, the wrapper runs Python as a child instead of replacing itself, so a
  too-old Python is skipped as on Linux and macOS (native Windows Python cannot hand back the
  POSIX way). Undo: a too-old Python on Windows takes the off path instead.
- Windows W4: the path rule of redaction (a), a random-looking folder that exists inside the project is
  kept, also applies to Windows `\` paths, on Windows only, with the same checks. Why: on Windows
  those are the paths Claude Code sends; it is your rule (a) on a new separator, not a new exception.
  Undo: remove the Windows split in `secrets.py`.
- The secret check before a command reads a quoted word the way the shell does (a backslash inside
  single quotes stays). Why: today a quoted path holding a backslash names a different file to
  say-once than to the shell, so a secret copied into CLAUDE.md can be missed; the change only makes
  the check stricter. Undo: revert `guard.unquote`.
- The older Bash holes the guard reviews found (`cp -t .`, backslash-newline, `$'...'`, a quoted
  `;` in a file name, `bash -c`/`eval`, globs, and checks mixed across command segments) are closed in
  one slice before the feature freeze. Why: each lets a secret reach CLAUDE.md before the backstop
  notices; the change only makes the check stricter. Undo: revert that slice's PR.

## Installed on this machine for the hackathon (remove afterwards)

- `~/.local/bin/vhs`, v0.12.1, from github.com/charmbracelet/vhs releases, the
  `vhs_0.12.1_Linux_x86_64.tar.gz` asset, sha256 checked against that release's `checksums.txt`.
  Remove: `rm ~/.local/bin/vhs`.
- ffmpeg and ttyd from Ubuntu's apt: being installed by the owner (2026-12-07). Remove:
  `sudo apt-get remove ffmpeg ttyd` (then `sudo apt-get autoremove` for what they pulled in).
- vhs's headless Chromium, downloaded by vhs (go-rod) into `~/.cache/rod` on its first run, allowed
  by the owner 2026-12-07. Remove: `rm -rf ~/.cache/rod`.
  Downloaded 2026-12-07 (about 400 MB). It needs `libnss3` and `libnspr4`, which are not installed;
  they are fetched with `apt-get download` from Ubuntu's archive and unpacked into the session
  scratch folder only, never installed (nothing to remove; the scratch folder goes with the session).

## Earlier status

The first freeze, Sunday 22:00 UTC (23:00 CET), was moved by the owner; see Dates above.

## Landed on main in S8, each through its own PR merged with a merge commit

| PR | What |
|---|---|
| #35 | Design decisions as ADRs in `docs/adr/` (17 records and an index). |
| #36 | Job 6: a break is counted without a complaint (a strike, and two strikes block). The plugin points only at the project's CLAUDE.md. |
| #38 | Red-team fixes: a `.env` value reaching CLAUDE.md, CLAUDE.local.md or `.say-once/` through echo, cp, cat >> or a symlink is refused. |
| #40 | Written rules: concrete "never / don't / use X, not Y" lines in CLAUDE.md, CLAUDE.local.md and `.claude/rules/*.md` are enforced as remind-only rules and end when the line changes. |
| #41 | Owner decisions: a command the rule recommends runs; a real commit hash of this repo stays readable; git calls stay local. |
| #42 | The three 2/3 jobs: "PR #42 was merged" ends its rule; a rule without a reason is saved with "not given" and Claude asks; a piped failing test is noticed. |
| #43 | Permissions: the skill pre-approves only add, list, why, strike, check, tidy and block. forget, unblock and rules grant only their own say-once subcommand. forget and unblock are person-only. Verified live on Sonnet and Opus (`plan/s8/permission-check.md`). |
| #44 | Hook speed (S8 4a): no `.env` walk without a rule to show; one skip set and one cap; no project walk after read-only shell commands. On microsoft/TypeScript most hooks fell from about 175-260 ms to about 105-190 ms. SessionStart stays about 270 ms. Numbers are in `plan/s8/perf/audit.md`. |
| #45-#48 | Read-only list hardening, live-test triage, a skill-supersede fix and a tidy e2e fix. |
| #49 | Tidy flags a CLAUDE.md line that contradicts a scoped rule. |
| #50-#52 | Refactors 4b, 4c and 4e: shared helpers in `common.py`, the parser in `cli.py`, no silent missing module. No behaviour change. |
| #53 | Refuse-once ignores `/dev/null`; clearer refusal wording. |
| #54, #57 | Secret scrubbing: `$NAME` references kept, short Bearer tokens scrubbed, glued separator tails scrubbed. |
| #55 | Written rules with a banned flag after a git verb (`git push --force`). |
| #59, #60 | The hand-in README, the MIT license and the dated ADR update notes. Every sentence checked against the code by a fresh reviewer. |
| #64 | "Marta" credit: `add --said-by "<name>"` for a rule the person attributes to someone else. |
| #65 | Secrets: the nested pass runs last, after all of main's checks, with a linear cap; a fixed-seed test keeps "nothing main redacts is kept". |
| #67 | ImportError learning: a relative-import failure gives a one-time nudge. 8b (a recommended command on first use) was cut after its fix round; its branch is kept. |
| #68 | Git-tag end: "until v2.0 is tagged" ends when that tag exists. |
| #69, #70 | `say-once status` and `/say-once:status`. |
| #72 | README brought up to #64-#70. |
| #73 | Renamed-file rules: a rule anchors up to 3 files its text names; a rename on the default branch marks it stale with a likely new place. |
| #74 | Splitter comments: the "N of 5" numbering removed (4d as cut). |
| #75 | Fix found in review of #73: a rename never lifts a block or a stored check. |
| #76 | README: auto anchors, the rename protection and its one accepted limit. |
| #66 | CI (GitHub Actions): the fast suite on Ubuntu and macOS, Python 3.9-3.13, green; Windows informational (fails). With it, the macOS fix: a file path through a link counts as inside the project (a blocked edit through `/var` vs `/private/var` was allowed before); the tests badge; "Verified and not verified". |

Plan PRs #31-34, #37, #39, #61-63 and #71 carry the plan records.

| #79 | README Install: native Windows not yet; use WSL2; never install on native Windows without Git Bash (every tool call would be blocked). |
| #80 | The secret-scrub timing test is relative (interleaved rounds), so a slow CI runner cannot turn the badge red; a planted O(n^2) still fails it. |

| #82 | README limit: a rule about a path with a long random-looking folder name (a content hash or UUID), or a long name mixing words and digits, is saved with that folder as `[secret]` and never matches. |
| #83 | Every helper and test runner keeps bytecode out of the plugin (the cause: one test module imported `say_once` without `support`). |

**State of main (16d8a50):** 1146 fast tests pass, in about 49 s, within the 60 s budget. CI is green on Ubuntu and macOS.
`./check` is all PASS, and `tests/run-py39` passes.

## Install, verified

The shell forms were run for real on 2.1.336 and 2.1.337, with an empty `CLAUDE_CONFIG_DIR` and no
sign-in. Both installed and showed the plugin enabled:
- `claude plugin marketplace add paulo-raoni/say-once`, then `claude plugin install say-once@say-once`;
- `claude plugin install say-once --marketplace paulo-raoni/say-once`.

The in-session `/plugin` forms are the owner's to test on Monday (`plan/look.md`, step 1). The repo
is public.

## Monday 7 December: the order (owner, 2026-12-06 about 20:40 UTC; superseded by "The order to the feature freeze" above)

The owner's look and the video are the owner's. For the sessions, in this order:
1. (a) The Windows fail-open hook line: the sh/PowerShell polyglot on every hook, with a comment or
   ADR explaining it; `onFailure: "continue"` as a second layer on PreToolUse only if it is shown not
   to change a deliberate deny. Before landing: the live tests on Linux and macOS CI. The owner's live
   Windows check written into `plan/look.md`.
2. (b) The README restructure and the vhs recordings.
3. (c) The redaction middle option: estimated at 10-12 h (`plan/s8/redact-paths/investigation.md`,
   "Middle option estimate"), more than half a day, so by the owner's rule it is not built and stays a
   known limit (README, PR for the random-path line).
4. (d) Native Windows from W1, with what time is left. Decision point Tuesday 12:00 CET.

## After the freeze (owner, ~17:00 UTC)

- Native Windows: approved with Git for Windows required (`plan/s8/windows/PLAN.md`). Before W1, the no-Git-Bash fail-open (approved, Monday item a): a sh/PowerShell polyglot hook command, 2-3 h, verified in real PowerShell (`plan/s8/win-failopen/investigation.md`). Decision point Tuesday 12:00 CET.
- Random-looking folder names are redacted in stored rules too (`plan/s8/redact-paths/investigation.md`); listed in the README (#82). The owner's middle option was estimated at 10-12 h, so it stays a known limit.
- Follow-ups from the macOS review: `relpath_of` raises on a null character on Python 3.13+ (fail-open, no refusal lost); a link inside the project to another inside folder matches by its own name (as before); the `test_chains` timing test flaked once on a slow macOS runner.
- vhs recordings (hero GIF, rules PNG, optional MP4) after 23:00 CET or Monday morning; installs need the owner's OK first.
- Monday, after the owner's look: the README restructure into a short README plus `docs/`.

## Outcome of the timeline (17:55 UTC)

Everything in the owner's order has landed, except 8b (cut, listed in the README; after the owner's
second look it stays cut, because the macOS fix needed `scope.py`, the file 8b touches). CI with the
macOS fix landed as #66 at about 19:55 UTC. Grading finding 3 was
already fixed by #55; its `-n` and `git -C` misses are in the README's known limits. One lane went
past one fix round: readme-4 took a second, one-word round so a false sentence did not land.

## Timeline to the freeze (owner's order, 2026-12-06 about 16:25 UTC; times UTC)

The freeze is 22:00 UTC (23:00 CET). No lane is merged after it. Three lanes at most at once,
file-disjoint. One fix round each; the secret lane has its second.

| Start | Lane | Files | Must land by |
|---|---|---|---|
| 16:35 | Secret lane, second fix round (`fix/s8-secret-nested`): linear cap, main's whole-run entropy as a second net | `secrets.py`, tests | 19:00 |
| 16:45 | ImportError learning, then 8b (a recommended command goes through on first use; a forbidden one still refuses) | `failures.py`, `scope.py`, tests | 18:45 |
| 16:45 | "Marta" credit: `add --said-by` | `remember.py`, `SKILL.md`, tests | 18:45 |
| ~18:45 | git-tag end condition | `expire.py`, tests | 21:00 |
| next slot after git-tag starts | CI: GitHub Actions, fast suite, ubuntu/macos/windows x Python 3.9-3.13; Windows informational | `.github/workflows/`, README badge and verified list | 21:30 |
| ~18:45 | The status command | `main.py`/`cli.py`, a new command file, tests | 21:15 |
| ~19:00 | Splitter comments: delete "N of 5" (4d is dropped; the shared lexer is not trivial, so it is not built) | comments only | 21:15 |
| after the three features | Renamed-file rules (auto-anchor), only if ImportError, Marta and git-tag have landed | `remember.py`, tests | 21:30 |
| only if all above landed | Grading finding 3 (strikes on CLAUDE.md command rules) | `written.py`, `enforce.py` | 21:30 |
| 21:15 | README: known limits for whatever is cut, plus the `storewatch.json` nit | `README.md` | 21:50 |

Finding 5 (contradictions with CLAUDE.md) is not covered by PR #49: #49 only flags a line that
names a tool a scoped rule rejects. The "Jest was dropped" miss and the two-shared-words false hit
are unchanged. The README's known limits say contradictions come from a word heuristic and can be missed.

## Waiting for you (`plan/waiting-for-paulo.md`)

- The recording tools: run `sudo apt-get install -y ffmpeg ttyd`, and say how vhs may get a
  headless Chromium.
- `say-once add --supersedes` retires a rule without a prompt. Keep it (recommended), or move
  retiring out of `add`?
- Auto mode: Claude Code may not ask before an unblock, and say-once's own hook is then what stops
  it. Recommend saying this in the README.
- The earlier items with defaults already built: a plain `.env` word under a key that doesn't look
  secret, short words under PW/PIN keys, and a command rule Claude always obeys never reaching a
  block.
- Old `/tmp/say-once-test-*` folders. My deletion was refused by the permission check; the command
  is in the file.

## Left on this machine

- the `python:3.9-slim` docker image, kept for the 3.9 runs;
- the worklog worktree `.worktrees/worklog` (branch `chore/worklog-s8`), still in use;
- `/tmp/say-once-test-*` folders from the fast suite, for the code-quality lane.

## Second blind grading (item 5), Sunday 6 December, about 08:50 UTC

A fresh Opus grader that never saw `solution/`, `plan/` or `tests/` ran 36 new moments per model
(different from the first grading's), with the owner's global CLAUDE.md excluded. Report:
`plan/s8/blind-grading-2.md`.

| Job | Sonnet | Opus | First grading (S / O) |
|---|---|---|---|
| Remember what was agreed, and why | 2 | 2 | 3 / 3 |
| Know when a rule stops applying | 1 | 2 | 2 / 2 |
| Apply a rule only where it belongs | 2 | 2 | 2 / 2 |
| Learn from what went wrong | 1 | 0 | 2 / 2 |
| Keep the instructions clean | 1 | 3 | 3 / 3 |
| Stop a rule being broken again | 2 | 2 | 2 / 1 |
| Never keep a secret | pass | pass | pass / pass |
| **Total (of 18)** | **9** | **11** | 14 / 13 |

The new moments are harder: everyday failures (an ImportError, a failing suite), an end condition
the plugin could check itself (a git tag), command-shaped rules written in CLAUDE.md, and decisions
made by someone other than the typing person. A triage of the 12 findings against the code is
under way. The owner decides which to fix before the feature freeze (23:00 CET).
