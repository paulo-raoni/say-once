# Critique of plan/s8/perf/TASK.md (S8 4a, lane "perf")

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read on main at
78cda12, read-only. Claims were checked by reading the code and by in-process probes. The probes ran
`main.dispatch` with `secrets._read_env_values` and `backstop._walk_project` wrapped to print their
callers, on a small scratch project with `CLAUDE_PLUGIN_DATA` set (as in Claude Code). The probe
files are deleted.

## Verdict: rework

The file:line anchors are all correct on 78cda12. The account of who triggers the env walk is
incomplete, though, and the gap breaks build item 1 inside the stated boundary. Also, the claim that
Stop catches what a narrowed PostToolUse misses is true only for strong hits. Two of the asked
tests contradict the task's own rules or cannot fail on main. Every fix is listed below. One of them
(finding 3) is a decision for the owner, not for the executor.

## Findings

1. **The env walk has more triggers than scope and expire, and one is outside the boundary.** With
   scope and expire both made lazy (simulated in a probe), the env walk still ran on every
   PreToolUse (Read and Bash), every UserPromptSubmit and every PostToolUse. The call path was
   `enforce.on_PreToolUse` (enforce.py:687) / `enforce.on_UserPromptSubmit` (enforce.py:617) /
   `enforce._count_written` (enforce.py:890) -> `_written_rules` (enforce.py:140) -> `written.load`
   (written.py:468) -> `written._refresh` -> `_scan(root, secrets.load_env_values(root))`
   (written.py:478). In a project with no instruction file, no ledger is kept (written.py:507-508,
   "a project with no instruction file keeps no ledger"). So the signature never matches and
   `_refresh` loads `.env` values on every call, even with no candidate file to read. The
   TypeScript clone is such a project unless it holds a CLAUDE.md. Second gap: `enforce.on_PreToolUse`
   calls `scope.field_scrubber(ctx)` unconditionally at enforce.py:695 whenever a data folder is
   set (enforce.py:109-110). `scope.on_UserPromptSubmit` does the same at scope.py:615, and the
   task names only expire for UserPromptSubmit. Today those calls are hidden by the per-process
   cache, but they walk as soon as scope's own call goes. As written, the "zero env walks" tests
   fail after the planned change.
   **Change:** rewrite the "What main does today" section with these triggers. Make
   `scope.field_scrubber` lazy: it returns a function that loads the values on its first call.
   That covers enforce.py:629/695/883/907/952 and scope.py:588/615 without touching enforce.py. Add
   `written.py` to Owns, limited to loading the values in `_refresh` (and `load` without a data
   folder, written.py:448) only when `_candidates(root)` is non-empty, or on the first line that
   needs them. State that a project with an instruction file still pays one env walk per hook
   whenever written's ledger is refreshed (signature change, `texts=True`, `force=True` at
   SessionStart). That cost is not removed by this lane.

