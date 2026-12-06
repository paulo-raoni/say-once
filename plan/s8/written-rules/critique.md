Verdict: accept with changes

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read
`plan/s8/written-rules/TASK.md`, `plan/slices.md:54-108` (S8 item 2 and item 2b word for word),
`plan/s8/job6/TASK.md`, the job6 diff, and the code named. Job6 landed on main as e21dbd9 while
this critique ran (`Merge pull request #36`), so the job6 names were re-checked on landed main.
Probes were read-only: a scratch script ran job6's `_forbids_command`, `_BACKTICKED`, `_TOOLS`,
`derive_check` and `scope.normalize_pattern` on the table's rows. No test suite was run.

## What is true (checked)

- Every main file:line in "What main already does" holds at 121e21e, within a line or two:
  `BLOCK_LINE` (enforce.py:62-63), `STRUCK`/`STRIKES_TO_BLOCK` (29, 34), the complaint's last
  sentence (530-531), `breaks` (431), `_in_context` (476-478), UNBLOCK_OK (494-497), `lift_targets`
  (166-193, `store.ID_RE` only), `derive_check` (260-283), `_CONDITIONAL` (225), `_segments`/
  `_written_paths` (288-332), `_in_glob` (353-360), `_holds_secret` (637-640), the id checks of
  `cmd_strike`/`cmd_unblock` (653, 707); `store.FIELDS` (25-28), `source` keys (148-155),
  `block_rules` (323-329), `_stamp_of` (776-777), `watch` (780 onward); `tidy.hand_lines`
  (154-181), `_LIST_MARK` (46); `state._locked` (31-44), `atomic_write` (56-74), `prune` names
  only `session-*`, `.lock`, `.tmp-*`; `main.MODULES` (20, enforce after expire and remember),
  `build_ctx` (80-86); `gitrun.run`/`environment` (11-41); `expire._end_rules` (559-582), stale at
  722-723; `remember` retire (388-389) and supersede (271-272); the pinned module order
  (`tests/test_dispatcher.py:136`, `tests/test_store_redteam.py:415-416`).
- Every job6 name the task imports exists on landed main: `_BACKTICKED` (300), `_CMD_WORD` (304),
  `_CMD_TAIL` (305), `_TOOLS` (308), `_plain_words` (316), `_forbids_command` (327),
  `_free_text_candidates` (346), `derive_command_check` (362), `_CMD_CONDITIONAL` (295),
  `_counted` (603). The job6 fix round (revision 3) changed only tests and the e2e helper.
- The probe agrees with every command row of table A once the new clause-tail test is added:
  job6 alone says True for "`git push --force` on main", so the tail test is load-bearing and the
  executor's mutation (gate 9) is well aimed. `pnpm` does not match `npm`; "`npm test` must pass
  before pushing" and "without approval" fall to `_CMD_CONDITIONAL`; the table row is not negated.
  The path rows give `migrations/**`, `api/schema.sql`, `web/legacy/**`, `.env` as stated.
- The extractor is narrow as the owner asked (backticked command or path after a negation, or
  "use X, not Y"), skips the managed block, fences, headings and `<!--` lines through the
  `hand_lines` refactor, and has a full verdict table.
- File ownership: the lane edits `enforce.py`, `tidy.py`, `SKILL.md` (free now job6 landed) and
  only `remember.cmd_add`; it never touches guard.py, backstop.py, secrets.py (redteam-fix:
  `git diff main...fix/s8-redteam` touches secrets.py), scope.py, main.py, gitrun.py (decisions,
  not started: no branch), expire.py, failures.py (jobs-2-3: its diff touches only those two, its
  tests and `tests/test_blind_b.py`, and no `remember.py`). SKILL.md is 71 lines; +3 stays under 75.
- Live proof is on both sonnet and opus, in a sample whose CLAUDE.md already holds the lines, with
  hard assertions that CLAUDE.md is byte-identical and no copy appears in `.say-once/rules/`.

