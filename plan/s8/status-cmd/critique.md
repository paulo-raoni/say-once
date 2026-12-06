# Critique of plan/s8/status-cmd/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read on main at
daef3f8, 2026-12-06 about 17:10 UTC. Read only; this file is the one output.

## Verdict: accept with changes

The slice is small and vertical (module, slash command, README, tests), and most claims about the
code hold. Four things must be fixed before dispatch: the "data folder" cannot be read from the CLI
as the task assumes (F1), the counts are not defined against the real statuses and mode (F2), the
wrapper change sits outside the Owns list and makes a README line wrong (F4), and the owner module
should be named, not left open (F3).

## Findings

### F1. The CLI never has the per-person data folder (blocking)
Evidence: `main.build_ctx` sets `data_dir` only when `hook` is true and `CLAUDE_PLUGIN_DATA` is set
(main.py:60-65). `CLAUDE_PLUGIN_DATA` is absent in Claude's Bash (plan/critique.md:42-52, recorded as
verified; repeated in plan/s8/written-rules/TASK.md:96-98). So in `say-once status`, `ctx.data_dir`
is always None, and the path `<CLAUDE_PLUGIN_DATA>/<sha256(root)[:16]>` cannot be computed.
Change wanted: say which folder "data folder" means. Recommended: show the project's `.say-once/`
folder (where the rules live; "not created yet" when absent), and one line that the per-person
data folder is known only to hooks. Do not guess the plugin data path.

### F2. The four counts are not defined against the store (blocking)
Evidence: `store.STATUSES = ("active", "expired", "stale", "retired", "superseded")` (store.py:30).
"blocked" is not a status: it is `mode == "block"` (store.py:199, enforce.py:849/893/998). "scoped"
is not a status: it is `not store.is_global(rule)` (store.py:56-58). So the owner's four words mix
one status, one field and one mode, and overlap. `list` shows `status == "active"` only
(remember.py:374), so `stale` rules are in neither `list` nor the "retired" count unless the task
says so; `list --all`'s help names retired, expired and superseded but not stale (remember.py:371,
README.md:241). Written rules (`w-` ids) also carry a `mode` of block, kept in
`<project>/.say-once/written/<id>.json` (written.py:9-11, store.py:808-831), which `list` never
shows.
Change wanted: fix the definitions in the task, for example: active = status active (= what `list`
shows); scoped = active and not `is_global` (a subset of active); blocked = active and mode block
(a subset of active; say whether written `w-` blocks are counted, recommended no, with a note);
ended = expired + stale + retired + superseded, shown by status or as "retired" with the others
named. Say that active + ended = what `list --all` shows. The executor then tests each.

### F3. Name the owner: `remember` (recommended)
Evidence: `run_cli` loads `main.MODULES` in order and stops at the first module whose `COMMANDS`
has the subcommand (main.py:216-236); MODULES is guard, expire, remember, ... (main.py:19).
`list` lives in remember (remember.py:437), so `status` there loads exactly what `list` loads
(guard, expire, remember plus their imports), and `secrets.own_text` (secrets.py:616-626, built
from every loaded say_once module) sees the same module set as for `list`. A new module needs a
main.py edit; appended at the end of MODULES it makes `status` import all nine modules, and in any
position it is imported in every hook (`_modules()` imports all of them per dispatch,
main.py:79-86), a cost against the 200 ms hook target. `common.store(ctx).list(None)` is the store
read `list` uses (remember.py:373-374, common.py:80-87). No running lane owns remember.py: the
worktrees in flight are ci (.github only), git-tag (expire.py only) and worklog.
Change wanted: name `solution/lib/say_once/remember.py` (`cmd_status` plus its entry in
`COMMANDS`) as owned, and drop the open choice. Keep main.py off limits.

