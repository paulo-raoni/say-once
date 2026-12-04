Verdict: accept with changes

Critique of `plan/s5/TASK.md`, by a context that did not write it. S1 code read on branch
`feat/s1-write-path-recall` (worktree `.worktrees/s1`) as of commit 96d73be plus its uncommitted
revision 5 item 9 work. Line numbers below are from that tree.

## Claims about S1, checked

| Claim in the task | Status | Evidence |
|---|---|---|
| `expire` right after `guard` in `main.MODULES` | Promised by revision 5 item 9; in the S1 worktree only as an uncommitted change | `main.py:18`; `git diff` shows `("guard", "remember", ..., "expire", "tidy")` on the committed tree; stub test `tests/test_dispatcher.py` class `ModuleOrder`, also uncommitted |
| Answer contract: `None` or a dict with `context` | True | `main.py:120-144` |
| `ctx` has `root`, `data_dir`, `session_id`, `now` (UTC) | True | `main.py:27-34`, `main.py:90` |
| `store.Store(ctx.root)`, `list("active")`, `update(id, {...})` | True | `store.py:335-340`, `store.py:423-433`, `store.py:395-406` |
| Updates pass the scrubber | True | `update` calls `_write` (`store.py:405`), which runs `scrub_record` (`store.py:354`) |
| Statuses include `expired` and `stale` | True | `store.py:29` |
| `until` shapes | True, except the tip | `store.py:146-164`; `remember.py:160-182` |
| Branch `tip` "40-hex SHA ... else empty" | Inexact: it is `null`, never `""`; and it is read only from `refs/heads/<name>` (a branch that exists only as `origin/<name>` gets `null`), and only when the name matches `^[A-Za-z0-9._/-]+$` | `remember.py:174-180`, `store.py:159-162` |
| `anchors` from `--anchor` | True | `remember.py:152`, `store.py:166` |
| State API after revision 4 | True; values ≤ 64 chars, lists ≤ 500; no-op without data dir; `flock` lock | `state.py:22-26`, `state.py:71-147` |
| `store.BLOCK_START` / `BLOCK_END` | True | `store.py:34-35` |
| Not named in the task but needed | `store.in_block_on_disk(root, rule)` answers "was this rule in the CLAUDE.md block" and does not depend on status | `store.py:328-330` |

## Findings

1. **A fresh branch counts as merged at once (blocker for the visible result and the e2e).**
   `git merge-base --is-ancestor <tip> <default>` is true for any branch that has no commits of its
   own yet. Reproduced: `git checkout -b redesign` from main, then `is-ancestor` of its tip and
   main succeeds; `git merge --no-ff redesign` then prints "Already up to date" and makes no merge
   commit. So the e2e (session 1 opens on a just-created `redesign`) and the owner's steps 1-3 pass
   without any merge happening, which proves nothing (C-27), and in real use the rule ends at the
   next SessionStart. The no-tip clause has the same hole: a rule said on main about a branch not
   yet created ends the moment someone runs `git checkout -b redesign`.
   **Change:** (a) a recorded tip that was already in the default branch when the rule was said
   (`git rev-list -1 --before=<said_at> <default>` = D_then; `is-ancestor tip D_then`) is not
   evidence: treat it as no tip. (b) With no usable tip: when the branch exists and its tip is not
   an ancestor of the default, record that tip with `store.update(id, {"until": {"branch": {"name":
   name, "tip": sha}}})` ("arming"). (c) Met only when an armed tip is an ancestor of the default,
   or the armed tip's branch is gone (see finding 2). (d) In the e2e and in the owner's steps, make
   one commit on `redesign` (edit `web/index.html`) before saying the rule; assert that a merge
   commit exists after the merge. Add a level-1 test: fresh branch with no commits, rule not ended.

2. **"Branch gone locally" ends rules in every teammate's clone.** `.say-once/` is committed
   (owner decision). A teammate's fresh clone has `origin/redesign` but no local `redesign`, so
   "tip recorded and the branch no longer exists locally" expires the rule there, and that status
   change is then committed. Also a branch deleted without merging (abandoned) is reported as
   "merged".
   **Change:** "gone" means: no `refs/heads/<name>` and no `refs/remotes/*/<name>`, and the tip
   commit exists locally (`git cat-file -e <tip>^{commit}`). Reason text: "branch <name> no longer
   exists" when gone, "branch <name> was merged into <default>" only when the ancestry test held.

