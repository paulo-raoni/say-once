# S8 lane "perf": no tree walk a hook does not need

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 78cda12. The file:line references come from
`plan/s8/code-review/verify.md` (written on d2cad04) and were re-located on 78cda12 by grep only;
your first step re-checks each one.

## Source

- `plan/slices.md`, S8 item 4a (owner, 2026-12-05): "scope.on_PreToolUse loads .env values through
  an unbounded os.walk before checking whether any rule exists; backstop._walk_project runs on
  PostToolUse. Check for rules first, load .env values lazily with one bounded walk and one shared
  set of skipped folders (including build, dist, target); run the backstop walk only when a command
  could have written an instruction file or the store. Measure on a large public repo before and
  after; target under 200 ms per hook." No behaviour change and no weakened test.
- Owner, 2026-12-06: measure each hook's time before and after on a large real repo (a cloned
  public repo with thousands of files, not the fixture); put the numbers in the audit; watch WSL
  memory during the runs (WSL is capped at 6 GB).

## Setup

- **Branch:** `perf/s8-hook-walks`, in worktree `.worktrees/perf`, made from main at 78cda12 or
  later. This file is copied to the worktree root as `TASK.md` (gitignored there); the original
  stays in `plan/s8/perf/`.
- **Audit:** `plan/s8/perf/audit.md`, committed on the lane branch. Record the model you ran on.
- **Scratch:** never use `git stash`. Scratch files, the cloned repo included, only in
  `/tmp/claude-1000/s/210135349012/scratchpad/perf-exec/`. Remove the clone when done.
- **Deadline:** built, reviewed and landed before Sunday 6 Dec 22:00 UTC (23:00 CET).

## Owns

`solution/lib/say_once/secrets.py`, `scope.py`, `expire.py`, `backstop.py`, `store.py` (only if
the walk work needs it), and a new test file `tests/test_s8_perf.py`. No other lane is in flight.
Do not edit `README.md`, `guard.py`, `hooks.json`, `bin/say-once`, `tests/support.py`, or any
existing test's assertions. Do not start the refactors of S8 4b-4e (shared helper module, splitter
merge, Parser move, removing tolerance for missing modules): they are the next lanes.

## What main does today (from verify.md; re-check it first and record any difference)

Two whole-tree walks run on hooks:

1. **The env walk**, `secrets._read_env_values` (secrets.py:568), cached per process in
   `_ENV_CACHE` (secrets.py:481). Its only bound is 200 `.env` files (`_ENV_MAX_FILES`); no cap on
   folders, files or depth. Skip set `_ENV_SKIP_DIRS` (secrets.py:227).
2. **The backstop walk**, `backstop._walk_project` (backstop.py:123), capped at 5,000 folders
   (`MAX_FOLDERS`), no cap on files. Skip set `backstop.SKIP_DIRS` (backstop.py:23).

Who triggers them, per event (measured on microsoft/TypeScript, ~70,000 files):

- **PreToolUse, every tool:** `scope.on_PreToolUse` (scope.py:585) calls `field_scrubber(ctx)`
  (scope.py:558) before `rules_for_call` (scope.py:480) looks for a rule, so the env walk runs on
  every tool call, also with no rules and no `.say-once/` folder (~43 ms).
- **UserPromptSubmit:** `expire._store(ctx)` (expire.py:515) passes `env_values=_env(ctx)` before
  `on_UserPromptSubmit` (expire.py:1082) checks whether the store folder exists, so the env walk
  runs on every prompt (~42 ms).
- **PostToolUse / PostToolUseFailure:** `backstop._after_tool` (backstop.py:551) walks after Bash
  and after any tool that is neither read-only nor a file tool (Agent, Skill, MCP tools). After
  Write/Edit/MultiEdit/NotebookEdit it walks only when the file is an instruction file or has more
  than one hard link (~50 ms).
- **SessionStart:** the env walk, then the backstop walk (~50 ms each). **Stop:** the backstop
  walk.

The four skip sets differ (verify.md, "Skip sets"), and so the env walk and the backstop walk see
different trees: a `.env` under `dist/` is read but never stamped by the backstop; a `.env` under
`third_party/` is stamped but never read.

Baseline (verify.md, WSL2, TypeScript shallow clone, medians of 5): SessionStart 191 ms,
UserPromptSubmit ~135, PreToolUse ~135, PostToolUse Read/Edit ~89, PostToolUse Bash ~140, Stop
~142. The ~89 ms floor is Python start-up, imports and ~40 ms of compiling (bytecode is off by
design; not this lane).

## What to build

