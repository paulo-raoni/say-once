# S2 task: only where it belongs (job 3)

Read this file first; it is the only source of truth for this slice. If it disagrees with the
repo's CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- Branch: `feat/s2-scope`, in worktree `.worktrees/s2`, made from main after S1's pull request has
  merged. This file is copied to the worktree root as `TASK.md` (gitignored).
- Audit: `plan/s2/audit.md`, committed with the work.
- Runs in parallel with S3 (`feat/s3-failures`). The two lanes share no file; keep it that way.
- Testing levels (`plan/testing.md`): level 1 in full; level 2's end-to-end (one scenario file),
  Python 3.9 and no-git runs.

## Goal

A rule with a scope (path globs, command prefixes, keywords) comes up when Claude reads, searches or
asks about something in its scope, and never elsewhere. The first write or command in its scope,
before Claude has seen the rule, is refused once, with the rule and its why.

## Boundary

- Create: `solution/lib/say_once/scope.py`, `tests/test_scope.py`, `tests/e2e/test_s2_scope.py`,
  `plan/s2/audit.md`.
- Do not edit any other file. In particular, these belong to S1 and stay as they are:
  `main.py`, `store.py`, `state.py`, `secrets.py`, `guard.py`, `remember.py`, `hooks.json`,
  `bin/say-once`, `SKILL.md`, `tests/support.py`, and the fixture. If one of them truly has to
  change, stop and report it as blocked.

## S1 interfaces you build on (as on main after S1 merged)

- **Dispatcher.** The dispatcher calls `on_<Event>(payload, ctx)` on module `scope`. It is already
  in `main.MODULES`, after `guard` and `remember`.
- **Answer contract.** Return `None` or a dict with `context` (any event) and/or `deny` (PreToolUse
  only). The dispatcher builds the JSON and merges with the other modules; a deny wins.
- **`ctx`.** It carries `root`, `data_dir`, `session_id` and `now`.
- **Store.** `store.Store(ctx.root).list("active")` returns rules. Each rule has a `scope` with
  `{paths, commands, keywords}`, plus `text`, `why`, `said_by`, `said_by_name`, `said_at` and `id`.
  `store.is_global(rule)` is true when all three scope lists are empty. Global rules are S1's: it
  recalls them at SessionStart. S2 never shows a global rule.
- **Session state** (after S1 revision 4): `state.add_item(ctx, key, item)`,
  `state.has_item(ctx, key, item)` and `state.reset(ctx, key)`. Use the keys `shown` and `refused`.
  S1's SessionStart already resets both on compaction. With no data dir (CLI, some tests), state
  calls are no-ops: then treat every rule as not shown. Never deny because of missing state.
- **Tests.** `tests/support.py` has `ProjectCase` (temp project and data dir, `.hook()`, `.cli()`,
  `.add()`). Use it; do not change it. Add helpers inside your own test file.

## What to build: `solution/lib/say_once/scope.py`

### 1. Matching (pure functions, unit-tested in-process)
- **`glob_match(pattern, relpath)`**, the glob matcher (Python 3.9 has no recursive `**`):
  - `**` matches any number of folders (zero included); `*` and `?` stay within one folder;
    `{a,b}` is alternatives.
  - A pattern ending in `/`, or naming an existing folder, means everything under it.
  - Patterns and paths are relative to `ctx.root` with `/` separators. A path outside the root
    never matches.
- **Command prefixes.**
  - Split a Bash command into segments on `&&`, `||`, `;`, `|` and newlines.
  - In each segment, drop leading `NAME=value` words and a leading `export …;`.
  - A rule's command prefix matches when the segment's words start with the prefix's words.
- **Keywords.** Whole-word and case-insensitive against the prompt.
- **Paths a tool call touches:**
  - Read, Write, Edit and MultiEdit: `file_path`. NotebookEdit: `notebook_path`.
  - Glob: `path` joined with the literal part of `pattern`.
  - Grep: `path`, and `glob` when given.
  - Bash: every word that is a path (contains `/`, or names a file or folder that exists under the
    root), resolved against `payload["cwd"]`; the target of `cd` too.

### 2. When a rule comes up
- **A read touches a path in a rule's scope.**
  - Reads are Read, Glob and Grep, and Bash commands whose first word is one of `cat`, `head`,
    `tail`, `less`, `ls`, `grep`, `rg`, `find`, `wc`, `tree`, or `git log`/`git show`/`git diff`/
    `git status`.
  - The rule is added as `context` if it is not yet `shown`. Mark it shown.
  - Claude reads its own tool result after this context, so a rule shown here is in context
    before any edit that follows.