3. **The rename hint in the e2e cannot come from the specified search.** Section 4 and 5 look for
   "a path with the same file name"; the e2e renames `api/app.py` to `api/main.py`, a different
   file name, and expects "it may now be `api/main.py`". The spec as written fails its own e2e.
   **Change:** first ask git for a rename: `git log -M --diff-filter=R --name-status --format= -n
   200` and take the newest `R<score>\t<old>\t<new>` whose old side is the missing path; also
   `git status --porcelain` for a staged `R old -> new`. Fall back to the same-name search. Say in
   the e2e that the test renames with `git mv` and commits. Name a candidate only when exactly one
   is found (`index.ts`, `__init__.py`, `README.md` match everywhere).

4. **Job 2 as graders play it: the conversational end is missing.** On an unseen project, "leave X
   alone until the redesign is merged" will often name a branch that does not exist locally, or be
   saved as `--until-text`; later the grader says "the redesign is merged now" in chat. Nothing in
   S5 reacts: a branch rule with no tip and no branch is never met, and text rules are only
   mentioned at SessionStart.
   **Change:** in `on_UserPromptSubmit` (no git needed), when the prompt holds a completion word
   (`merged`, `done`, `finished`, `shipped`, `landed`, `over`, `released`, `is out`) and one
   significant word of an active rule's `until.text` or `until.branch.name`, add one line:
   "say-once: rule <id> holds until "<condition>". If the person just said that happened, retire it
   with `say-once forget <id> --why "<what happened>"`." Once per rule per session (state
   `asked`). Treat a branch rule whose branch and tip are both absent like a text rule in section
   3. Add one test and, if cheap, one e2e turn.

5. **HEAD-moved detection by reading `.git` files breaks on common layouts.** In a worktree or a
   submodule `.git` is a file; after `git gc`/`pack-refs` the ref file does not exist; a fetch that
   moves `origin/main` touches no local ref; the fake `.git` folder `ProjectCase` makes is empty.
   Also undefined: what happens on the first prompt when `head` is not set yet.
   **Change:** one call, `git rev-parse HEAD <default>` (both lines), hashed and kept in `head`.
   SessionStart sets `head` after its own check, so the first prompt does not repeat it; a prompt
   with no stored value stores it and checks. No git or an error: no check.

