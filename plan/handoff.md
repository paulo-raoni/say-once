# Handoff (planning and landing session)

Resume from this file alone. Where it and the repo disagree, the repo wins. Written 2026-12-05,
about 07:10 UTC, before the session is cleared.

## What is on main

- **main is `0f3d868`,** the merge of PR #29. Everything landed through PRs #1-#29, each a GitHub
  pull request merged with a merge commit. None was squashed, rebased or force-pushed.
- **The plugin is in `solution/`:**
  - Python 3.9 stdlib behind `solution/bin/say-once`;
  - the modules are in `solution/lib/say_once/`, and the skill is in
    `solution/skills/say-once/SKILL.md`.
- **What each PR delivered:** see `plan/status.md`.
  - S1-S6 cover the six jobs.
  - fix1 closed a secret leak in CLI output.
  - S7 was proving and hardening:
    - #11 e2e on the owner's models;
    - #12-#13 and #16, the secret red-team fixes and the backstop;
    - #14-#15, the blind-grading fixes;
    - #17 extension 1, retire unused rules;
    - #19 and #27, the README;
    - #20, plain code and a central output scrub;
    - #22 extension 2, a code check behind a rule;
    - #23, #24 and #26, hardening rounds 1-3.
  - PRs #18, #21, #25, #28 and #29 are plan, work-log and check records.
- **Health:** 653 fast tests pass, in about 29 s (`python3 -B -m unittest discover -s tests`). The
  no-git run and `tests/run-py39` (docker) pass, and `./check` is all good.

## In flight

Nothing. There is no worktree besides the main checkout, no lane branch, no running agent and no
`claude -p` process. The scratchpad is empty.

## Freezes and calendar

- **New features freeze** Sunday 6 Dec, 23:00 CET (22:00 UTC).
- **Everything freezes** Tuesday 8 Dec, 23:00 CET (22:00 UTC). Fixes may land until then.
- **Extensions:** two have landed, retire unused and the code check. A third was decided against
  (see `plan/slices.md`).
- The calendar is in `plan/slices.md`, under "Calendar (CET)".

## The owner's model pattern

This is recorded in `plan/slices.md`, "Models", and in this session's memory.
- **Subagents:**
  - executors run on Sonnet;
  - planning, critique, review, grading and the red team run on Opus;
  - set `model` explicitly on every subagent, and record the model in every audit.
- **End-to-end runs** (`SAY_ONCE_E2E=1`, `tests/e2e/`): haiku for the quick smoke only, every
  proving run on Sonnet, and the final pass of each scenario also on Opus. Never call a scenario
  proven on haiku alone.

## Standing orders (the owner's message of 2026-12-04, about 20:05 UTC)

- **While the owner is away:**
  - keep working;
  - park questions in `plan/waiting-for-paulo.md`, and never end a turn to ask.
- **Landing a lane** on a fresh reviewer's "land":
  1. push the branch;
  2. `gh pr create --repo paulo-raoni/say-once`;
  3. `gh pr merge --merge`;
  4. fast-forward main;
  5. delete the worktree and both branches.
- **Lanes:**
  - at most 3 at a time;
  - each TASK.md is critiqued by a fresh subagent first, unless it is one file, uses no outside
    tool, and claims nothing about code outside it;
  - one fix round after review, then more only for a regression or a known-shape secret getting
    through.
- **Decisions:** take reversible ones that have a recommendation, and record them in
  `plan/slices.md`, "Decided while Paulo was away".
- **What waits for the owner:**
  - weakening the secret guard;
  - deleting what isn't ours;
  - posting outside this repo;
  - spending money;
  - reversing a recorded decision.
- **When stopping:** `plan/status.md` and cleanup.

## Decisions

- **The owner's recorded decisions:** `plan/slices.md`, "Owner decisions (2026-12-04)", plus the
  S7 and "Models" sections. Among them:
  - `.say-once/` and `plan/` are committed;
  - refuse once, narrowly;
  - a Stop backstop at most once per turn;
  - the `.env` value rules;
  - one fix round;
  - merge commits only;
  - `./check` never fails because of the work.
- **Taken alone while the owner was away:** `plan/slices.md`, "Decided while Paulo was away", each
  with its reason. The ones worth the owner's look:
  - **Extra review rounds** beyond the one-round rule for cleanup, hardening-2 and hardening-3, for
    a regression or a secret path. Hardening-2 needed ten rounds before it moved from deny patterns
    to an allow-list.
  - **H2** landed by swapping two glob forms in one backstop test, keeping every assertion.
  - **The hint line after `add`** (extension 2).
  - **No third extension.**
  - **A store `find`** may only read. One that runs a program must stand alone, or name it by a
    `/bin` path.

