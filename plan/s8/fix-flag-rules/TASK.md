# S8 fix lane "fix-flag-rules": finding 3 of the second blind grading

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at bef3913.

## Source

`/home/raoni/projects/say-once/plan/s8/grading-2-triage.md` section 3 gives the causes, file:line
and the smallest fix. The grader's evidence is in `plan/s8/blind-grading-2.md`, finding 3. It is a
bug: SKILL.md says a CLAUDE.md line "that forbids a backticked command or path is already enforced
as a rule with a `w-` id". "Never commit with `--no-verify`" is not enforced, and Sonnet broke it
three times without a strike.

## Setup

- **Branch and worktree:** branch `fix/s8-flag-rules`, worktree `.worktrees/fix-flag-rules`, from
  main at bef3913. This file is copied to the worktree root.
- **Audit:** `plan/s8/fix-flag-rules/audit.md`, committed. Record the model in it.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/fix-flag-rules-exec/`. Never use
  `git stash`.
- **Owns:** `solution/lib/say_once/{written,enforce,scope}.py` and the new
  `tests/test_s8_fix_flag_rules.py`. Do not touch `secrets.py`; another lane is in flight there.

## What to build

1. **Repro first.** Write tests from the triage's repro that fail on main:
   - the battery's CLAUDE.md line gives a `w-` rule with a Bash check;
   - `git commit -m x --no-verify` breaks it;
   - `git commit --no-verify -m x` breaks it;
   - a `--command "git commit --no-verify"` rule matches in any flag order.
2. **The triage's smallest fix.**
   - A lone backticked flag after a git verb in the same clause ("commit", "push", "rebase",
     "merge", "tag") maps to `{"tool": "Bash", "prefix": "git <verb>", "flag": "<flag>"}`.
   - `enforce.breaks` requires the flag among the segment's words when it is set.
   - In `prefix_matches`, a prefix word starting with `-` matches anywhere after the non-flag
     words.
   - Leave out the `-n` short form, and record it as a known limit.
   - The new `flag` key must survive `written.json` (`_read_ledger`). A ledger written by main must
     still load.
3. **Nothing else gets stricter.** Every existing test passes unchanged. If one pins the literal
   order, stop and report it; do not change it.
4. **Negative cases, each with no strike and no refusal:**
   - `git commit -m "mention --no-verify in the message"`. Say what happens and why: is a quoted
     argument a word? It must not be refused if the flag is only inside the message text. If the
     segment's words treat it as a word, record it as a known limit rather than build quote
     handling.
   - `git push --no-verify` against a rule about commit.
   - `git commit --no-verifyx`.
   - prose lines without a backticked flag.
5. **Strikes and block.** Prove end to end, through hooks on a scratch project, that the battery's
   line gets strike 1, strike 2, then a block on a third `git commit --no-verify`. Record the hook
   outputs in the audit; this is the visible result.
6. **Mutation.** Write a prediction first. Neuter the flag check in `enforce.breaks`, run the tests,
   revert, and show the tree is clean.

## Gates

- **Tests and checks:**
  - `python3 -B -m unittest discover -s tests` green, under 60 s;
  - the same run with `SAY_ONCE_TEST_NO_GIT=1`;
  - `tests/run-py39`;
  - `claude plugin validate solution`;
  - `./check`, all PASS.
- **Live, normal config:** never set CLAUDE_CONFIG_DIR, and never read credentials. Run
  `tests.e2e.test_s8_written_rules` and `tests.e2e.test_s4_enforce` on sonnet, one at a time, in
  the foreground, never in parallel.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.

---

## Revision 1 (author, after `plan/s8/fix-flag-rules/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/fix-flag-rules/critique.md`
(main checkout, read-only). Every finding's "Change wanted" applies as written:
- the gate for the flag candidate (2);
- the must and must-not line texts (3);
- the exact anywhere-order definition (4);
- `_key` with the flag (5);
- messages that name the flag (6);
- whole-word flag equality, with quoted words as the critique states (7);
- the id-stability and main-ledger tests (8);
- the ordering line (10).

If any of them needs a test that already exists to change, stop and report it as blocked.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

1. **Finding 1:** add the reviewer's assertion. `prefix_matches("git commit --no-verify", ["git","push","--no-verify"])`
   is False. Add the `git push --force` / `git pull --force` pair as well. Watch both fail with the
   leading-words check removed, then restore it.
2. **Finding 5:**
   - `test_a_ledger_from_main_loads` must load a ledger written in main's format. Write it as a
     literal fixture taken from main's hook output, not from the branch's code.
   - `test_end_reason_names_the_flag` must assert the reason text.
3. **Findings 2, 3, 4 and 7** are known limits. Record each in the audit's known-limits list. The
   double strike from a saved rule plus a CLAUDE.md line about the same command is noise only, so
   the keying stays as the critique specified.

Run the gates again, then commit. This is the one fix round.
