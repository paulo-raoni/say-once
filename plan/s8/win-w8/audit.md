# W8 step 1: the cache failure and the Windows skips (investigation only, no code changed)

Evidence: logs of run 47847316448 (f794a42), jobs py3.12 (146726565141) and py3.10 (146726564770),
and run 47763581422 (16fe867), jobs py3.12 (146443521977) and py3.10 (146443522265), read in full.
Nothing was run on Windows by me; every statement about Windows is from those logs and from code.

## 1. The cache failure

Test: `tests/test_s8_shared_helpers.py:197` `Cache.test_a_file_replaced_outside_the_store_is_seen_by_the_folder_stamp`.
It fills the cache (`common.rules(ctx)`), freezes `store_mod.writes()`, does two `os.replace` and an
`os.remove` of the rule file, and expects the next `common.rules(ctx)` to be `[]`. Line 205 got the
rule back: the cache was not dropped.

Code: `solution/lib/say_once/common.py:91` `_folder_stamp` is `(st_mtime_ns, st_ino, st_size)` of
`<root>/.say-once/rules`; `rules()` (l.117) drops the cache when `(store.writes(), stamp)` changed.
On NTFS a folder's size is constant and its inode constant, so the stamp is the folder mtime alone.
NTFS stamps a folder from the system clock, which ticks coarsely (about 1 to 16 ms, not the 100 ns
the field shows). The first stamp is taken right after `setUp` wrote the rule file; the replace,
replace, remove then all happen in microseconds. If that whole sequence is inside the same clock
tick as the last write to the folder, the mtime is identical and the cache is not dropped.

Would a Windows user see it? No, in practice. The cache lives on the dispatch's `ctx` and goes with
it (`common.rules` docstring; `test_no_cache_kept_across_dispatches`). Each hook call is a new
process and a new ctx, so a rule file replaced by `git checkout` or by hand between two hook calls
is always read afresh. The miss needs an outside change inside one dispatch, in the same clock tick
as the previous change of the folder: a window of milliseconds in a process that lives for
milliseconds. It is a test-only timing effect (folder mtime resolution), not a user-visible one.
I did not read any caller that keeps a ctx across calls (callers: tidy, usage, expire, remember;
all take the ctx of one dispatch or one command).

