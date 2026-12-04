# S5 task: know when a rule stops applying (job 2)

Read this file first; it is the only source of truth for this slice. If it disagrees with the
repo's CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- Branch: `feat/s5-expire`, in worktree `.worktrees/s5`, made from main after S1's pull request has
  merged. This file is copied to the worktree root as `TASK.md` (gitignored). "The base" means main.
- Audit: `plan/s5/audit.md`, committed with the work.
- May run in parallel with S2 and S3. The three lanes share no file; keep it that way.
- Testing levels (`plan/testing.md`): level 1 in full; level 2's end-to-end (one scenario file),
  Python 3.9 and no-git runs.
- Fix rounds: at most one after review (`plan/slices.md`).

## Goal

A rule ends when its condition is met, and Claude is told once that it ended and why. A rule that
talks about a file that no longer exists is marked stale, and Claude asks the person to update or
retire it. A line in the project's own CLAUDE.md naming a path that no longer exists is flagged
too.

## Boundary

- Create: `solution/lib/say_once/expire.py`, `tests/test_expire.py`, `tests/e2e/test_s5_expire.py`,
  `plan/s5/audit.md`.
- Do not edit any other file. S1's files (`main.py`, `store.py`, `state.py`, `secrets.py`,
  `guard.py`, `remember.py`, `hooks.json`, `bin/say-once`, `SKILL.md`, `tests/support.py`, the
  fixture) stay as they are. In `tests/e2e/`, create only your scenario file. If an S1 file truly
  has to change, stop and report it as blocked.

## S1 interfaces you build on (check each on the base first; if one differs, adapt and say so)

- **Module order.** `expire` is in `main.MODULES` right after `guard`, so on every event its
  handlers run before `remember` recalls rules and before `scope` shows them (S1 revision 5,
  item 9).
- **Answer contract.** Return `None` or a dict with `context`.
- **`ctx`.** It carries `root`, `data_dir`, `session_id` and `now` (UTC).
- **Store.** `store.Store(ctx.root)`.
  - `list("active")`, and `update(rule_id, {"status": ..., "status_reason": ...})`. Updates pass the
    scrubber.
  - Statuses include `expired` and `stale`.
- **`until` field** (set by `say-once add`):
  - `{date: "YYYY-MM-DD"}`, `{path_exists: p}` or `{path_absent: p}`.
  - `{branch: {name, tip}}`, where `tip` is the 40-hex SHA when git and the branch existed at add
    time, else empty.
  - `{text: "..."}`.
- **`anchors`.** A list of paths the rule talks about (`--anchor`).
- **Session state.** `state.get/set/add_item/has_item/reset`. Values are ids, counters and hashes
  (≤ 64 characters) or lists of them. There are no-ops without a data dir.
- **CLAUDE.md block markers.** `store.BLOCK_START` and `store.BLOCK_END`.

## What to build: `solution/lib/say_once/expire.py`

### 1. `applies(rule, ctx) -> bool` (public; S2 and S3 already call it if present)
False when the rule's `until` condition is met now:
- `date`: today (UTC from `ctx.now`) is after the date.
- `path_exists`: the path, relative to `ctx.root`, now exists.
- `path_absent`: the path is now gone.
- `branch`:
  - Met when the recorded `tip` is an ancestor of the default branch (`git merge-base
    --is-ancestor <tip> <default>`; the default is `origin/HEAD`'s target, else `main`, else
    `master`), or when the branch existed at add time (a tip is recorded) and no longer exists
    locally.
  - With no tip recorded: met when the branch exists and its tip is an ancestor of the default
    branch.
  - No git, or any git error: not met.
- `text`: never met by the script (see section 3).

Git calls use `subprocess.run` with a 3-second timeout, `cwd=ctx.root`, stdin closed and stderr
discarded. Cache the results per call of a handler, not across calls. Any exception means "applies"
(True).

### 2. `on_SessionStart` and `on_UserPromptSubmit`: end rules whose condition is met
- **SessionStart.** For every active rule with an `until` other than `text`, if `applies` is
  False: `update(id, status="expired", status_reason=<one plain sentence, e.g. "branch redesign was
  merged into main" or "date 2026-12-10 passed">)`. Answer `context`, one line per ended rule:
  "say-once: rule ended: <text> (<reason>)."
  - If an ended rule was in the CLAUDE.md block, add: "Run `say-once block` and apply it with Edit
    to remove it from CLAUDE.md."
