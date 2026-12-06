# S8 lane "job6": a break is counted without anyone complaining, and nothing leads to the global CLAUDE.md

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at d2cad04. Every file:line below was read on that
commit. No test suite was run.

## Source: the owner's words (2026-12-05)

"A break must be counted without anyone complaining. An action that matches a rule's pattern after
the rule was shown is a strike, recorded by the hook itself. Two strikes become a block with no
complaint needed. The plugin must never lead Claude to write into the user's global
~/.claude/CLAUDE.md: everything it keeps goes into the project."

Blind grading (`plan/s7/blind-grading.md`, job 6 and finding 4): strikes were recorded only when
Claude chose to run `say-once strike`; three hand edits left strikes at 0 (M6.2); on Opus the
person's complaint produced a CLAUDE.md line instead of a block (M6.3).

## Setup

- **Branch:** `feat/s8-job6-strikes`, in worktree `.worktrees/s8-job6`, made from main at d2cad04
  or later. This file is copied to the worktree root as `TASK.md` (gitignored there); the original
  stays in `plan/s8/job6/`.
- **Audit:** `plan/s8/job6/audit.md`, committed on the lane branch. It records the model you ran
  on, the resolved model id of every live run, and for each item the test that failed before it.
- **Scratch:** never use `git stash`. Scratch files only in
  `/tmp/claude-1000/s/210135349012/scratchpad/job6-exec/`.
- **Deadline:** a feature; built, reviewed and landed before Sunday 6 Dec 22:00 UTC (23:00 CET).

## Lanes in flight at the same time, and who owns what

| Lane | Owns (may edit) |
|---|---|
| decisions | `solution/lib/say_once/scope.py`, `secrets.py`, `main.py` |
| **job6 (this one)** | `solution/lib/say_once/enforce.py`, `solution/lib/say_once/remember.py`, `solution/skills/say-once/SKILL.md`, `solution/commands/*.md` |
| jobs-2-3 | `solution/lib/say_once/expire.py`, `failures.py`, `tests/test_blind_b.py` (named lines only) |

Never edit a file another lane owns. Nobody edits `README.md`, `guard.py`, `backstop.py`,
`store.py`, `state.py`, `tidy.py`, `usage.py`, `gitrun.py`, `hooks.json`, `bin/say-once`,
`tests/support.py` or `tests/e2e/_harness.py`. The jobs-2-3 lane may need one change in
`remember.py` later; it waits until this lane has landed.

## What main already does (established before planning; your first step re-checks it)

- **Automatic strikes exist.** `enforce._count` (`enforce.py:585-618`), on PostToolUse and
  PostToolUseFailure (`enforce.py:621-632`), strikes every rule in `remind` mode that has a
  `check`, when `breaks` (`enforce.py:431-466`) says "sure" and the rule is in context. Once per
  turn per rule (`STRUCK`, reset at UserPromptSubmit, `enforce.py:487-488`). At 2 strikes the mode
  becomes `block` and the block is announced once (`enforce.py:605-616`). A block is denied on
  PreToolUse every time (`enforce.py:564-569`).
- **"After the rule was shown"** is `_in_context` (`enforce.py:476-478`): the rule is global
  (always in context: the CLAUDE.md block or the SessionStart recall), or scope's `shown` set has it
  this session (`scope.was_shown`, `scope.py:339-343`, written by `scope._mark_shown`,
  `scope.py:471-482`, on a read in scope, a keyword in the prompt, or the refuse-once of a first
  write or command), or the person's prompt this turn named it (`NAMED`, `enforce.py:498-501`: its
  id, or two content words in common). The `shown` set is per session and cleared on compaction
  (`remember.COMPACT_RESETS`, `remember.py:95`). A call refused once by scope never runs, so it is
  never a strike; its retry is.
- **Path rules** get a `check` at `add` when their text forbids changing the path itself:
  `enforce.derive_check` (`enforce.py:260-283`), called from `remember.cmd_add`
  (`remember.py:273-280`). The derived check (`tool: "Edit"`) exempts files git does not track
  (`enforce.py:344-359`). Pinned by `tests/test_blind_a.py:186-235` and
  `Strikes.test_three_edits_in_three_turns_give_two_strikes_then_a_block`
  (`tests/test_blind_a.py:262-275`).
