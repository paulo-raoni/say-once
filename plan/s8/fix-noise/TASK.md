# S8 fix lane "fix-noise": findings 8a, 8b and 4 of the second blind grading

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at fedb1d2.

## Source

`/home/raoni/projects/say-once/plan/s8/grading-2-triage.md`: sections 8 (parts a and b) and 4, which
hold the repro, the cause, file:line and the proposed smallest fix. Read them first, and the
grader's evidence in `plan/s8/blind-grading-2.md` that they point to. Each is a bug, because the
plugin contradicts its own documented behaviour.

- **8a:** a read-only command with `2>/dev/null` (such as `grep -rn x src 2>/dev/null`) is refused
  once by the scope reminder, as if it wrote.
- **8b:** the first `npm test` of a session is refused once, even though the rule tells Claude to
  run it.
- **4:** once a CLAUDE.md rule is blocked, a Bash append of the agreed-rules block to CLAUDE.md is
  refused. The refusal message also says the call changes the line when it does not.

## Setup

- **Branch and worktree:** branch `fix/s8-reminder-noise`, in worktree `.worktrees/fix-noise`, from
  main at fedb1d2. This file is copied to the worktree root.
- **Audit:** `plan/s8/fix-noise/audit.md`, committed, with the model recorded.
- **Scratch:** `/tmp/claude-1000/s/210135349012/scratchpad/fix-noise-exec/`. Never use `git stash`.
- **Owns:** `solution/lib/say_once/{scope,enforce}.py` and new test files. The splitter functions'
  behaviour must not change except where 8a needs it. If 8a needs a splitter change, make the
  smallest one and list every corpus case whose result changes.
- **Not this lane:** the other findings. secrets.py belongs to another lane in flight.

## What to build

1. **Repro first:** for each of the three, write a test that fails on main from the triage's repro.
   Watch it fail.
2. **Fix each one** with the triage's smallest fix, or a smaller one. Say why in the audit if you
   differ. Keep the guarantees:
   - a command that really writes a scoped path is still reminded and refused once;
   - a blocked rule still blocks a real edit of its own line;
   - the redirect checks of guard and backstop are untouched.
3. **Attack tests** that must still be refused or reminded:
   - `grep x f > out 2>/dev/null`;
   - `cat f 2>/dev/null > src/a.js`;
   - `echo k 2>&1 > src/a.js`;
   - a Bash append that also rewrites the blocked line (`sed -i` on the line, plus a heredoc
     append);
   - `npm test > src/out.txt`.
4. **Mutation:** write a prediction first, then neuter one line of each fix, run, compare, revert,
   and show the tree is clean.

## Gates

- **The suite:**
  - `python3 -B -m unittest discover -s tests` green, under 60 s;
  - the same with `SAY_ONCE_TEST_NO_GIT=1`;
  - `tests/run-py39`.
- **Other checks:** `claude plugin validate solution` passes, and `./check` is all PASS.
- **Live, normal config** (never set CLAUDE_CONFIG_DIR, never read credentials): run
  `tests.e2e.test_s2_scope` and `tests.e2e.test_s4_enforce` on sonnet, one at a time, in the
  foreground.
- **Commits:** Conventional Commits, with no attribution lines. Leave a clean tree and no process
  running.

---

## Revision 1 (author, after `plan/s8/fix-noise/critique.md`; this section wins over anything above it)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/fix-noise/critique.md`, on the
main checkout, read-only. Every finding's "Change" applies, with these decisions:

- **8a (findings 1 and 2):** drop the exact target `/dev/null` from `targets` in
  `scope.bash_touches`, after the empty-segment check. No prefix or path match.
  - `_split_redirects` and enforce.py are not touched for 8a.
  - The attacks are those of finding 6.
- **8b is held (finding 3).** It needs the owner's ruling on test 23 (`test_s8_decisions` case
  `23_same_as_prefix`), so it leaves this lane. Do not touch `recommends`.
- **4 (findings 4 and 5):** the wording fix only, with no append allowance.
  - The new refusal text, for every refused call on a blocked CLAUDE.md line: "This call may drop
    or change that line. Use Edit: an Edit that keeps the line goes through." Keep the
    `/say-once:unblock <id>` part and the rule id.
  - Add a test that pins the sentence.
  - Pin the finding 6 attacks for 4 (truncation, tee, an append with no final newline, an append
    through a symlink) as still refused.
- **The test file:** `tests/test_s8_fix_noise.py`.
- **The live checks:** `tests.e2e.test_s2_scope`, `tests.e2e.test_s4_enforce` and
  `tests.e2e.test_s8_written_rules` on sonnet, one at a time.
- **The visible result (finding 8):** record in the audit the hook output on a scratch project for:
  - `grep -rn x src 2>/dev/null`, which gets context and no deny;
  - `cat f 2>/dev/null > src/a.js`, which is refused once;
  - the new refusal text, for a Bash append to CLAUDE.md under a block.
- **The splitter lane (4d),** if the owner keeps it, starts from this lane's merge.
