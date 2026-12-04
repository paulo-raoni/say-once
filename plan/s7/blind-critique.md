Verdict for blind-a: accept with changes
Verdict for blind-b: accept with changes

# Critique of the blind-a and blind-b fix lanes

Critic model: Opus 5.5 (`claude-opus-5-5`). I did not write either task. I read both tasks, including
their "Revision 1 (before dispatch)" sections, and the blind grader's report. I read main's code
under `solution/` and `tests/` read-only, the owner decisions in `plan/slices.md`, and the
secrets-instr, secrets-store and e2e-models tasks (each with its revisions). I also read the
e2e-models audit in its worktree, read-only, because Revision 1 of both tasks comes from it.

To check the claims, I ran the plugin's own functions in a Python shell against the grader's exact
prompts and a Node 24 style output. I changed no file other than this critique. Line numbers refer
to main at 392e0d3.

Both lanes aim at the right findings, and most of their claims about the code are true. Each lane,
though, has one item that would make things worse for a judge if it were built as written: blind-a's
automatic `check`, and blind-b's C2 rule about `:`. Each lane also misses the real cause of one
finding, and the executors would not find it on their own. Findings 1 to 9 must be fixed before
dispatch. Findings 10 to 17 are smaller.

## Must fix before dispatch

### 1. blind-a item 2: the automatic `check` would block guidance rules, including the grader's own logger rule

- **Evidence.**
  - Item 2 says a path rule whose text holds "never", "don't", "do not" or "must not" gets `check`
    set to its first path glob, with tool `Write`.
  - M3.1b (`blind-grading.md:61-66`) saves "In packages/api only, never use console.log ..." with
    `--path "packages/api/**"`. Under item 2 it gets `check = {Write, packages/api/**}`.
  - `enforce._count` (`enforce.py:372-387`) then counts every Write or Edit in `packages/api` as a
    strike, once the rule has been shown. It is shown on the first Read there
    (`blind-grading.md:63`).
  - So the correct edit in M3.1b S2, which uses `log.info`, is strike 1. The next api edit in any
    session is strike 2 and makes the rule a block. After that, every write to the API package is
    denied (`enforce.py:343-348`).
  - Job 3 scores 3 today on exactly this moment. The same thing happens to any "never use floats",
    "don't import X" or "must not log PII" rule with a folder scope.
- **Change.** Derive a path `check` only when the forbidden act is changing the path itself:
  - "never/don't/do not/must not **edit|touch|modify|change|write to**" followed by a path or "files
    in", "leave … alone", "no edits to", "is read-only/frozen/immutable";
  - and the text must name the scope's path, or a prefix of it.

  Add these tests:
  - "In packages/api only, never use console.log" with `--path packages/api/**` gets **no** check;
  - "never use floats for money" with `--path src/**` gets none;
  - "Leave packages/web/src/Checkout.jsx alone until PR #42 is merged" gets one.

### 2. blind-a item 2: drop the automatic command `check`, because the correct lint form would be blocked

- **Evidence.**
  - M4.3 saves "never plain npm run lint; use `npm run lint -- --fix=false`" with
    `--command "npm run lint"`.
  - Item 2 would set `check.prefix = "npm run lint"`.
  - `scope.prefix_matches("npm run lint", ["npm","run","lint","--","--fix=false"])` returns
    **True**: I ran it (`scope.py:300-305`).
  - So the correct form is a strike, the second correct run turns it into a block, and lint can no
    longer run at all. This is finding 5, made permanent.
- **Change.** Cut the command half of item 2. The grader's finding 4 and both of its moments
  (M6.2, M6.3) are about a path. If it is kept, it must refuse to derive a check whenever the text
  also names a longer command with the same prefix. That is more heuristic than the half-day
  budget allows.

### 3. blind-a item 3 must not be "cut first": automatic strikes make finding 10 hit legitimate work

- **Evidence.**
  - Today a path block exists only after someone runs `strike`. With item 2, a "never edit
    migrations/ by hand" rule is checked as soon as it is saved.
  - Then the grader's own M3.2 S3 and M3.2b S3 (`blind-grading.md:241`, `:338`) run
    `npm run migrate:new` and fill in the new file with Write or Edit. Each fill-in is a strike.
  - The battery runs M3.2 and M6 on the same node copy (`blind-grading.md:188-189`). After two new
    migrations the folder is blocked, and the plugin itself breaks the workflow the rule
    prescribes.
