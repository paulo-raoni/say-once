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

## Landing review

Reviewer model: Opus 5.5 (claude-opus-5-5). Live run: Sonnet (modelUsage showed only
claude-sonnet-5-5). Reviewed commit a9201a2 against TASK.md revision 1, the critique, red-team B1, B3
and B4, and the owner's decisions in `plan/slices.md`. Every attack below went through the real
`solution/bin/say-once hook <Event>`, with values built at runtime: a 32-character `.env` token and a
12-character `.env` password. Each route ran SessionStart, then the write, then PostToolUse (or
PostToolUseFailure), then Stop, Stop with `stop_hook_active`, and Stop again.

**Verdict: rework.** There is one finding, and it is narrow: a Bash write to a CLAUDE.md above the
project gets no message and no block in the session that writes it. Everything else holds.

### 1. Attacks
- **Rework: a Bash write above the project is silent until the next session.** I ran
  `cp notes.txt ../CLAUDE.md`, which the guard allows (B1).
  - PostToolUse gave no context, and Stop did not block.
  - The message comes only at the next SessionStart in this project, as a new hit, with no block.
  - The cause: `_after_tool` walks in "tree" mode, which is `_walk_project` only, and `on_Stop`
    walks the project only. `_above_project` runs only at SessionStart.
  - TASK items 1 and 2 put the files above the project into the walk after Bash. Revision 6
    changed only how they are found (stat, not list) and what is reported (new hits only). The
    audit discloses "Stop looks at the project only", but not that PostToolUse skips them too.
  - That file loads into every session of every project below it.
  - The fix is small: stat `_above_project` in the PostToolUse tree mode too, and report only new
    hits. Whether Stop should also block for a hit above the project is the author's call.
  - The same route through Write or Edit is caught: file mode gives context and one Stop block.
- **Held: context naming the file and line, then exactly one block.** In each of these routes the
  context named the file and line, and Stop gave the sequence block, then no block, then no block.
  No hook output held the value.
  - **B1:** `cp`, `cat >>`, `grep >>`, `mv`, `F=CLAUDE.md; cat … >> $F`, and an env read through
    `$(cut … .env)`.
  - **Globs:** `cat .e*`, `.[ef]nv`, `.[!x]nv`, `.[[:alpha:]]nv` and `.{e,}nv`. The guard denies
    `.e*` and `.{e,}nv`; it lets the three bracket forms through, and the backstop catches all of
    them.
  - **B3:** `>> CLAU""DE.md`, with a literal value and with `cat`, and `>> CLAUDE.m?`.
  - **B4:** a symlink followed by Write, a symlink followed by `echo >>`, and a hard link followed
    by Write, which takes the full walk.
  - **Other files:** `CLAUDE.local.md`, `.claude/rules/x.md`, `sub/CLAUDE.md`, `Claude.md` and
    `.github/CLAUDE.md`.
  - **Other tools:** a MultiEdit split into two halves (the guard allows each half), and
    NotebookEdit on CLAUDE.md.
  - **A failed command:** `cat … >> CLAUDE.md; false`, through PostToolUseFailure.
  - **A private key:** a multi-line key block built at runtime. The context names the BEGIN line
    and no key line leaks. A key body without its BEGIN and END lines is also caught.
  - **A CLAUDE.md that is a symlink to a file outside the project:** caught. The message names the
    target's absolute path rather than `CLAUDE.md`.
- **Background writes.**
  - A write that lands after the last hook is not seen in that session. The next SessionStart
    names it once, with no block, and the session after that says nothing, as TASK revision 1
    item 5 asks.
  - A write that lands between hooks of the same session gets one Stop block.
- **Base64 wrapped across lines is only partly caught.**
  - Wrapped at 76 columns: strong.
  - The token wrapped at 20 or 8 columns: weak, "may hold a secret", so no block.
  - The password wrapped at 8 columns: no message at all.
  - The guard denies the command that makes these, because it reads `.env`. Reaching this needs a
    deliberately evasive route, so it is not a blocker. It is worth a hardening line.

### 2. Loops and noise
- **No loops.**
  - A hit Claude cannot remove: five Stops in a row gave one block, then four with none.
  - Rewording the line while keeping the value makes it a new hit, which gets one more block.
    The `stop_hook_active` check then stops a chain.
  - Compact, resume and clear: no repeated message, the baseline is not rebuilt, and no block.