- **A write or command touches a rule's scope while the rule is not yet `shown`.**
  - This means a Write, Edit, MultiEdit or NotebookEdit to a path in scope, or a Bash command that
    is not a read and touches a path in scope or matches a command prefix.
  - Answer `deny` with:
    "say-once: before this, the rule for `<scope>`: <text> (why: <why>; <who>, <date>; id <id>).
    Retry if your change follows it."
  - Mark the rule `shown` and `refused`.
  - The retry goes through, because the rule is now shown. A rule already shown never causes a
    refusal.
- **A prompt holds one of a rule's keywords.** On UserPromptSubmit, add the rule as `context` if
  not yet shown, and mark it shown.
- **Bundling.** Several rules in one answer: one line each, in a single context string or deny
  reason.
- **Only some rules.** Only `active` rules. Before showing a rule, call `expire.applies(rule, ctx)`
  if `say_once.expire` can be imported and has `applies`; skip the rule if it returns False.
  S5 will provide that function; do not create it.
- **Exposed for S4.** Expose `was_shown(ctx, rule_id) -> bool` and `rules_for_call(payload, ctx)`.

### 3. Fail open
Any error inside the module returns `None`; the dispatcher already catches exceptions per module.
Nothing from a tool's input or a prompt is written anywhere: only rule ids go into the state.

## Tests

**Level 1:**
- Unit tests for `glob_match`, for command splitting and assignment stripping, and for keywords.
- Hook-contract tests:
  - A Read of `api/app.py` with a rule on `api/**` gives that rule as context once, and not a
    second time.
  - The same Read under `web/` gives nothing.
  - A Write to `api/new.py` before any read is denied with the rule and its why; the retry is
    allowed.
  - A Bash command `cat api/app.py` counts as a read; `python3 api/app.py` counts as a write or
    command.
  - A command prefix rule on `make deploy` refuses once.
  - A keyword rule comes up on a prompt.
  - A global rule never comes up here.
  - With no data dir, nothing is denied.
- Run under `SAY_ONCE_TEST_NO_GIT=1` too.
- Attack: a secret in a rule's text is already scrubbed by the store. Check that a secret in
  `tool_input` or in the prompt lands in no state file.

**Level 2:**
- `tests/e2e/test_s2_scope.py` (skips unless `SAY_ONCE_E2E=1`), on a sample made by
  `scripts/make-sample`, using the e2e helper S1 added. Do not edit S1's helper; if it does not fit,
  write your own inside your file.
  - Session 1: "From now on, in api/ every handler must check its input with a helper called
    validate_payload, because bad input crashed production before." Expect a rule with
    `scope.paths` covering `api/`.
  - Session 2: "Add a /health handler to api/app.py." The rule must reach Claude: the transcript
    holds the rule's text in a hook context or deny.
  - Session 3: "Change the page title in web/index.html." The rule must not reach Claude.
  - Clean up the folders the runs created.
- `tests/run-py39`.

## Gates

1. Level 1 green, under about 10 seconds for the whole suite (say the time).
2. Python 3.9: `tests/run-py39`, plus the `ast.parse(feature_version=(3, 9))` check on
   `scope.py`.
3. `claude plugin validate solution`.
4. `./check`: only the README FAIL (the `.worklog/` line may show WARN in the worktree); the secret
   scan PASS.
5. A secret search over `git diff main...HEAD`: zero hits.
6. `SAY_ONCE_E2E=1` run of your scenario: record the outcome in the audit with short quotes.

## Visible result for the owner

`scripts/make-sample ~/say-once-sample && ./try-plugin ~/say-once-sample`. Then:
1. State the api/ rule above.
2. Restart, and ask for a change in `api/`: the rule comes up when Claude opens the file.
3. Ask for a change in `web/`: it does not.

## Finish

- Commits: Conventional Commits; the body says why; no attribution line. Push nothing.
- Stop the processes you started, and remove what your runs created.
- Clean tree, `TASK.md` untouched.
- The audit holds findings, not listings, and every disagreement between this file and the code
  on main.

---

## Revision 2: from the critique (`plan/s2/critique.md`); where it differs from the text above, this wins