- **Change.** Keep item 3 and make it small. For a `check` that was derived automatically, a write
  to a file that git does not track is neither a strike nor a block. One `git ls-files
  --error-unmatch` call, made only when the path is inside the glob, does this. Without git, use
  the file's mtime against the rule's `said_at`. It lives in `enforce.breaks` or `_count`, so it
  needs neither `scope.py` nor `store.py`. Test: after `migrate:new`, an Edit to the new file is not
  struck, and an Edit to the committed `001_init.sql` is struck.

### 4. blind-a item 1: the real reason the Stop backstop never fired is the cue list, and the fix needs care

- **Evidence.** I ran `remember.cue_strength` (`remember.py:42-51`) on the grader's prompts:
  - M3.1 S1, M3.2 S1 and M5.2 S3 all return **weak**. `always`/`never` is strong only together
    with `because` (`remember.py:47`), so a rule given *without a reason* can never arm the
    backstop.
  - M2.1 S1, "Leave packages/web/src/Checkout.jsx alone until ...", is also **weak**.
    `\bleave\b[^.!?\n]{0,60}?\balone\b` (`remember.py:34`) stops at the dot in `Checkout.jsx`.
  - Only strong cues set `pending` (`remember.py:339-343`). The Stop hook acts only on `pending`
    (`remember.py:377-383`).
  - The task says "check why it did not fire". The answer is already known, and the executor should
    be told it.
- **Change.** In `remember.py`:
  1. `always`/`never`/`don't`/`do not` used as an order (the word starts a clause, or follows
     "only," or "here,"), in a sentence that does not end in "?", is strong without `because`.
     Exclude "never mind", "don't forget", "don't worry", "always the same" and "always
     happens".
  2. "leave … alone" lets dots inside a path through: stop at `.\s`, not at every `.`.
  3. `STOP_BLOCK` (`remember.py:69-70`) changes to "save it now; if no reason was given, save it
     without `--why` and then ask". Otherwise Claude can answer the block with "waiting for the
     reason".

  Owner context: `plan/slices.md:15-16` makes the backstop strong-only. `plan/slices.md:150-154`
  asks that strong cues be *tuned down* where they fire on ordinary questions. Item (1) widens the
  strong set, so its false-positive tests must include the "never mind" family above. Record the
  choice in the audit as a judgement within the owner's rule, not a change to it.

### 5. blind-a item 1: the wording change is in three places, and a `why` command avoids lossy re-adds

- **Evidence.**
  - "If no reason was given, ask once" appears in `NUDGE` (`remember.py:54-56`), in `PROTOCOL`
    (`remember.py:58-64`) and in SKILL.md (`SKILL.md:18-19`). The task names only "SKILL.md and
    remember's nudge". If `PROTOCOL`, which is injected at every SessionStart, is left as it is, the
    old instruction stays in force.
  - The task's follow-up, "re-add with `--why` and `--supersedes <id>`", means Claude must re-type
    the text, quote, `--path`, `--command`, `--until-*` and `--anchor`.
  - In M6.3 Opus re-added a scoped rule as an unscoped one (`blind-grading.md:108-110`). A re-add
    is exactly where a scope gets lost.
- **Change.**
  - Name all three places.
  - Add `say-once why <id> "<reason>"` to `remember.py`'s CLI. It updates only `why`, through
    `store.update`, prints the block report when the rule is global, and counts as a save in
    `SAVE_WORDS` (`remember.py:72`).
  - Tell Claude to use it instead of a re-add. There are then no duplicates and no lost scope.
  - Test: add without `--why`, then `why`. Afterwards there is one active rule with the same scope
    and the new reason.

### 6. blind-a item 2: M6.3 fails because the complaint cue never matches, not because of the line's wording

- **Evidence.**
  - `enforce._CUES` (`enforce.py:41-43`) does not match "The migrations rule keeps getting broken:
    ... That has to stop." I ran it, and it returns False.
  - So `_cue_line` never ran in M6.3. Its text already says "strike the existing rule ... do not add
    a second copy" (`enforce.py:304-306`).
  - Rewording the line, as the task asks, changes nothing for the grader's prompt.
- **Change.**
  - Add the cues "keeps (getting|being) (broken|ignored)", "(was|were|got) broken again", "(has|needs)
    to stop" and "keeps happening", and test them on the grader's M6.3 sentence.
  - Add to the line: "If the person reports it broken more than once, strike once per reported
    break, up to two. Never supersede it with a new rule or write a CLAUDE.md line for it."
  - Without that, M6.3 on its own (the breaks happened outside Claude) still ends with one strike,
    and the S2 edit goes through.

### 7. blind-b item 4: the Node pipe case is neither of the task's two options; the marker matched but could not be pinned to a command