6. **Default branch choice.** `origin/HEAD` alone misses a merge done locally and not yet pushed,
   and the owner's step 3 says `git checkout main`, while `scripts/make-sample` runs a plain
   `git init`, whose branch is `master` on a machine without `init.defaultBranch` (this machine has
   `main` set globally; graders' may not).
   **Change:** the default is the first of `refs/remotes/origin/HEAD`'s target, `refs/heads/main`,
   `refs/heads/master`, `init.defaultBranch`; count a tip as merged if it is in the local default
   or in its `origin/` counterpart. In the e2e and the owner's steps, read the starting branch name
   with `git symbolic-ref --short HEAD` instead of writing `main`.

7. **Branch names: always fully qualified.** A name may start with `-` (the add regex allows it)
   or equal a file name, and the store's entropy step can turn a random-looking branch name into
   `[secret]` (`store.py:219-220`), after which the lookup fails and, under the "gone" clause,
   the rule would end.
   **Change:** pass refs as `refs/heads/<name>` and `refs/remotes/<r>/<name>` only, never a bare
   name or a value starting with `-`; a name holding `[secret]` or failing the add regex is "not
   evaluable" (applies, and is treated like a text rule per finding 4).

8. **The CLAUDE.md path heuristic will flag a lot of prose on real projects.** As written, bare
   words with `/` and words ending in a known extension both count. False positives that real
   CLAUDE.md files hold: `and/or`, `CI/CD`, `TCP/IP`, `read/write`, `client/server`, `1.2/3`,
   `12/04`, `application/json`, `@types/node`, `owner/repo`, `github.com/x/y`, `python:3.9-slim`,
   `GET api/users/:id`, `Node.js`, `Next.js`, `socket.io`, `.env` (gitignored, absent in a fresh
   clone), `dist/`, `node_modules/...`, placeholders (`<name>`, `{id}`, `NNNN`, `YYYY`, `...`),
   example files in code fences, and bare file names like `settings.py` that live in a subfolder.
   Trailing punctuation, `:42` line suffixes and `#anchor` fragments make real paths look missing.
   "Known extension" is not listed, so the executor will have to ask or guess.
   **Change, as the rule to build:**
   - Candidates: backticked spans and Markdown link targets; bare words only if they contain `/`.
   - Strip surrounding `()[]<>"'`, trailing `.,;:!?`, a `:<digits>` suffix and a `#...` fragment.
   - Skip if it holds `://`, `*`, `?`, `{`, `}`, `<`, `>`, `$`, `@` at the start, `:`, `|`, a
     space, or `...`; if its first segment contains a dot and is not a file or folder at the root
     (`github.com`, `1.2`); if it starts with `~` or is absolute outside the root (compare
     `realpath` both sides, for macOS `/private/var`); if it is backslashed.
   - A bare word with `/` counts only if its first segment exists at the root as a folder, or
     existed there in git (`git log -1 --format=%h -- <first segment>` non-empty).
   - A token with no `/` counts only if it was backticked, has an extension from a fixed list
     written in the task (`.py .js .ts .tsx .jsx .mjs .cjs .json .toml .yaml .yml .md .sh .go .rs
     .rb .java .kt .php .cs .html .css .scss .sql .ini .cfg .lock`), and no file of that name
     exists anywhere in the bounded search.
   - Skip anything `git check-ignore -q` matches (one batched call with `--stdin`).
   - Lines inside code fences are read with the same rules (real commands there go stale too).
   - Line numbers count from the top of the whole file, block lines included.
   - Tests: one per false-positive family above, plus `api/app.py.` and `api/app.py:12` found.

9. **Stale anchors are irreversible and fire on branch switches.** An anchor that exists only on a
   feature branch disappears when the person checks out main; a generated or ignored path is
   absent in a fresh clone. Once `stale`, the rule is not active, so `remember` never recalls it
   and there is no command to make it active again. The line is said once, then the rule is gone.
   **Change:** mark `stale` only when the path is missing on disk, not ignored, and absent from the
   default branch's tree (`git cat-file -e <default>:<path>` fails); otherwise say the line without
   changing the status. Without git, say the line without changing the status. Skip anchors of a
   rule that this same run just expired. Also check rule `scope.paths` entries that hold no glob
   character (cheap, same code, catches rules saved without `--anchor`).

10. **Duplicate and competing lines with `remember` at SessionStart.** When `expire` ends a rule
    that is in the block, `remember` then sees the block differ from the store and adds
    `BLOCK_DIFFERS` (`remember.py:60-61`, `309-313`): "…prints the current one if the person wants
    it updated". S5 adds "Run `say-once block` and apply it with Edit". Two instructions about the
    same block, one optional, one not, and the ended rule stays in CLAUDE.md, where Claude keeps
    obeying it.
    **Change:** decide it in the task: S5 says "say-once: rule ended: <text> (<reason>); its line
    is still in the say-once block of CLAUDE.md, so run `say-once block` and apply it with Edit."
    and accepts that `remember`'s generic line follows. Detect "in the block" with
    `store.in_block_on_disk(ctx.root, rule)` before the update. No other overlap found: `remember`
    recalls only active rules (`remember.py:300-302`), so the expired rule is not recalled twice.

11. **Compaction keeps S5 from repeating itself when it should.** SessionStart with
    `source=compact` fires again with the same session id; `asked` and `stale_md` survive, so the
    lines are not repeated although the context that held them is gone. `remember` resets only
    `shown`, `refused`, `fails_refused` (`remember.py:69`, `283-285`), and S5 may not edit it.
    **Change:** `expire.on_SessionStart` resets its own keys (`asked`, `stale_md`, `head`) when
    `source == "compact"`.

12. **Caps leave rules unseen forever.** "At most 3 text lines" and "at most 5 CLAUDE.md lines"
    with per-session state mean rule 4 and path 6 are never mentioned in any session.
    **Change:** take them in a fixed order (oldest `said_at`, then line number) and end with one
    line "…and N more: `say-once list`" / "…and N more paths in CLAUDE.md".

13. **Echo before the re-scan (secrets).** `expire` runs before `remember`'s re-scan
    (`remember.py:288-289`), so a rule file edited by hand or pulled from git with a secret in its
    text is read unscrubbed by `store.list` and quoted in "rule ended: <text>". Section 6 scrubs
    outgoing lines but does not say with the entropy step.
    **Change:** quote the text from the record `store.update` returns (re-scrubbed on write), and
    pass every outgoing line through `secrets.scrub(line, secrets.load_env_values(ctx.root),
    use_entropy=True)`. State `stale_md` hashes are taken over the scrubbed token salted with the
    session id, so no unsalted hash of a short secret sits on disk. Add the attack test for a
    hand-planted secret in a rule file whose date has passed.

14. **Search and git cost on big repos.** A walk capped at 2,000 entries in `os.walk` order is
    both incomplete and machine-dependent (scandir order), and runs once per missing path. S2 and
    S3 call `applies` on PreToolUse, so a branch rule there spawns git on tool calls.
    **Change:** one index per handler call: in git, `git ls-files -co --exclude-standard`, read at
    most 50,000 lines; else a sorted walk with the stated caps, also skipping `.venv`, `venv`,
    `dist`, `build`, `target`, `__pycache__`, `.next`. Cache by attaching to `ctx` (each hook is
    one process, so a module dict is per call in production but leaks between in-process tests).
    In `applies`, the branch kind runs at most two git calls; total git time per handler is capped
    (e.g. stop calling git after 1.5 s and treat the rest as "applies").

15. **Smaller ambiguities the executor would otherwise ask about.**
    - Date: "after the date" in UTC means a rule "until 2026-12-10" ends at 00:00 UTC on the 11th.
      Say so; it is fine.
    - "Only if git and the branch existed": for `SAY_ONCE_TEST_NO_GIT=1`, a folder with no `.git`
      inside a parent repository (a dotfiles repo in `~`) would let git answer for the parent; set
      `GIT_CEILING_DIRECTORIES` to the parent of `ctx.root` in the git calls' environment.
    - The task's stub test for item 9 duplicates S1's `ModuleOrder` test; S5 should run the same
      check with the real `expire` module (a dated rule ends, the same SessionStart answer does not
      recall it).
    - Owner's step 3 says "Claude says the rule ended": the context is not spoken unless asked; the
      step should be "ask Claude which rules apply now", or show `.say-once/rules/<id>.json`.
    - Windows: out of scope (S1 uses `fcntl`); write it in the audit's known limits, with squash
      merges (never detected by ancestry; the rule ends when the branch is deleted everywhere, or
      by `forget`) and shallow clones (ancestry unknown: applies).

16. **Size: more than half a day, about one day.** Four git-aware condition kinds with arming,
    HEAD tracking, text asks, stale anchors, a path parser with a real false-positive list, rename
    detection, attack tests and a three-session e2e.
    **Cut first, keeping the visible result (branch rule ends after a real merge; renamed file
    flagged in CLAUDE.md):** (1) the same-name search, keeping git rename detection; (2) stale
    anchors (section 4), since few rules carry `--anchor` and the CLAUDE.md check covers "the code
    moved"; (3) the UserPromptSubmit HEAD check (SessionStart still ends the rule in the next
    session); (4) the completion-word nudge of finding 4. Never cut findings 1, 2, 8 and 13.

## Collisions and boundary

- Files: `expire.py`, `tests/test_expire.py`, `tests/e2e/test_s5_expire.py`, `plan/s5/audit.md`
  are disjoint from S2 (`scope.py`, `test_scope.py`, `test_s2_scope.py`) and S3 (`failures.py`,
  `test_failures.py`, `test_s3_failures.py`). State keys `head`, `asked`, `stale_md` collide with
  none of S1, S2 or S3's keys.
- Nothing in the task needs an S1 file changed, provided revision 5 item 9 lands. If `integration`
  does not yet have `expire` second in `MODULES`, the item-9 test is blocked, as the task says.
- `applies(rule, ctx)` signature matches what S2 (`plan/s2/TASK.md` "Only some rules", item 8) and
  S3 (`plan/s3/TASK.md` section 3) expect.