- **UserPromptSubmit.** Do the same only when git HEAD has moved since the last check: compare
  `.git/HEAD` plus the ref file's mtime, kept as a hash in the session state key `head`. So "the
  redesign is merged" ends the rule in the same session the merge happens in. No git means no
  check.

### 3. `text` conditions: ask once
At SessionStart, for each active rule with `until.text`, add one line (once per rule per session,
state key `asked`): "say-once: rule <id> holds until "<text>". If the person says that has
happened, retire it with `say-once forget <id> --why "<what happened>"`." At most 3 such lines per
session start.

### 4. Stale anchors
- At SessionStart, for each active rule with `anchors`: if an anchor path (relative to `ctx.root`)
  no longer exists, `update(id, status="stale", status_reason="<path> no longer exists")`.
- Answer one line: "say-once: rule <id> talks about `<path>`, which no longer exists: ask the
  person whether to update or retire it (`say-once forget <id>`, then `say-once add` with the new
  path)."
- If a path with the same file name exists elsewhere in the project (a bounded search: depth 6,
  skipping `.git`, `node_modules` and `.say-once`, at most 2,000 entries), name it as the likely
  new place.

### 5. Stale paths in the project's own CLAUDE.md
- At SessionStart, read `<root>/CLAUDE.md` outside the say-once block.
- Find path-like tokens: words in backticks or bare words containing `/` or ending in a known
  source or config extension. Skip URLs, globs (`*`, `?`) and `~` or absolute paths outside the
  root. Check that each exists relative to the root.
- For each missing one (at most 5 per session), answer: "say-once: CLAUDE.md line <n> names
  `<path>`, which no longer exists[; it may now be `<found>`]. Propose an edit to the person."
- Remember the hashes of the reported tokens in the state key `stale_md`, so each one is reported
  once per session.
- Read only. Never edit CLAUDE.md.

### 6. Fail open, and secrets
- Any error returns `None` or "applies".
- Context lines quote only rule text, which the store already scrubbed, and paths from the project
  or CLAUDE.md. Pass every outgoing line through `secrets.scrub` with the project's `.env` values,
  as S2 does.
- Nothing but ids and hashes goes into the state.

## Tests

**Level 1, in-process where possible (the whole suite stays under about 10 s; S5 adds at most
1.5 s):**
- `applies` for each kind:
  - a date passed or not;
  - a path that appeared or vanished;
  - a branch in a temp git repo: merged with `--no-ff`, deleted after merging, and not merged;
  - no git, which means applies;
  - a git timeout or error, which means applies.
- SessionStart marks a rule expired once, with its reason, and the line mentions the block when the
  rule was in it.
- UserPromptSubmit after a merge, with HEAD moved, ends the rule. Without a HEAD move, nothing is
  checked.
- Stale anchors: a renamed file makes the rule stale and names the new place.
- CLAUDE.md: a missing path is flagged once, while URLs, globs and existing paths are not.
- With a stub, check that `remember`'s SessionStart answer no longer recalls a rule `expire` just
  ended. This is only possible after S1 revision 5 item 9; if that is not on the base, report it
  as blocked.
- Run under `SAY_ONCE_TEST_NO_GIT=1` too.
- Attack: a fake secret in a CLAUDE.md line next to a missing path goes neither to stdout nor into
  the state.

**Level 2:**
- `tests/e2e/test_s5_expire.py` (skips unless `SAY_ONCE_E2E=1`), on a sample made by
  `scripts/make-sample`:
  - Session 1, on a branch `redesign`: "Leave web/index.html alone until the redesign branch is
    merged, because the redesign rewrites it." Expect a rule with `until.branch`.
  - The test merges `redesign` into main with `git merge --no-ff`, outside Claude.
  - Session 2: the start context says the rule ended. The rule file shows `expired`.
  - Then the test renames the path that the sample's CLAUDE.md names (`api/app.py` →
    `api/main.py`).
  - Session 3: Claude is told that the CLAUDE.md line names a missing path, and that it may now be
    `api/main.py`.
  - Clean up the folders the runs created.
- `tests/run-py39`.

## Gates

1. Level 1 green, under about 10 seconds for the whole suite (say the time).
2. Python 3.9: `tests/run-py39`, plus `ast.parse(feature_version=(3, 9))` on `expire.py`.
3. `claude plugin validate solution`.
4. `./check`: only the README FAIL (the `.worklog/` line may show WARN); the secret scan PASS.
5. A secret search over `git diff main...HEAD`: zero hits.
6. The e2e run is done once, when the slice is about to land. The executor runs it once at the end;
   record the outcome with short quotes.