## Findings

1. **Storage: move strikes and mode into the project; keep only caches in the data dir.**
   The per-machine ledger fails the owner's "Strikes and blocks as for saved rules" in four
   concrete ways, and reads against "everything it keeps goes into the project" (item 2; said
   about the global CLAUDE.md, so not decisive alone):
   (a) a saved rule's strikes and block are in `.say-once/rules/<id>.json`, committed, so they
   survive a clone, another machine and a teammate; a written block does not;
   (b) the data dir's id differs between `./try-plugin`/`--plugin-dir` (`say-once-inline`) and a
   marketplace install (README.md:89-90), so a block made in one is missing in the other;
   (c) `.say-once/` is guarded against Claude's own writes (guard.py:9-14, 21, 47); the data dir
   is not guarded at all, so `rm ~/.claude/plugins/data/*/<hash>/written.json` lifts a written
   block, which no Bash command can do to a saved one;
   (d) because the CLI has no data dir, decision 7 invents a second lift path (the hook lifts
   from the prompt itself), unlike saved rules, where Claude runs the CLI after the person's words.
   The task's reasons against `.say-once/` (schema change, a copy of the line, the CLAUDE.md
   block, tidy's "repeats rule", git dirt "just because CLAUDE.md holds a line") hold against full
   records, not against a counter file without text written only on a strike.
   **Change:**
   - Decision 1: strikes and mode live in `.say-once/written/<w-id>.json`, exactly
     `{"id": "w-…", "mode": "remind"|"block", "strikes": <0..2>}`; no text, no check (the check is
     derived again from the line), no file, no date. The file is written only when a strike is
     counted, and deleted when the rule is lifted to 0 strikes or ends. A rule with no strikes has
     no file, so a CLAUDE.md line alone never dirties the tree; a strike dirties it exactly as a
     saved rule's strike already does. One file per id, as `rules/`, so two people striking do not
     conflict in one JSON.
   - The data dir keeps only what is per person and recomputable: stamps, blame dates, the ids
     seen at the last refresh, `ended` with reasons, `saved_seen` (decision 9 is about this
     person's last session on this machine, so that stays there).
   - `store.watch` (store.py:780 onward) gains, beside `rules/`: keep `written/` when it is a real
     folder, not a link; inside it keep only regular, non-link files named `^w-[0-9a-f]{8}\.json$`,
     at most 256 bytes, whose JSON has exactly the three keys above with `id` equal to the name,
     `mode` in remind/block and `strikes` an int 0-2, plus a `.tmp-*` younger than 60 s (the
     atomic write); delete everything else without reading further. Because the schema admits only
     an id, an enum and a small int, no scrub pass is needed. Update the docstring. Move `store.py`
     from "Never touch" to "Edit (only `watch` and its docstring)", called out as the process
     requires for a shared file (`plan/slices.md:128-131`); no lane in flight edits store.py
     (redteam-fix keeps it as is, jobs-2-3 and decisions do not own it). No guard.py edit is needed.
   - Tests (add a group L): a good file kept; a link, a folder link, an oversize file, an extra key
     such as `"text"`, a bad name, a mode `"off"` and strikes 7 each deleted; an Edit, Write or
     `echo >` of `.say-once/written/x` refused by the existing guard.
   - Decision 7: `say-once unblock w-…` works as for saved rules: PreToolUse lets it pass only with
     the id in UNBLOCK_OK, and `cmd_unblock` checks the id against `written.parse(root, …)`
     (no data dir needed) and deletes the file. Drop the bullet "lifts it in the hook itself".
     `say-once strike w-…` keeps its message and writes nothing. Remove "the CLI cannot strike or
     unblock one" and "strikes kept on this machine only" from Known limits and the README lines.
   - Cost: about 30 lines in `store.watch`, its tests, and a strike writing one small committed
     file. If the author keeps the data-dir ledger instead, that is a departure from the owner's
     "as for saved rules" and must go to the owner as one plain line before dispatch (O-05, O-09),
     not be settled in the task.

2. **Hash the scrubbed line, not the raw line.** The id is the first 8 hex of
   `sha256(prefix + normalized)` (decision 2). If a line holds a short secret (a PIN, a short
   password) next to a forbidden command, case C2's shape, a 32-bit hash of an otherwise known line
   lets anyone who reads the id try every PIN. With finding 1 the id is committed and public.
   **Change:** in decision 2, normalized = the line scrubbed with `scope.field_scrubber(ctx)` (the
   same scrubber the printed line uses), then whitespace collapsed and casefolded. Add to C2: the
   id is the same whether or not the secret's value is changed in the line. Known limit: a change
   to `.env` that changes what the scrubber hides changes the id and ends the rule.

3. **Item 6 (`remember.cmd_add` refusal) is in scope and required, not a droppable last commit.**
   "Never duplicated" needs it: the complaint line and SKILL.md led Claude to save a copy, and
   decision 6 then makes the saved copy win, which (a) ends the written rule, so Claude lifts a
   written block just by running `say-once add` with the same check, and (b) writes an unscoped
   copy into the CLAUDE.md block, a line duplicated in CLAUDE.md, the exact case the owner rules
   out. **Change:** in Files, drop "record item 6 as blocked and stop": the jobs-2-3 diff touches
   no `remember.py` today, so item 6 is free; re-check at dispatch, and if jobs-2-3 then does
   touch `remember.cmd_add`, the lane waits for it rather than landing without item 6. In
   decision 6 add: a written rule in `block` mode is never displaced by a saved rule; it ends only
   through its line. Add F5: from a blocked written rule, a saved rule with the same check added
   through the store directly (bypassing `add`) does not lift the block.

4. **Decision 6 compares checks that a saved command rule does not have yet.** Job6 stores a saved
   rule's command check only at its first counted strike (`_count`, enforce.py:689 onward on
   landed main, `changes["check"] = derived`). A saved "Never run npm publish by hand" with no
   strike has `check: None`, so "same check" misses it and both rules strike on one call.
   **Change:** in decision 6 and in `written.find`, a saved rule's check is
   `rule["check"] or derive_command_check(rule) or derive_check(rule)`. Add to F3 a saved rule
   with no strike yet.

