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

---

## Revision 1: from the critique (`plan/s7/cleanup/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins. ext-retire has landed, so
branch from current main. Read the critique: each finding has file:line evidence.

**Boundary.** Any file under `solution/lib/say_once/` and `solution/bin/`, named one by one in the
audit, and new tests in `tests/test_cleanup.py`. No other test file may change.

**Do, in this order. Never cut these:**
1. **Item 5 first: `.env` values cached per hook run (finding 3).** Clear the cache at the start of
   every dispatch, so `test_backstop.py`'s in-process `.env` edits still pass.
2. **Item 1, the central scrub (findings 1, 2 and 10).**
   - Reword `remember.PROTOCOL` so it scrubs to itself (use ";"). Add a test that every module-level
     string the plugin outputs scrubs to itself.
   - `build_output` gets an optional root. Scrub each answer before joining and before `_cap`, and
     keep the per-module scrubs.
   - Route the CLI's output through one scrubbing `_say`; the three copies become one.
   - **The tidy leak:** `tidy.Quoter` must scrub before it cuts. Test it with the critique's
     reproduction, a GitHub-shaped token built at runtime in a CLAUDE.md line.
   - Mutation gate on this item, with the prediction written first.
3. **Item 3, the backstop gap (finding 5).**
   - Apply the no-baseline rule to Bash and to the Edit/Write route above the project
     (`backstop.py`, around 486-497).
   - Test the case and record in the audit that after a mid-session turn-on, the next SessionStart
     reports old secrets above the project once, `~/.claude/CLAUDE.md` included.
4. **Item 8:** take plan codes out of comments.
5. **Item 7:** fix the comments that lie.
6. **Item 11:** remove the clever and/or, and add `_name_parts` for the name splitter that is
   repeated four times in `secrets.py`.
7. **Item 6, dead code:** `learn`, `FILE_TOOLS`, and the Windows reparse-point code.
   **Keep `REFUSED`:** it is read.

**Do if time allows, in this order:**
8. **Item 10:** comment each dense regex with one example. **Do not merge the two one-liner
   regexes; they differ.** Use no `re.VERBOSE` rewrites.
9. **Item 4, only these sub-items:**
   - merge the identical git read-only lists;
   - one `_say`/`_fail`;
   - one atomic write for all five copies (backstop included), keeping the `.tmp-*.json` names
     and the file modes.
10. **Item 2, the git helper, only with an explicit contract (finding 4).**
    - Each caller keeps its own timeout value and its own search behaviour; the helper only sets
      `GIT_OPTIONAL_LOCKS=0`.
    - Do not stop git from searching above the project for remember and enforce.
    - Name the change, with a test.

**Dropped, because each fails a named test or changes behaviour:**
- merging `_who`;
- importing `_applies` normally;
- merging the read-only command lists beyond git's;
- removing `REFUSED`;
- merging the one-liner regexes;
- item 9 (named numbers); stored `[:16]` values must not change.

**Gates, sharpened (finding 10):**
- **Timing:** the median of three runs on main and on the branch; the branch within 5%.
- **Gate 8:** run the three red-team test files with `-v` on main and on the branch. The sorted
  lists of test names and results must be identical, apart from new tests.
- All other gates as before.

For hardening, not this lane: `_ONE_LINER` misses `/usr/bin/python3 -c` naming CLAUDE.md;
`remember.py:96` hard-codes other modules' state keys; store.py has two system-field mechanisms.

---

## Revision 2: fix round from the landing review (verdict "rework")

The review is appended to `plan/s7/cleanup/audit.md` in your worktree. Part of the cause is this
task's own item 1, whose test checked the plugin's strings with no `.env`. Where this revision and
the text above disagree, this revision wins. Each item gets a test that fails before the fix.

