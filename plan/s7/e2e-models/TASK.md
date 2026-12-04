# S7 lane "e2e-models": end-to-end runs on the owner's models

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part, and report it as blocked.

## Setup

- **Branch:** `test/e2e-models`, in the worktree `.worktrees/e2e-models`, made from main. This file
  is copied to the worktree root as `TASK.md`, which is gitignored.
- **Audit:** `plan/s7/e2e-models/audit.md`, committed with the work. The audit records the model you
  ran on, and the model of every e2e run.
- **Forbidden:** `git stash`.
- **Scratch files:** only in `/tmp/claude-1000/s/822785692779/scratchpad/e2e-models-exec/`. Delete it
  at the end.
- **Other agents:** a blind grader and a red team run `claude -p` at the same time in their own
  projects. Never touch their folders.

## Goal

The owner's model policy (`plan/testing.md`, "Models for end-to-end runs"):
- haiku is a quick smoke only;
- every proving run uses Sonnet;
- the final pass of each scenario also runs on Opus.

So far, every e2e scenario has only ever been run on haiku.

## Boundary

Edit only these files:
- `tests/e2e/test_s1_remember.py`
- `tests/e2e/test_s2_scope.py`
- `tests/e2e/test_s3_failures.py`
- `tests/e2e/test_s4_enforce.py`
- `tests/e2e/test_s5_expire.py`
- `tests/e2e/test_s6_tidy.py`

Create only `tests/e2e/_harness.py` (shared helpers) and the audit. No plugin code changes. If a
Sonnet run fails because of the plugin, record it as a finding with its evidence. Do not fix it.

## What to build

1. **Model from the environment.**
   - Every scenario reads its model from `SAY_ONCE_E2E_MODEL`, defaulting to `sonnet`, instead of the
     hard-coded `haiku`.
   - Each scenario writes the model it used into its log line.
   - Update the docstrings that say `claude -p --model haiku`.
2. **One shared harness, with targeted cleanup.**
   - Move the common code into `tests/e2e/_harness.py`: making the sample, running `claude -p` with
     try-plugin's flags, reading transcripts, and cleanup. Make each scenario use it.
   - S1's helper currently deletes every folder that appeared under `~/.claude/projects` during its
     run, and the whole `.inline` data dir if it did not exist before. That can delete folders it did
     not create. The harness deletes only:
     - the scenario's own sample folder (`~/say-once-e2e-<slice>-<pid>`);
     - its transcript folder (the sample path with every `/` and `.` turned into `-`);
     - its data folder `~/.claude/plugins/data/say-once-inline/<first 16 hex of sha256 of the
       project root>`, computed the way `solution/lib/say_once/main.py` computes it.

     Check each name before deleting. Never delete the `say-once-inline` folder itself.
   - Each scenario may still keep its own assertions and prompts.
3. **Each scenario's checks hold on every model.**
   - Where a check depends on haiku's habits, keep the intent and make the check model-neutral.
     Examples: an exact phrasing, or a fallback prompt that was only needed because haiku took a
     shortcut.
   - Never loosen what is proven. The plugin outcome checked on disk stays checked: rule files,
     statuses, CLAUDE.md content, refusals in the transcript.
   - Name every check you changed, and why, in the audit.

## Runs

- **Sonnet:** run each scenario file once, one file at a time:
  `SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_sN_…`.
  - Record pass or fail, the time, and short quotes.
  - When a run fails, record whether the cause is the plugin, the scenario's check, or the model's
    choice. Fix only the scenario's checks, within item 3, and rerun that file once.
- **Opus:** after all six pass on Sonnet, or are recorded as plugin findings, run each file once
  with `SAY_ONCE_E2E_MODEL=opus`, as the final pass. Record the results the same way.
- **S4:** record whether the block refusal is seen live on Sonnet or Opus. On haiku it was never
  seen, because haiku obeyed the rule and never tried the edit.

## Gates

1. The fast suite, timed (`python3 -B -m unittest discover -s tests`). The e2e files skip without
   `SAY_ONCE_E2E=1`.
