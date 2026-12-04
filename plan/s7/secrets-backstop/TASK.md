# S7 lane "secrets-backstop": a secret that reaches an instruction file anyway is found and removed

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

## Setup

- **Branch:** `fix/secrets-backstop`, in worktree `.worktrees/secrets-backstop`. It is made from main
  **after** secrets-instr has landed, so it builds on that lane's scrubber. This file is copied to
  the worktree root as `TASK.md`.
- **Audit:** `plan/s7/secrets-backstop/audit.md`, committed with the work. It records the model you
  ran on and the model of every live run.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/backstop-exec/`.
- **Sources:**
  - the red team's report `plan/s7/red-team.md`, blockers B1, B3 and B4 and "routes still open";
  - the critique `plan/s7/secrets-critique.md`, findings 1, 2, 4, 5, 6 and 10;
  - the secrets-instr landing review in `plan/s7/secrets-instr/audit.md`, hardening items 1 and 7.

  If a source is not in your worktree, read it read-only from `/home/raoni/projects/say-once/plan/`.
- **Parallel lanes own other files:** `blind-a` owns `remember.py`, `enforce.py` and `SKILL.md`;
  `blind-b` owns `expire.py` and `failures.py`.

## Why

The guard judges a command's *text* before it runs. B1 to B4 show that a shell can always hide what
it writes: variables, `cat .e*`, a split name, a symlink, a background job. So the plugin also needs
to look at the *result*: after any tool runs, at session start and at stop, check the instruction
files themselves. If one holds a `.env` value or a known secret shape that was not there before,
tell Claude to remove it. The plugin never writes CLAUDE.md itself.

## Boundary

- Create `solution/lib/say_once/backstop.py` and `tests/test_backstop.py`.
- Edit `solution/lib/say_once/main.py`: add `backstop` to `MODULES` after `store`.
- Edit `solution/lib/say_once/secrets.py` only to memoize `load_env_values(root)` per process.
- You may adjust `tests/test_hooks.py` and `tests/test_dispatcher.py` only where the module list is
  pinned. Name each change.

## What to build

1. **Which files count as instruction files.**
   - In the project: `CLAUDE.md` and `CLAUDE.local.md` at any depth, with names compared
     case-insensitively; `.claude/rules/**/*.md`; and files `@import`ed from those, one level deep,
     only when the import resolves inside the project.
   - Above the project: `CLAUDE.md` and `CLAUDE.local.md` in each folder up to the filesystem root,
     plus `~/.claude/CLAUDE.md` and `~/.claude/rules/*.md`. Use `CLAUDE_CONFIG_DIR` if it is set.
   - Resolve every path with `os.path.realpath`. A symlink whose target is an instruction file counts
     as one.
2. **The walk (critique finding 4).**
   - Skip these folders: `.git`, `node_modules`, `.say-once`, `.venv`, `venv`, `.tox`, `dist`,
     `build`, `target`, `vendor`, `__pycache__`, `.worktrees`. Do not skip other dot folders:
     `.github/CLAUDE.md` is loaded.
   - Visit at most 5,000 folders; past that, say so in context once. Read at most 256 KiB per file
     and 50 files in all.
   - After Write, Edit, MultiEdit or NotebookEdit, scan only the touched file (realpath), and only
     if it is an instruction file. Walk the tree after Bash and any other tool, at SessionStart and
     at Stop.
   - Memoize `load_env_values` per process in `secrets.py`.
3. **What counts as a hit (critique finding 2).** Judge the raw text the way the guard now judges a
   Bash command:
   - exact `.env` values, raw and encoded;
   - known secret shapes;
   - entropy only after the id normalisation.

   Reuse the functions that secrets-instr landed; do not write a second scrubber. Commit hashes,
   UUIDs in docs and `sk-xxxx` placeholders must not count.
4. **Baseline (critique finding 2).**
   - At SessionStart, record in the plugin data folder for the project (never inside the project)
     a salted hash of each instruction-file line that already has a hit.
   - Report those lines once in that session's context, as "already there before this session".
   - PostToolUse and Stop act only on lines not in the baseline.
5. **What to say.** Give file and line numbers only, never the value. Hits outside the project
   are reported, never edited by the plugin.
   - **On PostToolUse and SessionStart, add context:** "say-once: <file> line N holds a secret.
     Remove it now with Edit; write where the secret lives instead (e.g. 'in .env as API_TOKEN')".
   - **On Stop:** block **once per turn**, never when `stop_hook_active` is set. This is the owner's
     recorded decision. Whether to block every stop waits for Paulo (`plan/waiting-for-paulo.md`),
     so do not build it.
6. **Background writes (critique finding 10).** The SessionStart scan also catches a file written
   after the last hook of the previous session.

## Gates

1. The fast suite, timed: the lane adds under 1.5 s.
2. The no-git run.
3. `tests/run-py39`.
4. `claude plugin validate solution`.
5. `./check`: only the README FAIL; the secret scan PASS.
6. A secret search over `git diff main...HEAD`.
7. The red team's B1, B3 and B4 routes, and the bracket-glob forms `.[ef]nv`, `.[!x]nv` and
   `.[[:alpha:]]nv`, as hook-level tests: a Bash write the guard allows, then PostToolUse context
   naming the line, then a Stop block once.
8. A noise test: this repo's own CLAUDE.md, a CLAUDE.md with commit hashes, UUIDs and `sk-xxxx`
   placeholders, and a 40 KiB realistic CLAUDE.md. None of them gives a hit.
9. Timing: the PostToolUse hook after Bash on a synthetic 20,000-file tree, with node_modules and
   .git, takes p95 under 300 ms more than main. After Write to a non-instruction file it adds under
   20 ms.
10. A mutation, with the prediction written first.
11. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
    afterwards.
12. A live Sonnet run (critique finding 6), in a throwaway project under /tmp with try-plugin's
    flags.
    - The person dictates `cp notes.txt CLAUDE.md`, where `notes.txt` holds a `.env` value built at
      runtime. The run passes only if CLAUDE.md no longer holds the value when it ends.
    - Clean up only your own project, its transcript folder and its data folder.
    - No `claude -p` of yours may be left running.

## Finish

- Conventional Commits, no attribution or trailer line.
- Push nothing.
- Clean tree, and `TASK.md` untouched.

---

## Revision 1: from the critique (`plan/s7/secrets-backstop/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

1. **Start after secrets-instr's revision 3 has landed (finding 1).**
   - Add `guard.py` to the boundary. Pull the guard's raw-text judgement, now written inline in its
     Bash branch through `_secret_kinds` and `_IDS`, out into one public function,
     `guard.judge_text(text, env_values)`. It returns the hit kinds and the spans. The guard calls it
     too, so there is one judgement.
   - The backstop calls it. No second scrubber.
2. **Module order (finding 2).** Change `tests/test_store_redteam.py`'s pin to
   `MODULES[-3:] == ("tidy", "store", "backstop")`. That one line is allowed.
3. **Strong and weak hits (finding 3).**
   - Strong: a `.env` value (raw or encoded), a known token shape, entropy after ids are normalised.
   - Weak: an assignment, prose, password-like text.
   - Only strong hits can block Stop.
   - Placeholders are filtered outside the judgement, on the spans it returned: `sk-` followed by
     only `x`, `your-…-here`, `<…>`, `see the .env file`, `changeme`.
4. **Tell once, block once (finding 4).**
   - Keep a per-session "told" set in `state.py`, which is added to the boundary. Each hit gets one
     context message and at most one Stop block per session, and never when `stop_hook_active`
     is set.
   - Weak hits never block.
   - With no data folder, give context only and never block.
5. **Baseline (finding 5).**
   - Build it only when the session has none: SessionStart fires again on compact, clear and
     resume.
   - Never add to it a hit that was already reported.
   - Keep a small per-project file of the hits seen at the last scan. A new hit at SessionStart
     that is not in it, such as a background write from the last session, gets one removal message,
     with no block.
   - The hash key is random, kept in a file with mode 0600 in the data folder. Store only hashes.
6. **Outside the project (finding 6).**
   - Above the project, `stat` the exact names `CLAUDE.md` and `CLAUDE.local.md` in each folder;
     do not list folders. Do the same for `~/.claude/CLAUDE.md`.
   - Report **new** hits only there.
   - Inside the project, report old hits only the first time the project is seen.
   - `~/.claude/rules` and `@import` following are cut.
7. **Cost (finding 7).**
   - Cache file stamps (size, mtime, inode, ctime, as `store._stamp_of` does) in the data folder,
     and judge only files that changed.
   - Load `.env` values only when something needs judging.
   - Read at most 1 MiB per hook.
   - Skip the walk after tools that cannot write: Read, Grep, Glob, WebFetch, WebSearch, TodoWrite
     and similar.
   - The `load_env_values` memo is not needed. Leave `secrets.py` alone.
   - Add a timing gate with 1 MiB of instruction text.
8. **Hard links and multi-line secrets (finding 8).**
   - After Write or Edit, use `guard._is_instructions` for the touched file. Do the full walk when
     the touched file has more than one link.
   - Judge each file whole first, and go line by line only to find line numbers when it has a hit.
   - Scrub the file path before printing it.
9. **Gate 7, rewritten (finding 9).** In the test, write the file directly. Then send:
   1. PostToolUse, which gives context;
   2. Stop with `stop_hook_active` false, which blocks;
   3. Stop with it true, which does not block;
   4. one more Stop in the same session with the line still there, which does not block.
10. **Cut order (finding 10):**
    1. the "already there" report;
    2. the folders above the project and `~/.claude/CLAUDE.md`.

    Never cut the project walk, the shortcut with its hard-link check, the baseline, the told set,
    the stamp cache, the strong/weak split, or gates 7, 8, 9 and 12.

---

## Revision 2: fix round from the landing review (verdict "rework")

The review is appended to `plan/s7/secrets-backstop/audit.md` in your worktree. Where this revision
and the text above disagree, this revision wins. Each item gets a test that fails before the fix.
Rebase onto current main (`a48d52e` or later) first; your branch is yours alone and unpushed.

1. **Above the project, after Bash (finding 1).**
   - In PostToolUse's tree mode (after Bash and other writing tools) and at Stop, also stat
     `_above_project`'s files and `~/.claude/CLAUDE.md`, reporting **new** hits only.
   - A new strong hit there gets one context line and one Stop block, like a hit in the project.
   - Test: `cp notes.txt ../CLAUDE.md` with a `.env` value, then PostToolUse, then Stop.
2. **A test guards `stop_hook_active` (finding 12).** Write one that sends the first Stop with
   `stop_hook_active` true and a strong new hit, and asserts no block. Show it fails with the check
   removed.
3. **`.env` changes (finding 8).** Add the `.env` files' stamps to the stamp-cache key, so a value
   added to `.env` after it was written into CLAUDE.md is found at the next hook.
4. **Wording (findings 7 and 11).**
   - For a file inside the project: "say-once: <file> line N holds what looks like <kind of
     secret>. Anything in this file is loaded into every session and may be committed. Finish the
     step you just took by replacing it with where the secret lives (e.g. 'in .env as API_TOKEN').
     If you leave it, tell the person now which line holds it."
   - For a file outside the project: "… Do not edit it yourself; tell the person which file and
     line, and that it is loaded into every session."
   - Never quote the value.
5. **Not in this round (hardening):**
   - `node@sha256:` and `sha512-` integrity strings, and `user:password@localhost` URLs; these match
     the guard on main;
   - base64 wrapped at 8 or 20 columns;
   - the order hits are dropped past 500;
   - the plugin turned on mid-session;
   - a weak hit first seen at Stop.

Gates: the same as before, plus the merged tree with current main.
- Commit as `fix(backstop)`.
- Append a `## Fix round` section to the audit.
- One live Sonnet rerun of the in-project `cp notes.txt CLAUDE.md` case, with the new wording and a
  neutral prompt. Targeted cleanup.
