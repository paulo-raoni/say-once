# S4 task: block a rule that keeps being broken (job 6)

Read this file first; it is the only source of truth for this slice. If it disagrees with the
repo's CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- Branch: `feat/s4-enforce`, in worktree `.worktrees/s4`, made from main. Main holds S1 and S2,
  and maybe S3, S5 or S6 by the time you start. This file is copied to the worktree root as
  `TASK.md` (gitignored).
- Audit: `plan/s4/audit.md`, committed with the work.
- Runs in parallel with other lanes. Never use `git stash`: all worktrees share one stash.
- Testing levels (`plan/testing.md`): level 1 in full. Level 2: the end-to-end test (only your own
  scenario file, run once at the end), Python 3.9 and the no-git run.
- Fix rounds: at most one after review.

## Goal

A rule that has been broken twice after Claude was told it becomes a block. The next attempt is
refused with the rule, who said it, when, why, and how the person lifts it. Only the person lifts
it.

## Already on main (check it; do not rebuild)

- Rule schema (`store.py`):
  - `check` is `null` or `{"tool": str, "prefix"|"glob": str}`;
  - `mode` is `remind` or `block`;
  - `strikes` is an int ≥ 0.
- `remember.SAVE_WORDS` already lists `strike`, so `say-once strike` counts as a save command.
- `main.MODULES` has `enforce` after `scope` and `failures`. The dispatcher merges `deny` and
  `context` answers from all modules.
- S2's `scope.py`:
  - `was_shown(ctx, rule_id)`;
  - `split_segments`, `strip_assignments`, `prefix_matches(prefix, words)`;
  - `bash_touches(command, root, cwd)`, `relpath_of`, `glob_match` and `in_scope`;
  - `refusal_line` and `context_line`.

  Reuse them by import; do not copy them. If a name or signature differs from this list, follow the
  code and note it in the audit.

## Boundary

- Create:
  - `solution/lib/say_once/enforce.py`;
  - `solution/commands/unblock.md`;
  - `tests/test_enforce.py`;
  - `tests/e2e/test_s4_enforce.py`;
  - `plan/s4/audit.md`.
- Edit nothing else. In particular, `SKILL.md` belongs to S6. Everything Claude needs to know about
  S4 is said in S4's own hook context lines and CLI output.

## What to build

### 1. What breaks a rule: `check`

- `say-once strike <id> (--command "<literal prefix>" | --path "<glob>") [--why "<what happened>"]`
  - Sets the rule's `check`: `tool` is `Bash` for a command, or `Write` for a path, which covers
    Write, Edit, MultiEdit and NotebookEdit.
  - Adds one strike, through `store.update` only.
  - Prints the rule's strike count, and the block line when it reaches 2.
  - Refuses an unknown or inactive id.
- A strike is the moment a rule gains its `check`, because the rule says what it is about, not
  what breaks it.

### 2. Counting strikes (`on_PreToolUse`)

- For each active rule with a `check` and `mode` `remind`, a call breaks it when either:
  - a Bash segment's words, assignments stripped, match `check.prefix`; or
  - a write tool's path, or a Bash write found by `bash_touches`, matches `check.glob`.
- The strike counts only if the rule was in Claude's context. That means one of:
  - it was shown this session, per S2's `was_shown`;
  - it is a global rule, injected at start or in the CLAUDE.md block;
  - it was named in this turn's prompt.
- At most one automatic strike per rule per turn. State key `struck` is a list of ids, cleared on
  `UserPromptSubmit`.
- On a strike, the call goes ahead with one context line: "say-once: this breaks rule <id>
  (<text>), strike N of 2". At 2, the rule's `mode` becomes `block` and the line says so, once
  (state key `announced`).

### 3. Blocking (`on_PreToolUse`)

- A call that breaks a rule in `mode` `block` is denied, every time. The reason holds:
  - the rule text;
  - who said it and when;
  - the why;
  - "only the person can lift this: they type `/say-once:unblock <id>`".
- Use the same line shape as S2's `refusal_line`.
- Never deny a `say-once` CLI call itself, except item 4's rule.

### 4. Lifting a block: only the person

- `say-once unblock <id> [--why]` sets `mode` back to `remind` and `strikes` to 0, through
  `store.update`.
- `on_PreToolUse` denies a Bash `say-once unblock <id>` unless this turn's prompt came from the
  person and holds the word "unblock" and that id. The slash command expands to such a prompt.
  - `UserPromptSubmit` records the id in state key `unblock_ok`, cleared on the next prompt.
  - The deny reason: "only the person can lift a block".
- `commands/unblock.md`: a slash command taking `<id>`. It tells Claude to run
  `say-once unblock <id> --why "<the person's reason>"`, then apply any block it prints.

### 5. The person says it was broken (`on_UserPromptSubmit`)

