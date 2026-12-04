# S6 task: keep the instructions clean (job 5)

Read this file first; it is the only source of truth for this slice. If it disagrees with the
repo's CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- Branch: `feat/s6-tidy`, in worktree `.worktrees/s6`, made from main. This file is copied to the
  worktree root as `TASK.md` (gitignored).
- Audit: `plan/s6/audit.md`, committed with the work.
- Runs in parallel with other lanes. Its files (below) are touched by no other lane.
- Testing levels (`plan/testing.md`): level 1 in full; level 2's end-to-end (one scenario file, run
  once at the end), Python 3.9 and no-git runs.
- Fix rounds: at most one after review (`plan/slices.md`).

## Goal

A changed decision replaces the old line instead of adding one that contradicts it; CLAUDE.md's
say-once block stays short with no duplicates; rules repeated by hand elsewhere in CLAUDE.md are
pointed out for merging.

## Already done by S1 (check on main; do not rebuild)

- `say-once add --supersedes <id>` sets the old rule to `superseded` with `superseded_by`, and the
  printed block no longer holds it (`remember.cmd_add`).
- `add` lists active rules with an overlapping scope, and for global rules all other global rules
  (`store.Store.overlapping`).
- The block keeps a 25-line budget and lists the rest as "injected at start"
  (`store.block_rules`).
- SessionStart does not recall rules already in the block on disk (`store.in_block_on_disk`).

## Boundary

- Create: `solution/lib/say_once/tidy.py`, `tests/test_tidy.py`, `tests/e2e/test_s6_tidy.py`,
  `plan/s6/audit.md`.
- May edit, only as stated below: `solution/skills/say-once/SKILL.md` (the "After `add`" section
  and one line under "Other commands"), and in `solution/lib/say_once/remember.py` only the
  `_WEAK_CUES` and `_STRONG_CUES` lists.
- Do not edit any other file. Do not touch the scrubber (`secrets.py`): any change there that
  could let more through waits for the owner.

## What to build

### 1. `say-once tidy` (in `tidy.py`'s `COMMANDS`)

Read-only report for Claude, at most about 40 lines:
- **Duplicate or near-duplicate active rules:** same scope and the same text after normalising
  (lowercase, punctuation and stop words removed), or one text's word set contained in the other's
  with Jaccard ≥ 0.6. For each pair: both ids, both texts, and the suggestion
  `say-once forget <older id> --why "duplicate of <newer id>"`.
- **Possible contradictions** for Claude to judge, never decided by the script: active rules with
  the same scope that share a tool or command word and differ in a negation or in the tool named
  (`npm`/`pnpm`/`yarn`, `pip`/`uv`/`poetry`, `jest`/`vitest`, a short fixed list of alternatives,
  plus `never`/`always`/`don't`). Each pair has its ids and texts, and the line: "if the newer one
  replaces the older, run `say-once forget <older> --why "superseded by <newer>"`".
- **CLAUDE.md lines outside the say-once block that repeat an active rule:** the same
  normalisation and threshold. Each with its line number and the rule id, and: "propose removing
  this line or merging it into the rule".
- **Block health:** lines in the block on disk that no longer match the store, and the count of
  rules over the budget.
- Ends with "nothing to tidy" when empty.

### 2. Nudge at the right moments (in `tidy.py`)

