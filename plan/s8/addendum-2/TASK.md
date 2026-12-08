# Task: README and docs from the second addendum's checks

Branch `docs/s8-addendum-readme`, worktree `.worktrees/addendum-readme`. Docs only: README.md and
docs/*.md. Executor: Sonnet. The results the docs rest on are inlined below, from
plan/s8/addendum-2/checks.md. That file is in the main checkout, not this worktree; read it there if
you need detail: /home/raoni/projects/say-once/plan/s8/addendum-2/checks.md.

## Results (checked live on Claude Code 2.1.339, main 7e809fb, 2026-12-08)

- **Install.** README line 20, `claude plugin install say-once --marketplace paulo-raoni/say-once`,
  worked as written on an empty config with no sign-in: "Successfully installed plugin:
  say-once@say-once (scope: user)". The two-step form worked the same way.
- **Fast suite.** 1,513 tests in 69 modules, 0 failures, 19 skipped, 31.3 s.
- **CI.** 14 jobs: Ubuntu, macOS and Windows (informational) on Python 3.9 to 3.13, with 3.9 on
  ubuntu-24.04. The latest main run succeeded.
- **Hook timings.** Each hook timed through `solution/bin/say-once hook <Event>`, 20 runs each.
  Medians were 107-125 ms and the slowest run 148 ms, on a 14-CPU machine with Python 3.14.4.
  Use the per-hook numbers in checks.md.
- **Compaction, live: pass.** `claude -p --resume <id> "/compact"`; SessionStart got
  source=compact and cleared the shown marks; the next Write in the resumed session was reminded
  again.
- **Blind grading 4** (plan/s8/blind-grading-4.md:196): Sonnet 12/18, Opus 14/18, secrets pass.
  Give the run's date, 2026-12-07.

## What to do

1. **The repo name is unmistakable.**
   - The README's first line becomes `# say-once (paulo-raoni/say-once)`.
   - Every install instruction in README.md and docs/ names `paulo-raoni/say-once`. The
     `say-once@say-once` lines already follow a `marketplace add paulo-raoni/say-once`; check each
     one does, and fix any that doesn't.
   - Never mention any other entry or plugin.
2. **Keep README line 20 as it is:** it works. In docs/verified.md, add that the one-line form was
   run again on 2.1.339.
3. **A "Measured" section** in the README, after the Extensions table: at most 6 lines or a small
   table.
   - Grading 4 (with its date); the test count and modules; the CI matrix; the hook timings
     (median range and slowest, with the machine).
   - Only the numbers above. Nothing about anyone else's entry.
4. **Extensions table, "In the video" column.** Replace every "to confirm":
   - "Back an instruction with a check" becomes "shown (job 6 scene)".
   - Every other row becomes "not shown in the video; tested by `tests/<file>.py`". Pick the test
     module that covers that row (grep tests/ for it), and check the test exists on main.
   - Keep the column header.
5. **Compaction passed live.**
   - Remove "not yet in a live session" (and any equivalent wording) from README.md and
     docs/verified.md.
   - Add the live check to docs/verified.md: Claude Code 2.1.339, `claude -p --resume ...
     "/compact"`, and the result above.
6. **Gates:** ./check. One commit, `docs: repo name, measured numbers, live compaction`. No
   attribution, no push, no stash, no worklog entries. Never edit or delete TASK.md.
7. **Audit** at plan/s8/addendum-2/audit.md: each change, with its source.


## Revision 1 (author, from the independent review; this section wins)

Apply these:
1. **README "Measured", CI row.** `15 jobs: Ubuntu, macOS and Windows (Windows informational) x
   Python 3.9 to 3.13 (3.9 on ubuntu-24.04); the main run after PR #120 (2026-12-08) succeeded`.
   checks.md said 14; that was wrong (tests.yml: 3 x 5 = 15; run 47963302431 lists 15 jobs). Add a
   one-line correction note at the end of plan/s8/addendum-2/checks.md.
2. **README, compaction row.**
   - "What it does" ends: `Checked by running the hooks; in a live session on Claude Code 2.1.339
     only the scoped-rule reminder was seen coming back.`
   - Its video cell becomes: `not shown in the video; tested by `tests/test_hooks.py`,
     `tests/test_s8_seen_and_dupes.py`, `tests/test_expire.py``.
3. **docs/verified.md, the live compaction paragraph**, replaced by:
   `Claude Code 2.1.339, 2026-12-08, Sonnet 5.5, plugin loaded with --plugin-dir: `claude -p --resume <id> "/compact"` on a session where the rule for `src/legacy/**` had been shown. The debug log shows SessionStart:compact ran, and the session's shown marks were gone afterwards. The first resumed prompt was answered from memory with no tool call, so no hook ran; a later prompt that made Claude call Write was refused once with the rule text again. Only this scoped reminder was seen live; the other compaction resets are checked by the hook tests.`
4. **README, "Back an instruction with a check" video cell.** `shown in the video (job 6: strikes
   typed by hand, then the block)`.
5. **The fast-suite time.** docs/verified.md:50 matches the README: `31.3 s on 2026-12-08 with the
   parallel runner on a 14-CPU machine`.
6. **docs/verified.md:8, Claude Code row, "Verified" column.** Append: `; both shell install forms
   again on 2.1.339; one live compaction on 2.1.339 (Sonnet 5.5)`.
   - Line 21 (the two-step form) gets the same "run again on 2.1.339" note as line 20.
   - The Models row: "two blind gradings" becomes the number actually listed below it.
7. **docs/verified.md:48, the grading 4 line.** `Blind grading 4 (2026-12-07, Claude Code 2.1.337,
   `plan/s8/blind-grading-4.md`): Sonnet 5.5 12 of 18, Opus 5.5 14 of 18; the secrets check
   passed.`
8. **README hook timings.** Add "wall time including process start".
A new commit, `docs: measured numbers and live checks say only what was seen`. Update the audit. ./check.
