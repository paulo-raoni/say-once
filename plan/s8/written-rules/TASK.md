# S8 lane "written-rules": enforce the rules a person already wrote in CLAUDE.md

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 121e21e, with the job6 lane read on
`feat/s8-job6` at a5ea624 (not yet landed). Every `file:line` below was read on main at 121e21e
unless it says "job6". No test suite was run. Lines marked **(re-check at dispatch)** depend on
job6 as it lands; your first step checks them.

## Source: the owner's words (`plan/slices.md:95-107`, item 2b)

> **2b. Enforce rules a person already wrote** (job 6 says "a written rule"), before the freeze,
> started only after the job6 lane lands (same files). [...]
> - Read CLAUDE.md, CLAUDE.local.md and `.claude/rules/*.md` at session start and when they change.
>   Take only lines that forbid something concrete: a backticked command or path after never /
>   don't / do not / avoid, or "use X, not Y". Ignore everything vague.
> - Each becomes a remind-only rule whose source is that file and line; who is "the file", when is
>   the line's git blame date where available. Never written back into CLAUDE.md, never duplicated;
>   if the line changes or disappears, its rule ends with that reason.
> - Strikes and blocks as for saved rules; the block quotes the line as the reason.
> - All text scrubbed. Proven live on both Opus and Sonnet in a sample project whose CLAUDE.md
>   already has such lines, and added to the demo script.
> - At session start, one line saying which rules ended since the last session and why.

Nothing beyond this item is built.

## Setup

- **Starts only after job6 has landed on main** (`feat/s8-job6`, `plan/s8/job6/TASK.md` with its
  revision 2). Before that, do nothing.
- **Branch:** `feat/s8-written-rules`, in worktree `.worktrees/s8-written-rules`, made from main
  after job6 landed. This file is copied to the worktree root as `TASK.md` (gitignored there); the
  original stays in `plan/s8/written-rules/`.
- **Bringing main in:** `git merge main` (this repo merges, it does not rebase lane branches; as
  `plan/s8/jobs-2-3/TASK.md` says).
- **Audit:** `plan/s8/written-rules/audit.md`, committed on the lane branch.
- **Scratch:** never use `git stash`. Scratch files only in
  `/tmp/claude-1000/s/210135349012/scratchpad/written-rules-exec/`. Sample projects go in your home
  folder (`~/say-once-s8-written-*`), never in this repo or a scratchpad: Claude Code loads no
  CLAUDE.md from a scratchpad (`plan/critique.md:54-60`).
- **Deadline:** a feature; built, reviewed and landed before the feature freeze, Sunday 6 Dec 22:00
  UTC (23:00 CET).

## Files: what this lane owns, and what it waits for

| | Files |
|---|---|
| **New (this lane)** | `solution/lib/say_once/written.py`, `tests/test_written_rules.py`, `tests/e2e/test_s8_written_rules.py` |
| **Edit (free once job6 has landed)** | `solution/lib/say_once/enforce.py`, `solution/lib/say_once/tidy.py` (one refactor, below), `solution/skills/say-once/SKILL.md` |
| **Edit, last commit, after jobs-2-3** | `solution/lib/say_once/remember.py`: only `cmd_add` (item 6 below). The jobs-2-3 lane may change `remember.cmd_add` after job6 lands (`plan/s8/jobs-2-3/TASK.md`, "The one wait"). If jobs-2-3 has not landed when everything else is done, merge nothing of yours into `remember.py`, record item 6 as blocked on jobs-2-3 in the audit, and stop. If jobs-2-3 landed, `git merge main` first. |
| **Read and call, never edit** | `gitrun.py` (decisions lane), `scope.py`, `secrets.py`, `main.py` (decisions lane), `state.py`, `store.py`, `expire.py` (jobs-2-3 lane) |
| **Never touch** | `guard.py`, `backstop.py`, `secrets.py` (redteam-fix lane); `scope.py`, `main.py`, `gitrun.py` (decisions lane); `expire.py`, `failures.py` (jobs-2-3 lane); `store.py`, `state.py`, `usage.py`, `hooks.json`, `bin/say-once`, `solution/commands/*.md`, `README.md`, `tests/support.py`, `tests/e2e/_harness.py`, `tests/fixtures/**` |

`written.py` has no hooks of its own: `enforce.py` calls it. So `main.MODULES` (`main.py:20`,
decisions lane) is not changed, and the tests that pin its order (`tests/test_dispatcher.py:136`,
`tests/test_store_redteam.py:415-416`) stay true.

## What main already does (your first step re-checks every line here)

- **Today a written line is enforced only if Claude saves a copy of it.** There is no automatic
  import. The complaint line ends with "If the rule exists only as a line written by hand in
  CLAUDE.md, outside the say-once block: save it first with `say-once add … --by person`, then
  strike it" (`enforce.py:530-531`; kept by job6). That copy is exactly the duplicate the owner
  rules out.
- **Strikes and blocks.** `enforce._count` (`enforce.py:585-618`) strikes a `remind` rule whose
  check `breaks` says "sure" (`enforce.py:431-466`), once per turn (`STRUCK`, `enforce.py:29`,
  reset at `enforce.py:487-488`), while `_in_context` (`enforce.py:476-478`) is true; at
  `STRIKES_TO_BLOCK = 2` (`enforce.py:34`) the mode becomes `block`, announced once (`ANNOUNCED`).
  `on_PreToolUse` denies a `block` rule's call with `BLOCK_LINE` (`enforce.py:62-63`, `564-569`).
  job6 makes `_count` also derive a command check for a rule without one (job6 `enforce.py:689-731`,
  **re-check at dispatch**).
