# Audit: S8 W4, Windows paths in the product

Executor model: Sonnet 5.5. Branch `feat/win-native`, on top of 126148f (W3 landing review). Not pushed.
Revision 1 and the critique applied. Commit 66ede20 (code and tests), this audit in its own commit.
Environment of every Windows run (loop and CI-style alike): Python 3.13.17, Git for Windows (Git Bash),
`HOME` and `USERPROFILE` inside the throwaway clone, PATH explicit (no WindowsApps), `CLAUDE_PROJECT_DIR`
unset, no Claude files read, no Claude Code started. CI-style PATH: `Python313;Git\cmd;System32;Windows`.
Halfway note: after the triage and the `scope` fix the loop stood at 67 (from 128); the rest was
the other path modules, the scrubber split and test-side fixes.

## 1. Triage (before any fix), the 128 failures and errors of the loop at 126148f
(1308 tests, failures=104 errors=24; CI-style 105 failures, 3 errors, 26 failed modules.) Each failure read by
message and test body. Counts per class:

| class | n | modules |
|---|---|---|
| (a) product bug a Windows user would hit | about 62 | scope.relpath_of did not accept `C:\...`/`c:/...` as absolute and joined it onto cwd, so no scoped rule was shown and no write check fired: test_scope 9, code_check 9, macos_links (RelpathOf 6, Hooks 3, Enforce 1), blind_a 5+1, enforce 7, hardening_2 9, written_rules 1, retire 2, fix_anchor_block 1, job6 1, perf 1, redteam hook parts, dispatcher none |
| (a) forward-slash rule form | 8 | remember stored `os.path.normpath` anchors with `\` (auto_anchor 6, written to rule files); expire's file walk gave `src\lib\helpers.py` in a rename hint (1); backstop messages `.github\CLAUDE.md` (1) |
| (a) CLAUDE.md token | 1 | expire.path_token never accepted a drive path inside the project |
| scrubber (see below) | 29 | redact_b 22 + redact_paths 3 + enforce StrikeCli 2 + said_by/others |
| (b) test hardcodes a POSIX form, product right | 7 | dispatcher `/x/` regex, status `Python: /...`, hooks env file (shell quoting), redact_b env file, cleanup NoBaseline 3 and macos_links Shown (tests set HOME only; Windows reads USERPROFILE) |
| (c) W5 | 23 | symlinks 15 (redteam BL2/BL3/Backstop/Binary: `os.symlink` of a folder without `target_is_directory`), utime follow_symlinks 2, encoding 1 (packaging), file mode 0600 2, store_redteam FixRound 1, said_by `\r` argument 1, macos_links bash command with a native path 1 |

**Scrubber, the real cause (finding 1).** Of the 29: none comes from the `\` split except what step 4 now covers.
- (d) the nt gate of `main._cli_data_dir` (owner and mode cannot be checked): 11 `test_s8_redact_b` tests
  (5 errors, 6 failures) fail because say-once never records the digest on Windows, so a path it wrote is
  redacted again. Not touched, not skipped, not changed. **Question for the owner (one line):** on Windows say-once
  cannot check the data folder's owner and mode, so a path it wrote is redacted again after its folder moves; keep
  that, or accept a weaker check? Tests, by name:
  `Flow.test_a_digest_file_from_another_project_trusts_nothing`, `Flow.test_entries_of_rules_that_no_longer_exist_are_dropped_when_it_is_written`,
  `Flow.test_no_digest_and_no_path_bytes_in_the_rule_file_and_hashes_only_in_the_digest_file`, `Flow.test_no_digest_file_everything_is_scrubbed_as_today`,
  `Flow.test_the_digest_file_is_never_pruned_by_session_start`, `Flow.test_a_folder_gone_at_a_rescan_is_kept_when_say_once_wrote_the_path`,
  `Flow.test_a_rule_that_matches_a_read_after_the_folder_moved_back_and_forth`, `Flow.test_a_token_pasted_beside_a_trusted_path_in_the_same_field_is_redacted`,
  `Flow.test_every_path_field_is_kept`, `Flow.test_the_twin_a_folder_gone_and_the_digest_does_not_match_is_redacted`,
  `GitFlow.test_the_rule_goes_stale_then_comes_back_with_its_anchor_intact`.
- Test launch artifact, not a product bug: Git Bash started by Python expands `*` in its argument list against the
  folder (`--path web/**` arrived as `web/legacy/page.html`): 3 redact_paths, 2 enforce, about 8 redact_b. Fixed
  in `tests/support.py` for the Windows tests only (`MSYS=noglob` set at import on nt). Claude Code gives a hook one
  command string; that this is not exposed there is **not verified**.
- A `\` split gap that no existing test shows: a run is cut at `\`, a random folder in `C:\proj\cache\<rnd>` never
  reached the existence check. Built as step 4 below; shown only by the new twins.

## 2. What changed (product)
- New `solution/lib/say_once/paths.py` (imports nothing from say-once, so no cycle; `test_s8_cli_and_cycles`
  forbade putting it in scope because expire needs it): `relpath_of(path, root, cwd, flavour)`, `to_rule_form`,
  `is_absolute`. `flavour` is `os.path` unless a test passes `ntpath`/`posixpath`. `scope.relpath_of` delegates to it
  (same signature plus `flavour`), so scope and enforce (which calls it) need no other change.
  - POSIX branch is the old code moved, byte for byte (including `_clean` turning `\` into `/`, as before).
  - nt branch: absolute is a drive letter and separator, or a leading separator; `/c/...` Git Bash form is **not**
    mapped (W5, below). Case rule decided in the task: root and drive letter through `ntpath.normcase`, no
    per-folder probing; the rest of the path keeps its case; glob matching stays case-sensitive. A name whose
    folded form has another length counts as outside (fail closed). Direction check: used only where it adds
    context or protects more (scope, enforce); not in the scrubber; no write is let through that is blocked today.
- `remember`: anchors stored with `paths.to_rule_form` (identity on POSIX). `expire`: file walk and the `/`-rooted
  token branch use it; `path_token` takes a drive path inside the project on nt only (`C:\x\y.py` outside stays
  None). `backstop._shown`: on nt compares without case on one separator and shows project-relative and `~` forms
  with `/`; any other path is shown as it came (a first version converted those too and broke
  `test_above_the_project_after_bash_context_then_one_block`; caught by the loop, reverted).
- guard, written and the other `os.sep` compares: not changed; no failing test names them (finding 5).
- Scrubber step 4, only on `os.name == "nt"`, fail closed: in `_entropic_run` a run with no `/` and a `\` before or
  after it is asked through the existing `_kept_path` (the `.env` check first, `trusting()` unchanged), with the
  path as written (`\` kept), through the existing `_inside_root` / `_exists_in_root` / `_STAT_MAX` / realpath
  containment. No new stat route, no case folding (another drive-letter case is redacted), `.env` values, token
  patterns and the password pass untouched. Rests on the owner's decision of 2026-12-06 (an existing path in the
  root is kept) applied to Windows separators; anything beyond is the owner's call.
- Digest naming: `main.build_ctx` still hashes the raw root string; `C:\proj`, `c:\proj` and `C:/proj` give
  different data folders on Windows. Not normalised (it would change #92 pairing); no failing test shows it. For W5
  or the owner.

## 3. Tests changed (step 3), expected value before and after, on both systems
No assertion removed, loosened or skipped; no assertion method changed; no new skip on a existing test.
- test_dispatcher `test_ctx_fields`: `r"^/x/[0-9a-f]{16}$"` to `"^%s[0-9a-f]{16}$" % re.escape(os.path.join("/x", ""))`.
  POSIX: identical regex `^/x/...`. Windows: `^/x\\...`.
- test_s8_status `test_the_whole_screen`: POSIX regex identical string `^Python: /\S+ 3\.\d+\.\d+$`; Windows `^Python: [A-Za-z]:\\.+ 3...$`.
- test_hooks `test_env_file_appended` and test_s8_redact_b `..._env_file`: expected path wrapped in `shlex.quote`
  (the product quotes for bash). POSIX temp paths need no quote: byte-identical. Windows: `'C:\...'`.
- test_cleanup (`hook` helper) and test_s8_macos_links `Shown`: `USERPROFILE` set beside `HOME` (setup only).
- tests/support.py: `MSYS=noglob` on nt; in-process `ProjectCase.setUp` clears an outer `CLAUDE_PROJECT_DIR`
  (restored after), on every OS (W3 review item).
- test_s8_win_argv: one new test, `find_git_bash` refuses a bash.exe under the system folder through the git-on-PATH
  route and the Program Files route (W3 review item).
- New `tests/test_s8_win_paths.py` (33 tests): nt relpath from literals (both separators, case, `..`, prefix trap,
  other drive, UNC, cwd join), POSIX answers unchanged, `to_rule_form`/`is_absolute`, `path_token` flavour, and the
  scrubber: on POSIX `cache\<rnd>` stays redacted though `cache/<rnd>` exists, no stat is made; the nt twins
  (`ScrubberOnWindows`, 11 tests, `skipUnless nt` because they need real `\` paths, as the critique's finding 8
  asked): kept (middle segment, random folder at root, absolute under root); redacted (missing segment, token
  shape as folder, `.env` value and part of one, secret joined by `=:@`, other absolute path and `~` with `_lstat`
  never called, the stat cap, drive-letter case flipped, link out of the root). `ScrubberOnPosix` is `skipIf nt`
  (it asserts POSIX behavior). These gates are on new tests only, none on an existing one.

## 4. Gates (Linux)
`python3 -B tests/run_parallel.py`: 59 modules, 1341 tests (1308 + 33), 0 failures, 14 skipped (2 before; +12
nt-only). `SAY_ONCE_TEST_NO_GIT=1`: 0 failures, 110 skipped (98 before). `tests/run-py39`: 0 failures, 115 skipped
(103 before; the difference is the same +12 nt-only). `./check`: all good, incl. `claude plugin validate`.
Run also with `CLAUDE_PROJECT_DIR` set outside: green.

## 5. Mutations, prediction first (a different line from W3's)
1. Normaliser keeps backslashes (`to_rule_form` nt branch returns the path unchanged). Prediction: Linux exactly
   1 failure, `RuleForm.test_on_windows_a_backslash_becomes_a_slash`, all else green (the Linux relpath tests
   build their result in `_relpath_nt`, which does not call it; the rest is Windows-only). Windows: auto_anchor 6,
   the backstop and expire hints. Result on Linux: 1 failure, only in test_s8_win_paths. Windows side for this
   mutation not run (time); the failing tests are the ones listed. Reverted from a copy, `cmp` equal, 1341 green.
2. Scrubber split ignores `\` (`if False and _is_nt() ...`). Prediction: Linux zero failures (expected, not a
   finding: ignoring `\` only redacts more); Windows: the three `kept` twins (middle, root folder, absolute path).
   Result Windows: those three (7 subtests) fail, plus `test_the_stat_calls_are_capped`, which I had not predicted
   (with no stat made the cap is never reached: coupling to the same line, accepted). Reverted from a copy,
   `git diff` of secrets.py shows no `if False`; Windows clone deleted.

## 6. Windows totals
| run | before (126148f) | after |
|---|---|---|
| loop (serial, Git Bash) | 1308 tests, failures=104 errors=24 (128), skipped 44 | 1341 tests, failures=26 errors=8 (34), skipped 45 |
| CI-style (PowerShell) | 105 failures, 3 errors, 26 failed modules | 27 failures, 2 errors, 10 failed modules (29) |
Left (loop 34): 11 redact_b (the owner's question), W5 below 23. The CI-style run has one more than the loop:
`test_blind_b ... history_log_has_its_own_short_timeout` (git slow under parallel load, 1.3 s vs 0.5 s; passes serial).
Deleted: the clone and 1255 `say-once-*` entries in the Windows temp folder; `ls say-once*` finds none. No process left.

## 7. For W5 and the owner
W5: folder symlinks need `target_is_directory=True` (redteam 15); `os.utime(follow_symlinks=...)` (2); open text with
`encoding` (packaging test_python39_syntax); file mode 0600 asserts (backstop, cleanup); `\r` in an argv (said_by);
the timing flake; `test_macos_links...test_bash_through_the_link`: a Bash command holding a native `C:\` path
(shlex eats the backslashes; in Git Bash the form is `/c/...`). **Known gap:** `/c/Users/...` paths inside Bash
commands are not mapped to `C:/...`, so a scoped rule is not shown for such a Bash call (a Read/Write/Edit/Glob/Grep
call is). Digest of the raw root (above). Owner: the data-folder question (section 1).
Not verified: CI's Windows column, macOS, Python 3.9 on Windows, a hook run by real Claude Code.

## Landing review

Reviewer model: Opus 5.5, a fresh context that did not write W4 (C-04). Read TASK.md (Revision 1 wins), the
critique, this audit (as a claim), and `git diff 126148f..HEAD` in full. Nothing run on Windows.

**Verdict: fix round** (one secret-handling divergence, small and local; everything else may land as it is).

Checked and true:
- POSIX `relpath_of`: `_relpath_posix` is the old body byte for byte; `paths._clean` equals `scope._clean`;
  `_bases` defaults to `os.path`, as before; the nt branch is reachable on Linux only through `flavour=ntpath`,
  which only `test_s8_win_paths` passes. backstop `_shown`, expire `_index`/`path_token`, remember: identity on
  POSIX (`to_rule_form` returns its input, `fold` is the identity, `nt` branches skipped). guard, written, main
  untouched. Scrubber: `_is_nt()` is evaluated first, so on POSIX no new `_kept_path` call and no new stat.
- Tests: no assertion removed, loosened or method-changed. The 4 changed expected values keep POSIX byte-identical
  (`^/x/[0-9a-f]{16}$`; `^Python: /\S+ 3\.\d+\.\d+$`; `shlex.quote` of a safe temp path is the path itself), and
  none calls the code under test (`os.path.join`, `re.escape`, stdlib `shlex.quote`). The Windows status regex
  (`.+` for a path that may hold spaces) applies on nt only. New skips sit on new classes only, as finding 8 asked.
- `CLAUDE_PROJECT_DIR` clearing: `main.project_root` reads it before `SAY_ONCE_PROJECT`; in a real session both
  name the same project, so the precedence is not a product bug and clearing it in `ProjectCase.setUp` hides
  none. Shown: the full suite with `CLAUDE_PROJECT_DIR` set to an empty outside folder, green, folder still empty.
- `MSYS=noglob` (question 4): not a W4 finding. The extra MSYS glob only happens when a native program starts
  Git Bash with an argument list (the tests' `subprocess`); Claude Code hands Git Bash one `-c` command string,
  and the wrapper starts native Python, which MSYS never globs. Separately, and on every OS, Bash itself expands an
  unquoted `--path web/**` before say-once sees it; README quotes its examples, SKILL.md shows `--path <glob>`
  without saying to quote. That is older than W4 and outside it: an owner item (below), not a reason to block.
- Gate run once: `python3 -B tests/run_parallel.py` (with the outer `CLAUDE_PROJECT_DIR` above): 59 modules,
  1341 tests, 0 failures, 0 errors, 14 skipped.

Mutation (a line the executor did not touch), prediction written first: in `paths._relpath_nt`,
`folded.startswith(fbase.rstrip("/") + "/")` loses its `+ "/"` (the root's prefix trap). Predicted: on Linux
exactly one failure, `NtRelpath.test_outside_the_root_is_none`, subtest `C:\projx\a.py`; everything else green
(nothing else reaches the nt branch on Linux). Result on `test_s8_win_paths`, `test_scope`,
`test_s8_macos_links`: exactly that one failure (93 tests). Reverted from a copy; `git status` and `git diff`
of the file empty; module green again.

Findings:
1. **Secret kept on Windows that POSIX redacts for the same `/` path (fix wanted).** The nt branch of
   `_entropic_run` calls `_kept_path(prefix, [run], 0)`; when the run holds `=`, `_kept_path` drops the prefix and
   asks only about the part after `=` at the project root. So with a folder `<root>/<RND>` and no
   `cache\v=<RND>`, the text `cache\v=<RND>` (and `cache\v=<RND>\x`) is kept on nt, while `cache/v=<RND>` is
   `cache/[secret]` on POSIX. Reproduced on Linux with `secrets._is_nt` patched to True (the `=` branch never
   uses the `\` path, so no Windows needed). It breaks Revision 1's "the path as written" and finding 2 (ii).
   Fix: the nt keep does not apply to a run holding `=` (fail closed), or asks about the path as written with the
   prefix kept; plus a test that runs on every OS with `_is_nt` patched: `cache\v=<RND>` with `<root>/<RND>`
   existing is redacted, watched failing against today's code.
2. **The executor's mutation 1 was not watched on Windows (to do in W5's Windows loop).** On Linux only
   `RuleForm.test_on_windows_a_backslash_becomes_a_slash` catches it; the predicted Windows failures (auto_anchor 6,
   backstop and expire hints) are claims. Fix: run that mutation once in the next Windows loop and record it.
3. **Owner item, not W4: say to quote the glob.** SKILL.md's `--path <glob>` gives no quoting; Bash on any OS
   expands `web/**` when the folder exists. Fix: one line in SKILL.md (`--path 'web/**'`, quoted), its own slice.

## Fix round

Executor: Sonnet 5.5. Commit 371e1e8 (code and test), this section in its own commit.

1. Finding 1 (fail closed): in `secrets._entropic_run` the nt keep of a backslash run now also requires that
   neither the run nor the token start before it holds `=`. New test
   `ScrubberOnPosix.test_a_windows_run_holding_an_equals_sign_fails_closed_like_the_slash_path`: with
   `secrets._is_nt` patched True and `<root>/<RND>` present, `cache\v=<RND>` and `cache\v=<RND>\x` must not
   hold `<RND>`. Watched failing against the old code first: 2 subtests failed (both texts kept). Green after.
2. Finding 2: the first W4 mutation (`to_rule_form` nt branch returns the path as it came) run once in the
   Windows loop (throwaway clone, HOME and USERPROFILE inside it, explicit PATH, CLAUDE_PROJECT_DIR unset).
   Prediction written before: RuleForm test fails; auto_anchor about 6; backstop and expire hints more than the
   unmutated baseline. Baseline before mutating: test_s8_win_paths ok, backstop 1 failure (the known 0600 mode
   test), expire ok. Mutated: test_s8_win_paths 1 failure; test_s8_auto_anchor 6 failures; backstop 2 (the
   baseline one plus `test_skipped_folders`); expire 1 (`test_without_git_line_only_and_same_name_hint`).
   As predicted. The mutation lived only in the clone; the branch never held it.
   Deleted: the clone and its run script; `ls` of the Windows temp folder finds no `say-once*` entry; no process left.
3. Gates: `tests/run_parallel.py` 1342 tests, 0 failures; with `SAY_ONCE_TEST_NO_GIT=1` 0 failures; `tests/run-py39`
   0 failures; `./check` all good. Finding 3 not touched (separate slice on main).

## Re-review

Reviewer model: Opus 5.5, a fresh context that wrote neither W4 nor its fix round (C-04). Read TASK.md
(Revision 2), "## Landing review" and "## Fix round" above (as claims), and `git diff 42970aa..HEAD` in full.
Nothing run on Windows; Windows was simulated on Linux with `secrets._is_nt` patched to True and, where a `\`
path had to exist, `_exists_in_root` wrapped to read `\` as `/`.

**Verdict: not yet** (one secret-handling gap of the same class as finding 1, through mixed separators;
the rest may land as it is).

Checked and true:
- The diff touches only the nt condition in `_entropic_run`, the new test and this audit. The added clauses sit
  after `_is_nt()` in one `and` chain, so POSIX is unchanged. No assertion removed or loosened; the new test
  only adds. Finding 3 untouched.
- Finding 1 as written (`cache\v=<RND>` and `cache\v=<RND>\x`, only `<root>/<RND>` present) is now redacted
  under `_is_nt` True. Probed 815 `\`/`/` mixes of 31 starts and 15 ends (`:`, `@`, `;`, `,`, quotes, `.`,
  `=` after the random segment, `C:`, `C:/`, `//srv/share/`, `./`, `--out=`, `k=v,` and more) against the `/` form:
  no divergence without a `=` in the token. A UNC or other-drive path falls outside the root and is redacted.
- Mutation (a line the executor did not touch), prediction written first: `secrets._is_nt` returns True.
  Predicted: in the ten scrubber modules exactly one failure,
  `ScrubberOnPosix.test_no_stat_is_made_for_a_backslash_run_off_windows`; all else green (no literal
  `cache\<RND>` exists on Linux, so the nt keep never fires). Result: exactly that one failure. Restored from a
  copy; `git status` and `git diff` empty; module green again.
- Gate run once: `python3 -B tests/run_parallel.py` (CLAUDE_PROJECT_DIR unset): 59 modules, 1342 tests,
  0 failures, 0 errors, 14 skipped.

Findings:
1. **A `\` token holding `=` is still kept through the `/` branch (fix wanted).** Revision 2's rule is "on
   Windows, a `\` path is never kept when its text holds `=`". The fix covers only the run without `/`. When the
   run after the last `\` holds a `/`, `_entropic_run` takes the `/` branch and `_kept_path` drops the prefix at
   the `=`. With only `<root>/<RND>` present and `_is_nt` True: `cache\v=<RND>/x` and `cache\v=<RND>/` are kept,
   while `cache/v=<RND>/x` is `cache/[secret]/x`. On Windows the two texts name the same path, so `/` redacts
   what `\` keeps: finding 1 with its last separator flipped. The same path through `v=x\sub/<RND>` keeps
   a segment the `/` form redacts (there the folder exists as written, so it is a rule break, not a leak).
   Older than W4 on the `/` branch, but it is inside the rule this fix round states. Fix, fail closed, nt only:
   in `_kept_path`, when `_is_nt()` and the prefix holds `\` and `=` is in the prefix or in `segments[0]`,
   return False (this also covers the no-`/` branch). Test on every OS with `_is_nt` patched: `cache\v=<RND>/x`,
   `cache\v=<RND>/` and `cache\sub\v=<RND>/x`, only `<root>/<RND>` present, redacted; watched failing first.
2. **Note, not blocking:** on real POSIX the same text `cache\v=<RND>/x` is kept too (`\` is a file-name
   character there, and the `=` reading is the #92 rule). Not a W4 change; it is up to the author whether the
   fix above also covers POSIX.

## Revision 3

Change: in `_entropic_run`, on Windows (`_is_nt()`) a token or run holding both `\` and `=` (the `\` in the
prefix, before or after the run; the `=` in the prefix or run) is never kept as a path, in the `/` branch and the
no-`/` branch alike. POSIX unchanged.

Test: `test_a_windows_token_holding_backslash_and_equals_is_never_kept` (`_is_nt` patched, only `<root>/<RND>`
present): `cache\v=<RND>/x`, `cache\v=<RND>`, `cache\v=<RND>\x`, `a/b\v=<RND>`, `cache\v=<RND>/`,
`cache\sub\v=<RND>/x`. Watched failing against the old code (3 subtests failed), green after.

Gates: `tests/run_parallel.py` 59 modules, 1343 tests, 0 failures; `./check` all good. Nothing run on Windows.