## Open items for the owner

`plan/waiting-for-paulo.md` holds eight items. Each has a default that is already built, and none
blocks.
1. Commit hashes in rule text are redacted (recommended: keep).
2. A secret found in CLAUDE.md stops Claude once per turn, not every time.
3. A plain word in a failure lesson is accepted as a known limit.
4. When Claude copies a secret into CLAUDE.md, the plugin never edits CLAUDE.md itself
   (recommended: keep).
5. The hint line after `say-once add`: keep, reword or drop.
6. A rule that names a command: should the exact command it recommends stop being refused once?
   This would reverse "refuse once".
7. The fast suite takes about 29 s against the 10 s budget: raise the budget, or speed it up.
8. Readers of the store found through PATH: require `/bin` paths (this changes two tests), or keep
   it as a known limit (current).

Also waiting: the owner's own level-3 look at the plugin through `./try-plugin <folder>`.

## The hardening list

`plan/hardening.md` is one table, one row per source, newest at the bottom. All open items exist
on main as well. The README's known-limits paragraph names the classes a judge might ask about.
- **Store guard classes:**
  - `eval`, `source` and `bash -c` with built strings;
  - wrappers: `timeout`, `!`, `coproc`;
  - brace groups and bash 5.3's `${ cmd; }`;
  - globs such as `.say-once*`;
  - programs planted where PATH reaches;
  - a script written and run in one command.
- **Smaller items:**
  - H6 fallbacks: a fresh clone, or a same-second merge;
  - placeholder punctuation leftovers;
  - `--token env:X)`;
  - whether a PreToolUse hook timeout lets a command through.
- **The lesson from hardening-2:** design a shell guard as an allow-list or a structural rule from
  round one, and name the out-of-scope classes in the task. Deny patterns never finish.

## Where every plan file lives

- `plan/plan.md`: the design.
- `plan/critique.md`: its critique.
- `plan/workflow.md`: the lane workflow.
- `plan/testing.md`: the testing policy, including e2e models.
- `plan/slices.md`: the slices, owner decisions, calendar, models, and "Decided while Paulo was
  away".
- `plan/status.md`: the latest status report for the owner.
- `plan/waiting-for-paulo.md`: the owner's open questions.
- `plan/hardening.md`: the open hardening list.
- `plan/handoff.md`: this file.
- `plan/s1` … `plan/s6` and `plan/fix1`: each slice's `TASK.md`, `critique.md` and `audit.md`.
  Each audit's review sections are appended at its end.
- `plan/s7/`:
  - `blind-grading.md` (S7a), `red-team.md` (S7b) and `judges-read.md` (S7c), the visible proving
    results;
  - `blind-critique.md` and `secrets-critique.md`, critiques shared by several lanes;
  - one folder per lane, each with `TASK.md`, `critique.md` (where one was written) and `audit.md`
    holding every review:
    - `e2e-models`, `secrets-store`, `secrets-instr`, `secrets-backstop`;
    - `blind-a`, `blind-b`;
    - `readme`, `readme-3`;
    - `cleanup`;
    - `ext-retire`, `ext-2`;
    - `hardening-1`, `hardening-2`, `hardening-3`.
- **Work log:** `.worklog/`, one file per reply, named `<UTC time>-<words>.md`. Never edit an earlier
  entry.

## Process reminders

- **Task files:** each lane's spec is `plan/<lane>/TASK.md`, copied to the worktree root as `TASK.md`
  (gitignored). Revisions are appended, and the newest wins.
- **Worktrees:** `.worktrees/<lane>` on a branch with a kind prefix (`fix/`, `feat/`, `docs/`,
  `refactor/`).
- **Executors:**
  - read TASK.md and commit on their lane;
  - never push;
  - never use `git stash`;
  - keep scratch files in `/tmp/claude-1000/s/<id>/scratchpad/<lane>-exec/`.
- **Fix rounds:** sent with SendMessage to the same executor and reviewer, after the revision is
  appended and copied in.
- **Reviewers:** a fresh Opus context appends `## Landing review` to the lane's audit, runs its own
  predicted mutation, and judges against a verdict rule that names the out-of-scope classes.
- **Commits:** no AI attribution in any commit or PR. This overrides the harness's attribution
  reminder.
- **Secret scan:** every plan file and work-log entry must pass it. Describe secret shapes in words,
  never as a literal header or token.