## Visible result for the owner

1. `scripts/make-sample ~/say-once-sample`, then `cd` there and `git checkout -b redesign`.
2. `./try-plugin ~/say-once-sample` and say the "leave web/index.html alone until redesign is
   merged" rule.
3. Exit, `git checkout main && git merge --no-ff redesign`, and start again: Claude says the rule
   ended.
4. Rename `api/app.py`, and start again: Claude flags the CLAUDE.md line.

## Finish

- Commits: Conventional Commits; the body says why; no attribution line. Push nothing.
- Stop the processes you started, and remove what your runs created.
- Clean tree, `TASK.md` untouched.
- The audit holds findings, not listings, and every disagreement between this file and the code
  on the base.

---

## Revision 2: from the critique (`plan/s5/critique.md`); where it differs from the text above, this wins

1. **A fresh branch is not "merged" (blocker).** A branch condition is **armed** only once the
   branch has commits of its own, meaning its tip is not an ancestor of the default branch.
   - At each evaluation: if the stored `tip` is already an ancestor of the default branch while the
     branch still exists with that same tip, the condition is not armed. Update `until.branch.tip`
     to `null` through `store.update` (disarm).
   - When the branch, local or `origin/`, has a tip that is not an ancestor of the default branch,
     store that tip (arm).
   - Met only when an armed tip is an ancestor of the default branch, or under item 2.
   - The e2e and the owner's steps make a commit on `redesign` before merging.
2. **"Gone" needs more than a missing local branch.** A branch counts as gone only when neither
   `refs/heads/<name>` nor `refs/remotes/origin/<name>` exists, and the armed tip commit exists
   locally. Its reason reads "branch <name> no longer exists", not "merged".
3. **Refs and names.**
   - Always pass `refs/heads/<name>` or `refs/remotes/origin/<name>`.
   - A name starting with `-`, or containing `[secret]`, is not evaluable: the rule applies.
   - A branch rule with neither a usable name nor a tip is treated like a `text` rule.
4. **Default branch.** Resolve in this order: `origin/HEAD`'s target, then `init.defaultBranch`,
   then `main`, then `master`. Each must exist, locally or as `origin/`. Tests read the sample's
   actual starting branch name instead of assuming `main`.
5. **HEAD moved.**
   - Hash the output of one `git rev-parse HEAD <default>` call.
   - SessionStart stores the hash in the state key `head`; UserPromptSubmit compares against it.
   - Set `GIT_CEILING_DIRECTORIES` to the parent of `ctx.root`, so a folder without its own git
     never uses a parent repo's.
6. **Said in chat.** On UserPromptSubmit, a prompt with a completion word ("merged", "done",
   "finished", "shipped", "landed", "over", "no longer") plus a word of 4+ letters taken from an
   active rule's `until` (the branch name, path, or `text` words) gets one line, once per rule per
   session: "say-once: if <rule text> no longer applies (it held until <condition>), retire it with
   `say-once forget <id>`."
7. **Renames.** Find a stale path's likely new place first with
   `git diff --name-status -M <tip of default>~20..HEAD` and `git status --porcelain`, looking for
   rename lines (`R`). Fall back to the same-name search only if git gives nothing. Name a candidate
   only when exactly one is found.
8. **Stale anchors, undoable and branch-safe.**
   - Set `stale` only when the path is gone from disk, absent from the default branch
     (`git cat-file -e <default>:<path>`), and not gitignored.
   - Otherwise say the line without changing the status.
   - A stale rule whose path exists again (checked at SessionStart) goes back to `active`.
9. **The CLAUDE.md path heuristic** is the critique's finding 8 rule: its token rule, its
   extension list, and one test per false-positive family (`and/or`, `CI/CD`, `Node.js`,
   `@types/node`, `.env`, `<placeholder>`, trailing punctuation, versions such as `1.2/3`, code
   fences, URLs without a scheme).
10. **Wording next to `remember`.** When an ended rule was in the block, say only: "say-once: rule
    ended: <text> (<reason>); it is still listed in CLAUDE.md." `remember`'s own neutral line about
    the block then follows, and this is accepted.
11. **Compaction.** With `source` = `compact`, reset the keys `asked`, `stale_md`, `head` and the
    chat-nudge key.
12. **Caps with a count.** Use a fixed order (oldest rule first, then CLAUDE.md line order). Past a
    cap, add "and N more" with the count.
