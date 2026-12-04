Verdict: accept with changes

Critique of `plan/s6/TASK.md`, read against main at fda8acc (S1 merged). Line numbers are on main.

## Claims about S1's code

All five claims in "Already done by S1" are true:

- Supersede: `remember.py:153` (`--supersedes`), `:185-187` (unknown id refused), `:201-203` (old rule set `superseded`, `superseded_by`). `store.block_rules` keeps only `active` (`store.py:285`), so the printed block drops the old rule.
- Overlaps: `store.Store.overlapping` (`store.py:435-450`) returns every other active global rule for a global rule, else scope intersections. `cmd_add` prints them at `remember.py:209-214`. The update runs before this (`:201` before `:209`), so a superseded rule is not listed.
- Budget: `BLOCK_MAX_LINES = 25` (`store.py:33`), `block_rules` (`:283-289`), "Not in CLAUDE.md, injected at start" (`remember.py:117-119`).
- Recall skip: `remember.py:302` uses `store.in_block_on_disk` (`store.py:328-330`).
- SKILL.md has an "After `add`" section (`SKILL.md:32-38`) and an "Other commands" section (`:40-44`).
- `tidy` is already in `main.MODULES` (`main.py:18`, last), so no dispatcher edit is needed. The task could say so.

Two claims hold only in part. See findings 4 and 5.

## Findings

1. **The main case, a contradicting update, has no path that matches the e2e expectation.**
   - Block lines carry no ids (`store.rule_line`, `store.py:273-280`). SessionStart does not recall a rule that is already in the block (`remember.py:302`).
   - So in session 2 Claude sees "use npm" in CLAUDE.md with no id. It runs `say-once add` without `--supersedes`. `add` then lists the npm rule with its id.
   - From there, both routes the task offers fail its own e2e:
     - "Re-add with `--supersedes` (preferred)" (item 4) leaves two active pnpm rules, so "one active rule about pnpm" fails. It also creates the very duplicate S6 exists to prevent.
     - `forget` sets `retired`, not `superseded` (`remember.py:258`), so "the npm rule `superseded`" fails, and the link between the two rules is lost.
   - **Change:**
     - Add a command to `tidy.py`'s `COMMANDS`, inside the boundary: `say-once supersede <old> --by <new> [--why]`. It checks both ids, sets old to `superseded` with `superseded_by`, and prints the block the way `forget` does. It may import `remember._block_report` read-only; say so in the task.
     - Point the nudge, the `tidy` report and SKILL.md at this command instead of "re-add" or "forget".
     - Add one SKILL line: "when the person changes an earlier decision, run `say-once list` first and pass `--supersedes <id>`".

2. **Contradictions with lines the person wrote by hand in CLAUDE.md are not covered, and this is the likeliest grader case.**
   - The likely test: an unseen project whose CLAUDE.md already says "Use npm" by hand, then "we use pnpm now".
   - Item 1's third bullet looks only for hand-written lines that repeat a rule. The PostToolUse nudge looks only at other rules.
   - Result: the outdated hand-written line stays, and a contradicting pnpm line is added to the block. That is exactly what job 5 forbids.
   - **Change:** run the contradiction test (finding 6) against CLAUDE.md lines outside the block too, both in `tidy` and in the PostToolUse nudge after an `add`. Example: "CLAUDE.md line 12 ('...') may be replaced by rule <id>: propose editing it with Edit."
   - Add a level-1 test: a fixture CLAUDE.md with a hand-written "Use npm for installs" line, then an add of "use pnpm, not npm". The nudge must name line 12.

3. **The update is only offered, never made to happen.**
   - In a live (or `-p`, haiku) session, the PostToolUse nudge is one more line of context next to `add`'s own overlap list (`remember.py:211-214`). Nothing checks that Claude acted on it.
   - S1 solved the same problem for job 1 with a Stop backstop (`remember.py:359-365`).
   - **Change:**
     - When the nudge reports a contradiction, store the new rule's id in a state key (for example `tidy_pending`).
     - Add `tidy.on_Stop`. If both rules are still active, block once: "rule <new> may replace <old>: run `say-once supersede <old> --by <new>`, or say in one line why both stand." Then clear the key. Respect `stop_hook_active`.
     - This costs a turn only when a contradiction was found.