1. **No env walk when nothing needs it.**
   - PreToolUse: decide first whether any rule could apply to this call. Load `.env` values only
     when there is something to show or scrub. With no rule for the call, no env walk.
   - UserPromptSubmit: no env walk when there is no store folder or no active rule; otherwise load
     lazily, when a line is about to be scrubbed.
   - Every place that scrubs text bound for Claude still gets the `.env` values before that text is
     emitted. The secret policy (docs/adr/0005, 0006) does not change: the same output for every
     input that produces output today.
2. **One bounded walk, one skip set.** One module-level skip set, shared by the env walk and the
   backstop walk. It is the union of today's `_ENV_SKIP_DIRS` and `backstop.SKIP_DIRS`
   (it includes `build`, `dist`, `target`). The env walk gets a folder cap like the backstop's.
   State in the audit exactly which `.env` locations are read or stamped differently after the
   change; that difference is owner-ordered and is the only allowed behaviour change.
3. **Backstop walk on PostToolUse only when a write to an instruction file or the store is
   possible.** Keep the existing Write/Edit rule. For Bash, walk only when the command could
   write a file (a redirect, or a command word that writes, moves, copies, links or removes
   files, or runs another interpreter or shell); list the words you chose, and argue in the audit
   why each skipped command cannot write. When unsure, walk. Stop and SessionStart keep walking
   as today: Stop is the backstop of record (docs/adr/0011), so a write the PostToolUse filter
   misses is still caught at the end of the turn. Agent, Skill and MCP tools keep walking.
4. **Tests** in `tests/test_s8_perf.py`, by counting calls (patch `secrets._read_env_values` and
   `backstop._walk_project` with counters), not by timing:
   - PreToolUse with no rules, UserPromptSubmit with no store: zero env walks.
   - PreToolUse with a matching rule whose text holds a `.env` value: one env walk, and the value
     is scrubbed in the output.
   - PostToolUse Bash `ls -la` / `git status` / `npm test`: zero backstop walks. `echo x >
     CLAUDE.md`, `cp a CLAUDE.md`, `ln -s`, `mv`, `python3 -c ...`, `bash -c ...`, `tee`: one.
   - A `.env` under `build/`: neither read nor stamped (the owner-ordered change).
   - A write through a command the filter skips is still caught at Stop.
   Each new test is watched failing on main first; say so in the audit.

## Measuring (the owner's order)

- Clone `git clone --depth 1 https://github.com/microsoft/TypeScript <scratch>/repo` (verify.md
  used it; ~70,000 files). Run `python3 plan/s8/code-review/time-hooks.py <scratch>/repo --plugin
  <solution folder> --runs 5` against main (before) and against the branch (after), on the same
  clone, back to back.
- While each run is going, sample memory every 2 s (`free -m`, plus the peak RSS of the hook
  processes if you can get it) and record the peak. If available memory falls under 1 GB, stop the
  run and report it.
- Put both tables (before, after, per event, no rules and three rules) and the memory peak in the
  audit. The target is under 200 ms per hook; say which events meet it before and after.

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s; also the no-git run as
  `tests/README` or `./check` describes it.
- `tests/run-py39` green.
- `claude plugin validate solution` passes.
- `./check` all PASS.
- No existing test changed. Commit with Conventional Commits, no attribution lines of any kind.
- Stop every process you started and verify it is gone by its command line. Clean tree at the end.

## Visible result

The before/after table in the audit, measured on the TypeScript clone.

---

## Revision 1 (author, after the critique in `plan/s8/perf/critique.md`; this section wins over anything above it)

The critique's verdict was rework, with 12 findings. All of them are taken, with two decisions by the
author noted below. Read the critique in full before you start (`/home/raoni/projects/say-once/plan/s8/perf/critique.md`, read-only, in the main checkout): its file:line evidence is part of
this task.

### Owns (replaces the Owns section)

`solution/lib/say_once/secrets.py`, `scope.py`, `expire.py`, `backstop.py`, `written.py`, and the
new `tests/test_s8_perf.py`. `guard.py` and `enforce.py` are read and imported, never edited.
`store.py` is not owned (finding 9: the store needs no backstop change; `store.watch` lists
`.say-once` only and stays as it is).

### What main does today: corrections

- The env walk has more triggers than scope and expire (finding 1): `enforce` through
  `written.load` -> `written._refresh` (written.py:478), which in a project with no instruction file
  loads the values on every call; and `scope.field_scrubber` called without a condition at
  enforce.py:695 and scope.py:615.
