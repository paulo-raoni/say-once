# S7 lane "secrets-store": nothing but scrubbed rules can stay in .say-once/

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part, and report it as blocked.

- **Branch:** `fix/secrets-store`, in the worktree `.worktrees/secrets-store`, made from main. This
  file is copied to the worktree root as `TASK.md`. Commit the audit to
  `plan/s7/secrets-store/audit.md`; record the model you ran on in it.
- **Never use `git stash`.** Keep scratch files in `/tmp/claude-1000/s/822785692779/scratchpad/secrets-store-exec/`.
- **Other lanes run in parallel:** `secrets-instr`, which owns `guard.py` and `secrets.py`, and
  `e2e-models`, which owns `tests/e2e/`. Do not touch their files; call `secrets.py`'s public
  functions only.
- **Source:** the red team's report `plan/s7/red-team.md`, blockers B5 and B6, plus C2 and the
  backlog's `python3 -c` store gap. Every attack ends as a test that reproduces it, was seen failing
  first, and passes now. Build fake secrets at runtime.

## Boundary

- Edit: `solution/lib/say_once/store.py`, `solution/lib/say_once/main.py`,
  `solution/lib/say_once/failures.py`.
- Create: `tests/test_store_redteam.py`.
- You may adjust the expected values of existing tests only where a stricter rule now refuses what
  they allowed. Name each one in the audit.

## What to build

1. **B5 and the `python3 -c` gap: the store owns everything under `.say-once/`.**
   - **The rescan runs** at `SessionStart` and on `PostToolUse` for Bash, Write, Edit, MultiEdit and
     NotebookEdit. This is a new store hook through `main`'s dispatch; add `store` to `MODULES`
     right after `guard`. If a module named `store` would clash with the CLI registry, use the name
     `storewatch`.
   - **What the rescan walks:** every entry under `.say-once/`, dot files included.
     - A **symlink anywhere** inside it is unlinked. Remove the link, never its target.
     - A **file that is not a valid rule** at `.say-once/rules/<id>.json` is replaced: a readable
       text file is rewritten with its content scrubbed, and anything else is removed. A file that
       is not a rule never stays as written.
     - A **valid rule** is rewritten through the store's normal scrub of every field (see item 2).
   - **What it reports:** one context line, "say-once: removed or cleaned N files in .say-once/ that
     were not written by say-once". Paths only, never content.
   - **Limits:** at most 500 entries and 2 MiB read per pass. Stop past that and report it.
2. **B6: every stored field is scrubbed, including `source.session_id`.**
   - `session_id` must match the UUID shape, and it must not equal any `.env` value. Otherwise
     store `null`.
   - Audit the schema in `store.py` for any other field that is not scrubbed on write or on rescan,
     and scrub it. List the fields in the audit.
3. **C2: failure signatures keep no plain-word secrets.**
   - `failures.py` builds a command signature. Keep only the command and its subcommand words.
   - Drop any word holding `:`, `@` or `=`, any word after a flag such as `-p`, `--password`,
     `--token`, `-u` or `--user`, and any word over 24 characters.
   - Never more than 3 words.
   - Tests: `curl admin:<pw>@host`, `mytool <token>`, and `mysql -p<pw>` give signatures without
     the secret. `npm test` and `python -m pytest` stay as they are.

## Gates

1. The fast suite, timed, and the no-git run.
2. `tests/run-py39`, and `claude plugin validate solution`.
3. `./check`: only the README FAIL, and the secret scan passes.
4. A secret search over `git diff main...HEAD`.
5. **A mutation of your own:** write the prediction first, then revert it.
6. **The merged tree:** the full suite on this branch merged with main, in a throwaway detached
   worktree that you remove afterwards.

## Finish

Use Conventional Commits, one commit per item, no attribution or trailer line. Push nothing. Leave
a clean tree and an untouched `TASK.md`. The audit holds findings, not listings.

---

## Revision 1 (before dispatch): C2 moves to the blind-b lane

`failures.py` now belongs to the blind-b lane, which also fixes the blind grader's failure findings.
Drop item 3 (C2) and `failures.py` from this lane's boundary.


---