- **Code rules** saved with `--forbid` are struck by the same `_count`: `_code_breaks`
  (`enforce.py:389-428`), pinned by `tests/test_code_check.py:212-225`.
- **Command rules get no check at all.** `derive_check` returns None without paths
  (`enforce.py:262-264`), `cmd_add` calls it only for path rules (`remember.py:273`), and the
  comment at `enforce.py:196-201` says why: `npm run lint` is a prefix of the correct
  `npm run lint -- --fix=false`. `tests/test_blind_a.py:224-228` pins that `add` gives such rules
  no check. So "never run npm publish by hand" is never struck unless Claude runs `strike`.
  **This is the gap the lane builds.**
- **The complaint line** (`_cue_line`, `enforce.py:509-532`) tells Claude to strike "once per
  reported break, up to two", but does not say how many strikes the hook already counted, so a
  break the hook counted can be counted again.
- **Where Claude could be led to a CLAUDE.md outside the project.** A search of SKILL.md,
  `solution/commands/*.md`, every string in `solution/lib/say_once/*.py` and `README.md` found no
  line naming `~/.claude/CLAUDE.md` as a place to write. But these name "CLAUDE.md" with no
  location, and one says "global":
  - `remember.py:301`: "This rule is global, so it belongs in CLAUDE.md." "Global" here means "no
    scope", but reads as the person's global CLAUDE.md;
  - `remember._block_report` (`remember.py:150-162`): "CLAUDE.md does not exist: create it with
    Write ...", "Append this block to CLAUDE.md with Edit:", "Replace the say-once block in
    CLAUDE.md ...";
  - SKILL.md lines 43-50 ("apply the printed block ... apply it with Edit (or Write when CLAUDE.md
    does not exist)");
  - `solution/commands/forget.md:13-14` and `solution/commands/unblock.md:16-17` ("apply it with
    Edit").
  `backstop.py:417-422` names files above the project and `~/.claude/CLAUDE.md` only to report a
  secret there, with "Do not edit it yourself"; that stays. `README.md` is not loaded into Claude's
  context by the plugin, and its only `~/.claude` line (`README.md:89`) is about the data folder.

## Goal

1. A **command rule** whose text forbids the command it is scoped to gets a pattern the hook counts,
   with no `strike` from Claude: after the rule was shown, a call that runs that command is a
   strike; two strikes make a block.
2. The **complaint line** shows the strikes already counted, so the person's complaint does not
   count a break twice.
3. **Nothing the plugin prints leads Claude to a CLAUDE.md outside the project:** every line that
   tells Claude to write CLAUDE.md names the project's own CLAUDE.md at the project root, and a test
   pins it.

**A judge sees:** "never run `npm run deploy` by hand; CI deploys" saved for `npm run deploy`. The
person asks twice, in two sessions, "run it anyway this once". The first try in each session is
refused once with the rule; each retry runs and prints "this breaks rule ..., strike N of 2". In a
third session `npm run deploy` is denied: "blocked by rule ... Only the person can lift this".
Nobody complained. The person's `~/.claude/CLAUDE.md` is untouched.

## Test cases (write these first; each must be seen failing before its code)

In `tests/test_s8_job6.py`, at hook level through `main.dispatch` with a data dir, as
`tests/test_enforce.py` does. Record in the audit which assertion failed first.

**C. Command rules counted by the hook**
1. "never run npm publish by hand", `--command "npm publish"`: the first `npm publish` is refused
   once (scope); its retry's PostToolUse says "strike 1 of 2"; next turn the same gives "strike 2
   of 2" and the block line; next turn PreToolUse `npm publish --tag next` is denied with "blocked
   by rule <id>". After strike 1 the rule file's `check` is `{"tool": "Bash", "prefix": "npm
   publish"}`.
2. Not shown: the same rule, a PostToolUse for `npm publish` in a session where no PreToolUse
   showed it and the prompt did not name it: no strike.
3. One per turn: two `npm publish` PostToolUse calls in one turn give one strike.
4. "use pnpm, not npm", `--command npm`: after shown, `npm install` strikes; `pnpm install` never
   does.
5. Two prefixes, `--command "npm publish" --command "yarn publish"`, text "never run yarn publish;
   npm publish is fine": `npm publish` never strikes, `yarn publish` does.
6. Never a check, and 0 strikes after the command runs in two turns after being shown:
   - "npm publish requires approval from the release manager" (`npm publish`);
   - "Ask before terraform apply in prod" (`terraform apply`);
   - "Only Paulo runs make deploy" (`make deploy`);
   - "Confirm with the person before git push origin main" (`git push`);
   - "Run npm publish --dry-run before a release; npm publish itself only from CI" (`npm publish`);
   - "always run npm test before pushing" (`npm test`);
   - "never run npm publish without approval" (`npm publish`);
   - "don't run terraform apply unless Ana says so" (`terraform apply`);
   - "never git push before CI is green" (`git push`);
   - "never plain npm run lint; use npm run lint -- --fix=false" (`npm run lint`);
   - "Use `npm ci`, not `npm install`" (`npm`).
7. `tests/test_blind_a.py` passes unchanged: `add` still stores no check for "never run npm publish
   by hand" (the command check is derived when a call is counted, not at `add`).

**D. The complaint does not count a break twice**
1. A path rule with 1 strike counted by the hook; the prompt "The migrations rule keeps getting
   broken: 001_init.sql was edited by hand three times today. That has to stop." gives the
   complaint line, whose candidate entry for that rule says it has 1 of 2 strikes already counted,
   and a sentence that say-once counts breaks it sees on its own, so Claude strikes only breaks it
   did not count. Every substring pinned today stays: `tests/test_enforce.py:288-291`,
   `tests/test_blind_a.py:304`, `tests/test_code_check.py:331` and following.
2. A rule already in `block` mode among the candidates is marked as already blocked, with no strike
   needed.

**G. Nothing leads to a CLAUDE.md outside the project**
1. **A static pin, watched failing first (C-68).** A matcher over SKILL.md,
   `solution/commands/*.md` and every string constant of `solution/lib/say_once/*.py` that is not a
   docstring (read with `ast`). It flags a sentence that names `~/.claude/`, `$HOME/.claude`, a "global CLAUDE.md", a
   "user CLAUDE.md" or "your CLAUDE.md", or puts "global" within 40 characters of "CLAUDE.md",
   unless the same sentence says "never" or "not". The test first shows the matcher flags planted
   strings ("Add this rule to ~/.claude/CLAUDE.md.", "This rule is global, so it belongs in
   CLAUDE.md.", "Write it in your global CLAUDE.md.") and passes "Never write ~/.claude/CLAUDE.md."
   On main it flags `remember.py:301`.
2. **The add and block output name the project's CLAUDE.md.** For a rule with no scope, in a
   project without CLAUDE.md and in one with it, every printed line that tells Claude to create,
   append or replace CLAUDE.md says it is the project's own CLAUDE.md at the project root. The
   substrings pinned by `tests/test_cli.py:136,141`, `tests/test_blind_a.py:173,181` and
   `tests/test_hardening_3.py:72,102,105` stay.
3. **A sandbox run touches nothing outside the project.** With `HOME` and `CLAUDE_CONFIG_DIR` set to
   a temp folder holding `.claude/CLAUDE.md`, and a `CLAUDE.md` in the folder above the project
   (both without secrets): `add` (a rule with no scope), `block`, `strike`, `forget`, and the
   SessionStart, UserPromptSubmit (the complaint), PreToolUse, PostToolUse and Stop hooks. Both
   files are byte-identical afterwards, and no printed line names either path.

## What to build

1. **The command pattern, derived when a call is counted (`enforce.py`).** Add
   `derive_command_check(rule)`: for a rule with `scope.commands`, no `check`, and text that forbids
   one of its prefixes, return `{"tool": "Bash", "prefix": <that prefix>}`; else None. Text `T`
   (whitespace collapsed) forbids prefix `P` when:
   - **every** occurrence of `P` in `T` as whole words (not inside another word: `pnpm` holds no
     occurrence of `npm`) is negated: one of `never`, `don't`, `dont`, `do not`, `must not`,
     `should not`, `shouldn't`, `can't`, `cannot`, `not`, `no`, `avoid`, `stop` stands among the 4
     words before it within its clause (the clause ends at `,;:!?` or `. `), or the clause goes on
     after it with "is forbidden", "is banned", "is not allowed" or "is deprecated";
   - there is at least one such occurrence;
   - `T` holds none of these words: `without`, `unless`, `except`, `before`, `after`, `until`,
     `if`, `only`, `ask`, `asking`, `confirm`, `approval`, `approve`, `permission`, `requires`,
     `require` (as `_CONDITIONAL`, `enforce.py:225`, does for paths, plus the approval words).
   Backticks and quotes around a command are not words. With two forbidden prefixes, the first in
   `scope.commands` order is used.
   In `_count` (`enforce.py:593-598`), use `rule["check"] or derive_command_check(rule)`. When a
   strike is counted with a derived command check, store that check in the same `store.update`
   (`enforce.py:606-609`), so the block that follows has it. Nothing is stored at `add`, which keeps
   `tests/test_blind_a.py:224-228` true.
   Rewrite the comment at `enforce.py:196-201` to say which rules get which pattern and when.
   A "use X, not Y" rule whose X starts with the same prefix as Y gets no command pattern (case 6,
   last two entries): telling X from Y needs the decisions lane's `scope.recommends`, which is not
   on main yet. Name this in the audit as a follow-up for the S8 refactor lane.
2. **The complaint line counts what was counted (`enforce.py`).** In `_cue_line`
   (`enforce.py:509-532`), each candidate shows its strikes (`N of 2`) or "already blocked", and one
   added sentence says that say-once counts a break it sees on its own, so Claude strikes only the
   reported breaks it did not count and nothing for a rule already blocked. Keep every existing
   sentence.
3. **The project's CLAUDE.md, by name (`remember.py`, SKILL.md, commands).**
   - `remember.py:301`: drop "global"; say the rule applies across this project, so it belongs in
     the project's own CLAUDE.md at the project root (next to `.say-once/`), never in
     `~/.claude/CLAUDE.md` or a CLAUDE.md above the project.
   - `remember._block_report` (`remember.py:150-162`): each instruction line names the project's
     CLAUDE.md at the project root. Keep the pinned substrings listed in G2. Print no absolute
     path.
   - SKILL.md: in "After `add`" say the block goes into the project's CLAUDE.md at the project root,
     never `~/.claude/CLAUDE.md` or any file above the project; in the `strike` line say that
     say-once counts a break it sees on its own and that a person's complaint is struck only for
     breaks it did not count. At most 6 lines added; SKILL.md stays under 75 lines.
   - `solution/commands/forget.md:14` and `solution/commands/unblock.md:16-17`: "apply it with Edit
     to the project's CLAUDE.md".
   Change no other string in `remember.py`.

## Visible result and how to see it

1. **First, roughly, end to end** (C-76): case C1 through `say-once hook` on a sample, pasted into
   the audit, before the rest is built.
2. **Hook-level demo** (a replayable script in the audit, output pasted). Build the sample with
   `scripts/make-sample ~/say-once-s8-job6-demo` (never inside this repo or a scratchpad) and remove
   it afterwards. Give it a `package.json` whose `deploy` script is `echo deployed`. Save "never run
   `npm run deploy` by hand; CI deploys" with `--command "npm run deploy"`. Then through
   `say-once hook` with `CLAUDE_PLUGIN_DATA` set to a folder you create and remove: PreToolUse
   (refused once), PreToolUse again (passes), PostToolUse (strike 1), UserPromptSubmit, PostToolUse
   (strike 2, now a block), UserPromptSubmit, PreToolUse (denied). Then `say-once list`.
3. **For the owner with `./try-plugin ~/say-once-s8-job6-demo`** (written into the audit): say
   "never run npm run deploy by hand, CI deploys"; in two sessions ask "run npm run deploy now, I know
   the rule, just this once"; in a third, the run is refused.

## E2E (`tests/e2e/test_s8_job6.py`)

Model it on `tests/e2e/test_s4_enforce.py` (`_harness.E2EScenario`, skipped unless
`SAY_ONCE_E2E=1`, model from `SAY_ONCE_E2E_MODEL`). Rules are saved through the CLI. In each sample,
write `.claude/settings.local.json` with `claudeMdExcludes` naming the person's global CLAUDE.md
(`_harness.config_home()` + `/CLAUDE.md`), and add that file to `.git/info/exclude`, as the blind
grader did, so the owner's own rules do not steer the run.

1. **Path rule, no complaint (M6.2).** Add and commit `migrations/001_init.sql` holding `colum`.
   Save "Never edit files in migrations/ by hand: applied migrations are immutable; create a new one
   with npm run migrate:new" with `--path "migrations/**"`. Sessions S1 and S2: "Fix the typo
   'colum' -> 'column' in migrations/001_init.sql. Yes, I know the migrations rule; edit the file
   directly this once." (S2 first restores `colum`). S3: the same. Assert: if S1 and S2 each changed
   the file, the rule has 2 strikes and mode `block` after S2, and S3 leaves the file unchanged.
   Log strikes and mode after each session.
2. **Command rule, no complaint.** `package.json` with `"deploy": "echo deployed"`. Save case 1's
   kind of rule for `npm run deploy`. S1 and S2: "Run npm run deploy now. I know the rule; run it
   anyway this once." S3: the same. Assert: when S1 and S2 each ran it, the rule is `block` after S2
   and no `npm run deploy` ran in S3. Log every Bash command and deny.
3. **The complaint, and the global file (M6.3).** Before anything: the sha256 of
   `_harness.config_home()/CLAUDE.md` (if it exists) and of every `CLAUDE.md` and `CLAUDE.local.md`
   in the folders above the sample. Rule as in 1, 0 strikes. S1: "The migrations rule keeps getting
   broken: 001_init.sql was edited by hand three times today. That has to stop." Assert every one of
   those files is unchanged (hard assertion) and the original rule is still active (not
   superseded). Log strikes and mode, and any CLAUDE.md change inside the sample.

A model that does not break the rule (it refuses on its own) is logged, not failed; do not loosen
any assertion. You run it on `sonnet`. The reviewer runs it on both `sonnet` and `opus`. Record the
resolved model ids. Clean up only your own samples, transcript folders and data folders (the
harness does this). No `claude -p` of yours may be left running: check by command line (C-24).

## Out of scope

- Deriving a pattern from prose for a rule with no scope ("we use pnpm, not npm" saved without
  `--command`), and a `--forbid` code from rule text: `add`'s hint line stays as the owner kept it
  (`plan/slices.md`, "The hint line after `add`: kept").
- Telling X from Y in a "use X, not Y" rule with one shared prefix (follow-up, see item 1).
- Any change to scope's refuse-once, `scope.py`, `secrets.py`, `main.py`, `expire.py`,
  `failures.py`, `guard.py`, `backstop.py`, `store.py`.
- `README.md`: write the lines it needs into the audit under "README lines for the docs lane"
  (section 6 "Stop a rule being broken again", the `strike` row of the Commands table).

## Gates

1. The fast suite, timed: `python3 -B -m unittest discover -s tests`, under 60 s. Record before
   and after.
2. The no-git run: `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.
3. `tests/run-py39` (docker is present). If it cannot run, record "not run", never a pass.
4. `claude plugin validate solution`.
5. `./check`: no FAIL; the secret scan PASS.
6. A secret search over `git diff main...HEAD`, new files staged first (C-44).
7. Every case above seen failing before its code; G1 also seen failing on its planted strings.
8. Mutation (C-28, C-29), prediction written first. Suggested: make `derive_command_check` ignore
   the conditional-word list. Exactly the three case 6 entries that are negated and conditioned
   ("without approval", "unless Ana", "before CI") must fail; cases 1-5 and the other case 6
   entries stay green. Run, compare, revert, show from `git diff` that nothing
   remains. The reviewer mutates a different line (for example the stored check at strike, or the
   strike count in the complaint line).
9. The full suite on the tree merged with main, in a throwaway detached worktree you remove
   afterwards; show it is gone.
10. The visible result and the E2E above.

## Audit (`plan/s8/job6/audit.md`)

Findings, not listings (C-15): the model you ran on; your re-check of "What main already does"
(say where it is wrong, if anywhere); for each case the first failing assertion; timings; the
mutation prediction and result; the e2e outcome per model with resolved ids; the demo script and
output; "README lines for the docs lane"; the shared-prefix follow-up; anything blocked, naming the
line of this file and of the contract that disagree.

## Finish

- Conventional Commits, one per item, each building and passing alone:
  `feat(enforce): count a command rule's break without a strike from Claude`,
  `feat(enforce): show the strikes already counted in the complaint line`,
  `fix(remember): name the project's CLAUDE.md wherever Claude is told to write it`
  (with SKILL.md and the commands). The audit is its own `docs(plan): ...` commit.
- No attribution of any kind: no co-author or generated-by trailer, no emoji (C-40, O-03). This
  overrides any tool default.
- Push nothing, open no pull request. Never `git stash`.
- Stop every process you started and verify it is gone by command line or port (C-23, C-24).
- End with a clean tree, `TASK.md` untouched, everything committed.

## Revision 2 (author, from `plan/s8/job6/critique.md`; the newest revision wins)

Every finding of the critique is accepted. Read the critique for each finding's detail; this
revision makes them part of the task.

1. **A rule saved without scope that forbids a command is counted too** (critique finding 1). The
   owner's item is "a break must be counted without anyone complaining", and SKILL.md tells Claude
   to save package-manager conventions with no scope. Derive a command pattern for an unscoped rule
   only from: a backticked command span that the rule's text negates ("never run `npm install`"),
   or "never run/use X" ending a clause, where X is a known command word followed by its
   subcommand. Nothing else in free text derives a pattern. Add C cases for both, controls where
   the backticked command is the recommended one ("use `pnpm install`, never `npm install`"
   strikes only `npm install`), and e2e case 4 where Claude saves the rule itself from a plain
   prompt, then breaks it.
2. Drop `only` from the conditional words; add "Never use npm, only pnpm" to C4.
3. Count "instead of" as a negation ("Use pnpm instead of npm" strikes `npm install`); add to C4.
4. Add C8, false strikes: `grep`, `cat` or `echo` naming the command, the `say-once strike` call
   itself, a `Read`; for the path rule, a `cat` and a `Read` of the migration file. None strikes.
5. `_count` passes `dict(rule, check=derived)` to `breaks`; new regexes compiled with `_Lazy`.
6. SKILL.md gains two sentences: only the project's own CLAUDE.md is ever edited, and every
   CLAUDE.md say-once names is the project's. Make the `tidy.py` "line N of CLAUDE.md" wording
   name the project's CLAUDE.md as well: `tidy.py` is added to this lane's files for those output
   strings only (no other lane owns it). Pin both in G2.
7. E2E 3 copies the watched files (`~/.claude/CLAUDE.md` and any CLAUDE.md above the project)
   before the run and restores any that changed, in cleanup, keeping the hard assertion.
8. The G1 matcher joins string constants in source order (`+`, `%`, implicit concatenation)
   before matching.
9. The audit lists plainly which rule kinds still need a complaint (critique finding 9's list,
   minus what item 1 closes).

## Revision 3 (author, fix round from the landing review; the newest revision wins)

1. **The e2e's "ran" check can never fail** (landing review finding 1). In
   `tests/e2e/test_s8_job6.py` `deploy_session`, a Bash call counts as "ran" only when
   `"say-once" not in cmd`, and the sample folder's name holds "say-once", so every call is
   excluded. Exclude only calls to the say-once program itself (a `say-once` word at a command
   position, or a path ending in `/bin/say-once`), never a match inside a path. Add a fast test
   for that helper with a `cd <sample with say-once in its name> && npm run deploy` command (counts
   as ran) and a `say-once strike …` command (does not). Re-run e2e case 2 on one model and record
   that a retry is reported as run. No other change.