### F4. The wrapper change is outside Owns, and it makes README:606-607 wrong
Evidence: today, without a Python 3.9+, `bin/say-once` prints only for `hook SessionStart` and exits
0 for everything else (bin/say-once:36-41); `tests/test_packaging.py` `test_no_python_everything_else_silent`
pins silence for `hook PreToolUse`, `hook Stop`, `list` and no argument, not `status`. A message for
`status` alone (stdout, exit 0) can never fail a hook, because the branch tests `$1 = status`, so it
is feasible. But `solution/bin/say-once` is not in Owns, and README.md:606-607 ("hooks and
`say-once` do nothing and exit 0") would become false; that line is not in Owns either.
Change wanted: add `solution/bin/say-once` (that branch only) and README.md:606-607 (one clause) to
Owns. The test runs with the PATH-without-python3 fixture of test_packaging.py:25-40 in a new file;
it also checks the message is printed only when Python is missing, not when `lib/` is missing.

### F5. "Plugin on": decide it in the task, it has one honest signal
Evidence: in Claude's Bash `CLAUDE_PLUGIN_ROOT` and `CLAUDE_PLUGIN_DATA` are absent (bin/say-once:3,
plan/critique.md:42-52). The SessionStart hook appends `export SAY_ONCE_PROJECT=<root>` to
`CLAUDE_ENV_FILE` (main.py:149-154, README.md:306), so `SAY_ONCE_PROJECT` in the environment means
the hooks ran with a working Python in this session. A slash command that runs at all means the
plugin is enabled, so "enabled" alone tells nothing.
Change wanted: record the definition "hooks ran this session = `SAY_ONCE_PROJECT` is set", with
the limit that a person can export it by hand. Trap: tests/support.py:101 always sets
`SAY_ONCE_PROJECT` for CLI runs, so the "off" case needs its own env without it.

### F6. The allowed-tools pattern is misquoted
Evidence: rules.md grants `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)`, and
tests/test_s8_permissions.py pins each command's exact list (lines 57-67) and bans `status` from the
skill's grant (line 50). The task says "grants only `say-once status *`".
Change wanted: write the exact item `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" status *)`, keep the
body's call in the same shape as rules.md (with `$ARGUMENTS`, whose live check covered that shape,
README.md:65-70), keep it model-invocable, and add a CommandGrants-style test for status.md in the
new test file (not by editing test_s8_permissions.py, which is not owned). README:65 says
"`/say-once:rules` runs without asking too"; the same is unverified for status: either check it
live in `claude -p` or leave that line as it is and record it as not verified.

### F7. README lines to change: right section, one more line in it
Evidence: step 1 is README.md:54-56; the commands table is README.md:236-252. Step 1's text "It
answers 'No active rules.'" must change with the command. README.md:76 also says "Run
`/say-once:rules` again", which stays correct (it lists rules).
Change wanted: name the line ranges (54-56, 238-252) and the new step-1 sentence's expected answer.

### F8. Traps from the existing tests
- tests/test_s8_cli_and_cycles.py: remember must not import main (no `main.MODULES`,
  `main.project_root`); use `ctx.root`. A new private-name reach (`store._x`) fails the test.
- tests/test_s8_job6.py:336-349 scans every module's strings, and each module's strings joined
  with spaces, for `global.{0,40}CLAUDE\.md` (line 300-301). A status label such as "global" placed
  near remember's many CLAUDE.md strings could trip it; prefer "scoped" and "for the whole
  project" over "global".
- secrets.own_text: new short strings in remember enlarge the plugin's own text, so a `.env` value
  of 24 characters or fewer that becomes a substring of it is no longer redacted from output in
  every process that loads remember (secrets.py:569, 629-638). Keep the new strings few and plain;
  mention it in the audit.
Change wanted: list these three under the task's Tests or Setup.

### F9. Time budget and the read-only check
Evidence: one `say-once list` subprocess takes about 0.08 s here. The suite is near 55 s of 60.
Change wanted: unit tests call `remember.COMMANDS["status"]` in process with a fixture ctx; one CLI
subprocess for the whole screen, one for the read-only snapshot, one for the no-Python wrapper. The
read-only check should snapshot `.say-once/` and the project tree with `os.lstat` mtime_ns and bytes,
and also assert no `.say-once/` is created in a project that had none (`Store.list` does not create
it, store.py:486-491, but the test must show it).

### F10. Python detection: say what "reuse" means
Evidence: detection is only in the shell wrapper (bin/say-once:16-34); the module sees the chosen
interpreter as `sys.executable` (the wrapper `exec`s it, line 47) and `sys.version_info`.
Change wanted: one sentence: path = `sys.executable`, version = `platform.python_version()` or
`sys.version_info`; no second detection in Python.

### F11. File-disjointness: fine
Evidence: git-tag's diff against main touches expire.py, tests/test_git_tag.py and its audit; ci
touches .github and its audit. remember.py, commands/status.md, README.md and bin/say-once are free.
The `.worktrees/status` worktree already exists at daef3f8 on `feat/s8-status`.
Change wanted: none; keep the `git merge-tree` gate.
