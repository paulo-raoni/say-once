Verdict: accept with changes

Critique of `plan/s2/TASK.md`, by a context that did not write it. S1 read from branch
`feat/s1-write-path-recall` (worktree `.worktrees/s1`, commit bbcda94 plus uncommitted revision-4 work
in progress). Revision-4 items not yet on disk are judged against `plan/s1/TASK.md` lines 364-418.
Claude Code claims checked against https://code.claude.com/docs/en/hooks on 2026-12-04.

## Claim check (question 1)

| Claim in the task | Status | Evidence |
|---|---|---|
| `scope` in `main.MODULES`, after `guard` and `remember` | TRUE | `solution/lib/say_once/main.py:18` |
| Dispatcher calls `on_<Event>(payload, ctx)`; a raising module is skipped | TRUE | `main.py:169-176` |
| Answer contract: `context` any event, `deny` PreToolUse only, deny wins, merged | TRUE | `main.py:120-144`; context and deny are both emitted when both exist (`main.py:139-143`) |
| `ctx` carries `root`, `data_dir`, `session_id`, `now` | TRUE | `main.py:27-34`, `main.py:78-91`; `data_dir` is None unless `CLAUDE_PLUGIN_DATA` is set (`main.py:80-83`) |
| `store.Store(ctx.root).list("active")` | TRUE | `store.py:332`, `store.py:420-430` |
| Rule fields `scope{paths,commands,keywords}`, `text`, `why`, `said_by`, `said_by_name`, `said_at`, `id` | TRUE | `store.py:24-28`, `store.py:138-140` |
| `store.is_global(rule)` true when all three lists are empty | TRUE | `store.py:52-54`; note a rule with only `fails` is global, so S2 never sees S3's lessons (good) |
| Global rules recalled by S1 at SessionStart | TRUE | `remember.py:291-299` (only via `block_rules`, which filters `is_global`, `store.py:282`) |
| `state.add_item`, `state.has_item` | NOT YET ON DISK; promised | `state.py:61-85` has only get/set/reset; promised by S1 TASK revision 4 item 6 (`plan/s1/TASK.md:398-404`) |
| SessionStart resets `shown` and `refused` on compaction | PROMISED | today only `shown` (`remember.py:275-276`); `refused` promised by revision 4 item 6 |
| State calls are no-ops without a data dir | TRUE for get/set/reset | `state.py:16-20`, `62-64`, `70-72`, `79-81`; has_item's behaviour there is not specified in revision 4 |
| `tests/support.py` `ProjectCase` with `.hook()`, `.cli()`, `.add()` | TRUE | `tests/support.py:59-104`; `.add(text, *extra)` passes `--path/--command/--keyword` through (`remember.py:133-135`) |
| "the e2e helper S1 added" | UNCERTAIN | revision 4 item 7 asks for a scenario test in `tests/e2e/` (`plan/s1/TASK.md:412-414`), not a reusable helper; `tests/e2e/` does not exist yet |
| `scripts/make-sample` exists, fixture has `api/app.py` and `web/index.html` | TRUE | `.worktrees/s1/scripts/make-sample`; `tests/fixtures/sample-app/{api/app.py,web/index.html}` |
| Read `file_path` | VERIFIED | hooks docs, Read table; absolute, `~` and relative expanded before hooks run |
| Write/Edit `file_path` | VERIFIED | hooks docs, Write and Edit tables; always absolute |
| Glob `pattern`, optional `path` (defaults to cwd) | VERIFIED | hooks docs, Glob table |
| Grep `pattern`, optional `path`, optional `glob` ("glob pattern to filter files", e.g. `*.ts`) | VERIFIED | hooks docs, Grep table |
| NotebookEdit `notebook_path`, MultiEdit `file_path` | NOT CHECKED | not in the docs excerpt read; S1's guard already assumes them (`guard.py:88`) |
| Bash `command` | VERIFIED | hooks docs, PreToolUse Bash example |
| Payload `cwd` | VERIFIED | hooks docs common fields; it is the new directory after Claude runs `cd`, and the worktree root after Claude enters a worktree |
| PreToolUse `additionalContext` reaches Claude "alongside the tool result" | VERIFIED | hooks docs, PreToolUse decision table and "Add context for Claude" |
| What happens to `additionalContext` when the same answer denies | NOT CHECKED | docs excerpt silent |

## Findings

1. **Bash read/write classification is undefined per segment, and a redirect turns a read into a
   write.** The task classifies a Bash call by "first word" (TASK "When a rule comes up"), but
   splits into segments for prefixes. `cd api && cat app.py` has first word `cd`, so it is "a
   command that touches a path in scope" and is refused: a false refusal on a pure read. Conversely
   `cat > api/new.py <<EOF` and `ls > api/x` start with read words and slip through as reads (a first
   write that is not refused). Change: classify per segment after assignment stripping; `cd` is
   neutral; a call is a read only when every non-`cd` segment's first word is in the read list and
   no segment has an output redirection (`>`, `>>`, `>|`, `&>`, also glued forms like `>api/x`), and
   `find` with `-delete`/`-exec`/`-ok` is not a read. Add one hook test for `cd api && cat app.py`
   (context, no deny) and one for `cat > api/new.py` (deny).