- After any Write or Edit the tree is walked once today, through guard's instruction-target lookup
  (finding 2, backstop.py:558-564 -> guard.py:151-158). Guard's own PreToolUse walks
  (guard.py:1018-1027, 1187-1188) are out of scope and stay.
- Your first step is a dispatcher probe on main: through `main.dispatch`, with `CLAUDE_PLUGIN_DATA`
  set, count `_read_env_values` and `_walk_project` calls per event in a project with no instruction
  file and one with a CLAUDE.md. Put that table in the audit. It is the "before" walk count.

### Build item 1, revised: lazy `.env` values

- `scope.field_scrubber` returns a scrubber that loads the values on its first call, not when it is
  made. This covers enforce's and scope's callers without editing enforce.py.
- `written._refresh` (and `load` without a data folder, written.py:448) loads the values only when
  `_candidates(root)` is non-empty, or on the first line that needs them.
- `expire._store` and `expire.on_UserPromptSubmit`: no walk without a store folder or an active
  rule.
- Why this changes no output (finding 8, record it in the audit): every string a hook emits passes
  `main.build_output`, which loads `secrets.output_env_values(root)` whenever an answer holds text
  (main.py:126-135). The values are cached per process and cleared per dispatch, so loading later in
  the same hook gives the same values. Add a test that a non-rule answer is still scrubbed, with
  zero rules: guard's deny on a Bash command that writes a `.env` value into CLAUDE.md.
- A project with an instruction file still pays one env walk whenever written's ledger refreshes.
  Say so in the audit. This lane does not remove that.

### Build item 2, revised: one skip set, one cap (author decision A)

- The shared set is today's `backstop.SKIP_DIRS`, unchanged. It already holds `build`, `dist` and
  `target`. The union is not used: it would stop guarding instruction files under `third_party`,
  `vendored`, `site-packages` and `bower_components` (finding 5). With this choice, instruction-file
  coverage does not change. The env walk then reads a few more `.env` files (under `third_party`,
  `vendored`, `site-packages` and `bower_components`), which only adds redaction. It stops reading
  them under `.tox`, `.worktrees`, `dist`, `build` and `target`, as the owner ordered.
- The set lives in `secrets.py`, which backstop already imports. `backstop.SKIP_DIRS` stays as a
  name bound to it, because 4b moves it later. `_ENV_SKIP_DIRS` goes.
- Both walks prune the same way (top-down, sorted) with the same folder cap, `MAX_FOLDERS`. A
  `.env` past the cap is not read. The backstop's cap note (`_cap_note`, backstop.py:511-517)
  already tells the person when the cap is hit; the env walk adds no message of its own. These
  are the allowed behaviour changes, and the audit lists them: the `.env` files read differently
  (by folder) and the cap.

### Build item 3, revised: an allow-list for Bash on PostToolUse (author decision B)

- PostToolUse and PostToolUseFailure skip the backstop walk for Bash only when the command is
  read-only, judged by an allow-list. Skip only when every segment, every inner command included,
  starts with a known read-only program used read-only, and every redirect goes to `/dev/null` or a
  file descriptor. The programs: ls, cat, head, tail, wc, grep, rg, pwd, which, file, stat; `git
  status|log|diff|show|branch` without write flags (`--output`, `-D`, `-d`, `-m`, ...); `find`
  without action flags (`-delete`, `-exec`, `-execdir`, `-ok`, `-fprint*`, `-fls`); `sed` without
  `-i`; `sort` without `-o`; and echo and printf with no redirect. Anything else walks: npm, make,
  pytest, `./x.sh`, xargs, env, sudo, `$(...)`, backticks, `<(...)`, every interpreter and every
  unknown word. It also walks whenever `guard._Bash(...).could_write()` is true (guard.py:1010).
- Build it on guard's existing parser (`guard._Parsed`, `_Info`, `inner_commands`), imported, not
  edited. Write no new splitter: 4d exists to remove splitters.
- Why this needs no owner question (decision B): the critique's finding 3 is about a skipped
  command that writes. An allow-list skips only commands that cannot write a file. A weak hit can be
  missed only if a listed program is misjudged. The tests below pin each listed program's write
  flags, and the audit argues each one. If you find a listed program with a write path that is not
  covered, take it off the list. Do not handle it.
- Agent, Skill and MCP tools, and Write/Edit, keep walking as today.

### Tests, revised (findings 4, 6 and 7)

- Every count test goes through `main.dispatch` with `CLAUDE_PLUGIN_DATA` set, in a project with no
  instruction file, with a prompt that fires no cue.