5. **Circular import.** `enforce` imports `written` and `written` imports job6 names from
   `enforce`. `from say_once.enforce import _TOOLS` inside `written.py` fails when `enforce` is
   loaded first. **Change:** item 2 says `written.py` imports the module (`from say_once import
   enforce`) and reads `enforce._TOOLS` etc. at call time, or imports inside the functions; gate 3
   (py39) and the dispatcher tests cover it.

6. **Blame belongs at SessionStart only.** A line added or changed during a session is not
   committed, so blame returns the 40-zero commit and "no date" anyway; spending up to 150 ms of
   blame in a PostToolUse refresh buys nothing and threatens the 200 ms budget. **Change:**
   decision 8: blame runs only in `on_SessionStart` (still capped at 150 ms); a refresh in a tool
   hook gives new ids "no date" until the next SessionStart. Gate 6 records SessionStart separately.

7. **The session-start line duplicates expire's own end lines, and that is avoidable without
   touching expire.py.** expire prints every expiry at the moment it makes it (`on_SessionStart`,
   expire.py:943, and UserPromptSubmit, 1021), and it is the only writer of `status: expired`
   (expire.py:572). **Change:** decision 9 skips saved rules whose status is `expired`; delete the
   "Known overlap ... follow-up" sentence and that Known limits item; add I6: a rule expire ends at
   this SessionStart is named once (by expire), and not in the "ended since the last session" line.
   Re-check at dispatch whether jobs-2-3 added another end path; if it prints its own line, skip
   that status too. Known limit instead: an expiry that arrives through `git pull` is not named.