4. **`is_save_command` cannot tell `add` from `forget`.**
   - It is public (`remember.py:333`), but it returns True for `add`, `learn`, `strike` and `forget` (`SAVE_WORDS`, `:66`).
   - Item 2 says to use "the same segment test" for `say-once add`. As written, the executor must copy the private `_split_segments` or parse the command again.
   - "The newest rule" is also unclear. `said_at` has one-second resolution and ties fall back to a random id (`store.py:432`).
   - **Change:**
     - Gate on `is_save_command(cmd)`, then take the new id from the Bash `tool_response` stdout with `^saved (r\d{8}-[0-9a-f]{6})$`. If there is no match, no nudge.
     - This also excludes `forget` without parsing the command again.
     - Never echo `tool_response` (see finding 10).

5. **The cue change breaks an S1 test the executor may not edit.**
   - `tests/test_hooks.py:138-146` asserts that these are `strong`:
     - "In this project we use pnpm"
     - "Let's keep the old API"
     - "Let’s keep it"
     - "leave the legacy folder alone"
   - Item 3 makes all four weak. The boundary forbids editing `test_hooks.py`, and C-67 forbids loosening an assertion, so the executor is stuck.
   - Two of those prompts are real decisions. "In this project we use pnpm" is the job-5 phrasing itself, and demoting it drops the Stop backstop for it.
   - Also, "leave it, I'll do it" never matched (the strong pattern needs `alone`), so that test passes before the change. It proves nothing (C-27).
   - **Change:**
     - Tune for the false positives only, so the S1 test stays green. A cue in a prompt whose sentence ends in "?" counts as weak. `let'?s keep` gets a negative lookahead for `going|moving|on\b|at it|trying`. Leave "leave … alone" as it is.
     - Replace the test prompt with "leave it alone, I'll do it" only if that should be weak. That needs an explicit grant to edit the named subTest strings in `test_hooks.py`, recorded in the audit.

6. **The contradiction rule is undefined enough to give both misses and false hits.**
   - "Share a tool or command word" is not defined. "use npm for installs" and "use pnpm, not npm" share `npm` but differ by holding both.
   - "never commit .env" and "always commit the lockfile" share `commit` and flip always/never, so they would be flagged.
   - **Change:** define it exactly. A pair is a possible contradiction when either:
     - (a) one names member X of an alternatives group and the other names a member Y≠X of the same group (a rule naming both counts as naming its non-negated one); or
     - (b) the content-word Jaccard ≥ 0.5 after removing negation words, and exactly one side holds a negation (`not|no|never|don't|without`) or always/never flips.
   - Widen the groups a little for unseen projects: tabs/spaces, black/ruff/prettier/eslint, venv/conda/uv/poetry, yarn/npm/pnpm/bun, jest/vitest/mocha, pytest/unittest, single/double quotes.
   - Make the unit test use the e2e sentences verbatim, plus the commit/.env pair as a must-not-match.

7. **Duplicate normalisation can merge opposite rules, and the suggested fix can delete the stricter one.**
   - If the stop-word list holds `not`, `no` or `don't` (most stock lists do), then "don't use npm" equals "use npm".
   - "Containment with Jaccard ≥ 0.6" reads as AND; say so.
   - "never push to main" ⊂ "never push to main without review" scores 3/5 = 0.6 and is reported as a duplicate. The suggestion `forget <older>` would then retire the stricter rule.
   - **Change:**
     - Make negation words and digits never stop words.
     - Require exact-normalised equality or (containment AND Jaccard ≥ 0.6) AND the same negation set.
     - For near-duplicates (not exact), say "merge: keep the one that says more" and do not prescribe which to forget.
     - Add both pairs as must-not-match tests.

