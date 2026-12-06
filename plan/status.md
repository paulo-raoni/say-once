# Status: Sunday 6 December, about 06:00 UTC (07:00 CET)

The feature freeze is Sunday 22:00 UTC (23:00 CET).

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

Plan PRs #31-34, #37 and #39 carry the plan records.

**State of main (fcc7719):** about 902 fast tests pass, in about 39 s, within the 60 s budget.
`./check` is all PASS, and `tests/run-py39` passes.

## Install, verified

The shell forms were run for real on 2.1.336 and 2.1.337, with an empty `CLAUDE_CONFIG_DIR` and no
sign-in. Both installed and showed the plugin enabled:
- `claude plugin marketplace add paulo-raoni/say-once`, then `claude plugin install say-once@say-once`;
- `claude plugin install say-once --marketplace paulo-raoni/say-once`.

The in-session `/plugin` forms are the owner's to test on Monday (`plan/look.md`, step 1). The repo
is public.

## Next, in order

1. The refactors S8 4b-4e, one PR each. They start with the shared helper module.
2. The status command (`say-once status`, `/say-once:status`). It starts only after 4b-4e have
   landed.
3. Investigate two end-to-end tests that fail on main itself: tidy's npm-to-pnpm switch fails on
   both models, and the merged-PR job fails on Sonnet (`plan/hardening.md`, "S8 perf review").
4. The second blind grading, on both models.
5. The README lane, which starts no later than 17:00 CET (16:00 UTC) today, in its own worktree,
   whatever is in flight: the pitch, badges, LICENSE, Mermaid diagram, before/after, the GIF spot, "Why
   Python", the jobs table, verified on / not verified, the ADR link, the install line, the
   first-use approval note, a readable top with a Troubleshooting section, the hook timings and
   the known limits. A fresh agent checks it against the code.

## Waiting for you (`plan/waiting-for-paulo.md`)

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