2. **The Write/Edit description is wrong: PostToolUse Edit walks on every call today.**
   `backstop._after_tool` (backstop.py:558-564) evaluates
   `guard._is_instructions(real, ctx.root, guard._instruction_targets(ctx.root))` for any file
   whose name is not an instruction name. `_instruction_targets` (guard.py:151-158) runs
   `backstop.instruction_targets` -> `_walk_project` (backstop.py:165). The probe showed one
   backstop walk on PostToolUse Edit of `src/a.ts`. The same holds on PreToolUse Edit
   (guard.py:1187-1188) and on PreToolUse Bash when `could_write()` is true (guard `alias()`,
   guard.py:1018-1027 -> `targets()`). verify.md's 89 ms for PostToolUse Edit does not fit this.
   **Change:** correct the bullet ("after Write/Edit it walks once, through guard's target lookup,
   to find a hard-linked or symlinked instruction file; a second time when links > 1"). Say that
   guard's PreToolUse walks are out of scope (guard.py is not owned) and stay. Have the executor
   record the per-event walk counts on main from a dispatcher probe before trusting verify.md's
   attribution.

3. **Stop does not catch a skipped write that holds a weak hit; the output changes (owner
   decision).** `backstop.on_Stop` blocks only on `h.strong` (backstop.py:677). ADR 0011
   (docs/adr/0011-stop-backstop-once-per-turn.md:17-18) says "never for weak hits". PostToolUse
   today reports every new hit, weak kinds included (backstop.py:600-604: "secret assignment",
   "secret in prose", "a flag", "password-like string"). If the Bash filter skips the walk, a weak
   hit is not reported that turn. It is reported at the next walking PostToolUse of the session
   (`_new_hits` compares with the SessionStart baseline, backstop.py:588-593). If no such call
   comes, it is never reported: Stop's scan saves it into the book (backstop.py:675), and the next
   SessionStart treats it as already known (`previous = book.known()`, backstop.py:621, 646).
   Even strong hits change form: an `additionalContext` note right after the tool becomes a Stop
   `decision: block` at the end of the turn (one extra continuation). And if the write happens
   during a continuation (`stop_hook_active`, backstop.py:662), the hit waits a turn. So "Stop is
   the backstop of record ... still caught at the end of the turn" (TASK.md item 3) is false as
   stated.
   **Change:** state these output changes in the task. Bring the owner one line: "Skipping the
   check after read-only shell commands means a weak secret written by a command we misjudge is
   reported later or never; strong ones turn into an end-of-turn block. OK?" Until the owner
   answers, require the filter to err towards walking (finding 4).

4. **The Bash filter's word list and its tests contradict "when unsure, walk".** The task asks
   for zero walks on `npm test`, and at the same time for a walk on any command that "runs another
   interpreter or shell". `npm test` runs a package.json script through `sh`, which can write any
   file. So can `make`, `yarn`, `pytest`, `./script.sh`, `git checkout/restore/apply/stash pop`,
   `xargs`, `env`, `sudo`, `find -delete/-exec/-fprint`, `sed -i`, `perl -i`, `rm`, and any
   `$(...)`, backtick or `<(...)`. A list of "words that write" fails open on every word nobody
   listed. time-hooks.py also times `npm run build` (time-hooks.py:41), so classing npm as
   non-writing would flatter the after table.
   **Change:** make the filter an allow-list. Skip the walk only when every segment, including
   every inner command, starts with a known read-only program used read-only (ls, cat, head, tail,
   wc, grep/rg, pwd, which, file, stat, `git status|log|diff|show|branch` without write flags,
   `find` without action flags, `sed` without `-i`, `sort` without `-o`, echo/printf with no
   redirect), and every redirect goes to `/dev/null` or a file descriptor. Anything else walks.
   The filter must walk at least whenever `guard._Bash(...).could_write()` is true (guard.py:1010).
   Build it on guard's existing parser (`guard._Parsed`, `_Info`, `inner_commands`), imported and
   not edited. Do not add a new splitter: 4d exists to remove splitters (slices.md:83-84). Tests:
   zero walks for `ls -la`, `git status`, `grep -rn x src`, `cat a | wc -l`, `ls 2>/dev/null`. One
   walk for `npm test`, `make`, `./run.sh`, `git checkout -- CLAUDE.md`, `sed -i s/a/b/ CLAUDE.md`,
   `rm x`, `echo $(touch CLAUDE.md)`, plus the listed `echo x > CLAUDE.md`, `cp`, `ln -s`, `mv`,
   `python3 -c`, `bash -c` and `tee`. The same cases go through PostToolUseFailure.

5. **The union skip set also changes which instruction files are guarded, not only `.env`.** The
   backstop walk is also guard's instruction-file lookup (`instruction_targets`, backstop.py:161-166,
   used at guard.py:151-158). Adding `vendored`, `third_party`, `site-packages` and
   `bower_components` to it (secrets.py:227-228 vs backstop.py:23-24) means a CLAUDE.md or
   `.claude/rules` under those folders is no longer scanned by the backstop. Guard no longer sees
   it as a target either (hard links, symlinks, `alias()`). TASK.md calls the `.env` difference
   "the only allowed behaviour change". The env walk also stops reading `.env` under `.tox`,
   `.worktrees`, `dist`, `build` and `target`. Separately, a 5,000-folder cap on the env walk
   silently drops `.env` files past the cap, where today they are read and scrubbed.
   **Change:** list all three differences as allowed and owner-ordered, or bring the
   instruction-file one to the owner. The other choice is a shared set equal to today's
   `backstop.SKIP_DIRS` (instruction-file coverage unchanged; the env walk then starts reading
   `third_party`/`vendored`/`bower_components`/`site-packages` `.env` files, which means more
   redaction). Require both walks to prune in the same order (sorted, top-down) with the same cap,
   so they see exactly the same folders. Say whether the env walk at its cap stays silent; the
   backstop says so (`_cap_note`, backstop.py:511-517). Name where the set lives (secrets.py, which backstop
   already imports) and keep `backstop.SKIP_DIRS` as a name for it, since 4b moves it later
   (slices.md:79-80).