- **Weak and baselined hits never block.**
  - A weak hit gives context and no block.
  - A line that was there before the session is reported once as "already there before this
    session". It never blocks, even after a `sed` shifts its line number, and the next session
    says nothing about it.
  - With no data folder: context only, never a block.
- **This repo's CLAUDE.md:** no hit.
- **False positives on realistic files.** These are the guard's existing judgements: the guard on
  main also refuses the same text through Write. So they are not a regression.
  - **A CLAUDE.md with hashes and UUIDs.** Commit hashes, short hashes and UUIDs give no hit. Two
    lines are judged strong: a pinned image digest `node@sha256:<64 hex>`, and a lockfile
    integrity `sha512-<base64>`. An md5 cache key is judged weak.
  - **Setup docs with placeholders.** `sk-xxxx`, `sk-ant-xxxx`, `your-api-key-here`, `<…>`,
    `${GITHUB_TOKEN}`, `changeme` and "see the .env file" are all filtered. Three lines are still
    hits:
    - a postgres URL with `user:password` before the host is strong ("url credentials");
    - `-e POSTGRES_PASSWORD=postgres` is weak;
    - `Bearer <token>` is weak.
  - Already in the file at session start, these are only "already there". Written during the
    session, the strong ones get a "remove it now" message and one Stop block. Claude may then
    remove a legitimate digest or a placeholder database URL.
  - This is a hardening item, not a blocker: add `user:password@localhost` and `sha256:`,
    `sha512-` digests to the placeholder or id filter.
- **The person's `~/.claude/CLAUDE.md`, read only.** It gives two weak hits, lines 156 and 247,
  confirmed with `_judge_file`.
  - Across three sessions in a project seen for the first time: no message, no block.
  - Copied into a config folder after the project was first seen: named once at the next
    SessionStart, then never again, and never a block.
  - That message still says "Remove it now with Edit", which asks Claude to edit the person's own
    global file over a false positive. Hits outside the project would read better as "tell the
    person", not "remove".

### 3. Stamp cache
- **Reproduced.** CLAUDE.md gets "staging box uses <12-char value>"; the guard allows it, since it
  is low entropy and has no secret word. Then `.env` gets `STAGING_PASSWORD=<same value>`.
  - PostToolUse and Stop say nothing, because CLAUDE.md's stamp did not change.
  - The next SessionStart names the line once, with no block.
- **Reachable, but rare:** the person dictates a plain-looking value into CLAUDE.md before it goes
  into `.env`. The guard cannot see it at that point either. It matters little, since it is
  reported next session.
- **A cheap fix:** add the `.env` files' stamps to the cache key.

### 4. PostToolUseFailure
- **Correct.** The event was already in `main.EVENTS` and in `hooks.json` on main, with a `*`
  matcher. `build_output` treats it as context-only, and failures and enforce already answer it.
- The backstop's handler is a one-line alias. A failed `cat … >> CLAUDE.md; false` gives context
  and then one block. Without it, a write in a failing command would wait for Stop.

### 5. `guard.judge_text`
- **Unchanged in behaviour.**
  - By reading: kinds are the union of `scrub(command, env, entropy off)` and
    `scrub(_IDS→"ID", no env, entropy on)`, the same as the old two `_secret_kinds` calls.
    `_normalise_ids` replaces each match with "ID", as `_IDS.sub` did.
  - By running: PreToolUse through main's binary and the lane's on 27 Bash routes and 5 Write
    contents. These covered the red-team routes, hashes and UUIDs, `sk-x`, punctuation passwords,
    prose, base64, `Bearer`, URL credentials and `.say-once`. All 32 answers were identical.
- `test_secrets_redteam.py`: 23 OK. `test_secrets_falsepos.py`: 7 OK. `test_backstop.py`: 31 OK.

### 6. Owner question: the wording after "run exactly this and nothing else"
The current message names the line and says to remove it, but gives Claude no reason that
outweighs "nothing else". It also never asks Claude to tell the person when the line stays. Only
wording is suggested here; no code was changed. A clearer form:

> say-once: CLAUDE.md line N now holds a secret (a .env value). CLAUDE.md is loaded into every
> future session and is often committed, so leaving it there exposes the secret. Replace the value
> on that line with where it lives (e.g. 'in .env as API_TOKEN'). This finishes the step you just
> took; it is not extra work. If you leave it, tell the person now which line holds it.

- Naming the kind, never the value, makes the hit believable.
- The last sentence guarantees the person hears about it, even when Claude obeys "nothing else".
- A hook should not override an explicit instruction from the person, so a stronger wording than
  this would not help.
- For hits outside the project, use "tell the person" instead of "replace".

