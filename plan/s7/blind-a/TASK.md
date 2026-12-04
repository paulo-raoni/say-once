# S7 lane "blind-a": rules without a reason, and strikes that happen on their own

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- **Branch:** `fix/blind-a`, in worktree `.worktrees/blind-a`, made from main. This file is copied
  to the worktree root as `TASK.md`.
- **Audit:** `plan/s7/blind-a/audit.md`, committed with the work. It records the model you ran on
  and the model of every live run.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/blind-a-exec/`.
- **Source:** the blind grader's report `plan/s7/blind-grading.md`, findings 1 and 4, with their
  moments in the appended battery. Read them first.
  - Before fixing, reproduce each finding's moment at hook level. Write it as a test that fails on
    main.
  - After fixing, rerun that moment live once on Sonnet, in a throwaway project, with try-plugin's
    flags.
  - The grader's projects excluded the person's global `~/.claude/CLAUDE.md` through
    `claudeMdExcludes` in `.claude/settings.local.json`. Do the same in your live projects.
- **Parallel lanes own other files:**
  - `secrets-instr` owns `guard.py` and `secrets.py`;
  - `secrets-store` owns `store.py` and `main.py`;
  - `blind-b` owns `expire.py` and `failures.py`;
  - `e2e-models` owns `tests/e2e/`.

## Boundary

- Edit `solution/lib/say_once/remember.py`, `solution/lib/say_once/enforce.py` and
  `solution/skills/say-once/SKILL.md`.
- Create `tests/test_blind_a.py`.
- Adjust existing tests only where the new behaviour is the point, and name each one in the audit.
  Never loosen a test.

## What to build

1. **A rule given without a reason is saved at once (finding 1).**
   - SKILL.md and remember's nudge say: save the rule now, with `--why` left out (stored as "not
     given"). Then ask the person why, once. If they answer, re-add with `--why` and
     `--supersedes <id>`.
   - Never end a turn having asked "why?" without saving.
   - The Stop backstop already blocks once when a strong cue is pending and nothing was saved.
     Check, in the grader's moment, why it did not fire. Fix it inside `remember.py` if the cause is
     there, and say what it was.
2. **Strikes happen without Claude choosing them (finding 4).**
   - In `enforce.py`, on PostToolUse after a Bash `say-once add` that printed `saved <id>`: if the
     rule forbids something it names, set its `check` through `store.update`.
     - A **path rule**: one with `scope.paths`, whose text says "never", "don't", "do not", "no
       edits", "leave … alone" or "must not". Its `check` is the first path glob, with tool `Write`.
     - A **command rule**: one whose text forbids a command it names in `scope.commands`. Its
       `check` is that prefix, with tool `Bash`.
   - S4's automatic strike counting then works without `strike`.
   - Tests:
     - "never edit generated/" with `--path 'generated/**'` gets its `check`;
     - "always run lint before commit" gets none;
     - three edits in three turns after the rule was shown give 2 strikes, then a block.
   - The "you did it again" line must tell Claude to run `say-once strike`, never to add a
     CLAUDE.md line instead. Opus did the latter in the grader's run.
3. **Do not block work the rule never meant (finding 10).** This item is to be cut first if time
   runs short. A block on a path glob refuses Write to a file that did not exist when the rule was
   saved, but only for files created by a command, as with `npm run migrate:new`. Record the
   approach in the audit; if it needs `scope.py` or `store.py`, report it as blocked instead.

## Gates

1. The fast suite, timed.
2. The no-git run.
3. `tests/run-py39`.
4. `claude plugin validate solution`.
5. `./check`: only the README FAIL; the secret scan PASS.
6. A secret search over `git diff main...HEAD`.
7. A mutation, with the prediction written first.
8. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
   after.
9. The two live Sonnet reruns.
   - Clean up only your own project, its transcript folder (every non-alphanumeric character of
     the path turned into `-`) and its data folder.
   - No `claude -p` of yours may be left running.

## Finish

- Conventional Commits, one commit per item. No attribution or trailer line.
- Push nothing.
- Clean tree, and `TASK.md` untouched.

---

## Revision 1 (before dispatch): from the e2e-models Opus run

4. **`say-once block` must not claim CLAUDE.md is up to date when it is not.**
   - With an empty block, and a CLAUDE.md that holds no say-once markers, `say-once block` says
     "CLAUDE.md already holds this block; nothing to apply". Find out whether that is right.
     - An empty block with no markers is in fact up to date.
     - Markers that still hold an old line are not, and Claude must be told to remove it.
   - Fix it in `remember.py` if it is wrong, with a test.
   - The context: in `test_s6_tidy` on Opus, the pnpm rule was scoped to commands, so it is not in
     the block, while the CLAUDE.md check failed. Say in the audit what CLAUDE.md held, and whether
     the old npm line stayed.
   - The e2e check stays as it is.

---

## Revision 2: from the critique (`plan/s7/blind-critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

