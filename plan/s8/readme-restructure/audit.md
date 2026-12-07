# Audit: readme-restructure

Executor model: Sonnet 5.5 (`claude-sonnet-5-5`). Branch `docs/s8-readme-restructure`, from main d216744.
Nothing pushed. Files: `README.md`, new `docs/*.md`, this audit. No code, tests or other files changed.

## New structure

| File | Lines | Holds |
|---|---|---|
| README.md | 154 | pitch, hero slot (HTML comment for `docs/img/hero.gif`), five badges, install line, Install, Try it, six-job table, five steps, What it writes (short), Troubleshooting (short), Verified (short), likely limits (7), links, License |
| docs/how-it-works.md | 157 | Before and after, A rule's life (Mermaid), The six jobs in full |
| docs/commands.md | 26 | Commands |
| docs/secrets.md | 45 | Secrets |
| docs/storage.md | 128 | What it writes, Network, Extensions, Why Python, Hook timings |
| docs/permissions.md | 18 | the permission-prompt block of Try it |
| docs/verified.md | 28 | Verified and not verified (full) |
| docs/limits.md | 227 | Known limits, Troubleshooting (full) |
| docs/design.md | 25 | Design decisions, Uninstall, How it is built |

## Old heading to new place

| Old heading | New place |
|---|---|
| title, pitch, badges, install line | README.md (hero slot comment added) |
| Contents | dropped; replaced by README "More" |
| Install | README.md#install |
| Try it in five minutes | README.md#try-it-in-five-minutes; the permission block to docs/permissions.md |
| Before and after | docs/how-it-works.md |
| A rule's life | docs/how-it-works.md#a-rules-life (diagram); README has five text steps |
| Demo GIF placeholder | README hero comment |
| The six jobs (table) | README.md table, each row linked; also in docs/how-it-works.md |
| Jobs 1 to 6 | docs/how-it-works.md |
| Commands | docs/commands.md |
| Secrets | docs/secrets.md |
| What it writes, and where | docs/storage.md (README: short version) |
| Network, Extensions, Why Python, Hook timings | docs/storage.md |
| Verified and not verified | docs/verified.md (README: short version) |
| Known limits | docs/limits.md (README: 7 one-line limits) |
| Troubleshooting | docs/limits.md (README keeps a short `## Troubleshooting`, finding 2) |
| Design decisions, Uninstall, How it is built | docs/design.md |
| License | README.md |