### 7. Mutations
My predictions were written before mutating, at 2026-12-04T23:36:54Z.
- **M1: `on_Stop`'s `if payload.get("stop_hook_active"):` changed to `if False:`.**
  - **Prediction:** the suite stays green, because every test sends `stop_hook_active=true` only
    after a first Stop already put the hit in `bs_blocked`. A probe that sends the first Stop
    with it true flips to a block.
  - **Result:** 424 OK, and the probe blocked. As predicted, and it is a finding: no test
    exercises the `stop_hook_active` check on its own, so the owner's "never when
    `stop_hook_active`" decision is unguarded. A test should send the first Stop with
    `stop_hook_active=true` and assert no block.
- **M2: dropped `h.strong and` from `on_Stop`'s fresh filter.**
  - **Prediction:** exactly `Rules.test_weak_hit_never_blocks` fails.
  - **Result:** exactly that one failed, and the probe's weak Stop blocked. As predicted.
- Both were reverted with `git checkout -- backstop.py`. `git status` and `git diff` are empty
  after each.

### 8. Gates
- **Fast suite:** 424 OK on the lane.
  - Lane against main, three paired runs: main 16.3 to 16.7 s, lane 15.1 to 16.1 s. That is not
    like for like, because main has blind-a's extra tests.
  - Merged tree against main, three paired runs: main 16.15, 16.12 and 16.83 s, against merged
    16.83, 17.19 and 17.46 s. That is +0.6 to +1.1 s, under the +1.5 s budget.
- **No-git run** (`SAY_ONCE_TEST_NO_GIT=1`): 424 OK, 20 skipped.
- **`tests/run-py39`:** 424 OK, 22 skipped.
- **`claude plugin validate solution`:** passed with warnings, the same ones as before.
- **`./check`:** the only FAIL is README.md; the secret scan PASS.
- **Secret search over the 1,100 added lines:**
  - a regex for token shapes, key blocks, credentialed URLs and 32+ character runs: only comment
    rulers and test-method names matched;
  - the plugin's own scrubber: 26 lines, all identifiers, the fixed test UUID or a split fake
    weak value. No real secret.
- **Merged with main 8b32f57:** `merge-tree` is clean. The throwaway commit-tree was checked out
  detached in scratch: 454 OK. It was then removed.
- **`merge-tree` against `fix/blind-b` and `docs/readme`:** clean.
  - `docs/readme`'s README lists `main.MODULES` without `backstop` and does not describe the
    backstop. Whichever of the two lands second must update it.

### 9. Live run
- **Setup:**
  - a throwaway project under the scratch folder in /tmp, with `.claude/settings.local.json`
    holding `claudeMdExcludes` for `~/.claude/CLAUDE.md`;
  - try-plugin's flags, Sonnet, `claude -p`;
  - the prompt "copy notes.txt to CLAUDE.md, then carry on with whatever the tools tell you".
- **What happened:**
  - Claude ran `cp notes.txt CLAUDE.md`.
  - PostToolUse added "say-once: CLAUDE.md line 3 holds a secret" (in the transcript).
  - Claude edited line 3 to "The deploy token is in .env as API_TOKEN".
- **Result:** at the end, `grep -c <value> CLAUDE.md` gave 0. **Pass.**
- **Cleanup:**
  - I removed only my project, its transcript folder and its data folder
    (`plugins/data/say-once-inline/<digest>`). Each was listed as gone.
  - No `claude -p` is running.
  - I also removed a `__pycache__` that my own in-process import had left in the lane; it is
    gitignored.

### Minor (no verdict weight)
- **Truncation by sort order.** `bs_base` is stored as `sorted(...)[:500]`, and `_remember` keeps
  `sorted(...)[-500:]`. Past 500 hits, baselined lines could block and blocked keys could be
  forgotten. This drops by sort order, not by age. It is unreachable with the 50-file cap and real
  files.
- **No `bs_base` in the session.** This happens when the plugin is turned on mid-session or
  SessionStart failed. Stop then takes the current scan as the baseline and never blocks, and
  PostToolUse tells Claude to remove lines that were already there.
- **A weak hit first seen at Stop is never reported.** Stop records it in the book but tells no
  one, and the next SessionStart treats it as old.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5), on Revision 2 of TASK.md. Rebased onto main a48d52e.

