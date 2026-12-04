# S7 lane "cleanup": plain code for a judge who reads every entry, and two output fixes

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

## Setup

- **Branch:** `refactor/plain-code`, in worktree `.worktrees/cleanup`, made from main **after**
  ext-retire has landed. This file is copied to the worktree root as `TASK.md`.
- **Audit:** `plan/s7/cleanup/audit.md`, committed with the work. It records the model you ran on.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/cleanup-exec/`.
- **Sources:**
  - section B of the judge's read, plus A2 and A4 (`plan/s7/judges-read.md`);
  - the cleanup items in `plan/hardening.md`, the rows headed "judge's read" and
    "secrets-backstop fix-round review".

  If they are not in your worktree, read them read-only from `/home/raoni/projects/say-once/plan/`.
- **The only other lane in flight:** `readme`, which owns `README.md`.

## The rule of this lane

**Behaviour does not change, except items 1, 2 and 3.** Everything else is a refactor:
- every existing test passes unchanged;
- no test is loosened;
- the suite's results before and after are identical apart from new tests.

This is past the new-feature freeze, so nothing new is built.

## Boundary

- Any file under `solution/lib/say_once/` and `solution/bin/`.
- New tests in `tests/test_cleanup.py`.
- No other test file, no SKILL.md or commands, and no README.

## What to do

**Behaviour fixes:**
1. **A2.** Scrub every line the plugin outputs once, in `main.build_output` (or the one place all
   context and reasons pass through), with the project's `.env` values. Then "every line the plugin
   prints goes through the scrubber" is true.
   - Test: the judge's case, a symlinked `.say-once` with a token-shaped `why`, reaching
     SessionStart.
2. **A4.** Run every git call through one helper that sets `GIT_OPTIONAL_LOCKS=0` and a timeout. Name
   the timeouts as constants.
3. **The backstop gap.** With no session baseline (the plugin turned on mid-session), do not record
   hits above the project as known; the next SessionStart then reports them once.
   - Test: a write above the project in a session with no SessionStart, then SessionStart.

**Refactor**, ranked by what a judge notices first:

4. **One copy of each helper.**
   - The atomic write: one function, used by store and state.
   - `_who`: one function, one output format. If the two current formats both reach output, keep
     the one rule files store, and name the change in the audit.
   - `_scrubbed` and `_answer`: one each, in a shared module.
   - `WRITE_TOOLS` and the read-only command lists: one definition each.
   - `_applies`: imported normally, not through importlib, unless there is an import cycle. Name it.
5. **`.env` values loaded once per hook process.** Memoize `load_env_values(root)` per process, so
   each hook reads `.env` files once, not once per module.
6. **Dead code, removed:**
   - `learn` in `SAVE_WORDS`;
   - the always-true `FILE_TOOLS == TEXT_TOOLS` check;
   - scope's unread `REFUSED` key, if it is truly never read;
   - the Windows reparse-point code, if it cannot run on the supported systems (macOS and Linux).
   Prove each one is unused with a grep in the audit.
7. **Comments that lie, fixed:** the `is_save_command` docstring, the `watch` docstring (ctime), and
   the two that disagree about `expire.applies`.
8. **Plan codes out of comments.** Replace "S4's", "Job 2", "R3" and the like with plain words that
   say what the code does. A reader without `plan/` must understand each comment.
9. **Named numbers.** Give each unexplained number a named constant with a one-line comment: sizes,
   timeouts, entropy and length thresholds, slice lengths.
10. **Dense regexes explained.** Give `_STORE_ONE_LINER`, `_ONE_LINER`, `_ENV_REF`, `_VERSION`,
    `_CUES` and `_PROSE` a comment saying what each matches, with one example. Use `re.VERBOSE`
    where it helps. Merge the two one-liner regexes if they mean the same thing. Read `_PROSE` by
    group name, not number.
11. **Clever and/or precedence:** write out `secrets.py:112` and `:246` (or wherever they now are)
    with explicit parentheses or an if.
12. **Shell splitters: do not merge them in this lane.** Behaviour would change. Instead:
    - list them in the audit, with how they differ;
    - add one comment at each saying why it differs, or that it should not.

**Out of scope:** splitting long functions (`store.watch`, `cmd_add`). Do it only where a
helper falls out of items 4 to 11 naturally.

## Gates

1. The suite before (on main) and after: the same test names pass, plus the new ones. Timed: the
   lane must not make the suite slower.
2. The no-git run.
3. `tests/run-py39`.
4. `claude plugin validate solution`.
5. `./check`.
6. A secret search over `git diff main...HEAD`.
7. A mutation on item 1, with the prediction written first.
8. Behaviour check: run the hook-level red-team suites (`tests/test_secrets_redteam.py`,
   `tests/test_store_redteam.py`, `tests/test_backstop.py`) before and after, and diff their
   outputs.
9. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
   afterwards.
10. The diff stat: say in the audit how many lines the lane removed and added.

## Finish

- One commit per numbered item or per small group: `fix(output): …`, `refactor(…): …`. No attribution
  or trailer line.
- Push nothing.
- Clean tree, and `TASK.md` untouched.
