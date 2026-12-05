# Audit: lane "cleanup" (branch refactor/plain-code)

Model: Sonnet 5.5 (claude-sonnet-5-5), run as the executor. Base: main at 8154acf (ext-retire
and readme-2 already landed). The task file is TASK.md with its Revision 1, which wins.

Where Revision 1 and the text above it disagree, I followed Revision 1. I found no conflict
between the task file and the repo's CLAUDE.md. One item is blocked by the task's own rule: the
Windows reparse-point code (see "Not done").

## Commits (in order)

1. `refactor(secrets)`: `.env` values read once per run (item 5).
2. `fix(output)`: every printed line scrubbed in one place each (item 1).
3. `fix(backstop)`: nothing above the project is recorded without a session baseline (item 3).
4. `docs(code)`: plan codes out of comments, comments that lied (items 7, 8), and `learn` out of
   `SAVE_WORDS` (item 6, first part).
5. `refactor(secrets)`: one `_name_parts`, no and/or precedence, `TEXT_TOOLS` check gone (items 11, 6).
6. `docs(code)`: dense regexes explained, `_PROSE` read by group name (item 10).
7. `docs(code)`: why each shell splitter differs (item 12).
8. `refactor(failures)`: scope's read-only git list is the only one (item 4, git lists).
9. `refactor(state)`: one `atomic_write` (item 4, atomic write).
10. `refactor(git)`: one git helper (item 2).

## Files changed, one by one (boundary)

Under `solution/lib/say_once/`: `backstop.py`, `enforce.py`, `expire.py`, `failures.py`,
`gitrun.py` (new), `guard.py`, `main.py`, `remember.py`, `scope.py`, `secrets.py`, `state.py`,
`store.py`, `tidy.py`. Nothing under `solution/bin/`. New tests: `tests/test_cleanup.py` only. No
other test file, SKILL.md, command or README changed (`git diff main...HEAD --stat` shows 14
files). The shared files the plan names (main.py, store.py, secrets.py, guard.py, state.py) are
called out here as touched.

## What changed in behaviour (items 1, 3, and the git environment)

**Item 5, `.env` memo.** `secrets.load_env_values(root)` caches per root; `clear_env_cache()` runs
at the start of every `main.dispatch` and `main.run_cli`, so `test_backstop`'s in-process `.env`
edits still pass. It returns a fresh list each time.

**Item 1, central scrub.**
- `main.build_output(event, answers, root=None)` scrubs each answer string (context, deny, block)
  before they are joined and before `_cap`. `dispatch` passes `ctx.root`. `.env` values are loaded
  only when some answer has text. The per-module scrubs stay.