Why 3.11+ and not 3.9/3.10: I cannot show a version cause, and the evidence argues against one.
The same test, same code (`git diff 16fe867 f794a42` on common.rules, store.py, the test and
support.py is empty), same runner image (windows-2025-vs2026 20261129.326.1), PASSED on 3.9, 3.10,
3.11, 3.12 and 3.13 in run 47763581422 eight hours earlier, and passed on 3.9 and 3.10 now. So
it is a flake that hit 3 of 5 jobs this time; the 3.11+ split may be chance, or the faster 3.11+
interpreter makes the sequence land in one tick more often (my guess, unproven; it fits "all
three fail, both older pass" but not "all five passed last time"). Failing test time is
2.2 s in the log, so nothing else slow is involved.

Implication for step 2: the check is a race with the clock, so it can fail again. Options for the
author: a stamp that also lists the folder's entry names (a removal then always shows), or a test
that waits one tick (`time.sleep(0.05)` or `os.utime` on the folder) before the outside change.
I changed nothing.

## 2. Skips on Windows

Both py3.12 and py3.10 report 108 skips, module by module identical (checked by diff of the
per-module counts). Skip marks in tests, with counts from the Windows log:

| Module | Skips | Reason | Mark |
|---|---|---|---|
| test_s8_guard_holes.py | 38 | `POSIX`: "a backslash is a path separator on Windows" on 7 classes (Case1..Case7) | (c) see below |
| test_s8_guard_unquote.py | 14 | same `POSIX` on HookRefusesTheCopy (7) and HookRefusesTheEscapes (7) | (c) |
| test_s8_wrapper_speed.py | 20 | `SKIP_ON_WINDOWS`: POSIX execv hand-back and /bin/sh; whole classes TooOldLinux, CrashesOnStart, LaunchCount, StdinReaches, DarwinCopy, Entry, WrapperSyntax | (b) |
| test_s8_win_wrapper.py | 15 | "fakes are shebang scripts ... to run through Git Bash on Windows in W5": class WinWrapper (12) and 3 tests of EntryOnWindows | (c) |
| test_s8_redact_b.py | 8 | `NEEDS_DIGEST`: redaction (b), no digest kept on Windows (docs/limits.md) | (a) |
| test_s8_win_paths.py | 8 | POSIX-answer twins of Windows-only tests: ScrubberOnPosix (5), two bash_touches tests (2), one drive-letter digest (1) | (b) |
| test_s8_failopen.py | 2 | `ThroughSh`: `SH = None` forced on `os.name == "nt"`, "needs sh on PATH (not on native Windows)" | (c) |
| test_store_redteam.py | 1 | same-size edit with mtime put back: change time (docs/limits.md) | (a) |
| test_git_tag.py | 1 | `skipUnless(NO_GIT)`: the no-git run only; skipped on every OS in a normal run | (b), not a Windows skip |
| test_written_rules.py | 1 | same, no-git run only | (b), not a Windows skip |

Total 108. No other module skips on Windows. There is no skip for symlinks or for 0600 as such: the
redaction and change-time ones above are the W7 items; the 0600 and symlink-time cases from
8364dc9 (backstop, cleanup, hardening_1, said_by) leave no skip count in this log, so they run
(by a branch inside the test, not a mark, as far as the commit stat shows; I did not trace each).
Symlinks: tests that call `os.symlink` run on the runner and pass, so the runner can make links.

Suspicious ones (c), with reasons:
1. guard_holes (38) and guard_unquote (14): the mark's reason is about backslash paths, but the
   classes test how the guard reads a Bash command line. Claude Code on Windows runs Bash through
   Git Bash, so the command syntax is POSIX there too. Many of these never use a backslash:
   Case1 (6 tests, plain `cp secret.txt CLAUDE.md` forms), Case7 globs (4), Case5 (2, uses a symlink,
   so partly (b)), Case6 nested shells (6, 5 lines with `BS`), Case4 quoted `;` and `&` names. Only
   Case2 (backslash-newline) and the `$'\\u..'` parts of Case3 truly depend on a backslash. 52 skips
   hide whether the guard refuses a secret copy into CLAUDE.md on Windows, a user-visible
   security difference with no line in docs/limits.md. Marks came from main (02d79b4, e7c9dea), not
   from W7; the Windows lane never narrowed them.
2. win_wrapper (15): the reason says "to run through Git Bash on Windows in W5"; W5 landed (ff433c5,
   166faae) without doing it. So the real Windows branch of `bin/say-once` (uname MINGW, `py -3`,
   exit 87 move-on, WindowsApps skip) is tested only on Linux and macOS with a `uname` stub and is
   never run on a real Windows runner. A stale reason.
3. failopen ThroughSh (2): `SH` is forced to None on Windows, although the runner has Git Bash;
   the hook command through `sh` (the Git Bash route Claude Code uses) is not exercised there.

Tally: (a) 9 (redact_b 8, store_redteam 1); (b) 30 (wrapper_speed 20, win_paths 8, and the 2 no-git
skips, which are not Windows skips); (c) 69 (guard 52, win_wrapper 15, failopen 2). Total 108.

## 3. The jump from 61 to 108 (+47)

Per-module diff of the skip counts, 47 in all, three modules:
- test_s8_guard_holes.py +38: the module is new on this branch (not in 16fe867). It came in with
  `4e6446f Merge remote-tracking branch 'origin/main'` (PR #97, fix(guard) 02d79b4 and e7c9dea).
  All 38 are the `POSIX` class marks, written by main's author, not W7.
- test_s8_redact_b.py +8: this module FAILED in the old run (6 failures, so no skip was reported);
  commit 8364dc9 (W7) added `NEEDS_DIGEST`, so the 8 tests now skip. Owner-approved (a).
- test_store_redteam.py +1: failed before (1 failure); 8364dc9 added the change-time skip. (a).
Unchanged: guard_unquote 14, wrapper_speed 20, win_wrapper 15, win_paths 8, failopen 2, git_tag 1,
written_rules 1 (sum 61). Modules and counts in the old run: 61 modules, 1389 tests; now 62
modules, 1430 tests (+41 tests, of which guard_holes adds the new module).
So 38 of the 47 are a main-side module whose Windows mark nobody reviewed; only 9 are W7 skips.

## Could not determine
- The real reason 3.11+ failed and 3.9/3.10 did not this time (flake; no Windows access, no way
  to re-run CI, and a single run each).
- Whether the guard tests in (c) would pass on Windows: not run there. Whether the guard itself
  differs on Windows is unknown; only that the tests are not run.
- Why the 0600 and symlink-time tests of 8364dc9 show no skip: not traced test by test.
- The skip reasons are from code marks, not from the Windows log (the log is not verbose).

## Step 2

Changed tests only (no product code). Nothing was run on Windows; Windows results are for CI.
- `test_s8_shared_helpers`: on Windows only, the cache test sleeps 0.1 s after filling the cache,
  so the outside change lands in a later folder-mtime tick. No assertion changed (a fixed sleep, not
  the stamp polling the task also allowed; it is longer than any clock tick).
- `test_s8_guard_holes`, `test_s8_guard_unquote`: the class-level `POSIX` marks are gone. Per-test
  marks `BACKSLASH_PATH` (the command holds a backslash path or a file name with a backslash,
  an escaped space or quote) and `SYMLINK` (the test makes a symlink) remain. Judgement: a backslash
  that is a shell escape and not a path (backslash-newline, `$'\x72'` decoding, `\cA`, `cat x\>y`)
  was left to run on Windows.
- `test_s8_win_wrapper`: every skip citing W5 is gone. To make them runnable the harness starts the
  wrapper with `support.wrapper_argv` (Git Bash on Windows, `/bin/sh` as before on POSIX), the
  fakes through Git Bash (`via_bash`), and PATH with `os.pathsep`. This is a guess at how the stubs
  behave under Git Bash (shebang fakes, symlinked `dirname`/`cat`/`env`, `uname` stub); it may fail
  on Windows, and that is a finding.
- `test_s8_failopen` `ThroughSh`: `SH` is `find_git_bash()` on Windows; the class skips only if
  Git Bash is not found; the plain-wrapper side of the comparison also starts through Git Bash.

Forcing `os.name = "nt"` while importing (scratch script, removed) and counting marks:
- guard_holes: 33 run, 7 skipped on Windows (was 0 run of 38). Skipped: Case3 symlink test, Case4
  test_escaped_semicolon and test_benign_twins, Case5 both, Case6 symlink-newline test and
  test_benign_twins.
- guard_unquote: 19 run, 10 skipped (was 14 skipped): the five single-name backslash tests of
  HookRefusesTheCopy and five of HookRefusesTheEscapes.
- win_wrapper: 17 run, 0 skipped (was 15). failopen: its 2 ThroughSh tests run only where Git
  Bash is found (they skip here on Linux for that reason; forced "nt" cannot show more).
- Expected Windows skip count: 108 to about 56 (17 guard, 0 wrapper, 2 failopen if Git Bash is
  missing, plus the unchanged 38 others).
Gates, on Linux: `python3 -B tests/run_parallel.py` 62 modules, 1430 tests, 0 failures, 19 skipped;
`./check` all good. Not verified: any of this on Windows. A failing test there is a finding.

## Step 3

Run 47857462442, logs w3.9 and w3.13 (identical on both). The 43 failures are two families, and
both are the test harness, not say-once. Correction to the task's grouping: the four
`test_real_wrapper_session_start_and_deny` failures are in `test_s8_failopen.ThroughSh`, not in
`test_s8_win_wrapper`; so failopen has 40 (36 + 4) and `test_s8_win_wrapper` has 3. The 14
`WinWrapper` tests (the real wrapper's Windows branch through Git Bash) all passed.

### Family 1: `test_s8_failopen.ThroughSh` (40), class (a) harness

- Evidence: every failure is `('', 127)` with stderr
  `/usr/bin/bash: line 1: ${CLAUDE_PLUGIN_ROOT}/bin/say-once hook: No such file or directory`:
  the variable unexpanded and " hook" inside the command name. The plain side (`bash.exe <path>
  hook <event>`, no quotes in any argument) passes, so Git Bash, the wrapper and the stub work.
- Cause: `tests/support.py` sets `MSYS=noglob` at import on Windows. In the MSYS2 runtime
  (`winsup/cygwin/dcrt0.cc`, `quoted()`), when globbing is off the Windows command line is split
  the naive way: a `"` opens a quote and the next `"` closes it, both removed, and `\"` is not an
  escape. Python's `list2cmdline` writes the `-c` argument as
  `"set x ... ; \"${CLAUDE_PLUGIN_ROOT}/bin/say-once\" hook SessionStart #> ; exit 0"`, which then
  reaches bash as `set x ... ; \${CLAUDE_PLUGIN_ROOT}/bin/say-once\ hook SessionStart #> ...`.
  Reproduced on Linux by applying that split to `list2cmdline`'s output and running bash: the same
  127 and the same stderr, character for character. With globbing on (MSYS's default) `quoted()`
  honours `\"` and the line arrives intact.
- A Windows user: not affected. Claude Code does not set `MSYS=noglob`; with the default the hook
  line arrives as written. Only someone who sets `MSYS=noglob` globally would see it, and then
  every hook would fail with exit 127. That is not specific to say-once. The hook line
  (ADR 0018) is not at fault.
- Smallest fix: in `ThroughSh.run_sh`, on Windows, leave `MSYS` out of the child's env (or strip
  `noglob` from it), so the `-c` line is parsed as Claude Code's spawn would have it parsed. No
  `*` or `?` is in either argv, so dropping noglob globs nothing. No product change, no assertion
  changed.

### Family 2: `test_s8_win_wrapper.EntryOnWindows` (3), class (a) harness

- Evidence: exit 2 and stderr `.../py: line 2: import: command not found`, then
  `syntax error near unexpected token '('`. The fake `py` is a Python script with a
  `#!<sys.executable>` shebang. Step 2's `via_bash` starts it as `bash.exe <py> ...`, and bash
  reads a file named as its argument as a shell script and never honours a shebang. On POSIX the
  kernel honours the shebang, which is why it passes there.
- A Windows user: not affected. These tests drive `lib/say_once_run.py` (the "too old" exit 87
  and the quiet exit) through a fake interpreter. The wrapper starts the real Python by name and
  never feeds a Python file to bash. The wrapper path itself is covered by `WinWrapper`, which
  passed.
- Smallest fix: on Windows, start the fake with the interpreter it names:
  `[sys.executable, fake, "-s", "-E", "-B", ENTRY, "status"]` (in `run_entry` and in
  `test_too_old_posix_python_under_the_windows_wrapper_exits_87`) in place of `via_bash`. POSIX
  stays as it is.

Not verified: either fix on Windows, which only a Windows CI run can confirm. Product class (b):
none found. Unknown (c): none.

Step 4: applied both fixes in tests only (`MSYS` left out of `ThroughSh.run_sh`'s child env on Windows; `fake_argv` starts the fake as `[sys.executable, fake, ...]` on Windows in `test_s8_win_wrapper`, which also passes SYSTEMROOT through to the child there). Linux: 62 modules, 1430 tests, 0 failures; not verified on Windows.
