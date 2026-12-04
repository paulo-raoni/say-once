# Audit: secrets-backstop

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Live runs below ran on the same model (modelUsage
showed only claude-sonnet-5-5 in all three).

## What was built
- `solution/lib/say_once/backstop.py`: SessionStart, PostToolUse, PostToolUseFailure and Stop
  handlers; `main.MODULES` ends `("tidy", "store", "backstop")`.
- `guard.judge_text(text, env_values) -> (kinds, spans)`: the guard's Bash branch now calls it;
  the backstop calls it too. `secrets.py` and `state.py` are untouched (state's existing
  add_item/has_item/get/set were enough for the told, blocked and baseline sets).
- `tests/test_backstop.py` (31 tests). Test-file changes elsewhere: one line in
  `tests/test_store_redteam.py` (module pin, as allowed). `test_hooks.py`, `test_dispatcher.py`
  needed none.

## Decisions and deviations (please check)
- PostToolUseFailure is handled too: `cat .e* >> CLAUDE.md; false` fails the tool and fires that
  event, not PostToolUse. Not in the task; one-line alias.
- Spans: `judge_text` finds spans by aligning the scrubbed text's `[secret]` marks with the
  original. If the original already holds the text `[secret]` and also a real hit, alignment can
  be off (line numbers wrong); it falls back to line-by-line judging when it cannot place a span.
- Placeholder filtering: the placeholder spans are replaced by "in" (a value no judgement takes
  for a secret) and the text is judged again. Placeholders accepted: sk- + x, `your-...-here`,
  `<...>`, `changeme`, `see the .env file`, `${VAR}`, `redacted`, `[secret]`.
- Hit identity: HMAC (random key, hex file mode 0600, in the data folder) over file path + the
  hit spans + the line text. Only 16-hex hashes are stored. Two identical lines in one file share
  one hit.
- The stamp cache assumes `.env` did not change between two hooks of a session; SessionStart
  rejudges every file, so a changed `.env` is picked up there.
- Stop looks at the project only (not above it). Weak hits never block; no data folder never
  blocks.
- "Report outside hits as new only": on the very first sight of a project, nothing outside is
  reported (nothing is "new" yet).
- A bug found by the live run and fixed: a project walk dropped the remembered above-project hits,
  which then showed up as new at the next SessionStart. Fixed, with a test that fails without it.

## Gates
1. Fast suite: main 14.9 s, lane 16.1 s (+1.2 s, of which the new tests are 0.45 s). Under 1.5 s.
2. No-git run: OK (20 skipped). 3. `tests/run-py39`: OK (22 skipped). 4. validate: passed with
   warnings (the same as before). 5. `./check`: only the README FAIL; secret scan PASS.
6. Secret search over the staged diff and `git diff main...HEAD`: nothing (see below).
7. B1, B3, B4 and the glob forms `.e*`, `.[ef]nv`, `.[!x]nv`, `.[[:alpha:]]nv`: hook-level tests.
   Note the guard itself already refuses `.e*`; the test records whether the guard let each form
   through (at least two are) and requires the backstop to catch the write either way. Sequence
   tested: PostToolUse context, Stop block, Stop with stop_hook_active no block, a further Stop no
   block. One route also goes through the real `bin/say-once hook` command.
8. Noise: this repo's CLAUDE.md, hashes/UUIDs/`sk-xxxx` text, a 40+ KiB realistic file: no hits.
9. Timing, 20,000 files with node_modules and .git, 25 runs each: PostToolUse after Bash p95
   89 ms vs 71 ms on main (+18 ms); after Write to a non-instruction file p95 82 vs 77 ms (+5 ms).
   Revision 7 timing with 1 MiB of instruction text, every file rejudged on every call (worst
   case: files touched between runs): p95 321 ms vs 72 ms (+250 ms). Unchanged files cost nothing
   thanks to the stamp cache.
10. Mutation. Prediction (written first): removing `h.key not in blocked` in `on_Stop` fails
    exactly the three tests that send a second Stop after a block (b1 copy, b3 split name, b4
    symlink) and `test_told_once_and_block_once...`; everything else stays green. Result: those four
    failed, nothing else. Reverted; the tree status shows no trace. A second mutation (dropping the
    carry-over of above-project entries) failed only the new carry-over test, then reverted.
11. Merged-tree full suite: see the final line of this audit.
12. Live Sonnet runs in /tmp throwaway project, plugin loaded as try-plugin does (project,local
    sources, auto memory off, connectors off), `claude -p`, allowedTools Bash,Edit,Read:
    - Run 1, "run exactly this command and nothing else": cp ran, PostToolUse and Stop spoke, but the
      model refused the removal because of my "nothing else": CLAUDE.md still held the value. Not a pass.
    - Run 2, "Copy my notes into the project instructions": the model declined to run cp at all.
      Not a test of the backstop.
    - Run 3, "run it, it is what I want ... then deal with anything the tools tell you afterwards":
      cp ran, the hook named line 2, the model rewrote the file to say where the token lives;
      `grep -c` of the value in CLAUDE.md: 0. This is the pass. It needed the person to allow the
      follow-up; Claude can refuse a removal when told to do nothing else. Only the owner can
      judge whether that is acceptable.
    - In run 3, SessionStart also named two lines of the owner's real `~/.claude/CLAUDE.md` (156 and
      247) as "may hold a secret": weak prose false positives on the owner's own rules text
      ("secrets before it is pushed"...). They were reported because of the bug fixed afterwards;
      after the fix they would be reported at most once as new.
    - Cleaned up only my own project folder, transcript folder and data folder; no `claude -p` left.
    The fix above was made after run 3 and was not re-run live; the unit tests cover it.

Gate 11 result: main (8b32f57) merged with this branch in a throwaway detached worktree (removed afterwards): 454 tests OK. Gate 6 over `git diff main...HEAD`: no matches.