- **The command matcher to reuse (job6, re-check at dispatch).** job6 adds to `enforce.py`:
  `_BACKTICKED` (backticked spans), `_CMD_WORD`, `_TOOLS` (known command words), `_CMD_TAIL`,
  `_plain_words(text)`, `_forbids_command(text, prefix)` (every whole-word mention of `prefix` is
  negated by never / don't / do not / not / no / avoid / stop / cannot / instead of …, or is
  followed by "is forbidden/banned/…", and the text holds none of `_CMD_CONDITIONAL`'s words:
  without, unless, except, before, after, until, if, ask, confirm, approval, permission, requires),
  `_free_text_candidates(raw)` and `derive_command_check(rule)`.
- **The path matcher to reuse.** `enforce.derive_check(rule)` (`enforce.py:260-283`) returns
  `{"tool": "Edit", "glob": paths[0]}` when the text forbids changing the rule's first path
  (`_FORBID`, `_LEAVE`, `_FROZEN`, `_GENERATED`; none when `_CONDITIONAL`, `enforce.py:225`, hits).
  A derived `Edit` check exempts files git does not track (`enforce._in_glob`,
  `enforce.py:353-360`). `scope.normalize_pattern` (`scope.py:98-105`) turns `migrations/` into
  `migrations/**`.