2. The run without git.
3. `tests/run-py39`.
4. `./check`: only the README FAIL, and the secret scan passes.
5. A secret search over `git diff main...HEAD`.
6. After all runs, these must match what was there before your first run:
   - the listings of `~/.claude/projects` and `~/.claude/plugins/data/say-once-inline`, apart from
     other agents' folders that you can tell are not yours;
   - no leftover sample folder;
   - no `claude -p` process of yours.

## Finish

- Commits follow Conventional Commits, with a body that says why. No attribution or trailer line.
- Push nothing. Leave a clean tree, with `TASK.md` untouched.
- The audit holds findings, not listings. It records the results table: scenario × model, pass or
  fail, cause.

---

## Revision 2: from the critique (`plan/s7/e2e-models/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

1. **Which repo practice applies (finding 12).** This repo commits audits under `plan/` by the
   owner's recorded decision (`plan/slices.md`, owner decisions). That overrides the global "audits
   never enter history" rule for this repo. Commit the audit and do not block on it. The model policy
   is on main in `plan/testing.md`.
2. **The data folder (finding 2).**
   - Compute the root the way `main.project_root` and `build_ctx` do (`main.py:60-83`): the sample's
     absolute path, walked up to the first folder holding `.say-once/` or `.git`. Hash it with
     sha256 and keep the first 16 hex characters.
   - After the first `claude -p` call of each scenario, assert that both the data folder and the
     transcript folder exist. A wrong name must fail loudly, not miss silently.
3. **Transcript folder name (finding 3).** Turn every character of the path that is not a letter or
   digit (`[^A-Za-z0-9]`) into `-`.
4. **Safe deletion as code (finding 4).** The harness deletes a path only if all of these hold:
   - it equals a path computed in `setUp`;
   - its parent is the expected parent;
   - it is not a symlink;
   - it did not exist at `setUp`.

   Register the cleanup with `addCleanup` before `make-sample` runs.
5. **S1 reads only its own data (finding 5).** S1's scan for the token covers only its own data
   folder.
6. **One config folder rule (finding 6):** `CLAUDE_CONFIG_DIR` if set, else `~/.claude`, for every
   scenario.
7. **What "model-neutral" may change (finding 7). This replaces item 3's latitude.**
   - Frozen:
     - the person's statements;
     - every check on disk (rule files, statuses, CLAUDE.md content, refusals in the transcript);
     - each scenario's tool list;
     - each scenario's output format.
   - A check on the model's own wording may be replaced only by an equally specific check on the
     plugin's own `say-once:` output, and that new check must be seen failing once first.
   - No new fallbacks. Report the main path on its own. For S4, report whether the slash command
     alone worked. Never change a prompt to provoke an edit.
8. **Stale passes (finding 8).**
   - Every run records the commit it ran on.
   - If a file's checks change after a pass on one model, rerun that model's pass or mark it stale.
   - A second failure of a file after its one rerun stops that file: record it and move on.
9. **Order (finding 9).**
   1. One haiku smoke of the harness, on a single file.
   2. Sonnet, file by file.
   3. Opus, only on the files that passed on Sonnet. Skip files recorded as plugin findings.

   If a model is unavailable, stop. Never substitute another model.
10. **The model that actually ran (finding 10).**
    - `SAY_ONCE_E2E_MODEL` accepts only `haiku`, `sonnet` or `opus`; refuse anything else.
    - Each scenario logs the resolved model ID, taken from the stream's `init` event or `modelUsage`,
      not the alias. S1 gains a log line.
11. **Gate 6, made positive (finding 13).** After all runs:
    - none of the paths you computed remain;
    - no `~/say-once-e2e-*-<your pid>` remains;
    - no `claude -p` process of yours remains.

    Report any other difference in the listings, and never delete it.
12. **Smaller points (finding 14).**
    - Scenarios import the harness with
      `sys.path.insert(0, os.path.dirname(__file__)); import _harness`. It must run on Python 3.9.
    - Add an explicit check that all six files skip without `SAY_ONCE_E2E=1`:
      `python3 -B -m unittest tests.e2e.test_s1_remember …` shows `skipped`.
    - `--allowedTools` and the output format are harness parameters, per scenario, unchanged in
      value.
    - In S4, look for the refusal where `test_s4_enforce.py:101` looks for it now.
    - Create the scratch folder if it is missing.