13. **Secrets.**
    - Quote rule text from the record `store.update` returns, which is scrubbed.
    - Pass every outgoing line through `secrets.scrub` with the `.env` values and the entropy step.
    - State hashes are salted with the session id.
    - Attack test: a planted rule file with a fake key, ended by S5 before `remember`'s re-scan, is
      not echoed.
14. **Speed.**
    - Build the path index once per handler call: `git ls-files`, or a sorted, capped walk without
      git.
    - Cache it on `ctx`.
    - Cap total git time per handler call at 2 seconds.
    - `applies()`, called by S2 and S3 on tool calls, does no search: only its git checks, each
      cached on `ctx`.
15. **Small points.**
    - The date boundary is the end of the stated day in UTC: a rule "until 2026-12-10" ends at
      2026-12-11 00:00 UTC.
    - The interface claims: S1 stores `tip: null` when there is no tip, and the helper for "was in
      the block" is `store.in_block_on_disk(root, rule)`.
    - Use the real `expire` module in the module-order test, not a stub.
    - The owner's step 3 asks Claude "what rules are in force?" rather than waiting for it to
      speak.
    - Known limits for the audit: Windows, squash merges without the branch name in the message,
      and shallow clones.
16. **Size: about a day. Cut order if time runs short:**
    1. the same-name search (keep the git rename);
    2. stale anchors (keep the CLAUDE.md check);
    3. the UserPromptSubmit HEAD check;
    4. the chat nudge (item 6).

    Never cut items 1, 2, 9 or 13.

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

---

## Correction while in flight: no `git stash`

All worktrees share one stash, so two lanes stashing at once swap each other's files (it happened
between S2 and S5). Never use `git stash` in this lane. To measure or test without your change,
copy files to the scratchpad, or make a temporary commit on your own branch and reset it.

---

## Revision 3: a branch condition written as text (from the executor's e2e)

In the e2e, haiku saved "until the redesign branch is merged" with `--until-text` instead of
`--until-branch`, so the rule could never end. The skill wording is S6's (it owns SKILL.md). This
slice makes `expire.py` robust to it, whatever wording the model picks.

1. When a rule's `until.text` names a branch that exists locally (patterns: "the <name> branch is
   merged", "<name> is merged", "<name> (branch) lands", "<name> gets merged", "merge of <name>"),
   treat it exactly as `until.branch` with that name. Arm it the same way, at the first session
   start that sees it, with the tip recorded then. Never rewrite the rule file to do this: the
   reading happens in `applies()` and the handlers. Arming state goes where `--until-branch`
   arming already goes.
2. If no such branch exists, it stays a text condition, as today.
3. Tests, each seen failing first:
   - text "the redesign branch is merged" with branch `redesign` merged ends the rule;
   - with `redesign` unmerged, the rule stays;
   - with no `redesign` branch, the rule stays a text condition;
   - "the payments feature is merged" with no branch named that way does not match.
4. Rerun the e2e once at the end; it now passes whichever flag haiku picks. Record the outcome.
   Add a `## Revision 3` section to the audit.

Do not use `git stash`.

---

## Revision 4: the condition left in the rule's own text (from the revision 3 e2e)

haiku saved "Leave web/index.html alone until the redesign branch is merged" with no `until` at
all. Two small additions, both in `expire.py`. Do not use `git stash`.

1. **Read the text when no `until` was saved.** If a rule has `until` null and its own text holds
   "until <phrasing>", where the phrasing is one revision 3 accepts and names an existing local
   branch, judge it exactly as revision 3 judges `until.text`. Nothing else is read from rule text:
   no dates, no other conditions.
2. **Nudge at save time.** `on_PostToolUse` for a Bash `say-once add`. Take the new id from the
   `saved <id>` line of `tool_response`, and return early, with no store I/O, otherwise. If that
   rule has `until` null and its text holds "until", "once" or "after" followed by a condition,
   add one context line:
   - "say-once: rule <id> says it ends '<condition>' but has no end condition saved;
     re-add it with `--supersedes <id>` and `--until-branch <name>`, `--until-date YYYY-MM-DD` or
     `--until-text "<condition>"`."
   - Scrub the line, and never quote `tool_response`.
3. **Tests, each seen failing first:**
   - item 1 with a merged branch ends the rule;
   - an unmerged branch keeps it;
   - a rule without "until" in its text is untouched;
   - the item 2 nudge fires for "until the redesign branch is merged" with no `until`, and not when
     `until` is set.
4. Rerun the e2e once at the end. Record the outcome, and add a `## Revision 4` section to the audit.

This is the last round before the landing review.