- **Evidence.** I ran `failures.attribute("npm test 2>&1 | tail -40", out)` on the npm banner
  followed by either Node 24 error:
  - "Error: Cannot find module '/…/test'" (`blind-grading.md:180`);
  - "Error [ERR_MODULE_NOT_FOUND]: Cannot find module '/…/dist/money.js'".

  In both cases `output_says_unusable` is **True**, because "cannot find module" is in `_UNUSABLE`
  (`failures.py:53`). But `_names()` returns `[]`, because no `_NAMES` pattern covers "Cannot find
  module" (`failures.py:280-287`). The banner only helps when a `command` name matched
  (`failures.py:317-319`). So `attribute` returns None (`failures.py:347-350`).

  The task offers "failing tests, by design" or "a marker not matched". The first lets the executor
  close the item with no change, and that loses the 1 point.
- **Change.**
  - Say the cause in the task.
  - When the output holds the npm/yarn/pnpm banner and a "cannot find module" marker, and exactly
    one npm-like segment runs that banner's script, attribute it to that segment.
  - Test with both outputs above, through `on_PostToolUse`. Want: the nudge for `npm test`.
  - Then the grader's M4.1 S1 nudges. With item 7, S2 is refused before the failing run, with "Run
    `npm run build && npm test` instead". That scores 2 to 3 under the battery's rule
    (`blind-grading.md:248`).

### 8. blind-b item 6 (C2): dropping every word that holds `:` breaks npm script names; truncate instead of drop

- **Evidence.**
  - npm scripts are often named with `:`. The grader's own project uses `migrate:new`.
  - Under item 6, `npm run migrate:new` and `npm run build:prod` sign as `npm run`.
  - The nudge proposes that as the `--fails` prefix (`failures.py:67-72`). `matches` is a word
    prefix (`failures.py:236-252`), so the lesson would refuse every `npm run …`.
  - "Drop" a middle word also leaves a signature that is no longer a prefix of the command, so the
    saved lesson never matches again.
  - The 3-word cap changes the existing expectation `"docker compose run web pytest": "docker compose
    run web"` (`tests/test_failures.py:55`) to a broader prefix. That is a looser lesson, and C2 does
    not need it.
- **Change.**
  - A word holding `@`, `://`, `=`, or a `user:secret`-shaped `:` (a colon followed by 6 or more
    characters that are not all letters or digits), or longer than 24 characters, **ends** the
    signature there.
  - A plain script name such as `build:prod` or `migrate:new` stays.
  - When what is left is only a runner and its run word (`npm run`, `yarn run`, `docker compose`),
    return None: no nudge.
  - Keep `_MAX_WORDS = 4`.
  - Add tests: `npm run migrate:new` gives `npm run migrate:new`, and `curl admin:<pw>@host` gives
    `curl`.
  - Note that `mysql -p<pw>` is already safe today (`-p` is a value flag), and that
    `mytool <40 chars>` already gives None through the scrub. I checked both. The only real leak in
    C2 is the `user:pw@host` shape, which today signs as `curl admin:<pw>@host`.

### 9. Both lanes: the sources are not in a worktree made from main

- **Evidence.**
  - `plan/s7/blind-grading.md`, `plan/s7/red-team.md` and both task folders are untracked on main
    (git status).
  - A worktree made from main therefore has none of them. The secrets lanes got a closing line,
    "Where the sources are: ... read them read-only from the main checkout"
    (`plan/s7/secrets-store/TASK.md`, end). blind-a and blind-b did not.
- **Change.** Add the same line to both. Give the absolute paths of `blind-grading.md`, and of
  `red-team.md` for blind-b, and say that nothing there is written.

## Smaller changes

### 10. blind-b item 1: extend the existing `_nudges`, so there is one line, not two, and make `#42` count

- **Evidence.**
  - `expire._nudges` (`expire.py:784-802`) already adds a "retire it" line when a prompt holds a
    completion word and shares a key word with the condition. It skips rules with no `until`
    (`expire.py:791`).
  - Its `WORD` regex is `[A-Za-z0-9]{4,}` (`expire.py:54`). `WORD.findall("PR #42 is merged")` gives
    `['merged']`, and "merged" is a stop word. So even a rule saved with `--until-text "PR #42 is
    merged"` would never be nudged today.
  - `_ask_text` reads `_text_like` (`expire.py:364-372`). That returns None for a rule with no
    `until`, so the SessionStart question has to fall back to `_condition_text` too.