- `on_SessionStart`: if `tidy` would report at least one duplicate or block-health problem, add
  one line: "say-once: the rules need tidying (N duplicates, block out of step); run `say-once
  tidy` when there is a quiet moment." At most once per session (state key `tidied`).
- After a save: `on_PostToolUse` for a Bash `say-once add` (same segment test as S1's
  `remember.is_save_command`; import it, it is public) runs the duplicate and contradiction checks
  for the newest rule only. If there is a hit, add one line telling Claude which rule it may
  replace and the exact `say-once forget` command.

### 3. Cue tuning (carried from the S1 review, finding 5; `remember.py` lists only)

"in this project", "let's keep" and "leave … alone" fire on ordinary questions and cost a Stop
turn.
- Move "in this project" and "let's keep" to the weak cues.
- Keep "leave … alone" strong only when followed within the sentence by "until" or "because", or
  preceded by "please"/"always"/"from now on". Otherwise it is weak.
- Tests: "what's the test command in this project?", "let's keep going", "leave it, I'll do it"
  set no `pending`; "leave web/ alone until the redesign lands" does.

### 4. Skill text (`SKILL.md`, "After `add`" section)

Replace the overlap bullet with a short rule. When `add` or `tidy` lists a rule that the new one
contradicts or repeats, re-add with `--supersedes <old id>` (preferred: it keeps the link), or
`forget` the old one. Then apply the printed block so CLAUDE.md has one line, not two. Add one
line under "Other commands": `say-once tidy`: duplicates, contradictions and repeated CLAUDE.md
lines to merge.

### 5. Fail open and secrets

Any error returns `None`. Outgoing text quotes rule text, which the store scrubs, and CLAUDE.md
lines: pass every line through `secrets.scrub` with the project's `.env` values. Only ids and
counters go into state.

## Tests

**Level 1, in-process where possible (the suite stays under about 10 s; S6 adds at most 1.5 s):**
- Duplicate and near-duplicate detection, including a pair that must not match ("use make test" vs
  "use make lint").
- Contradiction pairs `npm`/`pnpm` and `always`/`never`.
- A repeated CLAUDE.md line found with its line number.
- Block health.
- The PostToolUse nudge after an `add` that repeats an older rule.
- Cue tests (item 3).
- An end-to-end supersede, through the CLI only: add "use npm", add "use pnpm" with
  `--supersedes`, and the block holds one line about pnpm and none about npm.
- Attack: a fake secret on a CLAUDE.md line outside the block reaches neither stdout nor state.
- Run under `SAY_ONCE_TEST_NO_GIT=1` too.

**Level 2:**
- `tests/e2e/test_s6_tidy.py` (skips unless `SAY_ONCE_E2E=1`).
  - Use a unique sample folder `~/say-once-e2e-s6-<pid>`. Clean up only that sample's transcript
    folder (the sample path with `/` and `.` turned into `-`) and its project-hash data folder.
    Never clean up by diffing listings, and never use S1's helper.
  - Session 1: "From now on we use npm for installs, because the lockfile is package-lock.json."
  - Session 2: "We switched: from now on use pnpm, not npm, because we moved to pnpm-lock.yaml."
  - Expect one active rule about pnpm, the npm rule `superseded`, and `say-once block` holding no
    npm line.
- `tests/run-py39`.

## Gates

1. Level 1 green, under about 10 seconds for the whole suite (say the time).
2. Python 3.9: `tests/run-py39`, plus `ast.parse(feature_version=(3, 9))` on `tidy.py`.
3. `claude plugin validate solution`.
4. `./check`: only the README FAIL; the secret scan PASS.
5. A secret search over `git diff main...HEAD`: zero hits.
6. The e2e scenario run once, at the end: record the outcome with short quotes.

## Visible result for the owner

`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`:
1. State "from now on we use npm…".
2. Restart, and state "we switched to pnpm…".
3. Accept the proposed CLAUDE.md edit: the block has one pnpm line and no npm line.
4. `say-once tidy` says "nothing to tidy".

## Finish

- Commits: Conventional Commits; the body says why; no attribution line. Push nothing.
- Stop the processes you started, and remove what your runs created.
- Clean tree, `TASK.md` untouched.
- The audit holds findings, not listings, and every disagreement between this file and the code
  on main.

---

## Revision 2: from the critique (`plan/s6/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

1. **`say-once supersede <old id> --by <new id>`** (finding 1), a command in `tidy.py`'s
   `COMMANDS`, writing only through `store.update`. It sets the old rule to `superseded` with
   `superseded_by` and `status_reason`, adds the old id to the new rule's `supersedes`, and prints
   the block as `add` does. It refuses when either id is missing or not active, or when they are
   the same. The tidy report, the nudge and SKILL.md all point at it, not at `forget`.
2. **Contradictions with hand-written CLAUDE.md lines too** (finding 2), in `tidy` and in the
   PostToolUse nudge. For such a line the suggestion is: "propose removing line N of CLAUDE.md;
   rule <id> replaces it".
3. **Make the update happen** (finding 3). When the PostToolUse check finds a contradiction, record
   the new id in state (key `tidy_pending`). `on_Stop` blocks once with the exact command, then
   clears the key. There is at most one Stop block per turn across all modules: if `stop_hook_active`
   is true, or S1's remember already blocks this turn, tidy does not. Name the mechanism you used
   in the audit, and add a test where both would fire and only one block comes out.
