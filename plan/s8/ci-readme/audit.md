# Audit: ci-readme

Executor model: Sonnet 5.5. Branch ci/s8-actions. README.md only.

## Claim table
| # | Changed claim | Checked against | Result |
|---|---|---|---|
| 1 | tests badge URL | workflow name `tests`, file tests.yml | matches |
| 2 | CI on Ubuntu and macOS, 3.9-3.13, fast suite | tests.yml matrix and run line | matches |
| 3 | every push to a PR and to main | tests.yml `on:` | matches |
| 4 | no live tests, SAY_ONCE_E2E never set | tests.yml step name | matches |
| 5 | Windows fails, informational | tests.yml continue-on-error; run 47692905297 (task fact) | matches task fact, not re-run |
| 6 | native Windows attempt on own branch | task text (owner answer) | not checkable in code |
| 7 | 1,146 tests, about 50 s | local run: 1146 tests, 48.6 s, OK (skipped=2) | matches |
| 8 | symlinked project path counts as inside | scope.relpath_of (realpath fallback) | matches |
| 9 | link inside project matched by own name | scope.relpath_of comment, direct compare first | matches |
| 10 | other-worktree paths never match | outside project root, unchanged | kept |
| 11 | macOS temp folder redacted as [secret] | task fact only, not traced in code | not independently verified |
| 12 | `~` shortening with HOME behind a link | not added to README | omitted |
| 13 | WSL2 is how it runs on Windows, live runs | prior README claims kept | kept |

Table size: 13 rows. Gates: ./check all PASS; fast suite OK. Nothing pushed; README.md the only change (plus this audit).

## Landing review

Reviewer: Opus 5.5 (`claude-opus-5-5`), a fresh context that did not write the lane. Reviewed commit
60398ac against the branch's code, `.github/workflows/tests.yml` and CI run 47692905297.

**Verdict: land.** No changed sentence claims more than the code or CI shows. Findings below are
non-blocking; one (6) is for the owner.

1. CI run 47692905297 ran on 488cd63. The commits after it (975e2a8, 609107f, 60398ac) touch only
   `plan/s8/macos/audit.md` and `README.md`, so its results hold for 60398ac. Run conclusion success;
   jobs: ubuntu-latest 3.10-3.13, ubuntu-24.04 3.9 and macos-latest 3.9-3.13 pass; windows-latest
   3.9-3.13 all fail, absorbed by `continue-on-error`. Matches the Python, OS and CI rows.
2. Test count: the CI logs say "Ran 1146 tests ... OK (skipped=2)" (checked on ubuntu-latest/3.13 and
   macos-latest/3.9). Matches "1,146". The "about 50 seconds" is the dev machine; CI took 61 s
   (ubuntu 3.13) and 170 s (macOS 3.9). The sentence does not say CI, so it is not wrong.
3. Triggers: `pull_request` (default types: opened, synchronize, reopened) plus `push` to main, plus
   `workflow_dispatch`. "Every push to a pull request and to main" is accurate. Step name and run line
   confirm the fast suite and that `SAY_ONCE_E2E` is never set.
4. Badge: workflow `name: tests`, file `tests.yml`, URL correct. Fetched now: `?branch=ci/s8-actions`
   renders "tests - passing"; `?branch=main` renders "tests - no status", because `tests.yml` is not
   on origin/main yet. Expected; it turns green with the first push to main after the merge.
5. Redaction traced (audit row 11 was not traced by the executor). `secrets.scrub` on
   `/private/var/folders/q2/p1t6rgxj5fj32g1dc7dmd49r0000gn/T/x/CLAUDE.md` returns
   `/private/var/folders/q2/[secret]/T/x/CLAUDE.md`, hit "high-entropy string". Path: the
   `_ENTROPIC` pass (`[A-Za-z0-9+/_=-]{24,}`), and because the run starts with `/` it is judged
   segment by segment (`_entropic_run`). A segment is redacted when it is 24 or more characters,
   holds a letter and a digit, is not kebab/snake plain words, has Shannon entropy of 3.5 bits or
   more (this one: 30 chars, 4.12), and is not a commit of this repository. So what goes is the
   per-user macOS `folders/<xx>/<30-char>` segment, not `T` or the temp leaf; a Linux
   `tempfile` folder (`/tmp/tmpk3j9x_q1`, 11 chars) is untouched; any such long random segment in
   any path, on any OS, is redacted. Shown paths go through it via `common.scrubbed`. The README
   wording "a random-looking folder name ... (such as a macOS temp folder)" is accurate.
6. For the owner: "a native attempt is in progress on its own branch" rests only on the owner's
   answer quoted in TASK.md. No such branch exists locally or on origin now. If the attempt has not
   started, "is planned on its own branch" would be exact.
7. Symlink limit: `scope.relpath_of` compares the normalised path first, then the realpath, so a
   link into the project counts as inside and a link inside the project keeps its own name.
   Matches the rewritten limit; no other README sentence still says symlinked paths never match.
8. Cosmetic: README line 47 now runs past the ~100-column wrap the rest of the file keeps.
9. `./check`: all PASS (plugin valid, README, worklog, no secrets).
- Revision 1: native Windows attempt reworded from in progress to planned, on its own branch, decision by Tuesday (claim 6 now matches plan/s8/windows/PLAN.md status in the task).