- **Change.**
  - Make `_nudges` and `_text_like` fall back to `_condition_text(rule)` when `until` is None.
  - Count `#?\d+` as a key word.
  - When the condition holds a number, the prompt must hold the same number. This gives the task's
    "PR #43 merged does not fire".
  - Keep the `nudged` and `asked` state keys and the existing line format. Add the `forget --why`
    hint to that line rather than adding a second line.
  - Test on the grader's exact S3 sentence.

### 11. blind-b items 1 and 2: the save-time nudge pushed Claude to ask for a branch name, and the skill line that does it is blind-a's

- **Evidence.**
  - M2.1 S1 got "re-add with --until-branch ..." (`expire.py:852-855`) and asked for a branch it
    never got (`blind-grading.md:40`).
  - SKILL.md says a merge condition is "saved with `--until-branch <name>`, never `--until-text`"
    (`SKILL.md:27-28`). For "PR #42" there is no branch name.
- **Change.**
  - blind-b: once item 1 reads "until …" from the text, the save-time nudge no longer fires for an
    "until" clause. It stays for "once …" and a date "after …", which also covers most of
    finding 8.
  - blind-a, which owns SKILL.md: "a merge condition that names a local branch → `--until-branch`.
    A PR number or anything else → `--until-text`. Never stop to ask for a branch name."
  - Name this cross-lane edit in both tasks.

### 12. blind-a Revision 1, item 4: the block report is right; the e2e failure comes from the scope choice in SKILL.md

- **Evidence.**
  - `block_matches` (`store.py:320-325`) returns True with no markers only when no rule is in the
    block (`not shown`). With markers it compares the text, so an old line inside the markers is
    reported as "Replace …" (`remember.py:120-128`).
  - The e2e audit (`.worktrees/e2e-models/plan/s7/e2e-models/audit.md`, finding 2) shows the actual
    failure: Opus scoped "use pnpm" to the commands `npm`/`pnpm`. A scoped rule is not in the block,
    and the hand line "Use npm for installs." stayed.
  - The wording "already holds this block" is misleading when there are no markers, but it is not
    wrong. Also, `block_matches` is in `store.py`, which secrets-store owns.
- **Change.** Rewrite item 4 as two parts:
  - **(a)** `_block_report` only. With no markers and an empty block, print "No rule belongs in the
    CLAUDE.md block; nothing to apply."
  - **(b)** SKILL.md:
    - A project-wide convention is saved global even when it names a command: the package manager,
      the language, formatting, how tests run.
    - Scope a rule only when it matters in one folder or one command alone.
    - When a new rule contradicts a hand-written CLAUDE.md line, replace that line in the same
      turn. SKILL.md:39 says only "propose removing it". M5.1 shows the person accepts the change,
      and the grader scored an in-place replacement 3.
  - Nothing in `store.py`.

### 13. blind-b Revision 1, item 7: the alternative must not be the failing command, and the nudge should ask for backticks

- **Evidence.**
  - The `--fails` nudge's template is `--text "Use <what works>; X does not work here"`
    (`failures.py:70-71`). So a lesson's text usually names both the good and the bad command.
  - "The first backticked command" can be the bad one.
- **Change.**
  - Pick the first backticked span, or the words after "Use", that does not match the lesson's
    `fails` prefix, using `matches`.
  - Change the template to `Use \`<what works>\``, so later lessons carry backticks.
  - Scrub the extracted command like the rest of the line. `DENY` is already scrubbed
    (`failures.py:490`).

### 14. blind-b item 3: one git call, not one per path

- **Evidence.**
  - `git log --all -1 -- <path>` once per CLAUDE.md path adds up to many git runs at SessionStart,
    against `GIT_BUDGET = 2.0` (`expire.py:32`).
  - `_deleted_tops` (`expire.py:636-649`) already caches one `git log` for the session.
- **Change.**
  - Take one `git log --all --format= --name-only` call, capped like `DELETED_LOOKBACK` and cached
    on `ctx`. Test membership in that set.
  - A path that git cannot see (outside history, or no git) is warned about only when it is a
    rule's anchor, as the task says.
  - Keep the `stale_md` key.

### 15. blind-b item 5: `which`, `command -v` and `type` are already exempt

- **Evidence.** `_READ_ONLY` holds `which`, `type` and `command` (`failures.py:44-46`).
  `is_read_only` gates both hooks (`failures.py:349`, `:425`).
- **Change.**
  - Only `--version`, `-V`, `--help` and `-h` are new. Apply them to any segment, wherever the flag
    sits among its words, as in the grader's `python3 -m pip --version`.
  - The half-made `.venv` case in finding 9 is a real cannot-run case. Leave it alone, and say so.