- `remember.PROTOCOL` now reads "Never save a credential; save where it lives instead." The old
  colon made the scrubber read it as an assignment (the critique's finding 1). Test: SessionStart
  holds `PROTOCOL` verbatim, and every module-level string over 20 characters scrubs to itself.
- The CLI prints through one `remember.say(ctx, text)`, which scrubs with the project's `.env`
  values. `remember._say/_fail`, `enforce._say/_fail` and `tidy._say` became `remember.say` and
  `remember.fail`. `enforce` no longer imports `sys`.
- `tidy.Quoter` scrubs the whole line first, then cuts (the critique's tidy leak). The cut now
  happens on scrubbed text, so a cut can land inside the word `[secret]`; it never holds a value.
- The judge's A2 case is a test: a symlinked `.say-once`, a token-shaped `why`, SessionStart.
  The context holds the rule and neither the token nor its first 12 characters.
- Honest limit: the per-module scrubs already covered most CLI lines, so `say` is a second guard
  that nothing was known to leak through. `test_say_scrubs_what_it_prints` calls it directly.

**Item 3, backstop gap.** Without a `bs_base` (no SessionStart ran in the session):
- Bash and PostToolUse tree scans use mode `tree` with `above=False`: entries above the project
  that are in the book stay as they were, and none is added.
- The Edit/Write route to a file above the project is not scanned or recorded. The book is still
  saved, so it is marked as seen.
- **Stop does the same** (`on_Stop` walks above the project only with a baseline). The task named
  Bash and Edit/Write; Stop would otherwise record the same hits at the end of the session and
  undo the fix. I added it for that reason.
- Consequence, as the critique asked: after a mid-session turn-on, the next SessionStart reports
  every existing hit above the project once, `~/.claude/CLAUDE.md` included, where a first run
  used to baseline them silently. Then nothing more (same session, and a later session). The three
  tests in `NoBaseline` pin this with a project folder and a config folder both holding a token.
- Left out of scope, as the critique said: the "no data folder" gap from the same hardening row.
- I made `_inside(path, root)` out of the three copies of "path is the root or under it".

**Item 2, git helper.** New `gitrun.run(root, args, timeout, input_text=None, confined=False)`
returns `(returncode, stdout)` or None.
- Every call sets `GIT_OPTIONAL_LOCKS=0`. Before, only expire did.
- Callers keep their own timeout: `remember.GIT_TIMEOUT = 5`, `enforce.GIT_TIMEOUT = 3`, and
  expire's budget logic stays in expire (`min(GIT_TIMEOUT, remaining)`). I added a comment that
  expire's `GIT_TIMEOUT = 3.0` is always cut by the 2 s budget; no value changed.
- Search behaviour is kept: `confined=True` (expire only) keeps the ceiling, no-prompt and
  dropped `GIT_DIR` variables. remember and enforce still find a repository above the project.
  Test: a project inside a repository, unconfined call succeeds, confined call does not.
- Two small differences for remember and enforce: git now runs with `cwd=root` instead of
  `-C root` (the same), and stdin is `/dev/null` instead of inherited. I named them; neither
  can change an answer from `rev-parse`, `config` or `ls-files`.
- `expire.py` keeps `import subprocess` (marked noqa): `tests/test_expire.py:192` patches
  `expire.subprocess.run`, and I may not edit that test. The calls themselves are in `gitrun`.

## Refactor: what was done

- **Item 7, lying comments.** Fixed: `is_save_command` (now `add|why|strike|forget`),
  `store.watch` (the stamp holds ctime as well), the two `_applies` docstrings. They disagreed:
  scope's treats any failure as "applies", failures' tolerates only a missing module and lets
  any other error propagate (the dispatcher then skips failures). I kept each behaviour and now
  say so in each docstring. Not merged (see below).
- **Item 8, plan codes.** Removed "Job N", "S2..S5", "Revision N", "critique finding 8", "owner's
  decision", "the slice plan", "the S4 lane". Grep after, over `solution/lib` and `solution/bin`
  for `\bS[0-9]|Job [0-9]|\bR[0-9]|[Rr]evision|critique|slice|lane|finding|owner`: only
  `tidy.py:196`, a section title "findings" that means tidy's findings.
- **Item 11.** `_name_parts(name)` replaces four copies in `secrets.py`. The `and/or` in
  `_only_weak_name` is an `if` plus a return; the `or ... and` in `_is_password_token` has
  explicit parentheses. Same truth tables.
- **Item 6, dead code, with proof.**
  - `learn`: `grep -rn learn solution` finds no command, hook, skill or test using it as a
    command word. Removing it changes `is_save_command("say-once learn ...")` to False; the
    command does not exist, so this is unreachable in practice.
  - `TEXT_TOOLS`: was the same tuple as `FILE_TOOLS` (`guard.py:9-10`), so
    `tool in TEXT_TOOLS` was always true inside `if tool in FILE_TOOLS`. Removed the name and the
    check. `grep -rn TEXT_TOOLS solution tests` is empty now. `FILE_TOOLS` stays (used by
    backstop).
- **Item 10.** One comment with an example on each of `_STORE_ONE_LINER`, `_ONE_LINER`,
  `_ENV_REF`, `_VERSION`, `_CUES` (enforce's, "you did it again") and `_PROSE`. `_PROSE` has
  named groups (`long`, `between`, `short`, `none`, `sep`, `connect`, `value`) and the code reads
  them by name. Not merged, no `re.VERBOSE`. `remember._CUES` does not exist; the regexes there
  are `_WEAK_CUES`/`_STRONG_CUES`, which already carry comments.
- **Item 12, shell splitters.** Five splitters, listed here with how they differ; each now has a
  comment saying why (`enforce._segments` and `enforce.cli_calls` borrow two of them):
  1. `guard._SEGMENT_SPLIT`: regex on `&&`, `||`, `|`, `;`, `&`, newline; ignores quotes, so it
     over-splits. Used to look for writes to the store, where a wrong split only refuses more.
  2. `guard._quote_aware_segments`: a loop that respects quotes and escapes; `;`, `&`, `|`,
     newline. Decides where a script one-liner's code ends.
  3. `remember._split_segments`: regex on `&&`, `||`, `;`, `|`, newline; a lone `&` does not cut,
     quotes are ignored. Finds a `say-once` call; enforce's `cli_calls` uses it.
  4. `scope.split_segments`: shlex tokens with punctuation, drops heredoc bodies and `#`
     comments, separators `&& || ; | & |& ;; ( )`; falls back to whitespace on a quote error.
     Used by scope and by enforce's `_segments`.
  5. `failures.segments`: shlex with `;&|<>` and newline; drops redirects and everything after a
     heredoc; returns None when it cannot split; parentheses do not separate.
  Not merged: it would change behaviour.
- **Item 4, only the safe sub-items.**
  - One git read-only list: `failures` uses `scope.GIT_READS` (`failures` now imports `scope`; no
    cycle, scope imports neither failures nor expire at import time).
  - One `say`/`fail` (above).
  - One `state.atomic_write(path, text)`, used at all five places (store x3, state, backstop).
    Kept: the `.tmp-*.json` name the store watcher deletes, `mkstemp`'s 0600 mode, and each
    caller's own `makedirs`. Tests: content, mode 0600, no leftover, temp removed on a failed
    rename with the old file kept.

## Not done, and why

- **Windows reparse-point code (item 6).** Blocked by the task's own rule. `store._REPARSE_POINT`,
  the `st_file_attributes` check in `_is_link`, and the `rmdir` fallback in `_remove_link` cannot
  run on macOS or Linux, but `tests/test_store_redteam.py` pins them
  (`test_a_reparse_point_counts_as_a_link`, `test_folder_link_fallback_for_windows`), and no test
  file but `test_cleanup.py` may change. Left as it was. To remove it, the owner must allow
  those two tests to go.
- `REFUSED` in scope: kept (it is read), as Revision 1 says. Only its comment was fixed.
- `_who`, `_applies` import, merged command lists, merged one-liner regexes, item 9 (named
  numbers): dropped by Revision 1.
- `WRITE_TOOLS` is still defined in `enforce.py` and `scope.py` (and `FILE_TOOLS` in guard):
  Revision 1's item 4 list does not include it. `_scrubbed`/`_answer` copies and store's two
  system-field mechanisms: not touched (cut order).
- Splitting long functions: not done.
- For hardening, not this lane (from the task): `_ONE_LINER` misses `/usr/bin/python3 -c` naming
  CLAUDE.md; `remember.py` hard-codes other modules' state keys (`COMPACT_RESETS`); store.py has
  two system-field mechanisms.

## Gates

1. **Suite before and after.** Before (main): 524 tests, OK. After: 541 tests, OK. I compared
   `-v` output of the whole suite: the sorted lists differ only by 17 new tests, all `ok`.
   Timing, median of three runs: main 17.52 s; branch without the new tests 17.60 s (+0.5%, within
   5%); branch with the new tests 18.93 s (+8%). The extra 1.4 s is the 17 new tests, several of
   which run the real command. The lane's code is not slower.
2. **No-git run** (`SAY_ONCE_TEST_NO_GIT=1`): 541 tests, OK, 32 skipped (main: 31 skipped; the
   extra skip is my git-repository test).
3. **`tests/run-py39`** (Docker, python:3.9-slim): 541 tests, OK, 34 skipped.
4. **`claude plugin validate solution`**: passed, with the one warning that the `bin/` folder is
   refused by claude.ai (it was there before this lane).
5. **`./check`**: all good.
6. **Secret search** over `git diff main...HEAD` (token shapes, PEM headers, URL credentials): no
   hit. All secret-shaped test values are built at runtime.
7. **Mutation, item 1, prediction written first.**
   - Prediction: if `build_output` stops scrubbing (`text_of` returns the stripped text), exactly
     four new tests fail: the symlink A2 case, the `.env` case, the deny/block case and the cut
     case. The protocol test, the module-strings test, the tidy tests and the CLI test stay green.
     The 524 old tests stay green, because the per-module scrubs remain.
   - Result: exactly those four failed; 533 ran; nothing else. Reverted.
   - Two more mutations: tidy cutting before scrubbing failed exactly the two tidy tests;
     `remember.say` writing unscrubbed text failed exactly `test_say_scrubs_what_it_prints`.
   - **Item 3 mutation:** `_has_baseline` forced to True. Prediction: the three `NoBaseline`
     tests fail and nothing else. Result: exactly those three. Reverted.
   - Each mutation was reverted by copying the saved file back; `git status` and the next full
     run (OK) show nothing of it remains.
8. **Red-team suites, `-v`, main vs branch** (`test_secrets_redteam` 23, `test_store_redteam` 42,
   `test_backstop` 35 lines): the sorted lists are identical.
9. **Full suite on the tree merged with main**, in a throwaway detached worktree (main had not
   moved, so the merge was a no-op): 541 tests, OK. Both throwaway worktrees (one for main's
   baseline, one for this merge) were removed; `git worktree list` shows only the two real ones.
10. **Diff stat** (`git diff main...HEAD`): 14 files, 567 insertions, 246 deletions. Without
    `tests/test_cleanup.py` (237 lines added): 330 added, 246 removed in `solution/`.

## What only the owner can confirm

- That the one-time report after a mid-session turn-on (old secrets above the project, once) is
  the wanted trade. It is a visible change.
- Whether the two Windows tests may go so the reparse-point code can be removed.
- README line 134 ("every line the plugin prints goes through the scrubber") is now true for hook
  output and for the CLI's `say`; I did not touch the README (readme lane).

## Left behind

Nothing running. Scratch files in
`/tmp/claude-1000/s/822785692779/scratchpad/cleanup-exec/` (backups and test-name lists) are
mine; they are removed at the end of this run.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a context that did not write this lane. Read: TASK.md with
Revision 1, the critique, the judge's read, this audit, and `git diff main...HEAD` in full.

**Verdict: rework.** One finding meets the verdict rule: the central scrub (item 1) now redacts
text the plugin must show whenever a project's `.env` holds a common word as a secret value. Every
other check passed. The fault is in the task as much as in the code: Revision 1 asked for exactly
this scrub, and its test of "strings scrub to themselves" uses no `.env` at all.

### Findings

1. **Rework: the central scrub redacts the plugin's own words.** `.env` values of 4 or more
   characters are matched as plain substrings, and `build_output` and `remember.say` now run that
   match over fixed text too, which main never did. A hook-level probe ran the same calls on main
   and on the branch, with a one-line `.env` each time:
   - `JWT_SECRET=secret`, a common development default:
     - the UserPromptSubmit nudge says "Never put a [secret] value in it";
     - the backstop says "replacing it with where the [secret] lives";
     - the guard's refusal says "this would put a [secret]";
     - the CLI says "[secret]s removed before saving".

     The first was also seen live. Main shows all four unredacted.
   - `DB_PASS=pass`: the SessionStart protocol says "[secret] `--path`, `--command` or
     `--keyword`".
   - A value of `once`: every `say-once ...` command shown to Claude becomes
     `say-[secret] ...`, including `/say-once:unblock <id>` and the `say-once add` instruction.
   - A value of `rule`: "This [secret] is global", and tidy says "repeats [secret] <id>".

   Rule ids, paths, commands and the "Run ... instead" lines read correctly in every probe. With
   no `.env`, the only change from main is the protocol's ";".

   A possible repair, for the task's author to choose: in `build_output` and `say`, leave out of
   the `.env` match any value that occurs inside one of the plugin's own module-level strings.
   Rule content is already scrubbed with those values when it is saved, and the per-module scrubs
   stay. Also add a test that runs `test_every_module_level_string_scrubs_to_itself` with a
   `.env` of common values.
2. **Minor: a new comment is not quite true.** `expire.py:30` says "all the git calls of one hook
   share GIT_BUDGET". `_git_alone` (the history call, `HISTORY_TIMEOUT`) does not; the comment on
   the next lines says so. It should read "the budgeted git calls".
3. **Behaviour preserved: everything else.**
   - Sorted `-v` results of the whole suite: main has 524; the branch has the same 524 plus 17 new,
     all ok. All three runs on each side are identical.
   - `remember.say`/`fail`: the exit codes, the stderr for errors and the stdout for answers are
     unchanged. `Parser.error` still never echoes a value.
   - `state.atomic_write`:
     - the `.tmp-*.json` name and mode 0600 are kept;
     - the temp file is in the same folder at all five sites (`_write_raw` is only called on
       paths in `self.dir`);
     - the bytes are the same: `json.dump` vs `json.dumps`, and the newline is kept or absent as
       before.
   - `gitrun.run`:
     - `cwd` instead of `-C` and `/dev/null` stdin cannot change an answer;
     - expire keeps its confinement and its budget;
     - patching `expire.subprocess.run` still reaches gitrun, because it is the same module
       object.
   - `scope.GIT_READS` equals the removed `_READ_ONLY_GIT`.
   - `_name_parts`, `_only_weak_name` and `_is_password_token` keep their truth tables (checked by
     hand).
   - `_PROSE` keeps its group numbers.
4. **Item 5 holds.** `.env` is read once per file per hook run. On a project with two `.env`
   files there were 2 opens on the branch, against 6 on main, for both SessionStart and a reporting
   PostToolUse.
   - Hook time on a 20,002-file project (subprocess, median of 9, branch vs main):
     - PostToolUse Bash: 0.089 s vs 0.090 s;
     - with a backstop report: 0.096-0.098 s on both.
5. **Item 3 holds.** A hook-level probe, main against branch:
   - **Mid-session turn-on**, with an Edit and then a Bash write above the project:
     - nothing is said, and Stop never blocks;
     - the next SessionStart reports it once (main said nothing);
     - SessionStart and Stop in later sessions say nothing.
   - **Normal sessions:** a write above the project made after SessionStart is still reported by
     PostToolUse and blocked once by Stop, both through Edit and through Bash.
   - **Above the project with no PostToolUse at all:** Stop still blocks.
   - **An Edit inside the project with no baseline** behaves as on main.
6. **Comments are true.** I ran each new regex example through its regex: `_STORE_ONE_LINER`,
   `_ONE_LINER`, `_ENV_REF`, `_VERSION`, `_CUES` and `_PROSE` (named groups), and all match as
   their comments say. Checked the same way:
   - the docstring examples of `_name_parts`;
   - the five splitter comments;
   - the `REFUSED` comment;
   - both `_applies` docstrings.

   Plan codes are gone. Overall the code is plainer for a judge.
7. **Mutation (mine).** I deleted `secrets.clear_env_cache()` in `main.dispatch`.
   - Prediction, written first: only `test_backstop ...test_value_added_to_env_after_it_was_written`
     fails.
   - Result: exactly that one failed (541 ran).
   - I reverted it by copying the file back; `git diff` is empty.
8. **Gates.**
   - Suite: OK on both sides.
     - Main: median 17.71 s.
     - Branch: median 18.84 s with the 17 new tests (+6%), and 17.52 s without them (-1%).
   - No-git run: 541, OK, 32 skipped.
   - `tests/run-py39`: 541, OK, 34 skipped.
   - `claude plugin validate solution`: passed, with the known warning.
   - `./check`: all good.
   - Secret search over the added lines: no hit.
   - Merge: main is still 8154acf and an ancestor of the branch, so the merged tree is the
     branch's tree.
9. **Live** (Sonnet, a throwaway project under /tmp, try-plugin's flags, `claudeMdExcludes` for
   `~/.claude/CLAUDE.md`):
   - the scoped rule was saved;
   - a new session recalled it (`say-once list`);
   - `npm test` was refused with the rule, its reason, its author and its id, all readable;
   - the only redaction seen was finding 1's "Never put a [secret] value in it", caused by the
     project's `JWT_SECRET=secret`.

   Afterwards I removed the project, its transcript folder and its data folder, and no `claude -p`
   is running.

## Fix round (Revision 2)

Model: Sonnet 5.5 (claude-sonnet-5-5).

**Finding 1, the central pass redacted the plugin's own words.** Fixed in `secrets.py`,
`main.py`, `remember.py`.
- `secrets.output_env_values(root)` is the `.env` list for the central pass only (`build_output`
  and `remember.say`). It leaves out any value that occurs, case-insensitively, inside the
  plugin's own text. `secrets.own_text()` builds that text once per process (again only if more
  plugin modules were loaded): every string held by a module-level value of any loaded
  `say_once.*` module, including tuples, dict keys (command names), and the string constants
  inside functions and classes. That covers templates written inside functions, such as the
  backstop and guard messages, and option names such as `--path`. The two caches that hold `.env`
  values (`_ENV_CACHE`, `_OWN_TEXT`) are skipped, or every value would count as "own".
- Known secret shapes, encodings and the other checks are unchanged in the central pass. The
  save-time scrub uses every `.env` value. **Correction (second fix round):** the per-module scrubs
  did not all use every value. The SessionStart recall had no `.env` scrub of its own, so the
  central pass was its only guard; Fix round 2 below adds one.
- Tests (class `OwnWordsSurvive`, with a `.env` of `secret pass once rule test password admin
  changeme path block`, plus `JWT_SECRET=secret` and `DB_PASS=pass`): every module-level string
  over 20 characters comes through `build_output` and `say` unchanged; the review's examples
  (nudge, backstop, guard, CLI, protocol, `say-once` commands, "This rule is global", tidy's
  "repeats rule") come through; a template written inside a function (the backstop message)
  comes through; a token-shaped and a random `.env` value are still redacted; the judge's
  symlink case still redacts the token and keeps `say-once add` intact.
- Mutation, prediction first: return every `.env` value (no filtering). Predicted: the three
  tests about the plugin's words fail, the token/random test and all old tests stay green.
  Result: those three failed, and also the symlink test, which I had not counted: it asserts
  that `say-once add` is intact in the same output, so it fails when `once` redacts it. That is
  right, not a coupling. Nothing else failed. Reverted by copying the file back; `git diff
  --stat` shows only the intended files.

**Finding 2.** `expire.py` comment now reads "the budgeted git calls of one hook share
GIT_BUDGET; the history read has its own timeout (HISTORY_TIMEOUT)".

**Gates, again.** Suite 546 tests OK (524 old plus 22 new). Timing, median of three: 17.56 s
without the new tests (main 17.52 s, +0.2%); 19.24 s with them. No-git run OK, 32 skipped.
`tests/run-py39` OK, 34 skipped. `./check` all good, `claude plugin validate` passes. Secret
search over the new lines: none.

One limit to know: a real secret whose value is also a word in the plugin's text (for example
`changeme` if some sentence held it) is no longer redacted by the central pass. It is still
redacted at save time and by the per-module scrubs.

## Landing review, fix round

Reviewer: Opus 5.5 (claude-opus-5-5). Read: Revision 2, the fix-round audit, and commit 7ac0079.

**Verdict: rework.** The plugin's own words are safe now. But the excluded set is wider than the
plugin's words, and that reopens the judge's A2 path for some real `.env` values. A second
redaction of a rule's reason, which I missed in the first review, is still there.

### Findings

1. **Rework: a secret path is reopened.** `own_text()` collects every string constant, docstrings
   and regex sources included, not only text the plugin prints. A `.env` value found anywhere in
   that text skips the central pass. Among 44 common development passwords, 13 escape it: `postgres`,
   `abc123`, `master`, `admin`, `root`, `test`, `password`, `secret`, `default`, `example`, `local`,
   `prod` and `pass`. Some come only from docstrings, such as `0003-use-postgres-for-storage` and
   `r…-abc123`.
   - Repro, hook level: `.env` holds `DB_PASSWORD=postgres`, the store is symlinked as in the
     judge's case, and the rule's text and why are edited by hand to hold the value. SessionStart
     then prints "login uses postgres on staging" in clear.
   - The branch before this fix redacted it, and so does the fix round for a value such as
     `Plum2Tree42x`. Main leaked it too, so this is the lane's guarantee falling short, not a
     regression from main.
   - The fix-round audit says "the per-module scrubs still use every value". That is not true for
     the SessionStart recall (`remember.py` around 385-388), which has no per-module `.env` scrub:
     there, the central pass was the only guard.
   - Repair: scrub the recalled rule fields with every `.env` value in that module. The same may
     apply to the other places that print rule text: `enforce.py` 436 and 516, `expire.py` 962.
     Also narrow `own_text` to strings that can be printed, leaving out docstrings and regex
     sources.
2. **Rework: the central pass hides a rule's reason.** I missed this in the first review. When a
   rule's text names a token, password or secret, the prose rule reads the composed line
   "<text> (why: <reason>" as "token ...: value" and redacts the first word of the reason.
   - At SessionStart on the branch, both before and after the fix: "Rotate the API token every
     month (why: [secret] policy requires it". Also "Never log the password field (why: [secret]
     audit found it" and "Use the staging secret from Vault (why: [secret] copies drift".
   - Main's SessionStart shows all three intact. Main's `say-once list` already had the same
     fault, since it scrubbed the composed line per module.
   - Repair: scrub each field (text, why) on its own before composing the line, as the store does
     when it saves, and stop scrubbing the composed recall line as prose.
3. **Fixed: the plugin's own words.** A probe compared main and the branch, through hooks and the
   CLI, for each of these `.env` files:
   - `JWT_SECRET=secret`, `DB_PASS=pass`, `once`, `rule`, `test`, `admin` and `password`.

   The output is identical to main's apart from the protocol's ";" and finding 2. That covers the
   nudge, the backstop, the guard's refusal, the CLI lines, the `say-once` and
   `/say-once:unblock` commands, "This rule is global" and tidy.
4. **Measured: which values escape the central pass.**

   | Values tested | Escape |
   |---|---|
   | Random 8-40 characters, letters and digits (20,000) | 0 |
   | Random 8-40 characters, with punctuation (20,000) | 0 |
   | Hex, 8-16 characters | 0 |
   | Digits, 4-8 | 0 |
   | Word plus digits, such as `summer2024` (104) | 0 |
   | The red team's 59 values (`support.tokens`, phrasing, verbs, glued keys) | 0 |
   | Hex, 4-7 characters | 2 of 20,000 (`ebab`, from "kebab") |
   | Common words | 13 of 44 (finding 1) |

   Where the escaping values reach output, I checked them through the CLI `list`, the scope
   refusal, tidy, the backstop and the prompt nudge: all redacted. The SessionStart recall is
   not.
5. **Cheap.** `own_text()` takes 2.0 ms to build once per process and 0.006 ms after that.
   Medians of 11 runs, branch against main:
   - SessionStart 93.1 ms against 91.9 ms;
   - UserPromptSubmit 84.3 ms against 83.0 ms;
   - PostToolUse 80.5 ms against 80.3 ms.
6. **Red-team `-v`, main against the branch.** `test_secrets_redteam`, `test_store_redteam` and
   `test_backstop`: 100 results on each side, OK, and the sorted lists are identical.
7. **Mutation (mine).** I deleted the `__code__` branch of `secrets._strings_in`, which collects
   the strings inside functions.
   - Prediction, written first: no test fails, because every word in `COMMON_ENV` also occurs in a
     module-level string.
   - Result: 546 ran, OK, as predicted. Hook probes for `secret`, `once`, `rule`, `pass`, `lives`
     and `finish` were also unchanged.
   - So no test exercises that branch, including `test_function_local_templates_survive`, which
     is named for it. This is a minor test gap.
   - I reverted it by copying the file back; `git diff` is empty.
8. **Gates.**
   - Suite: 546 tests, OK, three runs each, with stable results. Main has 524; the branch has the
     same 524 plus 22 new, all ok.
   - Medians: main 17.37 s; branch 19.27 s with the new tests, and 17.54 s without them (+1%).
   - The no-git run: OK, 32 skipped.
   - `tests/run-py39`: 546 tests, OK, 34 skipped.
   - `claude plugin validate solution`: passed. `./check`: all good.
   - Secret search over `main...HEAD`: no hit.
   - Main is still 8154acf and an ancestor of the branch, so the merged tree is the branch's tree.

## Fix round 2 (Revision 3)

Model: Sonnet 5.5 (claude-sonnet-5-5).

**1. Rule fields are scrubbed with every `.env` value where they are printed.** Places, one by one:
- `remember.on_SessionStart` recall: **changed.** Each recalled rule's text, why and said-by name
  go through `_scrubbed_rule(rule, env)` (every `.env` value, field by field).
- `remember.cmd_list` and the overlap list in `cmd_add`: **changed** the same way; they scrubbed
  the composed line before.
- `enforce.py` (the candidate line in `_cue_line`, and the strike line): **confirmed.** Both go
  out through `enforce._answer`, whose `_scrubbed` uses every `.env` value. They print the rule's
  text only, not its reason.
- `expire.py` (the "if ... no longer applies" nudge): **confirmed.** It goes out through
  `expire._answer`, which scrubs with every value.
- `scope.py` (the reminder, which does print "(why: ...)") and `failures.py`: not changed. They
  scrub the composed line with every value in their own `_answer`/`_scrubbed`, as on main. The
  prose problem of finding 2 may also touch scope's reminder; I did not change it (not asked), so
  it is a candidate for hardening.
- Test: `.env` with `DB_PASSWORD=postgres`, a symlinked store, a hand-edited rule holding it:
  SessionStart and `list` show no `postgres`. A second value, `master`, is one of the plugin's own
  words, so only the recall's own scrub can catch it.

**2. The plugin's own words are narrowed to what it can print.** `secrets.own_text()` now reads
the loaded modules at run time (1.4 ms, not the 55 ms an `ast` parse of all sources took, which I
tried first and dropped): module-level strings and the string constants inside functions and
classes. Left out: docstrings (module and function), any string that a compiled pattern of the
module holds, any string that reads like a regex (backslash, `(?`, `[^`, a range, leading `^`,
trailing `$`), and tuples, lists and dicts of words. The `.env` read of `output_env_values` is
skipped when every value is longer than 24 characters. `postgres`, `abc123`, `admin`, `root`,
`local`, `prod` and `changeme` are no longer in the excluded set; `secret`, `once`, `rule`,
`pass`, `test`, `password`, `path`, `block` still are (they occur in printed sentences).
- Tests: `postgres` and `abc123` are not in the text and stay in `output_env_values`; a probe
  module written to a temp file, with a docstring, a function docstring and a template only inside
  a function, shows the template counts and the docstrings do not.
- Mutation (prediction: removing the inside-function branch fails the probe test, and nothing
  else of the new tests): result, the probe test failed and so did
  `test_every_module_string_survives_build_output_and_say`, because some function-local templates
  contain words of the test `.env`; that is a correct second failure. Reverted.

**3. Text and reason are scrubbed apart, and the composed line is not read as prose.** `say(ctx,
text, fields_scrubbed=True)` and an answer key `"fields_scrubbed": True` (set by the SessionStart
recall) tell the central pass to skip the prose rule for that answer only: `secrets.scrub` got a
`use_prose` switch. Every other check (`.env` values, token shapes, assignments, entropy) still
applies to those lines. Test: "Rotate the API token every month" / "policy requires it", "Never
log the password field" / "audit found it", "Use the staging secret from Vault" / "copies drift":
the reason is intact in SessionStart and in `say-once list`.
- Mutation (prediction: setting `fields_scrubbed` False fails the reason test for all three
  cases, and nothing else): result, exactly those three subtests. Reverted.
- Mutation on item 1 (prediction: recall without field scrub fails only the postgres/master
  test): result, exactly that test. Reverted.

**4. The audit's sentence** "the per-module scrubs still use every `.env` value" is corrected
above, in the Fix round section.

**Gates.** Suite 550 tests OK (524 old plus 26 new). Timing, median of three: 17.41 s without the
new tests against 17.33 s for main (+0.5%). No-git run OK, 32 skipped. `tests/run-py39` OK, 34
skipped. `./check` all good; `claude plugin validate` passes. Secret search over the new lines:
none. Red-team `-v` against main: `test_secrets_redteam` (23), `test_store_redteam` (42) and
`test_backstop` (35) identical sorted lists. The throwaway worktree for main was removed;
`git worktree list` shows main and cleanup only.

## Landing review, fix round 2

Reviewer: Opus 5.5 (claude-opus-5-5). Read: Revision 3, the "Fix round 2" section, and commit
9aa7dd0.

**Verdict: rework.** It is one narrow finding, and the fix is small. Everything else in this round
holds, and it is better than main in several places.

### Findings

1. **Rework: the no-prose switch covers text that was not scrubbed field by field.**
   `remember.on_SessionStart` sets `"fields_scrubbed": True` on its whole answer. That answer also
   holds the line "say-once skipped rule files it could not read: <names>", and those names are
   raw file names from `.say-once/rules` that nothing scrubs.
   - Repro, hook level: a file named `the staging password is <value>.json` in `.say-once/rules`.
     SessionStart prints the value in clear.
   - The previous round (7ac0079) redacted it, through the central prose rule. Main leaked it too,
     so this is a path left open, not a regression from main. It is narrow: it needs a hand-made
     file name.
   - Repair: return the recall as its own answer with `fields_scrubbed`, and keep the rest of
     SessionStart's text under the full central pass. Or scrub the skipped names in the module.
     Add a test that fails before the fix.
2. **Holds: the postgres repro and the 44 common passwords.**
   - 7 of the 44 still skip the central pass: `master`, `test`, `example`, `secret`, `password`,
     `pass` and `default`. Each is now a printable plugin word (for example "init.defaultbranch,
     main, master" or "pass --command or --path"), not a docstring or a regex.
   - For each of the 44, I planted the value in a hand-edited rule's text and reason. None reached
     output at any of these places:
     - the SessionStart recall, through a plain store and through the judge's symlinked store;
     - `say-once list` and the overlap list in `cmd_add`;
     - scope's reminder;
     - enforce's cue line and its strike line;
     - tidy;
     - expire, which has its own per-module scrub with every value.
   - A control run with the value not in `.env` showed the value at all 8 places, so the probe
     has teeth.
   - Main and 7ac0079 leaked `postgres`, `secret` and `pass` in the symlinked recall; this round
     does not.
3. **Holds: the field scrub catches prose.** A hand-edited rule with "the staging password is
   <v1>" in its text, "the db pass is <v2>" in its reason and "pw=<v3>" as its name is redacted
   in all three fields at SessionStart. Main leaked all three.
4. **Holds: `own_text` is neither too broad nor too narrow.** I reran the round-one probe against
   main with 18 `.env` files: `secret`, `pass`, `once`, `rule`, `test`, `admin`, `password`,
   `lives`, `finish`, `block`, `changeme`, `person`, `strike`, `forget`, `global`, `instead`, a
   control, and `path`. For `path`, `add` fails the same way on both sides, so the probe stopped
   early.
   - The only differences from main are the protocol's ";" and lines where the branch is better.
     A rule about a token now keeps its reason in `say-once list` ("why: security policy..."
     where main printed "[secret] policy"). With `DB_PASSWORD=person`, main redacted "the person"
     in every list line; the branch does not.
   - No plugin word or command is redacted.
5. **Not a regression: scope's reminder.** Its "(why: ...)" redacts the reason in the same way.
   "Rotate the deploy token before npm publish (why: [secret] policy requires it" prints on main,
   on 7ac0079 and on this branch alike, because scope scrubs the composed line in its own module.
   This was already so on main, so it can stay a hardening item, as the executor left it.
6. **Mutation (mine).** I made `_scrubbed_rule` scrub only `text` and `why`, dropping
   `said_by_name`.
   - Prediction, written first:
     - the suite stays green;
     - a name shaped as prose ("my password is <v>") leaks at SessionStart;
     - a name shaped as an assignment ("pw=<v>") does not.
   - Result: exactly that. 550 ran, OK; the prose-shaped name leaked; the assignment did not.
   - I reverted it by copying the file back; `git diff` is empty, and the same probe is clean
     again.
   - Finding: no test covers `said_by_name` in the recall. That is a test gap; the code is right.
7. **Gates.**
   - Suite: 550 tests, OK, three runs each, with stable results. Main has 524; the branch has the
     same 524 plus 26 new, all ok.
   - Medians: main 17.42 s; branch 20.40 s with the new tests, and 17.47 s without them (+0.3%).
   - Red-team `-v` (`test_secrets_redteam`, `test_store_redteam`, `test_backstop`): 100 results
     on each side, OK, and the sorted lists are identical.
   - The no-git run: OK, 32 skipped.
   - `tests/run-py39`: 550 tests, OK, 34 skipped.
   - `claude plugin validate solution`: passed. `./check`: all good.
   - Secret search over `main...HEAD`: no hit.
   - Main is still 8154acf and an ancestor of the branch, so the merged tree is the branch's tree.

## Fix round 3 (Revision 4)

Model: Sonnet 5.5. Two items, one commit.
- **Skipped rule-file names:** `remember.on_SessionStart` now scrubs the skipped names itself,
  with every `.env` value and the prose rule, before it puts them in the answer that is marked
  "fields scrubbed". Test: a file named `the staging password is <value>.json` in
  `.say-once/rules` prints no value. Mutation (prediction: only that test fails): exactly that.
- **Test gap:** a new test sets an author name written as a sentence ("the password is <value>")
  on a symlinked store, where the re-scan is skipped, and checks the recall redacts it.
  Mutation (prediction: dropping `said_by_name` from `_scrubbed_rule` fails only that test):
  exactly that. Without the symlink the test did not fail, because the re-scan had already
  scrubbed the file; I added the symlink for that reason.
- Both mutations reverted by copying the file back; `git diff --stat` shows only the two intended
  files.
- Gates: suite 552 tests OK; 17.51 s median without the new tests (main 17.4 s); no-git run OK;
  `tests/run-py39` OK; `./check` all good; secret search none. The three red-team files pass;
  I did not re-diff their `-v` lists against main this round, since only
  `remember.on_SessionStart` changed.

## Landing review, fix round 3

Reviewer: Opus 5.5 (claude-opus-5-5). Read: Revision 4, the "Fix round 3" section, and commit
a4d9d5a.

**Verdict: land.** No finding meets the rework rule.

### Findings

1. **Fixed: rule-file names.** A hook-level probe compared the branch with main for skipped
   rule-file names in `.say-once/rules`. None prints a value on the branch:
   - a prose name, `the staging password is <v>.json`;
   - a name that is a whole token (`<github token>.json`) or holds one (`deploy-<token>-notes.json`);
   - a name that is a random `.env` value;
   - two names holding `.env` values that are also plugin words, `postgres` and `master`.

   Main leaked all six. Entries that are not `.json`, and dot entries, are never listed: `files()`
   reads only non-dot `.json` names, so they print nothing on either side.
2. **Nothing else in the answer is unscrubbed.** The SessionStart answer marked `fields_scrubbed`
   now holds only these:
   - fixed sentences;
   - hit kind labels;
   - a count;
   - the scrubbed skipped names;
   - the protocol;
   - recall lines made of the scrubbed text, why and author name, with `id` and `said_at` checked
     by `store.validate` and `said_by` turned into a fixed word;
   - the block-differs sentence.

   I probed a hand-edited `said_at`, `id`, `said_by` and `status` each holding a prose secret in a
   symlinked store. Each record is dropped by validation, so nothing prints, at SessionStart or in
   `list`.
3. **The new tests fail without the fix.** Predictions were written first.
   - Dropping `said_by_name` from `_scrubbed_rule` failed only
     `test_an_author_name_written_as_a_sentence_is_redacted_in_the_recall`.
   - Printing the skipped names unscrubbed failed only
     `test_a_skipped_rule_file_name_that_holds_a_secret_is_redacted`.
   - Both were reverted by copying the file back; `git diff` is empty.
4. **Gates.**
   - Suite: 552 tests, OK, three runs each, with stable results. Main has 524; the branch has the
     same 524 plus 28 new, all ok.
   - Medians: main 17.33 s; branch 20.71 s with the new tests, and 17.42 s without them (+0.5%).
   - Red-team `-v` (`test_secrets_redteam`, `test_store_redteam`, `test_backstop`): 100 results
     on each side, OK, and the sorted lists are identical.
   - The no-git run: OK, 32 skipped.
   - `tests/run-py39`: 552 tests, OK, 34 skipped.
   - `claude plugin validate solution`: passed. `./check`: all good.
   - Secret search over `main...HEAD`: no hit.
   - Main is still 8154acf and an ancestor of the branch, so the merged tree is the branch's tree.
5. **Still open as hardening, not in this lane:** scope's "(why: …)" reminder redacts a reason
   after a token, password or secret phrase in the text. It does the same on main.