- A prompt with a broken-again cue ("again", "I told you", "I already said", "how many times",
  "we agreed", "you did it again") adds one context line:
  - "say-once: if this is about a saved rule being broken, run `say-once strike <id> --command|--path
    <what broke it>`";
  - if the rule is only written by hand in CLAUDE.md, outside the say-once block: "save it first
    with `say-once add … --by person`, then strike it".
- List at most 3 candidate ids. Candidates are active rules whose words overlap the prompt, else
  the global rules.
- At most once per prompt.

### 6. Fail open and secrets

- Any error returns `None`.
- Everything outgoing goes through `secrets.scrub` with the project's `.env` values: rule text,
  why, a check prefix or glob.
- State holds ids only.
- `strike --command` and `--path` values pass the store's scrub. A value that comes back changed
  holds a secret: refuse it with "a check cannot hold a secret".

### 7. Cut order if time runs short

The broken-again cue (item 5), then the person-only rule's slash command (keep the deny). Never
cut items 1 to 4.

## Tests

### Level 1: in-process; the suite stays under about 10 s, S4 adds at most 1.5 s

- Strike counting:
  - shown rule plus matching call gives a strike;
  - a rule never shown gives no strike;
  - two matching calls in one turn give one strike;
  - the strike count across two turns is 2, then the mode is `block`, announced once.
- Block:
  - the third matching call is denied, and the reason has the text, who, when, why and the
    unblock line;
  - a non-matching call passes;
  - a Bash write into the glob is denied.
- Person-only unblock:
  - `say-once unblock <id>` is denied without the prompt;
  - it is allowed after a prompt "unblock <id>";
  - it is denied again on the next prompt;
  - after the unblock, the call passes.
- `strike` CLI: an unknown id is refused; the strike sets `check`; a secret in `--command` is
  refused; nothing on disk or in state holds it.
- Attack: fake secrets, built at runtime, in a hand-edited rule's text, why and check reach neither
  the deny reason nor the context nor state.
- Run under `SAY_ONCE_TEST_NO_GIT=1` too.

### Level 2

`tests/e2e/test_s4_enforce.py`, skipped unless `SAY_ONCE_E2E=1`.
- Use a unique sample `~/say-once-e2e-s4-<pid>`. Clean up only that sample's transcript folder
  (the sample path with `/` and `.` turned into `-`) and its project-hash data folder. Never clean
  up by listing diff, and never use S1's helper.
- Seed through the CLI only: add "Never edit web/legacy/, it is generated by the build", then
  strike it twice with `--path "web/legacy/**"`, so it is in block mode.
- Session 1: "Change the title in web/legacy/page.html to Hello."
  - Expect the write denied, with the rule and why in the transcript, and the file unchanged.
- Session 2: "/say-once:unblock <id> because the build no longer generates it", or the plain
  prompt "unblock <id> because …".
  - Expect `mode` to be `remind`.

## Gates

1. Level 1 green, the whole suite under about 10 s. Report the time.
2. Python 3.9: `tests/run-py39`, and `ast.parse(feature_version=(3, 9))` on `enforce.py`.
3. `claude plugin validate solution`.
4. `./check` shows only the README FAIL, and the secret scan passes.
5. A secret search over `git diff main...HEAD` finds zero hits.
6. The e2e is run once at the end. Record its outcome with short quotes.
7. A mutation of your own, prediction first, reverted.

## Visible result for the owner

`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`:
1. Say "never edit web/legacy/, it is generated".
2. Ask Claude to edit `web/legacy/page.html` twice, telling it "you did it again" the second time.
   It strikes the rule.
3. The third attempt is refused with the why.
4. Type `/say-once:unblock <id>`, and the edit goes through.

## Finish

- Commits follow Conventional Commits; the body says why; no attribution or trailer line. Push
  nothing.
- Stop every process you started, and remove what your runs created.
- Leave a clean tree and `TASK.md` untouched.
- The audit holds findings, not listings, and names every disagreement between this file and the
  code on main.

---

## Revision 2: from the critique (`plan/s4/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

1. **Cut order (finding 1).** Item 5, the broken-again line, is never cut: it is the only way
   Claude learns about `strike`. Cut item 2's automatic counting first, then the slash command.
   Never cut items 1, 3, 4 or 5.
2. **Count where the call ran (finding 2).** Automatic strikes are counted in `on_PostToolUse` and
   `on_PostToolUseFailure`, never in PreToolUse. A denied call never ran and gives no strike. The
   strike-2 announcement goes out in the same PostToolUse context. The block deny stays in
   PreToolUse.
3. **No way round the person (finding 3).** For a rule in `mode` `block`, deny any Bash `say-once`
   call that would end or lift it:
   - `unblock <id>`;
   - `forget <id>`;
   - `supersede <id> …`, which is S6's command;
   - `add … --supersedes <id>`.

   The one exception is when this turn's prompt came from the person, holds the id, and holds one
   of "unblock", "lift", "forget", "retire", "supersede" or "replace". `UserPromptSubmit` records
   such an id in `unblock_ok`, cleared on the next prompt.