- **Must fail on main** (watch them fail and say so):
  - zero env walks on PreToolUse Read, Edit and Bash with no rules;
  - zero env walks on UserPromptSubmit with no store;
  - zero backstop walks on PostToolUse and on PostToolUseFailure for `ls -la`, `git status`,
    `grep -rn x src`, `cat a | wc -l`, `ls 2>/dev/null`;
  - a `.env` under `build/` is neither read nor stamped.
- **Guards** (they pass on main; for each, write a prediction first and break one line to watch it
  fail, then revert):
  - one walk for `npm test`, `make`, `./run.sh`, `git checkout -- CLAUDE.md`, `sed -i s/a/b/
    CLAUDE.md`, `rm x`, `echo $(touch CLAUDE.md)`, `echo x > CLAUDE.md`, `cp a CLAUDE.md`, `ln -s`,
    `mv`, `python3 -c`, `bash -c`, `tee`, `git diff --output=CLAUDE.md`, `find . -fprint CLAUDE.md`,
    `sort -o CLAUDE.md x`, on PostToolUse and PostToolUseFailure;
  - the scrub test: a rule saved first, then its `.env` value written, and PreToolUse output shows
    `[secret]`;
  - the non-rule scrub test of item 1;
  - Stop still blocks on a strong kind (a `.env` value) written by a command.

### Measuring, revised (finding 10)

- "Before" is the main checkout's `solution/` at 78cda12, with `git -C /home/raoni/projects/say-once
  status --short solution` empty when you start. "After" is the worktree's `solution/`. Pass
  `--plugin` both times.
- Run time-hooks.py under `/usr/bin/time -v` and record "Maximum resident set size". Sample `free
  -m` every 2 s in a background loop: record its PID, stop it after, and verify by command line that
  it is gone. If available memory falls under 1 GB, stop and report.
- To show the filter, a scratch copy of time-hooks.py may add one `git status` PostToolUse row,
  reported separately. The original rows stay comparable.
- In the audit, report each event with the time and the walk counts side by side, before and after.
  Every baseline row is already under 200 ms, so the counts show the fix.

### Gates, corrected (finding 11)

The no-git run is `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.

---

## Revision 2 (owner, 2026-12-06; this section wins over anything above it)

The owner kept both author decisions (A: the shared skip set is today's `backstop.SKIP_DIRS`; B: an
allow-list of read-only commands). The owner added:

- The read-only list applies to the **whole command**, not its first word. Split the command with
  one of the existing shell splitters (guard's parser, as revision 1 says). Do not add another. A
  command is read-only only if **every** part is on the list and there is no redirection to a file
  and no write anywhere in it.
- **Attack tests** that must still run the project-wide check (one backstop walk), on PostToolUse
  and PostToolUseFailure:
  `grep x f > out`, `ls >> out`, `git status; echo k > f`, `git status && cp a b`,
  `cat f | tee out`, `ls $(touch f)`, a heredoc into a file (`cat <<EOF > f` with a body), and,
  since `find` is on the list, `find . -delete` and `find . -exec rm {} +`.
- **Mutation check:** remove the redirection check, predict in writing which of these tests fail,
  run them, and record that at least one fails. Then revert and show it is gone.

---

## Revision 3: the fix round (author, after the landing review in `plan/s8/perf/audit.md`; this section wins)

The reviewer's verdict was fix. Read its "Landing review" section in the audit on your branch. Fix
these, and nothing else:

1. **`sort` off the list.** `sort --o=CLAUDE.md`, `--outp=` and `--comp=PROG` get through, because
   GNU accepts unique prefixes of long options. Revision 1 says a program with an uncovered write
   path leaves the list.
2. **`sed` off the list.** `sed s/a/b/ CLAUDE.md --in-pl` and `--i` edit in place, because GNU sed
   reads options after the file name.
3. **`>&` redirect.** `ls >&1/../CLAUDE.md` passes. Make `_NULL_REDIRECT` (or its equivalent) accept
   `>&N` only when the fd number is followed by the end of the word, and `>&-`. Anything else after
   `>&` is a write.
4. **`file` off the list**, or walk whenever `file` has any option. Prefer off the list. `--comp`
   writes a `.mgc` file.
5. Finding 5 (git config drivers and fsmonitor) is accepted as a known limit: it needs an earlier
   write to `.git/config`, and Stop still catches the result. Add one line saying so to the audit's
   list of known limits.

For each of 1 to 4, add the reviewer's exact commands as attack tests (each must get one backstop
walk on PostToolUse and on PostToolUseFailure). Watch each fail before the fix. Run the gates again.
Commit, and report.

Findings 6 to 8 are not this lane's. The author records them.