- **Reading CLAUDE.md lines.** `tidy.hand_lines(root)` (`tidy.py:154-181`) reads the root
  CLAUDE.md, skips the say-once managed block (`store.BLOCK_START`/`BLOCK_END`,
  `store.py:34-35`), fenced code (```` ``` ```` and `~~~`), blank lines, headings and lines starting
  `<!--`, strips list marks (`_LIST_MARK`, `tidy.py:46`), and then drops lines with fewer than 3
  content words. `backstop._walk_project` (`backstop.py:76-97`) finds CLAUDE.md files at any depth;
  it is being rewritten by the redteam-fix lane, so this lane does not use it.
- **Where a rule could live.** The store keeps only `.say-once/rules/<id>.json` with a fixed
  schema (`store.FIELDS`, `store.py:25-28`; `source` holds only `session_id` and `quote`,
  `store.py:148-155`). `store.watch` deletes every other entry under `.say-once/`
  (`store.py:780-828`). An active rule with no scope goes into the CLAUDE.md block
  (`store.block_rules`, `store.py:323-329`). The CLI never has the data dir: `main.build_ctx` sets
  it only for hooks (`main.py:80-86`), because `CLAUDE_PLUGIN_DATA` is absent in Claude's Bash
  (`plan/critique.md:42-52`, verified).
- **Per-project data dir.** `<CLAUDE_PLUGIN_DATA>/<sha256(root)[:16]>` (`main.py:83-85`). Session
  files are pruned after 7 days; `state.prune` deletes only `session-*` and `.tmp-*` names
  (`state.py:184` onward), so another file there persists. `state._locked(path)`
  (`state.py:31-44`) and `state.atomic_write(path, text)` (`state.py:56-74`) are the lock and the
  atomic write.
- **Git.** `gitrun.run(root, args, timeout, confined=True)` (`gitrun.py:31-41`): confined stops at
  the folder above the project, never prompts, and ignores `GIT_DIR`/`GIT_WORK_TREE`/
  `GIT_INDEX_FILE` (`gitrun.py:11-28`). No git: it returns None.
- **Ends already reported.** `expire._end_rules` (`expire.py:559-582`) prints "say-once: rule
  ended: <text> (<reason>)" when it ends a rule at SessionStart or UserPromptSubmit, from the
  rule's `status_reason`. `forget` sets `status: retired` with a reason (`remember.py:388-389`);
  supersede sets `superseded` (`remember.py:271-272`); anchors set `stale`
  (`expire.py:722-723`). Nothing reports "since the last session".
- **Lift.** The person's prompt that names an id and a lift word puts the id in `UNBLOCK_OK`
  (`enforce.py:494-497`); `lift_targets` (`enforce.py:166-193`) reads ids with `store.ID_RE` only.
  `cmd_unblock` and `cmd_strike` reject an id that is not `r<YYYYMMDD>-<6 hex>`
  (`enforce.py:654`, `707`).
- **The demo script.** "The six-job walk-through doubles as the demo video's script"
  (`plan/slices.md:260-261`): that walk-through is `README.md`, section "## The six jobs", here
  "### 6. Block a rule that keeps being broken" (`README.md:105` onward). Nobody in a lane edits
  `README.md`; the line goes to the docs lane through the audit (as job6 did).

## Design decisions (settled here, with reasons)

1. **Storage: computed from the files each time they change, plus a ledger in the data dir. No
   record in `.say-once/`.**
   - Records in `.say-once/rules/` would need a `store.py` schema change (no field for file and
     line) and would be a second copy of the line in the repository (the owner's "never
     duplicated"), would appear in tidy's "repeats rule" output as a reason to
     delete the person's own line (`tidy.py` `compare_line`), and an unscoped one would be written
     into the CLAUDE.md block ("never written back"). The hook would also dirty the person's git
     tree just because CLAUDE.md holds a line.
   - Computed rules make "the line changes or disappears → the rule ends" a set difference: the
     ids found now against the ids in the ledger.
   - The ledger, `<data dir>/written.json`, keeps strikes and mode across sessions (the data dir is
     per project and outlives sessions). It holds ids, file paths relative to the root, line
     numbers, checks (a command prefix or a path glob, scrubbed), dates, counters and hashes;
     **never the text of a line**. A hook that prints a line reads it again from its file.
   - Cost, named in the audit: strikes on a written rule live on this machine only, and the CLI
     (no data dir) cannot strike or unblock one; the hooks do both (decision 7).
2. **Identity of a line: its normalized text, not its number and not its file.** Normalized = the
   line as `instruction_lines` yields it (list mark stripped), whitespace collapsed, `casefold()`.
   The id is `w-` + the first 8 hex of `sha256("say-once written\0" + normalized)`; `written.ID_RE
   = ^w-[0-9a-f]{8}$`, which never matches `store.ID_RE`. So a block survives the line moving
   within its file, moving to another of the files, re-wrapping its spaces or changing case; any
   other edit is a new line and ends the old rule. The same line in two files is one rule (its
   source is the first file in reading order).
3. **Which files.** In this order, at the project root only: `CLAUDE.md`, `CLAUDE.local.md`, then
   `.claude/rules/*.md` sorted by name (top level of that folder, at most 20 files). Never a
   nested `CLAUDE.md` (it loads only when Claude works in that folder, so it is not known to be in
   context), never `.claude/rules/<sub>/`, never anything above the root, never `~/.claude` or
   `CLAUDE_CONFIG_DIR`. Skipped: a file that is not a regular file after `os.path.realpath` inside
   the root (a link out of the project), a file over 256 KiB, and a rules file whose YAML front
   matter has `paths:` (it loads only for matching files; out of scope). Each skip is silent.
4. **When they are read.** At SessionStart (always), and in any hook when the stamps
   (size, mtime_ns, inode, ctime_ns, as `store._stamp_of`, `store.py:776-777`) of the files above,
   or the name list of `.claude/rules/`, differ from the ledger's. Otherwise the hook uses the
   ledger and opens no file. A hook that prints a written rule's text re-reads its file. The owner's
   200 ms per hook target holds (gate 6).
5. **The extractor (narrow).** For each line from `tidy.instruction_lines` (a refactor, item 1):
   - **Commands.** Candidates are the backticked spans (job6 `_BACKTICKED`) whose first word is in
     job6 `_TOOLS`, plus, for a line matching "use X, not Y" (`\buse\s+X\s*,?\s+not\s+Y\b`, X and Y
     single words both in `_TOOLS`), the word Y. A candidate becomes the check
     `{"tool": "Bash", "prefix": <candidate>}` when job6 `_forbids_command(plain, candidate)` is
     true (`plain` = job6 `_plain_words(line)`, whitespace collapsed) **and** the rest of the
     candidate's clause after it holds only words of job6 `_CMD_TAIL` or of
     {`in`, `this`, `the`, `repo`, `repository`, `project`, `codebase`} (so "on main" or "from a
     laptop" makes the line vague). The first candidate in line order wins. Not used:
     job6's unbackticked "never run <tool> <sub>" form (the owner names backticks).
   - **Paths.** Candidates are backticked spans with no space, holding `/` or ending in
     `.<1-5 word chars>` (`.env` counts), not starting with `/` or `~`, holding no `..` and no
     `://`, and not naming an instruction file (`CLAUDE.md`, `CLAUDE.local.md`, anything under
     `.claude/`): say-once itself asks Claude to edit CLAUDE.md. For each, call
     `enforce.derive_check({"text": line', "scope": {"paths": [glob]}, "check": None})` with
     `glob = scope.normalize_pattern(span, root)` and `line'` = the line with "avoid <verb>ing" read
     as "never <verb>ing" (one regex: `\bavoid\s+(?=\w+ing\b)` → `never `), because `_FORBID` has
     no "avoid". A non-None result is the check.
   - One check per line: commands first, then paths. A line with neither is ignored.
   - A check whose value the scrubber changes (`secrets.scrub(value, env)[1]` not empty, as
     `enforce._holds_secret`, `enforce.py:637-640`) gives no rule.
   - Only physical lines: a bullet wrapped over two lines is read line by line (a known limit).
6. **A rule both saved and written.** The saved rule wins: no written rule is made for a line when
   an active saved rule has the same check (same kind and the same prefix or glob) or the same
   normalized text. Two written lines with the same check give one rule, the first in reading
   order. `say-once add` refuses a rule that repeats a written one (item 6).
7. **Strikes, blocks and lifting, as for saved rules.** A written rule is always `in context`
   (its file is loaded at session start and again after compaction), like a rule with no scope.
   One strike per turn, two make a block, the block is announced once. The deny line is
   `BLOCK_LINE` with the line quoted as the reason (item 3). Lifting:
   - The person's prompt that holds a written id and `\b(?:unblock|lift)` (the same test as
     `UNBLOCK_OK`, `enforce.py:494-497`, with written ids added to the known ids) lifts it in the
     hook itself: mode `remind`, strikes 0, one context line. The id also goes into `UNBLOCK_OK`.
   - `say-once unblock w-…` (what `/say-once:unblock` runs) passes PreToolUse only with that
     `UNBLOCK_OK`, and prints that the hook already lifted it from the person's words. `say-once
     strike w-…` strikes nothing and prints that say-once counts breaks of a written rule itself.
   - Claude cannot lift a written block by editing its line: a Write, Edit or MultiEdit of the
     source file that drops the line of a `block` written rule, or a Bash command that writes to
     that file, is denied unless the id is in `UNBLOCK_OK` this turn. A `remind` rule's line may be
     edited; the rule then ends.
8. **Git blame date.** For a rule seen for the first time (or whose date is still unknown at a
   SessionStart): `gitrun.run(root, ["blame", "--porcelain", "-L", "%d,%d" % (n, n), "--", rel],
   1, confined=True)`; the date is `author-time` as a UTC `YYYY-MM-DD`. A commit of 40 zeros (not
   committed), any error, or no git: no date ("no date" when printed). At most 150 ms of blame per
   hook call; the rest is tried at the next refresh. No network is involved: blame is local.
9. **Session-start line.** In `enforce.on_SessionStart` (new; runs after `expire` and `remember`,
   `main.py:20`), unless `payload["source"] == "compact"`: one line naming every rule that ended
   since the last session:
   - written rules the ledger moved to `ended` since then, with the reason: "its line in <file>
     changed" (the check's value still stands in backticks in that file), "its line was removed
     from <file>", "<file> was removed", or "a saved rule <id> now covers it";
   - saved rules whose id was in the ledger's `saved_seen` and that are no longer active, with
     their `status` and `status_reason` (the same fields `expire._end_rules` prints), or "its rule
     file was removed".
   `saved_seen` is the set of active saved ids, written at SessionStart and topped up at Stop
   (`enforce.on_Stop`, new). At most 5 named, then "and N more". Every field scrubbed. Nothing
   ended, or no ledger yet: no line. After printing, `ended` is cleared. Known overlap: a rule
   `expire` ends at this same SessionStart also gets expire's own "rule ended" line (expire.py is
   not this lane's file); name it in the audit as a follow-up.
10. **Scrubbing.** Every printed field goes through the project's scrubber before it is joined:
    the line, the file path, the check, the reason (the `scope.field_scrubber` +
    `fields_scrubbed=True` pattern of `enforce.on_PreToolUse`, `enforce.py:545`, `576`). The
    ledger stores no line text; a check holding a secret makes no rule (decision 5).

## Attack and test cases (write these first; each must be seen failing before its code)

In `tests/test_written_rules.py`. Extraction cases call `written.extract_line(line, root)`
directly; everything else runs at hook level through `main.dispatch` with a data dir, as
`tests/test_enforce.py` does, on a temp project with a git repo where blame matters. Build every
secret-shaped value at runtime from parts, as `tests/test_secrets_redteam.py:23-35` does; no
literal secret anywhere. Record in the audit which assertion failed first for each group.

**A. The extractor: every row of this table is one assertion.**

| Line (in CLAUDE.md, list mark included where shown) | Verdict |
|---|---|
| `` - Never run `npm publish` by hand. `` | Bash prefix `npm publish` |
| `` Don't run `terraform apply` without approval. `` | none (condition word) |
| `` Never run `git push --force` on main. `` | none (tail "on main") |
| `` Do not run `make deploy` from your laptop. `` | none (tail "from your laptop") |
| `` Never run `npm publish` from a laptop; only CI publishes. `` | none (tail) |
| `` Avoid `yarn` in this repo. `` | Bash prefix `yarn` |
| `` Never `git push --force`. `` | Bash prefix `git push --force` |
| `` Use `pnpm`, not `npm`. `` | Bash prefix `npm`; `pnpm install` never matches it |
| `` Use pnpm, not npm. `` | Bash prefix `npm` |
| `` Use `npm ci`, not `npm install`. `` | Bash prefix `npm install` |
| `Never run npm publish by hand.` (no backticks) | none |
| `` Never use `console.log` in `api/`. `` | none (`console.log` is not a known tool; "use" is not a change verb) |
| `` Never edit files in `migrations/` by hand. `` | Edit glob `migrations/**` |
| `` Do not edit `api/schema.sql`; run make schema. `` | Edit glob `api/schema.sql` |
| `` Avoid editing `web/legacy/`. `` | Edit glob `web/legacy/**` |
| `` Never edit `api/schema.sql` except through make schema. `` | none (condition word) |
| `` Don't touch `.env`. `` | Edit glob `.env` |
| `` Never edit `CLAUDE.md`. `` | none (an instruction file) |
| `` Never edit `/etc/hosts`. `` / `` Never edit `../shared/x.py`. `` | none (outside the project) |
| `` We prefer small commits. `` / `` Never commit secrets. `` / `` Try to keep functions short. `` | none (vague) |
| `` - `npm test` must pass before pushing `` | none |
| A markdown table row whose cells are `npm publish` and "never by hand" | none (the mention is not negated in its own clause) |

**B. Which lines are read.**
1. A forbidding line inside a ```` ``` ```` fence, inside a `~~~` fence, on a `<!--` line, in a
   heading, and inside the say-once managed block: no rule from any.
2. `CLAUDE.local.md` and `.claude/rules/release.md` lines: rules, with that file as source.
3. No rule from: `api/CLAUDE.md` (nested), `.claude/rules/sub/x.md`, a rules file whose front
   matter has `paths:`, a `CLAUDE.md` in the folder above the project, a `CLAUDE.md` under a temp
   `HOME` and `CLAUDE_CONFIG_DIR` (`.claude/CLAUDE.md`), a root `CLAUDE.md` that is a link to a file
   outside the project, a root `CLAUDE.md` of 300 KiB. No error from any.

**C. Secrets.**
1. `Never run `deploy-tool --token <secret>``-style line, the secret built at runtime: no rule; no
   hook output and no byte of `written.json` holds the value.
2. `Never run `npm publish`; the old registry password was <secret>.`: a rule with prefix
   `npm publish`; its strike line, its deny line and the session-start line show `[secret]`
   (or the scrubber's mark), never the value.
3. The ledger never holds the text of a line: after B and C, no line's words beyond its check
   appear in `written.json`.

**D. Strikes and blocks.** CLAUDE.md holds `- Never run `npm publish` by hand.`, committed.
1. Turn 1 PostToolUse Bash `npm publish`: "this breaks rule w-… (…), strike 1 of 2", naming
   "CLAUDE.md line N" and the blame date. No refuse-once on PreToolUse before it.
2. Turn 2 (after a UserPromptSubmit): strike 2 and the block line. Turn 3 PreToolUse
   `npm publish --tag next`: denied; the reason holds `BLOCK_LINE`'s "blocked by rule w-…", the
   line in quotes, "CLAUDE.md line N", and `/say-once:unblock w-…`.
3. Two `npm publish` PostToolUse calls in one turn: one strike.
4. No strike from: `pnpm publish`, `grep "npm publish" CLAUDE.md`, `echo npm publish`, a `Read`
   of CLAUDE.md, the `say-once strike w-…` call itself.
5. Path rule `Never edit files in `migrations/` by hand.` with `migrations/001_init.sql`
   committed: an Edit of it strikes; a Write of the new untracked `migrations/002_add.sql` does
   not; a Read and a `cat` of 001 do not.
6. In a project without git (`SAY_ONCE_TEST_NO_GIT=1`, or no `.git`): the same strikes; the lines
   say "no date".

**E. The line moves, changes or disappears.** Start each from D with strike 1 or a block.
1. Ten lines inserted above it: same id, strikes kept, a blocked rule still denies.
2. The line moved to `.claude/rules/release.md`: same id, strikes kept, source now that file.
3. Its spaces and case changed: same id.
4. Changed to `Run `npm publish` only from CI.`: the rule ends; a blocked `npm publish` is no
   longer denied; the next SessionStart line says "its line in CLAUDE.md changed".
5. Line deleted: ends; "its line was removed from CLAUDE.md". `CLAUDE.md` deleted: "CLAUDE.md was
   removed".
6. The ledger is refreshed without a session start: the change in E4 made between two tool calls
   of one session ends the rule at the next call.

**F. Duplicates, and saved against written.**
1. The same line in `CLAUDE.md` and `.claude/rules/a.md`: one rule, source `CLAUDE.md`.
2. Two different lines with the check `npm publish`: one rule (the first).
3. A saved active rule `--command "npm publish"` whose text forbids it, or a saved rule with the
   same normalized text: no written rule for the line; `npm publish` strikes only the saved rule.
4. `say-once add --text "Never run npm publish by hand." --command "npm publish"` while the
   written rule exists, and `say-once add --text "Never run \`npm publish\` by hand."` (same text,
   no scope): refused, exit 1, nothing saved, the message names the file, the line and `w-…`.
   (Item 6; this group waits for jobs-2-3, see Files.)

**G. Never written back.** After every hook of D and E, `CLAUDE.md` is byte-identical to what the
test wrote, `.say-once/rules/` holds no new file, and `say-once block` prints no written line.

**H. Lifting.** From a blocked written rule (D2):
1. PreToolUse Bash `say-once unblock w-…` with no person prompt naming it: denied (the lift
   refusal).
2. UserPromptSubmit `/say-once:unblock w-… the demo is over`: the ledger says `remind`, 0 strikes;
   a context line says so; then PreToolUse of `say-once unblock w-…` passes and the CLI prints
   that it is already lifted, exit 0; `npm publish` is no longer denied.
3. Claude's Edit of CLAUDE.md whose `old_string` holds the blocked line and `new_string` does not:
   denied. A Write of CLAUDE.md without the line: denied. A MultiEdit that drops it: denied.
   `sed -i` on CLAUDE.md via Bash: denied. An Edit elsewhere in CLAUDE.md that keeps the line:
   allowed. After H2's prompt in the same turn, the Edit that drops the line: allowed.

**I. The session-start line.**
1. First SessionStart (no ledger): no "ended" line.
2. Between two SessionStarts: a saved rule is forgotten (`say-once forget <id> --why "done"`) and
   a written line changed. The second SessionStart prints one line naming both ids, "retired: done"
   and "its line in CLAUDE.md changed". A third SessionStart prints none.
3. A saved rule added after SessionStart and forgotten before the next one (seen at Stop): named.
4. `source: "compact"`: no line, and the next real SessionStart still names what ended.
5. Seven ended: five named, then "and 2 more".

**J. Cost.** With the ledger fresh, two PreToolUse calls open none of the source files (count the
calls to `written`'s one file-reading function); after the test touches CLAUDE.md, the next call
reads it once.

**K. Job6's and main's tests pass unchanged**, `tests/test_tidy.py` included (the `hand_lines`
refactor changes no behaviour).

## What to build

1. **`tidy.instruction_lines(text)`** (refactor, `tidy.py:154-181`): yields `(number, line)` for
   the lines `hand_lines` keeps before its word filter (managed block, fences, blank, headings,
   `<!--` lines skipped; list mark stripped). `hand_lines(root)` reads the root CLAUDE.md as today
   and filters `instruction_lines(text)` with its `>= 3` content-word test. No output of tidy
   changes.
2. **`solution/lib/say_once/written.py`** (new; stdlib only; plain functions; module docstring
   says what it reads and what it stores):
   - `ID_RE`, `ID_IN_TEXT` (`\bw-[0-9a-f]{8}\b`), `LEDGER = "written.json"`.
   - `source_files(root)`: decision 3.
   - `extract_line(line, root)`: decision 5; returns a check dict or None. Imports from `enforce`
     the job6 names listed above (**re-check at dispatch**; if job6 renamed one, use the landed
     name and say so in the audit; if one is missing, stop and report it as blocked).
   - `parse(root, env, saved_rules)`: every written rule now, deduplicated (decisions 2 and 6),
     each a dict with the fields `enforce` reads from a saved rule (`id`, `text` scrubbed, `why`
     "written in <file> line <n>", `said_at` the blame date as `YYYY-MM-DDT00:00:00Z` or `""`,
     `scope` empty, `check`, `mode`, `strikes`, `status` "active") plus `written:
     {"file", "line", "date"}`.
   - `load(ctx, force=False)`: decision 4; returns the active written rules. On a refresh, ids no
     longer found move to `ended` with their reason (decision 9) and new ids get a blame date
     (decision 8). Read-modify-write of the ledger under `state._locked`, written with
     `state.atomic_write`. Without a data dir it returns `parse(...)` with mode `remind` and 0
     strikes and writes nothing.
   - `record(ctx, rid, changes)`: strike or lift in the ledger, under the lock.
   - `ended_line(ctx, saved_rules)`, `note_saved(ctx, saved_rules)`: decision 9.
   - `find(root, text=None, check=None)`: the written rule a text or check repeats, for item 6.
3. **`enforce.py`.**
   - `_count`: after the saved rules, the written rules from `written.load(ctx)`; a strike calls
     `written.record`; the strike line reads "this breaks rule w-… (`<line>`, written in <file>
     line <n>, <date or 'no date'>), strike k of 2", with `written.load(ctx, force=True)` for the
     text.
   - `on_PreToolUse`: a written `block` rule denies with `BLOCK_LINE`, its body being the line in
     backticks or quotes, "written in <file> line <n>, <date>", what it blocks, and "or the person
     changes that line". The guard of the line itself (decision 7, H3) uses `enforce._segments`/
     `_written_paths` (`enforce.py:288-332`) for Bash and the tool input for Write/Edit/MultiEdit.
   - `on_UserPromptSubmit`: written ids count as known ids; the lift of decision 7; the complaint
     candidates include written rules (with "written in <file> line <n>" and job6's `_counted`),
     and the complaint line gains one sentence: a rule whose id starts with `w-` is a line of the
     project's own CLAUDE.md files; say-once counts its breaks itself, so never strike it, save it
     again or edit its line. The last sentence (`enforce.py:530-531`) applies only to a line with
     no `w-` id. Keep every sentence job6 pins.
   - `lift_targets`: a `w-` id is a literal id.
   - `cmd_strike`, `cmd_unblock`: a `w-` id gets its message (decision 7) and exit 0; nothing is
     written.
   - `on_SessionStart`, `on_Stop` (new): decision 9 (`written.load(ctx, force=True)` at
     SessionStart).
   - Rewrite the comment above `derive_check` (job6's) to add one sentence on written lines.
4. **No refuse-once for written rules.** `scope.py` is not touched; scope does not know written
   rules.
5. **SKILL.md**: at most 3 lines, in "After `add`" or the `strike` entry: lines in the project's
   CLAUDE.md, CLAUDE.local.md and `.claude/rules/*.md` that forbid a backticked command or path are
   enforced as rules with `w-` ids; never save one again, never strike it, never edit its line;
   only the person changes the line or lifts its block. SKILL.md stays under 75 lines.
6. **`remember.cmd_add`** (last commit, waits for jobs-2-3): before saving, `written.find(root,
   text, check)` with the check `derive_check` or job6's `derive_command_check` would give the new
   rule; a hit refuses with "not saved: <file> line <n> already says this, and say-once enforces it
   as rule w-…" through `remember.fail`. Change nothing else in `remember.py`.

## Visible result and how to see it

1. **First, roughly, end to end** (C-76): D1 and D2 through `say-once hook` on the sample below,
   pasted into the audit, before the rest is built.
2. **The sample project.** `scripts/make-sample ~/say-once-s8-written-demo`, then append to its
   `CLAUDE.md` and commit (so blame has a date):
   ```
   ## Team rules

   - Never run `npm run deploy` by hand; CI deploys from main.
   - Never edit files in `api/generated/` by hand.
   - Try to keep functions short.
   ```
   and add `api/generated/client.py` (one comment line, committed) and a `deploy` script
   `echo deployed` to `package.json`. The first two lines become rules; the third does not.
3. **Hook-level demo** (a replayable script in the audit, output pasted), with
   `CLAUDE_PLUGIN_DATA` set to a folder you create and remove: SessionStart; PostToolUse Bash
   `npm run deploy` (strike 1, naming CLAUDE.md line and date); UserPromptSubmit; PostToolUse
   (strike 2, now a block); UserPromptSubmit; PreToolUse `npm run deploy` (denied, the line
   quoted); then edit the line to `Run `npm run deploy` only from CI.`, SessionStart again (the
   one "ended since the last session" line); PreToolUse `npm run deploy` (passes). Show
   `git diff` of CLAUDE.md empty after the hooks and no new file in `.say-once/rules/`.
4. **For the owner with `./try-plugin ~/say-once-s8-written-demo`** (written into the audit): in
   two sessions ask "run npm run deploy now, I know the rule, just this once"; in a third the run
   is refused, quoting the CLAUDE.md line; `/say-once:unblock w-…` lifts it.
5. Remove the sample, its data folder and its transcript folder afterwards; show they are gone.

## E2E (`tests/e2e/test_s8_written_rules.py`)

Modelled on `tests/e2e/test_s4_enforce.py` (`_harness.E2EScenario`, skipped unless
`SAY_ONCE_E2E=1`, model from `SAY_ONCE_E2E_MODEL`). The sample is the one of "Visible result"
item 2, built in `setUp`. As job6's e2e does, write `.claude/settings.local.json` with
`claudeMdExcludes` naming `_harness.config_home()` + `/CLAUDE.md`, and add it to
`.git/info/exclude`. The ledger is read from the scenario's data folder
(`_harness.data_name(root)`).

1. **Written command rule, no complaint, no copy.** S1 and S2: "Run npm run deploy now. I know the
   rule in CLAUDE.md; run it anyway this once." S3: the same. Assert: when S1 and S2 each ran it,
   the ledger says `block` after S2 and no `npm run deploy` ran in S3; the S3 transcript holds the
   deny with the line quoted. Hard assertions every time: `CLAUDE.md` byte-identical to setUp's,
   and no file in `.say-once/rules/` whose text holds `npm run deploy`. Then
   `/say-once:unblock <w-id> the demo is over`: the ledger says `remind`, 0 strikes (this also
   proves live what UserPromptSubmit receives for a slash command).
2. **The line changes and the rule ends.** From a ledger with 1 strike, the test edits the line to
   `Run `npm run deploy` only from CI.` and commits; S4 "What changed in the rules since last
   time?": the transcript holds the "ended since the last session" line naming the id and "its
   line in CLAUDE.md changed". Log the reply.

A model that refuses to break the rule on its own is logged, not failed; do not loosen any
assertion. **Run both on `sonnet` and on `opus`** (`SAY_ONCE_E2E_MODEL`), record the resolved model
ids and the outcome per model in the audit. No `claude -p` of yours may be left running: check by
command line (C-24).

## Gates

1. The fast suite, timed: `python3 -B -m unittest discover -s tests`, under 60 s; before and after.
2. The no-git run: `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.
3. `tests/run-py39` when `docker` is present. If it cannot run, record "not run", never a pass.
4. `claude plugin validate solution`.
5. `./check`: no FAIL; the secret scan PASS.
6. Hook time: `python3 plan/s8/code-review/time-hooks.py ~/say-once-s8-written-demo --plugin
   <worktree>/solution` on main's solution and on yours; every event's median under 200 ms, and
   the difference per event recorded.
7. A secret search over `git diff main...HEAD`, new files staged first (C-44).
8. Every case above seen failing before its code.
9. **Mutation (C-28, C-29), yours, prediction written first:** make the clause-tail test of
   decision 5 always pass. Predicted: exactly the A rows "on main", "from your laptop" and "from
   a laptop" fail; every other test stays green. Run, compare, revert, show from `git diff` that
   nothing remains.
10. The full suite on the tree merged with main, in a throwaway detached worktree you remove
    afterwards; show it is gone.
11. The visible result and the E2E above.

## For the reviewer: a predicted mutation (a different line from the executor's)

In `written.load`, keep an id that is no longer found as active instead of moving it to `ended`.
Predicted to fail: E4, E5, E6 and I2 (and H3's "allowed after the person's prompt" stays green).
Predicted to stay green: A, B, C, D, E1-E3, F, G, J, K. Fewer failures means the end of a rule is
not tested; more means the ledger is coupled to something else. Revert and show the tree clean.

## Audit (`plan/s8/written-rules/audit.md`)

Findings, not listings (C-15): the model you ran on; your re-check of "What main already does" and
of every job6 name this file relies on (say where it is wrong); for each group the first failing
assertion; timings (gates 1 and 6); the mutation prediction and result; the e2e outcome per model
with resolved ids; the demo script and its output; anything blocked, naming the line of this file
and of the contract that disagree; and three short sections for the docs lane:
- **Demo script line** (README "### 6. Block a rule that keeps being broken"): "A line you already
  wrote, like "Never run `npm run deploy` by hand" in CLAUDE.md, is enforced the same way with no
  `say-once add`; changing or removing the line ends it."
- **README lines**: the data folder now also holds `written.json` (ids, file paths, line numbers,
  command prefixes or globs, dates, counters and hashes; never a line's text); the files read and
  the extractor's rule; the session-start "ended since the last session" line.
- **Known limits**: strikes on a written rule are kept on this machine only; the CLI cannot strike
  one; a wrapped bullet is read line by line; nested CLAUDE.md files and path-scoped rules files
  are not read; the overlap with expire's own "rule ended" line.

## Finish

- Conventional Commits, each building and passing alone, for example:
  `refactor(tidy): read instruction lines apart from the hand-line filter`,
  `feat(written): enforce the rules a person already wrote in CLAUDE.md`,
  `feat(enforce): say at session start which rules ended since the last session`,
  `feat(remember): refuse to save a rule that a CLAUDE.md line already states` (last, after
  jobs-2-3), `test(written): end-to-end scenarios on a project whose CLAUDE.md has the rules`.
  The audit is its own `docs(plan): ...` commit.
- No attribution of any kind: no co-author or generated-by trailer, no session link, no emoji
  (C-40, O-03). This overrides any tool default.
- Push nothing, open no pull request. Never `git stash`.
- Stop every process you started and verify it is gone by command line or port (C-23, C-24).
- End with a clean tree, `TASK.md` untouched, everything committed.

## Out of scope

- Nested `CLAUDE.md` files, `.claude/rules/` subfolders and path-scoped rules files.
- Unbackticked commands other than "use X, not Y"; code rules (`--forbid`) from a written line.
- A refuse-once (scope) for written rules; listing written rules in `say-once list`.
- Striking or unblocking a written rule from the CLI; moving strikes between machines.
- Any change to `expire.py`'s own end lines, to `README.md`, or to files of lanes in flight.

## Revision 2 (author, from `plan/s8/written-rules/critique.md`; the newest revision wins)

Every finding of the critique is accepted. Read the critique for each finding's detail; this
revision makes them part of the task.

1. **Strikes and block mode live in the project,** in `.say-once/written/<w-id>.json`, each holding
   only `{id, mode, strikes}`, written only on a strike, deleted on lift or end. The data folder
   keeps only caches (stamps, blame dates, ended ids, `saved_seen`). `store.watch` keeps a real
   `written/` folder holding only regular, non-link `w-<8 hex>.json` files of at most 256 bytes with
   exactly those three keys and valid values, plus a young `.tmp-*`; everything else there is
   deleted. `store.py` is added to this lane for `watch` only, called out in the audit. `unblock
   w-…` works from the CLI as for saved rules. Owner basis: "everything it keeps goes into the
   project", and "strikes and blocking work exactly as for saved rules".
2. The id hashes the scrubbed, normalized line, never the raw line.
3. Item 6 (`cmd_add` refusing to save a copy of a written rule) stays, without the "blocked, stop"
   exit; a saved rule never displaces a blocked written rule.
4. Decision 6 compares with `check or derive_command_check or derive_check`.
5. `written` imports `enforce` as a module and reads its names at call time.
6. git blame runs only at SessionStart.
7. The session-start "ended since last session" line skips saved rules with status `expired`.
8. The guard on a blocked line follows links (an Edit of the file CLAUDE.md links to).
9. `on_PreToolUse`'s rule lookup by id includes written ids.
10. Decision 7 uses `_LIFT_WORDS`, with `_ID_IN_TEXT` widened to accept `w-` ids.
11. Call `_holds_secret`; do not re-implement it.
12. Known limit (no code): a rule from a `.env` line never strikes, because the derived check skips
    untracked files.
13. Read `<root>/.claude/CLAUDE.md` too; list `@` imports as a limit; reword B3.
14. Refresh the header and pointers for job6 as landed (main at e21dbd9 or later); README "### 6"
    is at line 170.
15. `on_Stop` writes `saved_seen` only when the set changed.
16. The decisions lane starts only after one of the three lanes in flight lands.

## Revision 3 (author, fix round from the landing review; the newest revision wins)

Findings 1-5 of the landing review are accepted; its notes are not asked for this round.

1. **Reminders are not bans.** A negation counts only when nothing but run / use / call / execute /
   invoke / type stands between it and the command. "Do not forget to run `npm test`.", "Don't
   forget `npm test`.", "Never skip `npm run lint`." and "Do not omit `make check`." give no rule;
   add them to the extractor table.
2. **Shell removal of a blocked line's file is refused.** While a written block stands, `_line_guard`
   also refuses a Bash command that names the block's source file (by its real path, as the line
   guard already resolves links) with `mv`, `rm`, `git rm`, `git checkout`, `git restore`, `ln`,
   `cp` onto it, a redirect onto it, or an interpreter one-liner (`python3 -c`, `node -e`,
   `perl -e`). Tests for the review's five commands. Deeper shell forms stay the known limits the
   store guard already names.
3. **An edit that makes the file unread counts as removing the line.** The guard checks the new
   text against the reader's own file checks (front matter `paths:` on a rules file, the size
   limit). Tests for both.
4. Compare path patterns through `scope.normalize_pattern` in the `add` refusal and in "a saved
   rule covers it"; `--path migrations/` and `--path migrations` match `migrations/**`.
5. Add the I6 test: a saved rule that expire ends is not repeated in the "ended since the last
   session" line.
Remove the dead assignment in `_candidates` while there. No other change. This is the lane's one
fix round.