6. **Two asked tests cannot fail on main.** "PreToolUse with a matching rule ... one env walk, and
   the value is scrubbed" and "a write through a command the filter skips is still caught at Stop"
   both pass on main (one cached walk; Stop walks on every turn, backstop.py:669). The task says
   every new test is watched failing on main. **Change:** say which tests must fail on main (the
   zero-walk and `build/.env` tests) and which are guards. For the guards, require a written
   prediction and a mutation (C-27/C-29): for example, make the lazy loader return `[]` and watch
   the scrub test fail. Make the Stop test use a strong kind (a `.env` value or `sk-...`), since
   Stop ignores weak kinds. Add a weak-kind case that shows the documented later report (finding 3).

7. **The tests must run the way the hooks run, or they pass while the hook still walks.** If a
   test calls `scope.on_PreToolUse` alone, or runs without a data folder, enforce returns early
   (enforce.py:109-110, 681-682) and the zero-walk count is met while the real hook still walks
   (findings 1 and 2). **Change:** require every count test to go through `main.dispatch` with
   `CLAUDE_PLUGIN_DATA` set, in a project with no instruction file (the case that walks today),
   with a prompt that fires no cue (remember and enforce emit text on cues, and `build_output`
   then loads the values by design, main.py:131-135). A scrub test's rule must get its `.env`
   value after it is saved (write `.env` after `add`), because `add` scrubs rule fields on save
   (store.py:416).

8. **"No behaviour change" for lazy loading holds for emitted text; say why in the task.** Every
   string a hook emits passes `main.build_output`. It loads `secrets.output_env_values(root)`
   whenever any answer holds text (main.py:126-135) and scrubs every context, deny and block. So no
   module's text, rule-based or not, leaves the plugin without the env pass. Stderr carries only
   the module name and the exception type (main.py:60-61). The values are cached per process and
   cleared per dispatch (main.py:190, secrets.py:557-565), so loading later in the same hook gives
   the same values. No leak was found. **Change:** add this reasoning, and a test that
   `build_output` still scrubs a `.env` value in a non-rule answer, such as guard's deny on a Bash
   command that writes the value into CLAUDE.md, with zero rules.

9. **"Or the store" needs no backstop change; say so.** The backstop walk never looks at the
   store (`.say-once` is in `SKIP_DIRS`, backstop.py:23). The store is guarded before the call
   (guard.py:1185-1186, 1197-1198) and cleaned by `store.on_PostToolUse` -> `watch` on every
   PostToolUse (store.py:961-962). That lists `.say-once` only and does not walk the tree.
   **Change:** state that `store.watch` stays as is and why, and drop store.py from Owns unless
   finding 5's placement needs it.

10. **Measuring: sound and safe in 6 GB, with three gaps.** The hooks run one at a time and are
    small. The clone is about 70,000 files on disk, and page cache shows as "available" in
    `free -m`. **Changes:** (a) Peak RSS: run time-hooks under `/usr/bin/time -v` (present at
    /usr/bin/time); its "Maximum resident set size" is the largest waited child. Sample `free -m`
    in a background loop whose PID is recorded and stopped, and verify it is gone by its command
    line (C-23/C-24). (b) Name the "before" plugin path exactly: the main checkout's `solution/`
    at 78cda12, with `git -C <main> status --short solution` empty. The "after" path is the
    worktree's `solution/`. Pass `--plugin` both times, since the default is the script's own
    checkout (time-hooks.py:29). (c) The script's PostToolUse Bash row is `npm run build`, which
    must keep walking (finding 4). To show the filter, allow a scratch copy of time-hooks.py with
    one extra `git status` case, reported as a separate row; the original rows stay comparable.
    Also note that every baseline row is already under 200 ms (verify.md:194-203, worst
    SessionStart 191). The audit should report walk counts per event next to the times, because
    the time target alone does not show the fix.

11. **Gate wording.** `tests/README` does not exist. The no-git run is
    `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`, as in
    plan/s8/decisions/TASK.md:327. **Change:** write that command.

12. **Scope check.** Nothing beyond 4a is asked, apart from findings 4 and 5, which keep the work
    inside 4a's "one shared set" and "only when a command could have written". The boundary is
    not enough as written: it needs `written.py` (finding 1). It reads guard.py without editing it
    (findings 2 and 4). It does not need `store.py` (finding 9). The existing test
    `test_env_file_cap_and_vendored_folders` (tests/test_secrets_redteam.py:186-193) keeps passing
    under the union, since it uses `vendor/` and `node_modules/`. No existing test was found that
    puts an instruction file under the folders the union adds.