2. **Folder and ancestor matching is unspecified.** `glob_match` is defined for a file `relpath`,
   but Glob (`path` + literal part of `pattern`), Grep (`path`), `ls api`, `cd api` and `find api`
   yield folders. Is `api` in scope of `api/**`? Is the root (`""`, from a Grep with no path or
   `find .`) in scope of every rule? The executor must guess, and the guess decides both noise and
   the visible result. Change: state that a folder path matches when the pattern matches the folder
   itself or could match something under it (so `api` and `api/sub` match `api/**`), and that the
   project root and any folder that is a strict ancestor of the scope's literal prefix never match
   (a repo-wide search shows nothing). Add the unit cases.

3. **Grep `glob` is a file filter, not a path.** Docs: `glob` is e.g. `*.ts`. Treating it as a
   root-relative path (TASK "Grep: `path`, and `glob` when given") makes `*.py` mean "a file named
   `*.py` at the root" and gives pattern-against-pattern matching nobody defined. Change: for Grep,
   the touched path is `path` (or nothing, see finding 2) joined with the literal leading part of
   `glob` when that part contains a `/`; same literal-prefix rule as Glob. Define "literal part" as
   the leading `/`-separated components with no `*?[{`.

4. **Bash path heuristics give false refusals and misses on unseen projects.** "Names a file or
   folder that exists under the root" turns ordinary words into paths: `make deploy` with a
   `deploy/` folder, `npm run build` with `build/`, `pytest tests`. Words with `/` that are not
   paths also hit: branch names (`git checkout -b api/health` matches `api/**`), URLs, `sed`
   expressions. Misses: `--config=api/x.py` (no split on `=`), relative names after `cd api &&`
   (checked against the wrong folder), unbalanced quotes (shlex raises). Change: (a) existence check
   relative to `payload["cwd"]` (or the last `cd` target within the command), not the root; (b) split
   `--opt=value` and take the value; (c) skip words that look like URLs (`scheme://`) and the word
   after `-b`/`-B`/`checkout`/`switch`/`push`/`branch` is out of scope only if cheap, otherwise
   list it as a known limit in the audit; (d) on `shlex` failure fall back to whitespace split;
   (e) say in the task which wrappers are stripped before the first word (`sudo`, `env`, `time`,
   `nohup`, `command`) or that they are not. Cut option if time runs short: drop the "exists under
   the root" clause entirely and keep only words containing `/` plus `cd` targets.

5. **The read list misses common read commands Claude uses, so harmless reads are refused.**
   Claude often reads with `sed -n`, `awk`, `nl`, `diff`, `stat`, `file`, `du`, `more`, `git grep`,
   `git blame`. Each is today "a command in scope" and refused once. One refusal per rule is the
   owner's accepted cost, but it is avoidable noise. Change: add `sed` without `-i`/`--in-place`
   (reuse the shape of `guard._SED_INPLACE`, `guard.py:20`, by copying, not importing a private),
   `awk` without `-i inplace`, `nl`, `diff`, `stat`, `file`, `du`, `more`, `git grep`, `git blame`.