8. **The hand-written-line scan will hit code and headings.**
   - Lines inside fenced code blocks ("npm install"), headings and one- or two-word bullets will match short rules.
   - **Change:** skip fenced blocks, headings and lines with fewer than 3 content words. Cap the output at 5 lines.

9. **The SessionStart nudge duplicates S1's message and costs every session.**
   - "Block out of step" is already said once per block digest (`remember.py:309-313`, `BLOCK_DIFFERS`). The budget overflow is already listed as "injected at start".
   - **Change:** the SessionStart nudge counts duplicates and contradictions only. Drop "block health" from the nudge; keep it in the `tidy` report, or cut it (finding 12).
   - The PostToolUse cost is small: `matcher: "*"` already runs the dispatcher on every tool call (`hooks.json`). `tidy.on_PostToolUse` must return before touching the store unless the tool is Bash, `is_save_command` is true and a `saved <id>` line is present. Add a test that a Read payload does no store I/O.

10. **Secrets are mostly handled; one test does not exercise the risk.**
    - Rule text is scrubbed at write time (`store.py:353-354`), and the task scrubs CLAUDE.md lines with `secrets.scrub(text, env_values)` and puts only ids and counts in state. Good.
    - Gaps:
      - The attack test as written ("a fake secret on a CLAUDE.md line") passes trivially if that line repeats no rule, because it is never printed.
      - The `--why` text that S6 suggests is fixed text plus ids. Fine.
      - Bash `tool_response` must never be quoted, only matched for the id.
    - **Change:**
      - The attack line must both repeat an active rule and carry an `.env` value. Assert that the line is reported (line number present) and that the value is absent from stdout and the state file.
      - Run the test once with the scrub call removed, to see it fail (C-27).
      - Pass `.env` values from `secrets.load_env_values(root)` (`secrets.py:177`).

11. **The e2e test checks the store, not the file.**
    - `say-once block` renders from the store, so "block holds no npm line" is true by construction after the store update. Job 5 is about CLAUDE.md.
    - **Change:** assert on `<sample>/CLAUDE.md`: exactly one block line mentions pnpm and none says to use npm. In the store: exactly one active pnpm rule, and the npm rule not active (`superseded`, or `retired` if finding 1 is not taken).
    - The data folder to clean is `~/.claude/plugins/data/say-once-inline/<sha256(root)[:16]>` (`main.py:81-83`, and S1's e2e `WATCHED`). Name it in the task so the executor does not guess.
    - The sample has no CLAUDE.md npm line (`tests/fixtures/sample-app/CLAUDE.md`). To exercise finding 2 end to end, the test should first append a hand-written "Use npm for installs." line to the sample's CLAUDE.md.

12. **Size: more than half a day as written. Cut in this order:**
    - (a) block health in the report and nudge, which S1 already covers;
    - (b) the SessionStart nudge;
    - (c) widening the alternatives list beyond package managers and test runners.
    - Keep: the supersede command (finding 1), the contradiction check against rules and hand-written lines with the PostToolUse nudge and Stop backstop (findings 2 and 3), duplicate detection, the cue fix that keeps S1 green, and the e2e.

13. **Collisions with other lanes: none found.**
    - S2, S3 and S5 each list `remember.py` and `SKILL.md` as untouched, and S4 will not edit SKILL.md.
    - State keys in use: S1 `pending`, `pending_count`, `block_said`; S2 `shown`, `refused`; S3 `failed`, `fails_refused`; S5 `asked`, `stale_md`, `head`. `tidied` and the proposed `tidy_pending` are free.
    - One note for the audit: S3's lessons with only `fails` count as global (S3 TASK "Known overlap"), so they enter tidy's pairwise checks. A "Use make test; npm test does not work here" rule against a "use npm" rule is a correct contradiction hit and should be covered by a test.