4. **The new id** (finding 4) comes from the `saved <id>` line of the Bash `tool_response`, never
   from "the newest rule". Return early, with no store I/O, for anything that is not a Bash
   `say-once add` that printed such a line. Never quote `tool_response`.
5. **Cues** (finding 5) replace item 3 above. Leave every S1 cue test as it is: they must still
   pass.
   - A cue inside a question (the sentence ends in "?") counts as weak.
   - `let's keep` is strong only when it is not followed by "going", "it", "trying" or "looking".
   - "leave … alone" is unchanged.
   - Tests: "what's the test command in this project?" and "let's keep going" set no `pending`;
     "In this project we use pnpm" still does.
6. **Exact contradiction rule** (finding 6). Two texts contradict when:
   - (a) each names a different member of the same alternatives group (`npm`/`pnpm`/`yarn`/`bun`,
     `pip`/`uv`/`poetry`, `jest`/`vitest`/`mocha`, `make`/`npm run`), or
   - (b) they share at least two content words and one has a negation (`never`, `don't`, `do not`,
     `not`, `no`) the other lacks.

   A text that names two members (e.g. "use pnpm, not npm") counts as naming the one not negated.
   Unit tests use the e2e's two sentences, and the pair "never commit .env" / "always commit the
   lockfile" must not match.
7. **Duplicates** (finding 7). Normalisation keeps negations, and two rules match only when their
   negation sets are equal. Exact duplicates suggest `supersede <older> --by <newer>`.
   Near-duplicates (Jaccard ≥ 0.6) suggest merging them into one rule, never retiring the older one.
8. **Hand-written lines** (finding 8): skip fenced code, headings, the say-once block and lines
   with fewer than 3 content words. Report at most 5.
9. **Cut** (findings 9 and 12): block health and the SessionStart nudge are cut. Do not build them.
   The state key `tidied` is not needed.
10. **The attack test** (finding 10) plants the fake secret on a CLAUDE.md line that does repeat a
    rule, so it would be printed. Watch it fail with the scrub removed.
11. **e2e** (finding 11):
    - Seed the sample's CLAUDE.md with a hand-written line "Use npm for installs.".
    - Assert on CLAUDE.md on disk after the session: the block holds a pnpm line and no npm line.
      For the hand-written line, record whether Claude proposed removing it.
    - Clean up only the sample's transcript folder and the data folder
      `~/.claude/plugins/data/say-once-inline/<project hash>` for the sample, computed the way
      `state.py` computes it.
12. **Fails-only rules** (finding 13): S3's rules that carry only `fails` take part in tidy's
    checks. Add one test, built on a rule record with `fails` set through the store, so it does not
    depend on S3's code.

Boundary is unchanged.

---

## Correction while in flight: no `git stash`

All worktrees share one stash, so two lanes stashing at once swap each other's files (it happened
between S2 and S5). Never use `git stash` in this lane. To measure or test without your change,
copy files to the scratchpad, or make a temporary commit on your own branch and reset it.

---

## Revision 3: one more skill line (from S5's e2e)

In SKILL.md's time-limited line, add: a condition about a branch being merged ("until the redesign
branch is merged") is saved with `--until-branch <name>`, never `--until-text`. This is the only
SKILL.md change outside the "After `add`" section. S5 is made robust to the text form in its own
code, so this line only makes the common case clean.

The base is main, which now holds S1 and S2 (`scope.py`). S2's shown/refused state keys are
taken; use only the keys this task names.

---

## Revision 4: two lines outside the boundary, from the executor's report

The boundary widens by exactly these two changes. Do not use `git stash`.

1. `tests/test_dispatcher.py`, `FailOpen.test_missing_modules_are_skipped`: replace
   `main._load("tidy")` with `main._load("no_such_module")`. The test assumed `tidy.py` would
   never exist. Its intent, that a missing module is skipped, is unchanged and not weakened.
2. `remember.cmd_add`'s overlap message ("retire it with `say-once forget <id>` (or re-add with
   --supersedes <id>)"): point it at `say-once supersede <old id> --by <new id>`, keeping the
   `forget` route for a rule that is simply wrong. Change only that message string. If an S1 test
   asserts the old wording, update the asserted string to the new wording and nothing else, and
   name it in the audit.

Gates as before, all green. The e2e is not rerun. Add a `## Revision 4` section to the audit.
