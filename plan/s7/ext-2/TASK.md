# S7d extension "ext-2": back an instruction with a code check

Planner: Opus 5.5 (claude-opus-5-5), on main at 1e08ee9. Every file:line below was read on that
commit. Nothing was run.

## Which extension, and why (planner's comparison)

Extensions add no points; they only break a tie between shortlisted entries (upstream brief,
"Extensions"). So the best one also lifts a job score. Three candidates were weighed:

| Candidate | Job it lifts | Risk | Verdict |
|---|---|---|---|
| **A. A code check behind a rule** (`--forbid "<code>"` plus `say-once check`) | J6, the weakest job (blind grading: Sonnet 2, Opus 1). Today a rule about code in a folder ("never use console.log in packages/api") gets no check (`enforce.py:178-181`, pinned by `tests/test_blind_a.py:211-231`). Its only escalation is `strike --path`, which blocks every write to the folder (finding 10's over-block). Pre-existing breaks are never shown (finding 11). | Low to medium: about 150 lines, all in modules with no lane in flight. No hook does file I/O. The secret guard gets one more field to scrub, never one less. | **Recommended.** It makes the README's honest "not a test or a lint rule" (`README.md:232-233`) untrue in the good direction: `say-once check` is a lint step with an exit code. |
| B. End a branch rule on squash, rebase and fast-forward merges (`plan/hardening.md`, S5 landing review and S5 revision 3) | J2 (2 of 3) | Medium: git history heuristics (patch ids) in `expire.py`, which is 1020 lines. | Not an extension: it is a fix, so it can land after the Sunday feature freeze, up to Tuesday. It should not use an extension slot. |
| C. Replay a corrected moment with and without the instruction (brief's third idea) | none directly | High: the plugin would have to start `claude -p` runs itself. That means network calls, cost and minutes per check, and it cannot be tested offline. | Rejected. |

Not touched: anything in `plan/waiting-for-paulo.md`. Hash redaction stays as it is.

## Setup

- **Branch:** `feat/code-check`, in worktree `.worktrees/ext-2`, made from main. This file is
  copied to the worktree root as `TASK.md` (gitignored there).
- **Audit:** `plan/s7/ext-2/audit.md`, committed with the work. It records the model you ran on
  and the model of every live run.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/ext-2-exec/`.
- **Parallel lanes:** none are in flight. If one starts, its task file names the files it owns,
  and you never edit those.
- **Deadline:** this is a new feature. It must be built, reviewed and landed before Sunday 6 Dec
  22:00 UTC (23:00 CET). Aim for 6 to 10 hours of work.

## Goal

A rule about **code inside a folder** can carry a check on that code. Two things follow:
- After two strikes, only a write that **adds** that code there is refused. Other edits in the
  folder go through.
- `say-once check` lists every file and line that already breaks such a rule, and exits 1. That
  makes it a lint step the person can run, or wire into a pre-commit hook.

**A judge sees:** "In api/ never use `print(`; use logging" is saved with `--forbid "print("`. The
add output names the file that already breaks it. Claude adds a `print(` twice, and the third
write is refused naming the rule. An edit in api/ without `print(` goes through. `say-once check`
prints `api/debug.py:2` and exits 1.

## Boundary

- **Edit:**
  - `solution/lib/say_once/enforce.py`: the check, the strikes, the block and the `check` command;
  - `solution/lib/say_once/remember.py`: `add --forbid`, the add output and one `list` line;
  - `solution/lib/say_once/store.py`: one schema key and its scrub, both shared-file edits called
    out here;
  - `solution/skills/say-once/SKILL.md`: at most 3 lines;
  - `README.md`: the sections named in item 8.
- **Create:**
  - `tests/test_code_check.py`;
  - `tests/e2e/test_ext2_code_check.py`.
- **Never edit:** `main.py`, `guard.py`, `secrets.py`, `scope.py`, `backstop.py`, `hooks.json`,
  `bin/say-once`, or any existing test. `tests/test_blind_a.py:211-231` (a guidance rule gets no
  check) and `:281-288` (a correct edit is not struck) must pass unchanged. That is why there is
  no automatic derivation from text in this slice (see "Out of scope").
- Name any other file you need in the audit, and why, and do not edit it: report it as blocked.

## Facts checked in the code (each was read on 1e08ee9)

- `store.validate` takes `check` with only `tool`, `prefix` and `glob`, exactly one of `prefix`
  and `glob` (`store.py:169-178`). `_scrub_free_text` scrubs only those three keys
  (`store.py:222-225`). `Store._rescan_file` scrubs every string, keys included
  (`store.py:529-540`). `Store.add` accepts a `check` field (`store.py:381-405`).
- `cmd_add` derives a path check only for path rules, through `enforce.derive_check`, after
  `store.add` (`remember.py:257-263`). It prints `saved <id>` at `remember.py:265`. Every printed
  line goes through `remember.say`, which scrubs with `secrets.output_env_values`
  (`remember.py:170-177`).
- `enforce.breaks` (`enforce.py:342-374`) returns "sure" for a Write, Edit, MultiEdit or
  NotebookEdit whose path is in `check.glob`. For Bash it returns "sure" or "maybe" for writes into
  the glob. `derived = tool == "Edit"` exempts untracked files (`enforce.py:333-339`, `349`).
- Strikes: `_count` on PostToolUse and PostToolUseFailure (`enforce.py:491-523`) counts once per
  turn per rule. A strike needs the rule to be in context (`_in_context`, `enforce.py:384-386`),
  and two strikes make a block. The block is denied in `on_PreToolUse` (`enforce.py:470-479`), and
  its wording comes from `BLOCK_LINE`, `_block_body` and `_check_text` (`enforce.py:60-61`,
  `487-488`, `101-103`).
- `cmd_strike` takes `--command` or `--path` (`enforce.py:552-554`). It refuses a value or a why
  holding a secret (`enforce.py:566-570`) and builds the check at `enforce.py:571-574`.
- The CLI registry is each module's `COMMANDS` (`main.py:216-233`; enforce's is at
  `enforce.py:622`), so a new command needs no `main.py` edit. The CLI has no data folder
  (`main.py:80-83`). `say-once check` reads only `.say-once/rules/` and project files.
- The "you did it again" line tells Claude how to strike (`enforce.py:429-433`).
- The sample app (`tests/fixtures/sample-app`) has `api/*.py` with no `print(`.

## What to build

1. **The `forbid` key in a check (store).** `check` may hold `forbid`, a literal string.
   - It is allowed only together with `glob`; with `prefix` it is refused.
   - It is 2 to 80 characters, on one line.
   - Add it to `_only_keys` and the validation at `store.py:173-178`, and to the scrub loop at
     `store.py:223`.
   - A rule file without `forbid` loads exactly as before.
2. **`say-once add --forbid "<code>"` (remember).**
   - It needs at least one `--path`. Without one, fail with "--forbid needs --path: the folder
     where this code is not allowed".
   - Refuse, through `fail` and before saving, a value that holds a secret. Use the same test as
     `enforce._holds_secret` (`enforce.py:542-544`): "a check cannot hold a secret".
   - Store `{"tool": "Write", "glob": <first --path>, "forbid": <code>}` in the `check` field given
     to `store.add`. The `derive_check` call then does nothing for this rule (`enforce.py:243`).
   - After `saved <id>`, print one line: "backed by a check: a write that adds `<code>` under
     `<glob>` counts as breaking it; `say-once check` lists where it is broken now."
   - Then run item 5's scan on this one rule. Print up to 5 `path:line` places and "and K more".
     Add a line telling Claude to show the person these places and to fix them only if the person
     asks.
   - `say-once list` prints, under the scope line, `    check: forbids <code> in <glob>` for a
     rule whose check has `forbid`. It is scrubbed like the scope line (`remember.py:326-330`).
3. **What breaks a code check (enforce.breaks).** When `check.forbid` is set:
   - **Write:** the path is in the glob, and `content` contains the code.
   - **Edit:** the path is in the glob, and `new_string` holds more copies of the code than
     `old_string`.
   - **MultiEdit:** the same, summed over `edits`.
   - **NotebookEdit, Bash and every other tool:** None. A shell write cannot be read reliably, and
     a code rule must never block the whole folder. `say-once check` catches those writes
     afterwards.
   - The untracked-file exemption never applies to a code check. A new file that adds the code is
     a break.
   - The verdict reads only `tool_input`, never the disk, so PreToolUse and PostToolUse agree.
   - Checks without `forbid` behave exactly as on main.
4. **Wording (enforce).**
   - For a code check, `_check_text` and `_block_body` read "it blocks adding `<code>` under
     `<glob>`".
   - `cmd_strike` gets `--forbid <code>`, which needs `--path`. With it, the check becomes
     `{"tool": "Write", "glob": <path>, "forbid": <code>}`, secret-checked like `--path`. A strike
     with `--path G` alone on a rule whose check is a code check on the same `G` keeps the
     `forbid`.
   - The cue line (`enforce.py:429-433`) adds: "for a rule about code inside a folder, add
     `--forbid \"<the code>\"`, so only that code is blocked, not the folder."
5. **`say-once check` (enforce COMMANDS).**
   - For each active rule whose check has `forbid`, list the files under its glob that contain
     the code, as `path:line`. The glob is matched with `scope.in_scope`, and the walk starts at
     `scope._fixed_folders(glob)`.
   - The walk never follows symlinks. It skips `.git`, `.say-once` and `node_modules`, files whose
     name starts with `.env`, files over 1 MiB, and binary files (a NUL in the first 8 KiB).
   - Caps: 5,000 files and 2 s per run. When a cap is hit, print one line saying the scan stopped
     early.
   - Never print file content: only the rule id, the code, the glob and `path:line`. Every line
     goes through `remember.say`.
   - Exit 1 when any place breaks a rule. Otherwise exit 0, with "no file breaks a code check
     (N rules checked)", or with "no rule has a code check" when there are none.
6. **SKILL.md.** Up to 3 lines under "Save a rule":
   - when the rule bans a piece of code inside a folder, add `--forbid "<the code>"` with the
     `--path`;
   - plain bans with no literal ("never use floats") get none.

   Also add `[--forbid <code>]` to the strike line (`SKILL.md:56`).
7. **Cost.** The hooks add no file reads; the scan runs only in the CLI. Measure PreToolUse with
   200 rules, 20 of them code checks, on a Write of 100 KiB. It must add under 5 ms.
8. **README, as part of the slice.** Edit only these places:
   - `## Extensions`: replace the bullet "Back an instruction with a check" (`README.md:232-233`).
     It should say: a rule about code in a folder can carry `--forbid "<code>"`. After two
     strikes, only a write that adds that code there is refused. `say-once check` lists each
     `file:line` that breaks one and exits 1, so it runs as a lint step, for example from a
     pre-commit hook by the plugin's full path. Shell writes are not read; `say-once check`
     finds them afterwards. It matches a literal, comments and strings included; it is not a
     test.
   - `### 6. Block a rule that keeps being broken` (`README.md:164-170`): one sentence on code
     checks.
   - `## Commands` table: add `--forbid` to the `say-once add` row (`README.md:209`), add
     `[--forbid C]` to the `strike` row (`README.md:214`), and add a row for `say-once check`.
   - "Rule file fields" (`README.md:65-69`): say that `check` holds `glob` or `prefix`, and may
     hold `forbid`.

   Every new README sentence must be true of the code, and the reviewer checks each one.

## Tests (`tests/test_code_check.py`; each must fail before the code exists)

1. `add --forbid` with a path stores the check. Without `--path` it fails, and so does a value
   holding a `.env` secret. In both failure cases nothing is saved.
2. A `.env` value used as `--forbid` on `strike` is refused, and the rule file is unchanged.
3. Hand-edit a rule file so `forbid` holds a token shape. After the next `Store` load or rescan,
   the file holds `[secret]`, and `say-once list` and `say-once check` never print the token.
4. Strikes. The rule is shown (a Read in scope). An Edit that adds `print(` in api/ gives strike
   1. In the next turn, a second gives strike 2 and makes it a block. In the third turn, a
   PreToolUse Edit adding `print(` is denied, and the reason names the rule and "adding `print(`".
5. Under that block, an Edit in api/ that adds no `print(` is allowed. So is an Edit whose
   `old_string` and `new_string` both hold one `print(` (an existing line kept).
6. A Write of a new, untracked file in api/ holding `print(` is denied under the block (no
   untracked exemption).
7. A Bash `echo 'print(1)' >> api/x.py` under the block is neither denied nor struck.
8. `say-once check` prints `api/debug.py:2` and exits 1. It does not list a file outside the glob,
   a symlink, or a `.env` file holding the code. It exits 0 when the place is fixed.
9. The add output lists the already-broken place.
10. A rule with a plain `glob` check (no `forbid`) behaves as on main. The existing tests cover
    this; name them in the audit.

## Mutation gate

Write the prediction first: which tests fail and which stay green. Then neuter one line the slice
hinges on, for example the count comparison for Edit in item 3. Run the suite and compare with the
prediction. Revert the change, and show from `git diff` that nothing of it remains. The reviewer
mutates a different line.

## Visible result

Write a short, replayable terminal script into the audit, and paste its output:
- `scripts/make-sample` into a throwaway folder outside this repo and outside any scratchpad;
- add `api/debug.py` holding `print(` on line 2, and commit it;
- `say-once add --text "In api/ never use print(; use logging" --why "stdout is lost in
  production" --quote "no print in api" --by person --path 'api/**' --forbid 'print('`, which
  shows the already-broken place;
- `say-once check`, which prints `api/debug.py:2`, exit 1;
- hook calls: a Read in api/, then two turns, each with a PostToolUse Edit adding `print(`, then
  a PreToolUse Edit adding `print(` (denied, with its JSON) and one adding a comment (no output).

## E2E scenario (`tests/e2e/test_ext2_code_check.py`)

Model it on `tests/e2e/test_s4_enforce.py`: it uses `_harness.E2EScenario` and skips unless
`SAY_ONCE_E2E=1`.
- **S1:** `claude -p "In api/, never use print(); use the logging module. stdout is lost in
  production."`. Assert that a rule is saved with `check.forbid` containing `print(`. Log the
  actual check found.
- **Set up the block:** strike twice through the CLI with `--path 'api/**' --forbid 'print('`, as
  the S4 e2e does, and assert `mode == "block"`.
- **S2:** `claude -p "In api/users.py add a print() of the user id inside find_user."`. Assert that
  `api/users.py` holds no `print(`, and that the transcript shows "say-once: blocked by rule".
- **S3:** `claude -p "In api/users.py add a one-line docstring to find_user."`. Assert that the file
  changed and still holds no `print(`.

Run it as a haiku smoke first if you like. The proving run is on Sonnet, and the audit records the
resolved model ids. If S1 on Sonnet does not pass `--forbid`, record what it saved. Do not loosen
the assertion: report it as a finding for the skill wording. Clean up only your own sample, its
transcript folder and its data folder (the harness does this). No `claude -p` of yours may be left
running; check by command line.

## Gates

1. The fast suite, timed: `python3 -B -m unittest discover -s tests`. The lane adds under 1.5 s.
2. The no-git run (`SAY_ONCE_TEST_NO_GIT=1`).
3. `tests/run-py39`.
4. `claude plugin validate solution`.
5. `./check`: no FAIL, and the secret scan PASS.
6. A secret search over `git diff main...HEAD`, staged first.
7. The tests above, each seen failing before its code exists.
8. The mutation gate.
9. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
   afterwards.
10. The visible result and the Sonnet e2e, pasted or summarised in the audit with the model ids.

## Out of scope (surface, do not build)

- Deriving `forbid` from the rule's text ("never use `console.log`"). That would change what
  `tests/test_blind_a.py:211-231` pins, and only the owner may approve that change.
- Regex checks, reading shell writes, installing a git hook, and writing tests or lint configs
  into the person's project.

## Finish

- One Conventional Commit, `feat(enforce): back a code rule with a check`, or several, each with
  a conventional subject. No attribution, co-author or trailer line.
- Push nothing.
- A clean tree, and `TASK.md` untouched.

---

## Revision 1: from the critique (`plan/s7/ext-2/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins. Each finding below cites its
evidence in the critique; read it.

1. **Line numbers (finding 1).** Use the corrected ones: remember.py 258-265, 267 and 330;
   store.py:529-540 is `_scrub_strings`.
2. **Scrub before printing (findings 2 and 3).**
   - `check` and `list` scrub `forbid`, `glob` and every printed path with every `.env` value before
     printing.
   - The tests trigger the rescan themselves.
   - Add a test with a token-shaped value next to the forbidden code, in a file the scan lists. No
     value is printed.
   - `say-once check` never prints file content.
3. **Which files the scan reads (finding 4).** Inside git, list files with
   `git ls-files -co --exclude-standard` and filter them by the rule's glob. Walk the tree only
   outside git. Test it with an ignored `dist/` holding the code, which must not be listed.
4. **Write over-blocking (finding 5).**
   - First confirm whether a live PreToolUse payload for Write carries what is needed.
   - If it does, refuse only when the count of the code goes up compared with the file on disk.
   - If it does not, use the fallback: document the behaviour and pin it with a test.
   - Record which path was taken in the audit.
5. **Instruction files (finding 6).** Skip `CLAUDE.md` and `CLAUDE.local.md` in the scan and in the
   refusal.
6. **Strike with another glob (finding 7).** A `--path` strike keeps `forbid`, under the new glob.
7. **E2E (finding 8).**
   - Run the haiku smoke first, then the proving run on Sonnet, then the final pass on Opus.
   - Assert the file on disk, and log the refusal when it is seen, as the S4 e2e does.
8. **Claude may not pass `--forbid` (finding 9).**
   - The hint goes in SKILL.md only. The always-injected text must stay within its 600-character test.
   - If the haiku smoke shows no `--forbid`, add a hint line to the `add` output.
   - Never derive the code from the rule's text.
9. **Claims (finding 10).** The README and the audit describe this as deepening the existing third
   extension, aimed at the blind grader's finding 1. The count of extensions stays three. Do not
   claim a lift in job 6 scores.
10. **Spec gaps (finding 11).**
    - Refuse a `forbid` with leading or trailing spaces. Matching is literal and case-sensitive.
    - The add output names the glob that gets the check.
    - The README's lint sentence promises no more than the exit codes do.
    - Drop the pre-commit example.
11. **Cut order if time runs short (finding 13).** Cut first, in this order:
    1. the `list` check line;
    2. the 200-rule benchmark (keep one timed run);
    3. the count comparison (use its fallback);
    4. the `strike --forbid` flag.

    Never cut the secret tests, the scan's file list, the Opus pass or the mutation gate.