## Revision 2: from the critique (`plan/s7/secrets-critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

1. **Delete, don't rewrite (finding 15).** The walker removes every entry under `.say-once/` that
   is not a valid rule file at `.say-once/rules/<id>.json`. Only rule files go through the store's
   rescan and scrub.
2. **Walker safety (finding 16).**
   - Never follow a symlinked `.say-once` or `rules` out of the project. If either is a symlink,
     unlink the link and report it.
   - Leave temp files younger than 60 s alone, since a parallel `add` may be writing them; name the
     temp pattern the store uses.
   - Treat Windows folder links like symlinks.
   - The walk runs even when `rules/` is missing.
3. **When it runs, and cost (finding 18).**
   - Run on `SessionStart`, on `PostToolUse` for any tool, and on `Stop`.
   - Keep a fingerprint of `.say-once/` (names, sizes, mtimes) in the plugin data folder for the
     project, and re-check only entries that changed.
   - Never rewrite a rule file that is already clean: `.say-once/` is committed, and a rewrite
     shows up as a change.
4. **Module order (finding 14).**
   - Add `store` at the end of `main.MODULES`, after `tidy`. The recorded order of `guard` and
     `expire` stays.
   - Drop the `storewatch` sentence: a module named `store` does not clash with the CLI.
5. **B6, corrected (finding 13).**
   - `source.session_id` must be a UUID that equals no `.env` value. Otherwise store `unknown`;
     `null` fails validation.
   - `until.branch.tip` gets the same check against `.env` values.
   - List every stored field and how it is scrubbed.
6. **Tests you may adjust (finding 11).** Only `tests/test_store_state.py`,
   `tests/test_dispatcher.py` and `tests/test_hooks.py`, where the module list is pinned. Name
   each change.
7. **Timing.** The whole suite on the branch must not grow by more than 1.5 s. Report the hook
   time on a project with 200 rule files.

---

**Where the sources are:** `plan/s7/red-team.md`, `plan/s7/secrets-critique.md` and `plan/hardening.md` are not in your worktree yet. Read them read-only from the main checkout, `/home/raoni/projects/say-once/plan/...`. Never write there.

---

## Revision 3: fix round from the landing review (verdict "rework")

The review is appended to `plan/s7/secrets-store/audit.md` in your worktree. Fix the items below,
each with a test that fails before the fix. Where this revision and the text above disagree, this
revision wins.

1. **One rule file over 2 MiB must not stop the watcher (finding 1).**
   - Every pass reads at least one file.
   - A rule file larger than the cap is deleted, not skipped, and reported in the context line.
   - Files that sort after it are still checked in the same pass, up to the cap.
   - The cap message must not repeat on every tool call.
2. **The change stamp also holds `st_ctime_ns` (finding 2).** An in-place edit that keeps the size
   and resets the modification time must still be re-scanned.
3. **A `.say-once` that is a regular file (finding 3).** If `.say-once` exists and is not a folder,
   it is deleted and reported.
4. **Never follow a symlinked `rules` at session start (finding 4).** Any re-scan of rule files
   inside `store.py` refuses to read or write when `.say-once` or `rules` is a symlink. Leave that
   case to the walker.
   - Do not change `remember.py`, which another lane owns, and do not change the module order. Put
     the guard in `store.py`'s re-scan function.
   - If remember's re-scan does not go through `store.py`, report this item as blocked.
5. **A young temp file holding a secret is deleted at once (finding 5).** Decided while Paulo was
   away: this only makes the guard stricter.
   - A `.tmp-*.json` file under 60 s old is kept only if the scrubber finds nothing in it.
   - `add` writes only scrubbed text, so a parallel `add` is not hurt. Keep the parallel-`add` test
     green.
6. **Audit accuracy (finding 8).** Correct "two commits" to the true count.

Findings 6 and 7 are not this lane's: telling the person that `.say-once/` holds only rule files
goes to the README, and unlinking a symlinked `.say-once` stays as decided.

Gates: the same as before, including the merged tree with current main and the timing.
- Add one commit per item, or one `fix(store)` commit for items 1 to 5, plus the audit.
- Append a `## Fix round` section to the audit.