8. **The line guard must follow a CLAUDE.md that is a link.** The red team's A1 setup
   (`CLAUDE.md -> AGENTS.md`, `plan/s8/redteam-fix/TASK.md:155`) is a common layout; decision 3
   reads it (realpath inside the root), but decision 7's guard compares the tool's target with the
   source file, so an Edit of `AGENTS.md` that drops a blocked line passes. **Change:** decision 7
   and item 3: compare `os.path.realpath` of the tool's target with the realpath of the source
   file. Add to H3: `CLAUDE.md -> AGENTS.md`, an Edit of `AGENTS.md` dropping the blocked line is
   denied.

9. **`on_PreToolUse` must know written ids.** Its `by_id` is built from saved rules only
   (enforce.py `rules = _rules(ctx)`, `by_id = {...}` in `on_PreToolUse`), so after `lift_targets`
   learns `w-` ids, `say-once unblock w-…` is refused with "no active rule with that id".
   **Change:** item 3, `on_PreToolUse` bullet: `by_id` includes the written rules, so the refusal
   names the line; H1 asserts the line appears in the refusal.

10. **The lift-word test is misquoted.** Decision 7 says `\b(?:unblock|lift)` is "the same test as
    UNBLOCK_OK"; the real test is `_LIFT_WORDS` (enforce.py:37: unblock, lift, forget, retire,
    supersede, replace) with `_ID_IN_TEXT` (38). **Change:** say "`_LIFT_WORDS`, with
    `_ID_IN_TEXT` widened to `\b(?:r\d{8}-[0-9a-f]{6}|w-[0-9a-f]{8})\b`".

11. **`_holds_secret` is misdescribed.** Decision 5 says "`secrets.scrub(value, env)[1]` not empty,
    as `enforce._holds_secret`"; `_holds_secret` tests `clean != value` (enforce.py:748 on landed
    main). **Change:** "a check for which `enforce._holds_secret(value, env)` is true gives no
    rule"; call it, do not re-implement it.

12. **The `.env` row makes a rule that can never strike.** A derived `Edit` check exempts files git
    does not track (`_in_glob(..., derived=True)`), and `.env` is untracked in practice.
    **Change:** keep the row, and add to Known limits: "a written rule on a file git does not
    track (such as `.env`) never strikes". No code.

13. **`<root>/.claude/CLAUDE.md` is also a project CLAUDE.md** in Claude Code, and CLAUDE.md
    `@path` imports load more files. **Change:** decision 3 adds `<root>/.claude/CLAUDE.md` right
    after `CLAUDE.md` (it is the owner's "CLAUDE.md" in its other place), and B2 gets a row for it;
    `@` imports go to Known limits. Reword B3's "`.claude/CLAUDE.md` under a temp HOME" to
    "`$HOME/.claude/CLAUDE.md` and `$CLAUDE_CONFIG_DIR/CLAUDE.md`" so the two are not confused.

14. **Header and pointers are out of date.** Job6 landed at e21dbd9 during this critique.
    **Change:** the header says main at e21dbd9 with job6 landed; Setup's "Before that, do nothing"
    becomes satisfied; the enforce.py lines move on landed main (`derive_check` 266, `_segments`
    382, `_written_paths` 404, `_in_glob` 447, `_in_context` 570, `on_UserPromptSubmit` 577,
    complaint sentence 634, `on_PreToolUse` 639, `_count` 689, `_holds_secret` 748, `cmd_strike`
    753, `cmd_unblock` 811); "### 6. Block a rule that keeps being broken" is README.md:170 (105 is
    "## The six jobs").

15. **`on_Stop` writes on every turn.** Decision 9 tops up `saved_seen` at each Stop. **Change:**
    write the ledger at Stop only when the set of active saved ids changed (one stat-free
    comparison with the stored list).

16. **Lane count.** With redteam-fix and jobs-2-3 in flight, this lane makes three (C-51). **Change:**
    add to Setup: the decisions lane does not start while these three run.