1. **The central output pass must not redact the plugin's own words (review finding 1).**
   - In the central pass only (`build_output` and `remember.say`), leave out every `.env` value that
     appears, case-insensitively, inside any of the plugin's own fixed strings: the module-level
     constants, the templates and the command names (`say-once`, `forget`, `--path` and the rest).
     Build that set once per process.
   - Known secret shapes, encodings and every other check still apply in the central pass.
   - The save-time and per-module scrubs are **unchanged**: rule text is scrubbed with every `.env`
     value when it is saved, exactly as now.
   - Tests:
     - with a `.env` holding common values (`secret`, `pass`, `once`, `rule`, `test`, `password`,
       `admin`, `changeme`, `path`, `block`), every fixed string and every command the plugin tells
       Claude to run comes through `build_output` and `say` unchanged;
     - the review's four examples are unchanged;
     - a token-shaped `.env` value and a long random `.env` value are still redacted by the central
       pass, including the judge's A2 case.
   - Mutation, with the prediction written first.
2. **The comment at `expire.py:30` (review finding 2):** "the budgeted git calls of one hook share
   GIT_BUDGET; the history read has its own timeout".

Gates: the same as before. Add one `fix(output)` commit and a `## Fix round` section in the audit.

---

## Revision 3: second fix round from the fix-round review (verdict "rework")

This is a second round. The owner's standing order allows one for a regression or a secret getting
through, and both apply. The review is the `## Landing review, fix round` section in your audit
(commit 905c733). Where this revision and the text above disagree, this revision wins. Each item
gets a test that fails before the fix.

1. **Scrub recalled rule fields with every `.env` value, where they are printed (finding 1).**
   - The SessionStart recall in `remember.py` (around 385-388) scrubs each rule field it prints
     (text, why, who) with every `.env` value, exactly as the save-time scrub does.
   - Do the same wherever rule fields are printed without such a scrub: check `enforce.py` (around
     436 and 516) and `expire.py` (around 962), and list in the audit each place you changed or
     confirmed.
   - Test: the review's repro gives no clear value. That is `DB_PASSWORD=postgres`, a symlinked
     store, and a hand-edited rule holding the value.
2. **Narrow the plugin's own words to text it can print (finding 1).**
   - Collect module-level string constants, and the string templates inside functions that reach
     output.
   - Leave out docstrings and regex pattern sources: compiled patterns, and strings passed to
     `re.compile` or `re.*`.
   - Add a test that fails if the inside-function branch is removed (finding 7).
   - Test: `postgres` and `abc123` in `.env` are no longer in the excluded set.
3. **Scrub a rule's text and its reason separately, then compose the line (finding 2).**
   - In the SessionStart recall and in `say-once list`, so "(why: …)" is never read as part of a
     secret phrase in the text.
   - Test: "Rotate the API token every month", with why "policy requires it", shows the reason
     intact; the review's password and secret examples too.
4. **Correct the audit's sentence "the per-module scrubs still use every value"** to what is now
   true.

Gates: the same as before, plus the red-team `-v` comparison against main.
- Add one `fix(output)` commit.
- Append a `## Fix round 2` section to the audit.

---

## Revision 4: third, narrow fix round (verdict "rework": a secret path)

The review is the `## Landing review, fix round 2` section in your audit (commit ce4a2be). It is
allowed by the same standing-order exception as revision 3. Do only these two things, each with a
test that fails before the fix:

1. **The skipped rule-file names (finding 1).** The SessionStart answer that carries
   `"fields_scrubbed": True` must hold only text scrubbed field by field. Scrub each skipped file
   name in the module with every `.env` value and the prose rule, or give those names their own
   answer without the switch. Test: a file named `the staging password is <value>.json`, with the
   value built at runtime, prints no value at SessionStart.
2. **The test gap (finding 6).** Add a test that an author name written as a sentence ("the
   password is …") is redacted in the SessionStart recall.

Gates: the same as before. Add one `fix(output)` commit and a `## Fix round 3` line in the audit.