Not grouped: the limits keep their existing groups and order. "Before and after" moved (not in the owner's list).

## Nothing lost

Script: scratchpad `lost.py`. It splits the old README into paragraphs, table rows and headings, normalizes
each (whitespace collapsed, `[text](target)` to `text`, heading markers dropped) and looks for it in the
normalized concatenation of README.md and `docs/*.md`. Result: 145 units, 136 matched, 9 unmatched, all
listed here. Planted failure: removing one Secrets paragraph from a copy raised the unmatched count from 9 to
10 (the check can fail).

| Unmatched old text | New text | Why |
|---|---|---|
| Contents (heading and link list) | README "More" | structure change |
| Bold Windows sentence in Install | Install, Windows paragraph | fact update, see below |
| Demo GIF comment and line | README hero comment | task item 1 |
| Job 2 "A rule's own command" bullet, last sentence | same bullet, plain shapes sentence | fact update, #87 |
| Verified table, Operating system row | same row | fact update, Windows |
| Tests paragraph | same paragraph, 1,171 | fact update, test count |
| Known limits "Reminders and blocks", first limit | rewritten, plus one new limit | fact update, #87 |
| "Seventeen records ... `docs/adr/`" | "Eighteen records ..." | fact update (ADR 0001 to 0018) |
| (heading change only) | | |

## Facts updated, and how each was checked

- Plain recommendation (#87): ran `scope.recommends` on `scope.py` at main: "Use `npm test`", "Use
  `npm test`, not `yarn test`", "Instead of yarn, use `npm test`", "Use them with `npm test`" go through;
  "Always use `npm test` before pushing", "npm test requires approval", "Please use `npm test`" refuse. "Use
  `npm test`, not yet" and "not locally" also pass (the known limit, now in docs/limits.md). The shapes were
  read from `_plain_shape` and `_VERB`.
- Windows: ADR 0018, `solution/hooks/hooks.json` (polyglot line on all six events), `state.py:11` `import fcntl`,
  branch `feat/win-native` exists. No clock time is written (critique 5). With Git Bash: only "not supported
  (it needs `fcntl`)". ADR 0018 says it was run in real PowerShell 5.1 and 7, not inside Claude Code; the
  text says so.
- Test count: ran `python3 -B -m unittest discover -s tests` on this tree: 1171 tests OK (2 skipped), 53 s.
  Was 1,146.
- ADR count: `ls docs/adr` shows 0001 to 0018.
- Also checked, unchanged: six hook events (`main.EVENTS`), module order (`main.MODULES`), skill allowed-tools
  list, the slash commands present, the CLI command list (`say-once --help`).
- Not changed, flagged for the final README pass: the claim that `tests.e2e.test_s3_failures` fails on
  Sonnet (docs/verified.md), which #87 may have changed; not run here. PR #88 is not described.

## Links

Script `links.py`: resolves relative file targets and `#anchor`s (GitHub slug rule) in README.md and `docs/*.md`.
Result: 51 links checked, 0 bad. Planted bad anchor (`#a-rule-life`) gave 1 bad. External URLs not fetched.

Files outside the boundary that name README sections in prose (no link, none edited): ADR 0001 ("Network"
section, now docs/storage.md#network), ADR 0002 (the requirement, now README Troubleshooting and
docs/limits.md), ADR 0003 (README "says so", now docs/storage.md), ADR 0005 (shell-trickery limits, now
docs/limits.md), ADR 0015 (known limits, now docs/limits.md), `plan/look.md` step 5 (the README leads with
the shell form: still true, README Install). `git grep -E 'README(\.md)?#'` outside README.md finds nothing,
so no link target changed. `solution/bin/say-once:45` and `tests/test_s8_status.py:181` say "Troubleshooting in
the README": the README keeps `## Troubleshooting`.

## Visible result

README rendered with `gh api markdown` (GFM) to HTML in the scratchpad: ten sections, the table, the badges
and the install block present. Mermaid is not rendered by that API; the diagram text is unchanged from main
and was not seen rendered.

## Gates

`./check` all PASS (README 154 lines); `wc -l README.md` 154 < 200; `git merge-tree --write-tree HEAD
origin/main` clean (tree 796da85). Link and nothing-lost scripts as above. Fast suite 1171 OK before the
edit (docs only change).

## Conflicts with the contract

The task asks for the Windows planning time; Revision 1 and critique 5 drop it; followed the revision.

## Landing review

Reviewer: Opus 5.5 (`claude-opus-5-5`), fresh context, did not write the lane. Reviewed 816e71f
against origin/main d216744. I checked README.md and the changed sentences myself. Three Opus 5.5
helper contexts each checked one group of pages against the code: how-it-works; storage, secrets,
commands and permissions; limits, verified and design. Each ran the CLI and hooks in its own scratch
project with its own `CLAUDE_PLUGIN_DATA`, using `python3 -B`. I re-ran every FALSE finding below,
by code reading or by a run.

### Gates and checks (all pass)
- `./check`: all PASS (README 154 lines).
- `git merge-tree --write-tree HEAD origin/main`: clean.
- The diff touches only README.md, `docs/*.md` (new) and this audit. No secrets in the diff: the
  matches are documented examples moved from main.
- My own nothing-lost script (paragraphs, list items and table rows, normalized):
  - 180 units, 9 unmatched. They are the same 9 the audit lists: Contents, the Windows sentence, the
    GIF slot, the job 2 bullet, the Operating system row, the Tests paragraph, the first limit under
    "Reminders and blocks", and "Seventeen" changed to "Eighteen".
  - Dropping one line from a copy of `docs/secrets.md` raised the count to 10.
- My own link check: 51 relative links, 0 bad. A planted `#a-rule-life` gave 1 bad.
- All five badges are present. The README is 154 lines and reads well as a pitch, install and
  try-it.
- Behaviour I ran myself:
  - The refuse-once on a `generated/**` write; the retry goes through.
  - "Use `npm test`" passes as context.
  - `CLAUDE_ENV_FILE` gets one `export SAY_ONCE_PROJECT=` line.
  - The `--help` command list matches.
  - `recommends` gives True for "not yet", "not locally", "use them with" and "Instead of yarn, use";
    it gives False for "Please use" and an unbackticked "use npm test".
- Verified true: the Windows facts (ADR 0018, the `fcntl` import at `state.py:11`, the
  `feat/win-native` branch), 1,171 tests (one helper's run: 1171 OK, 2 skipped), 18 ADRs, and the
  CI matrix (Ubuntu and macOS, Python 3.9 to 3.13, Windows informational).

### Findings introduced by this lane (fix before landing)
1. **docs/limits.md:25-26**: "Any other wording of a rule on `npm test` that says "use npm test"
   still refuses it once."
   - False. The sentence before it gives only "Use `npm test`" and "Use `npm test`, not
     `yarn test`", so "any other wording" takes in shapes that do go through.
   - These return True from `scope.recommends` (`scope.py:344-345` and `410-421`): "Always use
     `npm test`.", "Run `npm test`", "Prefer `npm test`", "Use it with `npm test`", "Use `npm test`
     rather than yarn" and "Instead of yarn, use `npm test`".
   - A hook run on "Always use `npm test`." gave context, not a refusal.
   - Fix: say "Any wording outside the plain shapes (listed in
     [How it works](how-it-works.md#2-bring-it-back-where-it-belongs)) still refuses it once."
2. **docs/limits.md:213**: "Nothing in this README describes the rest as working."
   - False after the move: this page is not the README.
   - Fix: "on this page" or "in these docs".

### False sentences moved unchanged from main (true on neither branch)
Each of these is word for word on main, so this lane did not cause them. They are listed so the
"moved facts are still true" check is complete. Because the task says "text unchanged", I recommend
fixing them in a follow-up docs slice rather than widening this one. That is the planner's call.

3. **docs/how-it-works.md:111-113**: "...ends when you say "PR #42 was merged" in a message that is
   not a question and does not say "not yet"..."
   - The check runs per sentence: "PR #42 was merged. Can you check the build?" ends the rule.
   - Many more words than "not yet" stop it: `_NOT_DONE` at `expire.py:1077` (may, will, should,
     revert ...).
4. **docs/how-it-works.md:98-99** (and the Mermaid edge at line 29): "A rule whose `anchors` path is
   gone is marked `stale`."
   - It is stale only when the path is absent from the default branch, not gitignored, and the rule
     is not enforced (`expire.py:778-781`).
   - An uncommitted `git rm` gives an ask line, and the rule stays active.
5. **docs/how-it-works.md:122-123**: "A failing test run that is piped to `tail` ... its output is
   read for the failure instead."
   - Test-runner results are excluded on purpose (`failures.py` `_RUNNER_RESULT`, around line 383).
     Only a cannot-run marker is read.
   - A piped failing `npm test` gave no nudge; "Missing script" gave one.
6. **docs/storage.md:100-101**: "without one every hook exits 0 and says "say-once is off"".
   - Only the SessionStart hook says it, plus `say-once status`. The other hooks print nothing
     (`bin/say-once:40-47`).
7. **docs/storage.md:127**: "(PRs #50 to #57)".
   - `solution/lib` was also changed after the measurement by #46, #47, #49, #64-#69, #73-#75 and
     #87 (`git log --first-parent`).
8. **docs/secrets.md:16**: "Without git, every hash stays redacted."
   - A hash of up to 20 hex characters stays readable: `scrub('commit 6238bdc7fe6f9582af3c')` is
     unchanged.
   - 24 characters and up become `[secret]`.
9. **docs/commands.md:10**: "`--all` adds retired, expired and superseded ones".
   - It also adds stale ones (`remember.py:426`, `store.list(None)`), and `say-once status` itself
     says "stale".
   - The same gap is in `solution/commands/rules.md` and the `--help` text.
10. **docs/limits.md:27**: "A longer command that the rule's text names runs at once."
    - Only when the text recommends it: "Never run `npm test -- --ci`" on `npm test` is denied
      (`scope.py:353-367`).
11. **docs/limits.md:204**: "Without Python 3.9+, `say-once` exits 0 silently".
    - `say-once status` prints the off line (`bin/say-once:44-46`). limits.md:221 and README:109-110
      say so correctly.
12. **docs/limits.md:133-135**: "A `Bearer` token of 8 to 19 letters in one case with no digit is
    read as prose and kept".
    - All capitals is scrubbed: `scrub('use Bearer ABCDEFGHIJK here')` gives `Bearer [secret]`.
    - Only lower-case or Capitalized runs are kept.
13. **docs/limits.md:179-180**: "not through a glob, a variable or after `cd`"
    - A variable is caught: `f=notes.txt; cp $f CLAUDE.md` is denied by the `$`-expansion rule
      (`guard.py:16-19`).

### Not checkable from code (not marked true)
- The install runs on 2.1.336 and 2.1.337.
- The in-session `/plugin` forms ("the owner tests them on Monday", README:35-36, which goes stale).
- Live runs on WSL2 and on Sonnet 5.5 and Opus 5.5, and the blind-grading claims.
- `test_s3_failures` failing on Sonnet (already flagged in the audit).
- Claude Code behaviour: the `say-once-inline` id, `say-once` on PATH, pre-approval lasting a turn,
  auto mode, and forget or supersede from the skill asking in Manual mode (only unblock was checked
  live).
- Everything about what the model does (how-it-works lines 14, 41, 55-60, 135-136 and 152-153).

### Minor (no fix needed to land)
- The audit's line counts are a few lines low: how-it-works is 161, limits 232, permissions 19 and
  verified 29.
- docs/secrets.md and docs/commands.md repeat their title as an H2 (`# Secrets` then `## Secrets`).
- README:19 and :44 both say "Start a new session after installing".

### Verdict: fix
Fix findings 1 and 2, two one-line changes in docs/limits.md, then land. Findings 3 to 13 were
already false on main. They go to a follow-up docs slice unless the planner chooses to fold them in.

## Fix round (Revision 2)

Executor: Sonnet 5.5 (`claude-sonnet-5-5`). README and docs pages only; each sentence checked against the
code named in the review (`scope.py`, `expire.py` `_NOT_DONE` and the stale branch near line 778,
`failures.py` `_RUNNER_RESULT`, `bin/say-once`, `secrets.scrub` run on a 20-character hash and on an
all-capitals `Bearer` token).

| Finding | Fix |
|---|---|
| 1 | limits.md: "any wording outside the plain shapes" (linked to How it works) |
| 2 | limits.md: "on this page" |
| 3 | how-it-works.md: the PR end names the per-sentence blocking words (not, never, yet, will, should, may, revert) |
| 4 | how-it-works.md and the diagram edge: stale only when the path is gone from the default branch, not ignored and the rule not enforced; else Claude asks |
| 5 | how-it-works.md: a piped failing test run is not read; only a cannot-run marker is |
| 6 | storage.md: only SessionStart says "say-once is off"; other hooks print nothing |
| 7 | storage.md: "PRs #50 to #57 and others since" |
| 8 | secrets.md: without git, up to 20 hex characters stay readable, 24 or more are redacted |
| 9 | commands.md: `--all` adds stale too |
| 10 | limits.md: a longer command runs at once only when the text recommends it |
| 11 | limits.md: `say-once status` prints the off line |
| 12 | limits.md: the kept Bearer case is lower case or Capitalized |
| 13 | limits.md: a variable is refused, not let through |
| minor | duplicate H2 removed from secrets.md and commands.md; "Start a new session" said once; "owner tests them on Monday" now "were not run"; line counts below |

Follow-up (product text, not changed): `solution/commands/rules.md` and the `say-once --help` text give the
same incomplete `--all` list (stale is missing).

Line counts now: README 154, how-it-works 164, commands 24, secrets 43, storage 128, permissions 19,
verified 29, limits 235, design 25 (the first table above is a few lines low).

Re-run: nothing-lost 145 units, 123 matched, 22 unmatched: the original 9 plus the rewrites in this table
(Install not-verified paragraph, "Start a new session" paragraph, Mermaid edge, jobs 3 and 4, the commands
`list` row, Secrets bullets, Why Python, the timings note, and the limits groups that carry a fixed sentence);
none is a dropped paragraph. Links: 52 checked, 0 bad. `./check` all PASS; `git merge-tree` clean.

## Re-review

Reviewer: Opus 5.5 (`claude-opus-5-5`), the landing reviewer. Reviewed 9a1471b against 90ff5bc and
origin/main d216744. This round changes only README.md, five `docs/*.md` pages and this audit.

### Gates (all pass)
- `./check`: all PASS (README 154 lines).
- `git merge-tree` against origin/main: clean.
- My own link check: 52 links, 0 bad. All five badges are present.
- My own nothing-lost script splits more finely than the executor's: 245 units, 23 unmatched. The
  extra one is the Contents heading, which my split counts on its own.
- Each unmatched unit is a rewrite this audit records, not a dropped paragraph. Every one has its
  counterpart in the new files: either a long common run with the new text, or a known replacement
  (Contents, the Windows sentence, the GIF slot, the first command limit).
- The word diff 90ff5bc..9a1471b shows only the replaced words. No other sentence was removed.

### Fixes confirmed against the code
- **Finding 1, limits.md:25-26:** true; `recommends` passes the plain shapes.
- **Finding 2:** "on this page".
- **Finding 5:** the piped test run.
- **Finding 6:** only SessionStart prints the off line (`bin/say-once:40-47`).
- **Finding 7:** the PR list.
- **Finding 8:** 20 hex characters stay readable and 24 are redacted (run).
- **Finding 9:** `--all` now includes stale.
- **Finding 10:** "Never run `npm test -- --ci`".
- **Finding 11:** the `status` exception.
- **Finding 12:** run: lower case and Capitalized are kept; all capitals and a token with a digit
  are `[secret]`.
- **Finding 13:** the `$`-expansion refusal in `guard.py`.
- **The minor ones:** the duplicate H2s and the repeated "Start a new session" are gone. README:35-36
  ("were not run") no longer names a day.

### Findings
R1. **docs/how-it-works.md:112** still says the PR end needs "a message that is not a question".
- False. The question test is per sentence like the rest (`expire.py:1114`: `"?" in sentence`).
- Run: `_merged_in("PR #42 was merged. Can you check the build?")` gives `{42}`, so the rule ends.
- Fix: "in a sentence that is not a question and has no word such as ...".

R2. **docs/how-it-works.md:98-100**: "...is marked `stale`, unless the path is ignored by git or the
rule is enforced; otherwise Claude is asked whether to update or retire it."
- "otherwise" says Claude is asked only when the rule is not marked stale. In the code the ask line
  is added in every case, once per rule and path (`expire.py:782-793`, after the stale update).
- Fix: "...or the rule is enforced. Either way, Claude is asked once whether to update or retire
  it."

R3. Minor, true as written: secrets.md:14 says nothing about hashes of 21 to 23 characters. They also
stay readable (run). "Up to 23" would be exact. No fix needed to land.

### Verdict: not yet
Fix R1 and R2, two one-clause wording changes in docs/how-it-works.md, then land. Everything else in
the round checks out.