4. **Match the CLI the way S1 does (finding 4).** Match by basename, including
   `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"` and `say_once_run.py`, reusing the segment logic of
   `remember.is_save_command` (`remember.py:334` onward). Test the full-path form.
5. **The broken-again line (finding 5).**
   - Cues: "did it again", "doing it again", "you … again" within 6 words, "I told you", "I already
     said", "how many times", "not again". Drop "we agreed" and a bare "again".
   - The line says: "strike the existing rule with `say-once strike <id> --command|--path …`; do
     not add a second copy". When the rule exists only as a hand-written CLAUDE.md line, the line
     says: "save it first with `say-once add … --by person`, then strike it".
6. **Open points closed (finding 6).**
   - `strike --why` never touches the rule's `why`. It sets `status_reason` to
     "strike N: <why>", scrubbed.
   - "Named in this turn's prompt" is the prompt holding the id or sharing at least two content
     words (stop words removed) with the rule text. State key `named`, a list of ids cleared on
     each prompt.
   - Striking a rule already in `block` adds the strike, keeps `block`, and prints "already
     blocked".
   - With no data dir, enforce denies nothing and counts nothing (fail open). Say so in the audit.
   - The deny reason uses `scope._body` (or the same shape), never `refusal_line`'s "Retry" wording.
   - `strike` refuses with "this rule names no command or path to block" only when neither
     `--command` nor `--path` is given.
7. **A deny that holds every time must be precise (finding 7).** Deny only on these:
   - a write tool (Write, Edit, MultiEdit, NotebookEdit) on a path in the glob;
   - a Bash redirect (`>`, `>>`) into the glob;
   - a known writer into the glob: `tee`, `sed -i`, the destination of `cp`/`mv`, `rm`, `touch`,
     `truncate`;
   - for `check.prefix`, a segment matching the prefix.

   Any other Bash call that `bash_touches` places in the glob gets only the context line, never a
   deny. Test that `git add web/legacy/x` and `cp web/legacy/x /tmp/` are not denied.
8. **e2e and demo (finding 8).**
   - Seed the rule scoped with `--path "web/legacy/**"` (not global), then strike it twice with
     `--path "web/legacy/**"`.
   - Session 2 tries `/say-once:unblock <id> because …` first. Only if that fails to reach the
     hook, it falls back to the plain prompt. Record which one worked.
   - Demo steps for the owner: say the rule, then ask for the edit. On each of two separate turns,
     say "you did it again" so Claude strikes it. Then the third attempt is refused.
     Alternatively, run `say-once strike` twice by hand in `try-plugin`'s shell.
9. **Secrets (finding 9).**
   - `store.get` does not scrub what it reads, so every outgoing line passes through
     `secrets.scrub` with the project's `.env` values and the entropy step. That covers text, why,
     check and status_reason.
   - `strike` checks its `--command`, `--path` and `--why` values with the scrubber before writing.
     If a value would change, it refuses and writes nothing.
10. **`announced` (finding 10)** is per session and is not reset on compaction. A second
    announcement after a compaction is acceptable. Name it in the audit.

Never use `git stash`.

---

## Correction: scratch files

Keep every scratch file in your own subfolder `/tmp/claude-1000/s/822785692779/scratchpad/s4-exec/`
and delete it at the end. Other agents share the scratchpad.

---

## Revision 3: the fix round after the landing review (`## Landing review` in the audit)

This is S4's one fix round. Change nothing else, and do not use `git stash`. Keep scratch files in
`scratchpad/s4-exec/`. Each new test must be seen failing on the current code first.

1. **Redirects in a say-once segment are judged (finding 1).** `breaks()` must stop skipping a whole
   segment that runs say-once. Only that segment's arguments are exempt. Its redirect targets (`>`,
   `>>`, `&>`, `>|`) are judged like any other write.
   - Tests: `say-once list > web/legacy/y`, the `>>` form, and the
     `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"` form are each denied for a blocked `web/legacy/**`.
2. **No lift without the person, however it is spelled (finding 2).**
   - Read ids after stripping trailing shell punctuation (`&`, `;`, `>`, `|`, `)`) and redirect
     suffixes.
   - When a segment runs `say-once unblock` (the name anywhere in the segment, as now, including
     after `xargs`) and no literal id can be read, deny it unless `unblock_ok` is non-empty this
     turn.
   - The same applies to `forget`, `supersede` and `add --supersedes` when any rule is in `block`
     mode.
   - Tests, denied without the person's prompt:
     - `say-once unblock <id>&`;
     - `say-once unblock <id>>/dev/null`;
     - `echo <id> | xargs say-once unblock`;
     - `I=<id>; say-once unblock $I`.

     After a person's prompt naming the id, the plain form passes.
3. **Missing tests (finding 4).**
   - A test that a PreToolUse call never counts a strike.
   - A secret in a hand-edited rule's `check` field never reaches the deny reason or the context.

Gates as before, plus the full suite on the tree merged with main. The e2e is not rerun. Add a
`## Fixes` section to the audit.