6. **Risk of a refusal loop when state cannot be written.** "Never deny because of missing state"
   covers `data_dir is None` only. If `data_dir` is set but the write fails silently, or `has_item`
   reads an older file, every retry is denied again: a blocked session. Also the task does not say
   how the module detects "no data dir" (`has_item` returning False is indistinguishable from "not
   shown"). Change: deny only when `ctx.data_dir` is truthy, and only after `state.add_item(ctx,
   "shown", id)` returned without error and `state.has_item(ctx, "shown", id)` is then True;
   otherwise answer `context` with the same text instead of `deny`. Add a test with an unwritable
   data dir: nothing denied.

7. **Parallel tool calls race on the session state.** `state._save` is load-modify-replace with no
   lock (`state.py:32-46`, `68-75`). Docs say PostToolUse fires concurrently for parallel tool calls;
   PreToolUse concurrency is NOT CHECKED but likely the same. Two parallel Reads can each lose the
   other's `shown` item, so a rule that was shown can later be refused once (a false refusal), and
   S3's writes to the same file in the same moments add to it. S2 may not edit `state.py`. Change: in
   the task, say this is a known limit to name in the audit, and raise a follow-up for S1's
   `state.py` (a `fcntl` lock on POSIX, best effort) rather than working around it in `scope.py`.

8. **Path normalisation: symlinks, case, separators, worktrees and monorepos are unaddressed.**
   `ctx.root` is `abspath`, not `realpath` (`main.py:65`); on macOS `/tmp` vs `/private/tmp` or a
   symlinked checkout makes every `relpath` start with `..`, so nothing ever matches (a silent miss
   on the unseen project). `relpath` raises across Windows drives. Docs: after Claude enters a
   worktree, paths are under the worktree, so `.claude/worktrees/x/api/app.py` never matches
   `api/**`. In a monorepo launched from `packages/svc`, the root walks up to the repo top
   (`main.py:60-75`) while Claude may save `--path api/**` relative to its own folder. Change: compute
   the relative path against both `abspath(root)` and `realpath(root)` with `realpath(path)`, take
   the first that does not start with `..`; catch `ValueError`; normalise `\` to `/`; match
   case-sensitively (say so). Name worktrees and monorepo-relative paths as known limits in the
   audit, with one line for the owner: the skill (S1's file) should tell Claude that `--path` is
   relative to the project root.

9. **The deny wording leaves `<scope>` and `<who>` open.** Change: `<scope>` is the first rule
   pattern or prefix that matched (the rule's own scrubbed string, never the command or path from the
   tool input); `<who>` is `said_by_name` or "the person" for `said_by` person, "Claude" for claude,
   as `remember._who` does (`remember.py:84-87`; copy it, it is private); `<date>` is
   `said_at[:10]`. State the context line format too (same fields, without "Retry").

10. **Secrets: the output path re-reads rule files that may have been hand-edited since the last
    scrub.** `Store.get` validates but does not scrub on read (`store.py:405-411`); SessionStart's
    rescan runs only at session start (`remember.py:277-279`). A value planted in a rule file
    mid-session would be echoed into context or a deny reason. Nothing from tool input is persisted
    if the task is followed (only ids). Change: pass each outgoing context/deny string through
    `secrets.scrub(text, secrets.load_env_values(ctx.root))` once per answer (only when there is an
    answer, to keep the cost off the quiet path); extend the attack test to assert, with
    `assertNowhere`, that the planted value is absent from stdout and stderr as well as the state
    files.

11. **Expire hook-in error handling is unspecified.** "Call `expire.applies(rule, ctx)` if it can be
    imported" does not say what happens when the import raises something other than
    `ModuleNotFoundError`, or `applies` raises. Change: any exception from importing or calling
    means "applies" (show it), so an S5 bug cannot silence every scoped rule; import it the way
    `main._load` does (`main.py:94-100`).

12. **The e2e scenario is flaky in ways the task can fix.** (a) "Expect a rule with `scope.paths`
    covering `api/`" is undefined; define it as `glob_match(p, "api/app.py")` true and
    `glob_match(p, "web/index.html")` false for some `p`. (b) Haiku may save the rule without
    `--path` (the SessionStart protocol, `remember.py:51-56`, does not mention scope; only the skill
    does, `SKILL.md:21-22`); if so the run shows S1's behaviour, not S2's. The test should then fail
    with a clear message ("rule saved without a path scope"), and the audit says so; S2 does not edit
    the protocol. (c) Whether the transcript records PreToolUse `additionalContext` is NOT CHECKED;
    add a second signal: the session-2 state file's `shown` list holds the rule id, and session 3's
    does not. (d) "the e2e helper S1 added" may not exist as a reusable helper (see claim table);
    say "if S1 left a reusable helper in `tests/e2e/`, use it; otherwise write your own inside your
    file". Also say how the file imports `tests/support.py` from `tests/e2e/` (sys.path insert).

13. **Test time budget.** S1 was at about 12.5 s and must get under 10 s (`plan/s1/TASK.md:408-409`).
    The task lists about ten hook-contract behaviours; at one subprocess each, plus the no-git rerun,
    the S2 set alone can cost one to two seconds. Change: require handler tests in-process (call
    `scope.on_PreToolUse(payload, ctx)` with a small ctx object and a temp data dir), and keep at
    most three subprocess hook tests (read context once, first write denied then allowed, no data
    dir). Gate 1 should name S2's own share (for example under 1.5 s).

14. **`refused` is written but never read.** The task marks `refused` but no S2 behaviour depends on
    it. Change: say why it is kept (S4 counts refusals, or the audit), or drop it. Minor.

15. **Scope against owner decisions and job 3 (question 2).** The design matches the recorded
    decision (`plan/slices.md:12-15`, `86-90`): shown on read/search, refuse once on a write or
    command in scope when not shown, rule and why in every refusal. Keyword-on-prompt is within
    job 3 ("the task or moment it's meant for", README line 76). Nothing beyond job 3 apart from the
    two small S4 exports, which are cheap; keep them. No change.

16. **Lane collision with S3 (question 3).** File sets are disjoint (`plan/s2/TASK.md` Boundary vs
    `plan/s3/TASK.md:21-25`); state keys are disjoint (`shown`/`refused` vs `failed`/`fails_refused`).
    Both write `tests/e2e/`: if `tests/e2e/__init__.py` or a shared helper is missing, neither lane
    may create it, or the two branches collide. Change: one line in both tasks, "do not create any
    file in `tests/e2e/` other than your scenario file". Both read and write the same per-session
    state file concurrently (finding 7).

17. **Size (question 6).** About half a day is plausible but tight with the e2e runs and finding 1-4
    fixes. If it slips, cut in this order and keep the visible result (`api/` rule on Read, nothing
    in `web/`, first Write in `api/` refused once): the "exists under the root" Bash heuristic, the
    `{a,b}` alternatives, the extra read commands of finding 5 beyond `sed -n`, the S4 exports.
    Never cut finding 1 or 6.