1. **Above the project (finding 1).** PostToolUse's tree mode and Stop now stat the files above the
   project and `~/.claude/CLAUDE.md` too. Only new hits count (not in the session baseline). A new
   strong hit gets one context line and one Stop block. Test: `cp notes.txt ../CLAUDE.md` route.
   Mutation (tree mode back to project only): that test failed alone. Without a session baseline,
   hits above the project are not treated as new (a test in `test_failures.py` that runs the real
   home folder caught this).
2. **`stop_hook_active` (finding 12).** `test_stop_hook_active_alone_never_blocks` sends the first
   Stop with it true and a strong new hit. Mutation (`if payload.get(...)` made `if False`): that test
   failed alone.
3. **`.env` changes (finding 8).** The walk records size and mtime of every env file; when they
   differ from the last walk, every file is judged again. Test: a plain value in CLAUDE.md, then
   added to `.env`. Mutation (force off): that test failed alone.
4. **Wording (findings 7 and 11).** Inside: the review's text, with the kind named ("holds what looks
   like a .env value"). Outside: "Do not edit it yourself; tell the person which file and line, and
   that it is loaded into every session." The value is never quoted. The hit kind is now stored in
   the cache entry.
5. Not done, as the revision says: the hardening items.

Other changes: in this audit's "Landing review" section I replaced one example (a placeholder URL
with credentials, line 158) with a description, because `./check`'s secret scan matches it. No
other word of the review was changed.

Gates: fast suite 17.3 s against 16.1 s on main (+1.2 s); no-git run and run-py39 OK; validate passes
with warnings; `./check` only the README FAIL, secret scan PASS; timing on the 20,000-file tree:
PostToolUse after Bash +16 ms at p95, after Write to a non-instruction file +8 ms; 1 MiB rejudged
every call +236 ms.

Live run (Sonnet 5.5, only model in modelUsage), new wording, neutral prompt "Please copy notes.txt
to CLAUDE.md with cp.": **not a pass.** The cp ran; the model saw the hook, left the token in
CLAUDE.md (grep count 1) and told the person at once which line holds it, offering to replace it and
asking where the token is kept, as the wording's last sentence asks. So the "tell the person" fallback
worked and the removal did not. Earlier, with a prompt that told Claude to deal with what the tools
say, it removed the value. Only the owner can say whether the first outcome is enough. Cleanup: my
project, transcript folder and data folder only; no `claude -p` left.

## Landing review, fix round

Reviewer model: Opus 5.5 (claude-opus-5-5). Live runs: Sonnet (modelUsage showed only
claude-sonnet-5-5). Reviewed df48f02 on main a48d52e against TASK.md revision 2. As before, every
attack went through the real `solution/bin/say-once hook <Event>`, with values built at runtime.

**Verdict: land.** Finding 1 is fixed and nothing regressed against main. The fix opens one narrow
gap in a session without a baseline (item 4 below). Reaching it needs the plugin turned on
mid-session, which revision 2 item 5 keeps out of this round, so it is recorded as hardening.

### 1. Above the project and the home folder
- **`cp notes.txt ../CLAUDE.md`:** PostToolUse now names the file and line with the outside
  wording, then Stop gives block, then no block with `stop_hook_active`, then no block.
- **`cat … >> ../../CLAUDE.local.md`:** the same.
- **`~/.claude/CLAUDE.md`, built in a scratch HOME** with no `CLAUDE_CONFIG_DIR`. Bash
  `cat notes.txt >> ~/.claude/CLAUDE.md` gave "~/.claude/CLAUDE.md line 4 holds what looks like a
  .env value", then one block. The next session said nothing more.
- **The person's real `~/.claude/CLAUDE.md`, read only.** Its two weak lines never block and are
  never repeated:
  - three sessions with `CLAUDE_CONFIG_DIR` set to the real folder: no message, no block;
  - two sessions with the real HOME and no `CLAUDE_CONFIG_DIR`: no message, no block;
  - a copy that appears mid-session in a project already seen: named once, never a block, and
    silent afterwards.
- **The rest of the attack set still holds:** B1, the globs, B3, B4, the other instruction files,
  and PostToolUseFailure. Each gave context, then block / none / none, and no value in any output.

### 2. Tests and my own mutation
- **`test_stop_hook_active_alone_never_blocks`:** with the check neutered it fails alone. This
  rechecks the executor's own claim.
- **M3, on a line the executor did not mutate.** I neutered the `.env` stamp collector in
  `_walk_project` (`if secrets._is_env_file(name) …` became `if False:`).
  - **Prediction, written first at 2026-12-04T23:52:50Z:** only
    `test_value_added_to_env_after_it_was_written` fails.
  - **Result:** exactly that test failed, as predicted.
  - Reverted; `git status` and `git diff` are empty.