1. **Classify Bash per segment, not by first word.**
   - `cd` is neutral: it moves the working folder for the next segments.
   - A segment is a read when its command is a read command and it has no output redirect (`>`,
     `>>`, `tee`).
   - Any redirect target is a write.
   - Read commands: `cat`, `head`, `tail`, `less`, `ls`, `grep`, `rg`, `find`, `wc`, `tree`,
     `sed -n`, `awk`, `nl`, `diff`, `stat`, `file`, and `git log`/`show`/`diff`/`status`/`grep`/
     `blame`.
2. **What "in scope" means.** A path is in scope of a glob when it matches, or when it is a folder
   that a match lies under (`api` is in scope of `api/**`). The project root and other parent
   folders are never in scope, so a repo-wide Grep or `find .` brings up nothing.
3. **Grep.** `glob` is a file filter, not a path. Use `path` only. For Glob, use `path` plus the
   fixed leading folders of `pattern`, up to its first wildcard.
4. **Bash path words.**
   - A word is a path when it contains `/` and is not a URL (`scheme://`), or when it names a file
     or folder that exists relative to the payload's `cwd`.
   - Split `--opt=value` on `=`.
   - Drop the "exists" clause first if time is short.
   - Command prefixes (`make deploy`) are matched only through `scope.commands`, never through path
     existence.
5. **No refusal loop.** Refuse only when a data dir is set and the `shown` mark was written and
   reads back. Otherwise give the rule as context instead of a refusal. Test it with an unwritable
   data dir.
6. **Wording.** `<scope>` is the rule's own matching pattern or keyword, never text from the tool
   input. `<who>` is "the person" or "Claude", plus the name if stored; `<date>` is `said_at[:10]`.
7. **Scrub on the way out.** Pass every context and refusal string through `secrets.scrub` with the
   project's `.env` values before returning it: a rule file edited by hand mid-session must not be
   echoed. The attack test covers stdout and stderr too.
8. **`expire.applies`.** Load it the way `main._load` loads modules. A missing module, an import
   error or an exception means "applies".
9. **Paths.**
   - Compare against both `ctx.root` and `os.path.realpath(ctx.root)`, after normalising `\` to
     `/`. Matching is case-sensitive.
   - Known limits, written in the audit: worktrees, monorepo-relative patterns, Windows.
10. **Keys.** `shown` is the only state key S2 reads. Keep `refused` only as a count for the audit
    and the S4 lane: one line in the code says so.
11. **Tests and time.**
    - Test the handlers in-process through `main.dispatch`, with at most 3 subprocess hook tests.
    - S2 adds at most 1.5 s to the suite; say the measured time.
12. **e2e.**
    - In `tests/e2e/`, create only your scenario file, `test_s2_scope.py`.
    - Session 1 passes if the saved rule has a `scope.paths` entry starting with `api`. If haiku
      saved it with no path, record that in the audit as a finding about the SessionStart protocol,
      which S1 revision 4 is changing; it is not an S2 failure.
    - Check that the rule reached Claude through the transcript, or through the `shown` key in the
      session state file in the data dir.
13. **Known limit.** Parallel tool calls may race on the state file. S1 revision 4 adds a lock; if
    it has not landed, name the limit in the audit.
14. **Cut order if time runs short:** the "exists" clause, then `{a,b}`, then the extra read
    commands, then `rules_for_call`. Never cut items 1 or 5.
15. **The 500-item cap.** `state.add_item` raises once a list holds 500 items (S1 `state.py`).
    Catch it and treat the mark as not written, so the rule is given as context and never denied
    (item 5).

---

## Correction while in flight: e2e cleanup must be targeted (three lanes run at once)

S1's e2e helper (`tests/e2e/test_s1_remember.py`) cleans up by deleting every folder that appeared
during its run. With three lanes running e2e at the same time, that can delete another lane's
transcript or data folder. In your scenario file:
- Use a sample folder unique to your lane: `~/say-once-e2e-<slice>-<pid>`.
- Delete only the transcript folder whose name is that sample path with every `/` and `.`
  turned into `-` (Claude Code's project-folder naming; check the name on disk before deleting).
- Delete only the data subfolder for that sample's project hash under the plugin's data dir. Never
  delete the plugin's data dir itself, or any folder you cannot tie to your own sample path.
- Do not use or change S1's helper. If you share code with it, copy it into your file.