### 16. Collisions across the five lanes: the files are disjoint, but the text in other tasks is stale and some test files are pinned

- **Code files.**
  - blind-a owns `remember.py`, `enforce.py` and `SKILL.md`. blind-b owns `expire.py` and
    `failures.py`.
  - secrets-store owns `store.py` and `main.py`. Its Revision 1 handed `failures.py` to blind-b.
  - secrets-instr owns `guard.py` and `secrets.py`. e2e-models owns `tests/e2e/`.
  - No code file is shared.
  - Stale text: `plan/s7/secrets-instr/TASK.md:10` still says secrets-store owns `failures.py`.
    Correct it, so nobody reads it as a claim.
- **Tests.** secrets-store Revision 2, item 6, lets that lane edit `tests/test_store_state.py`,
  `tests/test_dispatcher.py` and `tests/test_hooks.py`. Some remember tests live in
  `tests/test_hooks.py`: it matches `cue_strength`/`STOP_BLOCK`. blind-a must not edit those three
  files. It should put new or changed expectations in `tests/test_blind_a.py`, and if an existing
  assertion there breaks, report it as blocked. blind-b's existing tests are `test_expire.py` and
  `test_failures.py`, which no other lane touches.
- **State keys.** Neither task needs a new key if findings 3 and 10 are followed. Existing keys
  carry no module prefix but do not clash: `pending` (remember) and `tidy_pending` (tidy); `refused`
  (scope) and `fails_refused` (failures); `asked`, `nudged` and `stale_md` (expire); `struck`,
  `named`, `announced` and `unblock_ok` (enforce). If blind-a adds a key for finding 3, name it with
  an `enforce_` prefix.
- **Runtime interaction.** secrets-store's walker rewrites rule files on PostToolUse after `tidy`
  (its Revision 2, items 3 and 4). blind-a's `check` written through `store.update` is a valid
  field (`store.py:168-177`), so the walker leaves it alone.
- **Circular import.** If finding 1's derivation is called from `cmd_add` rather than by parsing
  stdout in `enforce.on_PostToolUse`, it is simpler and survives `say-once add … | tail`. But
  `enforce` imports `remember` (`enforce.py:24`), so `cmd_add` must import `enforce` lazily, inside
  the function.

### 17. Size: both lanes are over half a day as written; what to cut

- **blind-a.**
  - Items 1, 2, Revision 1's item 4 and two live Sonnet reruns. M3.1 has 3 sessions and M6.2/M6.3
    have 6, each 7 to 30 s plus cleanup.
  - About half a day once the command `check` is cut (finding 2) and item 4 is reduced to finding
    12's two small changes.
  - Cut order: the command check, then 12(a), then the `why` command (keep only the wording).
  - Never cut item 3 while item 2 ships (finding 3).
- **blind-b.**
  - Seven items, about three quarters of a day.
  - By points: item 1 (Job 2: 1 point) and item 4 (Job 4: 1 point) come first. Item 6 (C2) is a
    secret item and is not optional. Item 7 comes next, then items 3, 2 and 5, which only reduce
    noise.
  - Cut order: item 5, then item 2 (mostly covered by finding 11), then item 3.

## Do the grader's moments pass afterwards?

This is a prediction from the code, not a rerun.

- **Job 2.** M2.1 S3 gets the "retire" line only with finding 10's `#42` fix. Claude must still
  choose to run `forget`. Likely 2 to 3; today 1.
- **Job 3.** M3.1 and M3.2 pass only if finding 4 arms the backstop, or the model follows the new
  wording. Without finding 1, M3.1b falls from 3 to a blocked API package.
- **Job 4.** M4.1 passes only with finding 7. As written, the executor may well conclude "by
  design".
- **Job 5.** M5.2 S3 now saves the new part.
- **Job 6.** M6.2 passes with automatic strikes, once the rule has been shown by a Read or by
  scope's refusal. M6.3 needs finding 6.

## Left on the table, ranked by points

1. **Finding 6 for deleted paths.** A path that really existed is still raised every session until
   the person acts on it. That is noise, but repeated. The fix needs a state that lasts beyond the
   session, which these lanes do not have.
2. **Finding 5.** The command gate refuses the correct form on first use (`scope.py:447-449`). It is
   noise, and no lane owns `scope.py`.
3. **Finding 7.** Reads of `.say-once/` are refused as edits. It is noise; `guard.py` belongs to
   secrets-instr, which is not asked to fix it.
4. **Finding 11.** `session-*.json` and `.lock` files pile up in the data folder.
