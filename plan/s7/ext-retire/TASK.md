# S7d extension "ext-retire": retire instructions that never matter

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

## Setup

- **Branch:** `feat/retire-unused`, in worktree `.worktrees/ext-retire`, made from main. This file
  is copied to the worktree root as `TASK.md`.
- **Audit:** `plan/s7/ext-retire/audit.md`, committed with the work. It records the model you ran
  on and the model of every live run.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/ext-retire-exec/`.
- **Parallel lanes:** `secrets-backstop` owns `guard.py`, `main.py`, `backstop.py` and
  `tests/test_store_redteam.py`. `readme` owns `README.md`.
- **Deadline:** this is a new feature. It must land before Sunday 6 Dec 23:00 CET (22:00 UTC).

## Why

The brief lists "Retire instructions that never matter" as an extension. It fits job 5, keeping the
instructions clean. A rule that never comes up costs context in every session where it is recalled,
and makes the rules that matter harder to see.

## What "never matters" means

A rule matters when the plugin **acts on it**. That means one of these:
- **scope:** a scoped rule is shown because the work touched its paths, commands or keywords
  (`scope._mark_shown`), or a first write is refused for it;
- **failures:** a failure lesson refuses a command, or a nudge names it;
- **enforce:** a strike is counted, or a block refuses;
- **expire:** the end of a rule is asked about.

Project-wide rules (no scope) are recalled at every SessionStart. Recall alone does not count as
mattering, but they cannot be judged by use either. Leave them out of retirement.

## Boundary

- Create `solution/lib/say_once/usage.py` and `tests/test_retire.py`.
- In each of `scope.py`, `failures.py`, `enforce.py` and `expire.py`, add one call at the point where
  the plugin acts on a rule. These are one-line changes; name each one in the audit.
- In `tidy.py`, add a report section and a SessionStart nudge.
- Name in the audit any other file you need, and why. Never edit the files the parallel lanes own.

## What to build

1. **A usage log.**
   - `usage.record(ctx, rule_id)` stores, per project, in the plugin data folder (`ctx.data_dir`,
     never in the project): each rule id, the date it was last acted on, and a count.
   - `usage.record_session(ctx)` counts SessionStarts, once per session id.
   - Write atomically, cap the file at 64 KiB by dropping the oldest ids, and do nothing without a
     data folder.
   - No rule text and no secrets go into it: only ids, dates and counts.
2. **What counts as unused.** An active scoped rule or failure lesson is unused when all of these
   hold:
   - it was saved at least 14 days ago;
   - at least 10 sessions have started in this project since it was saved;
   - the plugin has never acted on it, or not in the last 30 days and the last 10 sessions.

   Name these numbers as constants at the top of `usage.py`.
3. **Report it in `say-once tidy`.** Add a section, "Never came up", listing each unused rule: its
   id, its text (scrubbed and shortened), its age, and the sessions since it was last acted on.
   Under it, the command to retire it:
   `say-once forget <id> --why "never came up in N sessions"`. Retirement is the person's choice;
   the plugin never forgets a rule by itself.
4. **A nudge.** At SessionStart, add one context line, at most once every 7 days per project, when
   at least one rule is unused: "say-once: N rules never came up in the last M sessions; run
   `say-once tidy` and ask the person whether to retire them." Never in a session with no data
   folder.
5. **Data folder is per machine.** Say in `say-once tidy`'s section header that use is counted on
   this machine only.

## Gates

1. The fast suite, timed: the lane adds under 1.5 s.
2. The no-git run.
3. `tests/run-py39`.
4. `claude plugin validate solution`.
5. `./check`: only the README FAIL, or none, and the secret scan PASS.
6. A secret search over `git diff main...HEAD`.
7. Tests, each failing before the code exists:
   - a scoped rule never acted on over 10 sessions and 14 days is listed;
   - one acted on is not listed;
   - a project-wide rule is never listed;
   - a failure lesson that refused a command is not listed;
   - the nudge fires once in 7 days;
   - no data folder means nothing happens;
   - the log holds no rule text.
8. A mutation, with the prediction written first.
9. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
   afterwards.
10. **Visible result:** in a throwaway project, use the CLI and hook calls to save two scoped rules,
    run 10 SessionStarts with dates set back, and act on one rule. Then paste `say-once tidy`'s
    output into the audit. No live `claude -p` run is needed.

## Finish

- Conventional Commits, `feat(tidy): …`, with no attribution or trailer line.
- Push nothing.
- Clean tree, and `TASK.md` untouched.

---

## Revision 1: from the critique (`plan/s7/ext-retire/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins. Read the critique: each
finding has the file:line evidence.

1. **The report is the SessionStart nudge, not `say-once tidy` (finding 1).** The CLI has no data
   folder.
   - The SessionStart line itself lists the unused rules: id, scrubbed short text, and
     `say-once forget <id> --why "never came up in N sessions"`, at most 5.
   - `say-once tidy` keeps its current behaviour.
   - Do not export the data path through `CLAUDE_ENV_FILE`.
2. **Candidates are only rules that are not project-wide (finding 2).** A lesson saved with only
   `--fails` counts as project-wide and is never listed. Replace test 7.4 with two tests:
   - a fails-only lesson is never listed;
   - a scoped lesson that refused a command is not listed.
3. **Drop `expire.py` and `enforce.py` from the boundary (findings 3 and 4).** Rules in block mode,
   or with strikes, are never listed.
4. **Where to record (finding 5).** Record at `scope._mark_shown`'s call sites and at the failures
   refusal. Optionally also record where a lesson covers a failure. Nothing else.
5. **The usage log (findings 6 and 8).**
   - Record the session-start dates themselves, keyed by session id, skipping "unknown".
   - Store per rule the last date it was acted on, using the critique's proposed schema.
   - Name the file `usage.json`, and lock it like `state._locked`.
   - Over the cap, drop the ids of inactive rules first.
   - Tests use `ctx.now`.
6. **The nudge (finding 7).** Nudge only when the set of unused rules has changed since the last
   nudge. Add: "A rule for files that are rarely touched may still be worth keeping."
7. **Visible result (finding 10).** A short terminal script in the audit:
   - make a throwaway project and save two scoped rules, with `said_at` set back by hand;
   - run 10 SessionStart hook calls with distinct session ids;
   - act on one rule (a PreToolUse in its scope);
   - run the 11th SessionStart, whose output lists only the unused rule.

   Paste the output.
8. **Keep the added SessionStart cost under 20 ms** with 200 rules, and measure it.