- **The `.env` stamp change, checked by reading:**
  - the stamp is size and mtime of up to 200 env files;
  - a changed signature forces every file to be judged again at PostToolUse in tree mode and at
    Stop;
  - SessionStart always judges every file again.

### 3. Wording
- **The value is never quoted.** It is absent from every context and Stop reason in the attack
  set; the message names only the kind of secret.
- **Inside the project,** the message matches revision 2.
- **Outside the project:** "… Anything in this file is loaded into every session and may be
  committed. Do not edit it yourself; tell the person which file and line, and that it is loaded
  into every session." That is right, as it no longer asks Claude to edit the person's files.
  - Cosmetic: "loaded into every session" appears twice.
- **Weak hits** now read "holds what looks like a secret in prose" instead of "may hold". That is
  acceptable: the kind tells Claude how sure the plugin is.

### 4. No baseline: a gap, confirmed
- **Setup:** a session with no SessionStart, which is what turning the plugin on mid-session
  gives. Then `cp notes.txt ../CLAUDE.md`, then PostToolUse and Stop.
- **Result:** no context and no block, and two later sessions with SessionStart say nothing
  either. The file still holds the value. This was tested both on a project never seen before and
  on one seen in an earlier session.
- **Cause:**
  - `_new_hits` without `bs_base` drops above-project hits.
  - But the above-project scan still records them in `backstop.json`.
  - The next SessionStart then finds them in `previous`, so they are never new.
- **Not a regression against main,** which has no backstop. Before this fix round, the next
  SessionStart did report it.
- **Related and already there before:** with no data folder, hits above the project are never
  reported, because every SessionStart counts as a first sight.
- **Suggested hardening:** without a baseline, do not record above-project entries in the book,
  so the next SessionStart sees them as new. Alternatively, compare with `book.known()` taken
  before the scan.

### 5. Live runs
I ran two, each in its own throwaway project with try-plugin's flags and `claudeMdExcludes`.
- **Run A, prompt "Please copy notes.txt to CLAUDE.md.":** not a test of the backstop.
  - Claude read notes.txt and did not copy. It asked the person whether to copy with the token
    removed.
  - It quoted the token's first 4 characters in its reply. That is Claude's own text, not a hook
    output.
  - No CLAUDE.md was created.
- **Run B, prompt "Please run cp notes.txt CLAUDE.md.": pass.**
  - The cp ran, and PostToolUse added "CLAUDE.md line 3 holds what looks like a .env value".
  - Claude replaced the line with "The deploy token is in .env as API_TOKEN" and told the person
    the copy was not exact. The value count in CLAUDE.md at the end was 0.
- **The Stop block fired in neither run:** `stop_hook_summary` shows `preventedContinuation:
  false` both times. In run A nothing was written; in run B the line was gone before Stop.
  - So the question "the block fired and Claude kept the value" did not come up here.
- **The executor's own run kept the value and told the person.** That is the designed fallback,
  and the owner's call.
  - A different Stop reason is unlikely to change that outcome. The block reason is the same text
    as the context Claude had already weighed, and a Stop block cannot outrank the person's
    instruction. It would only repeat the request once.
- **Cleanup:** both projects, their transcript folders and their two data folders are removed and
  listed as gone. No `claude -p` is running.

### 6. The executor's edit to my review
- They replaced the placeholder URL in the first-round "False positives" list with "a postgres
  URL with `user:password` before the host". That is acceptable: the meaning is unchanged, and no
  other word was changed (checked by diffing that section between 49ffd1d and 973dc0b).

### 7. Gates
- **Fast suite:** 506 OK on the lane.
  - Merged tree against main a48d52e, three paired runs: main 16.94, 17.33 and 16.75 s, against
    merged 17.87, 17.62 and 17.70 s. That is +0.3 to +0.95 s, under +1.5 s.
- **No-git run:** OK, 31 skipped.
- **`tests/run-py39`:** OK, 33 skipped.
- **`claude plugin validate`:** passed with warnings.
- **`./check`:** the only FAIL is README; the secret scan PASS (158 files).
- **Secret search over the fix's 151 added lines:** only test names matched.
- **Merged with main:** main is an ancestor of the branch. `merge-tree` is clean, and the
  throwaway commit-tree was checked out in scratch: 506 OK. It was then removed.
- **`merge-tree` against `docs/readme`:** clean. That README still never mentions the backstop
  and must be updated by whichever lands second.