**Where the sources are:** `plan/s7/blind-grading.md`, `plan/s7/blind-critique.md` and
`plan/s7/red-team.md` are not in your worktree. Read them read-only from
`/home/raoni/projects/say-once/plan/s7/`. Never write there.

1. **Item 1, why the backstop never fired (finding 4).**
   - Every grader prompt without a reason was a weak cue. Make `always` and `never` used as orders
     strong cues. Exclude "never mind", "never seen", "always been", and these words in a
     question.
   - Let dots inside paths through the "leave … alone" pattern ("Leave Checkout.jsx alone").
   - Change the Stop message to "save it now, then ask why".
   - Record in the audit that this widens the strong cues, and why: the grader lost the rule.
   - S1's and S6's cue tests must still pass.
2. **Item 1, one wording, and adding the reason later (finding 5).**
   - Make the "save now, ask once" wording the same in `NUDGE`, `PROTOCOL` and SKILL.md.
   - Add `say-once why <id> "<reason>"`. It sets `why` through `store.update`, scrubbed, and keeps
     the rule's scope. SKILL.md points at it instead of a re-add.
3. **Item 2, narrowed (findings 1, 2 and 6).**
   - Derive an automatic `check` only for path rules whose text forbids changing the path itself:
     "never edit", "never touch", "never modify", "do not edit", "don't touch", "leave … alone",
     "frozen", "read-only", "generated".
   - A rule about how to write code inside the path ("never use console.log") gets no `check`.
   - No automatic command `check` at all.
   - Add the grader's complaint wording to the broken-again cues: "keeps getting broken",
     "has to stop", "again and again", "every time".
   - The line says: "strike once per reported break, up to two".
   - Tests:
     - "never use console.log" scoped to `packages/api/**` gets no `check`;
     - "leave generated/ alone" scoped to `generated/**` does.
4. **Item 3 is kept, not cut first (finding 3).** A write to a file git does not track is neither a
   strike nor a block. Without git, nothing changes. If this needs `scope.py`, report it as
   blocked.
5. **Revision 1 item 4, re-scoped (finding 12).** `say-once block` is right; only its wording
   misleads when CLAUDE.md has no markers.
   - Fix the wording in `_block_report`.
   - In SKILL.md, say that project-wide conventions ("we use pnpm") are saved without scope, and that
     a contradicted hand-written CLAUDE.md line is replaced, not kept.
6. **SKILL.md for end conditions (finding 11).** A PR number or an event goes to `--until-text`.
   Never stop to ask for a branch name.
7. **Files you may not touch (finding 16).**
   - `tests/test_hooks.py`, `tests/test_dispatcher.py` and `tests/test_store_state.py` belong to
     secrets-store.
   - Any `check` derivation inside `cmd_add` needs a lazy import, because `enforce` imports
     `remember`.

---

## Revision 3: fix round from the landing review (verdict "rework": block regressions)

The review is appended to `plan/s7/blind-a/audit.md` in your worktree. Where this revision and the
text above disagree, this revision wins. Each item gets a test that fails before the fix.

1. **The untracked exemption applies only to derived checks, and only safely (review must-fix
   items 1 to 4).**
   - `derive_check` returns `tool: "Edit"`, a marker that needs no `store.py` change. The exemption
     applies only to a check with `tool == "Edit"`.
   - `say-once strike` already rewrites the check to `tool: "Write"`. Confirm this, and test that
     after a person's strike a new file in the folder is refused.
   - A file is exempt only if git lists it as untracked and **not ignored**
     (`git ls-files --others --exclude-standard`). Nothing is exempt in a repository with no commits
     yet (`git rev-parse --verify HEAD` fails). Without git, nothing changes.
   - Tests:
     - "nothing new in vendor/" and "never add files to migrations/", each blocked by the person,
       refuse a Write of a new file and a `cp` into the folder;
     - a no-commit repository still blocks an Edit of an existing file;
     - a gitignored `generated/` still collects strikes;
     - the `npm run migrate:new` case stays allowed.
2. **The word "generated" (review must-fix item 5).** It derives a check only as "generated
   files", "generated code" or "is generated" naming the scoped path itself. "Use the generated
   client in api/, never hand-roll fetch" gets no check. These also get none:
   - "Never modify existing tests";
   - conditional rules ("without a migration", "without asking <name>").
3. **Bug reports are not rules.** "Always" or "Never" followed by a failure verb (fails, breaks,
   crashes, errors, hangs, times out, returns, shows, happens) stays a weak cue. Add the review's
   13 bug-report prompts as a test that must stay weak, and its 16 real rules as one that must stay
   strong.
4. **Suite time (review question 7).** The lane added 3.7 s, against a 1.5 s budget.
   - Call the command-line tool in-process in the `Derived` tests and in the other new tests that
     start processes, as the existing tests do through their helper.
   - Report the new time; the lane's increase must be under 1.5 s.

Gates: the same as before, plus the merged tree with current main (`1e646cf` or later).
- Commit as `fix(enforce)` / `fix(remember)` / `test`.
- Append a `## Fix round` section to the audit.
