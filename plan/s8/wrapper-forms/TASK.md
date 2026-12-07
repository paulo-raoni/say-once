# Wrapper forms: a blocked CLAUDE.md line, and the secret check, see through wrappers (main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Executor: Sonnet. Critique first.
Branch `fix/s8-wrapper-forms`, worktree `.worktrees/wrapper-forms`, from main.

## Why
Job "Stop a rule being broken again": once a CLAUDE.md line is blocked, plain `mv CLAUDE.md x` is
refused, but the README review (`plan/s8/readme-final/audit.md` on `docs/s8-readme-final`, finding
D3) ran these through the real hooks and all went through: `bash -c 'mv CLAUDE.md x'`, `sh -c`,
`eval`, `timeout 5 mv`, `sudo mv`, `git -C . rm`, `find -delete`, `rsync`. The check protecting a
blocked line (`_line_guard`, `enforce.py:723`) never looks inside them. Separately, the secret check
before a Bash command (`guard.py`, after #97) still misses `bash -e -c` and other options before
`-c`, `timeout 5 bash -c`, `| sh`, `bash <<<`, a heredoc fed to bash (`plan/status.md`, "Known Bash
forms").

## What
1. One shared reader of wrapper forms, used by both checks: `bash|sh|zsh|dash [opts] -c [--] STR`
   (options before `-c`, including `-e`, `-x`, `+e`, `-o pipefail`), `eval STR...`, and command
   prefixes `timeout [opts] N`, `sudo [opts]`, `env [VAR=..]`, `nice [-n N]`, `nohup`, `command`,
   `exec`, `xargs` (as far as its fixed arguments go), stripped to the command they run. Depth as
   #97 (three). Where it lives: decide from the code (`guard.py` already reads `bash -c`/`eval` for
   the secret check); no copy of the logic in two places.
2. `_line_guard` reads every form the shared reader yields: a blocked line's file cannot be moved,
   removed or overwritten through any of them, nor through `git rm`/`git -C <dir> rm`/`git mv`,
   `find ... -delete`/`-exec rm`, `rsync --remove-source-files`/onto CLAUDE.md.
3. The secret check reads the same forms, plus `... | sh|bash` and `bash <<< STR` / a heredoc fed to
   `bash`/`sh` (the text is read as a further command).
4. Benign twins stay allowed (each tested): `bash -c 'npm test'`, `sudo apt-get update`,
   `timeout 60 npm test`, `git rm src/old.js`, `find . -name '*.tmp' -delete`, `echo hi | sh` with
   no CLAUDE.md in it, `eval "$(ssh-agent -s)"`.

## Tests
Each attack form through the real hook, refused, watched failing on main first; each twin allowed.
Mutation: prediction first, neuter the shared reader's `-c` option skip, revert, prove nothing
remains. Timing: 10 KB commands, main vs branch, recorded.

## Rules
Only stricter. No existing assertion loosened. Benign twin of each case allowed. If a form cannot be
handled without refusing common benign commands, stop and write it in the audit.

## Gates and done
`python3 -B tests/run_parallel.py`, `SAY_ONCE_TEST_NO_GIT=1` run, `tests/run-py39`, `./check`.
Commits `fix(guard): ...` / `fix(enforce): ...`; audit `plan/s8/wrapper-forms/audit.md` committed;
the docs/limits.md lines these forms close updated in the same branch (read the README branch's
version first: `git show origin/docs/s8-readme-final:docs/limits.md` once pushed, else main's).
Clean tree; no push. Visible result: a table in the audit, each form and its hook answer on main and
on the branch. Scratch only in `/tmp/claude-1000/s/210135349012/scratchpad/wrapper-forms/`.

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

Read `/home/raoni/projects/say-once/plan/s8/wrapper-forms/critique.md` (main checkout, read-only) and
apply every finding. Decisions the critique left to the author:
- `bash -e -c` and other options before `-c` are already read by the secret check
  (`guard._nested_commands`): regression tests only.
- The shared reader lives in `guard.py`; `enforce` uses it inside `_line_guard` only, never in
  `enforce._segments`.
- The pipe and heredoc forms (`echo '...' | sh`, `bash <<< '...'`, a heredoc fed to `bash`/`sh`) go
  to the line guard as well as the secret check, bounded as the critique says (literal
  `echo`/`printf` text only for pipes).
- The store guard reads the same prefixes (`timeout 5 rm -rf .say-once`, `nice -n 5 ...` refused);
  `time` stays a prefix.
- Bounds for false positives exactly as the critique's finding 4 lists (`find`, `rsync`, `xargs`,
  `git -C`/`-c`).
- Order and cut line: 1) line guard, 2) secret check and store guard through the same reader,
  3) timing, mutation, audit. If the clock reaches Monday 23:00 UTC with part 2 unfinished, stop,
  commit part 1 with its tests, and write what is left in the audit.
- Mutation prediction names the #97 tests that will fail too.
- `docs/limits.md`: not in this lane until the author appends "README landed" to this file; then
  merge `origin/main` into the branch (never rebase) and update only the lines these forms close.

---

## Revision 4 (author, after macOS 3.9 CI on #106; this section wins)

Finding (investigated, reproduced on Linux by emulating CPython 3.9.13's `posixpath.realpath`):
before the backport in later 3.9 releases, `os.path.islink` returns False on an embedded NUL
instead of raising, so `realpath` never raises ValueError. `enforce._real` then returns a path with a
NUL in it, never `_UNRESOLVED`, and `rm \0` or `rm CLAUDE\0.md` is allowed: a fail-open on
older Pythons (GitHub's macOS 3.9 is 3.9.13; Apple's stock python3 is 3.9.6).

Fix, fail closed, not relying on `realpath` raising:
1. `enforce._real`: a path containing `"\0"` returns `_UNRESOLVED` before `realpath` is called.
2. `guard.resolved()` (and any other place in guard.py/scope.py that relies on realpath or
   os.path raising on NUL to fail closed): the same explicit check.
3. Test: a new test that patches `os.path.realpath` (and `os.path.islink`) to behave like 3.9.13
   (return the NUL path, never raise), and shows `rm \0` and `rm CLAUDE\0.md` refused and
   `ls a\0b` still allowed. Watch it fail with fix 1 removed, then pass. No existing assertion changes.
4. Merge origin/main into the branch first (it carries #100's CI timing limit).
Gates: the suite and `./check`. Commit `fix: refuse a NUL path without relying on realpath`. Append
"## Revision 4" to the audit. Clean tree, no push.

---

## Revision 5 (author, after the Revision 4 review: fix first; this section wins)

1. Blocker: the NUL check in `enforce._real` looks only at the word. A NUL in the folder the command
   runs from still fails open under 3.9.13 semantics: `git -C \0 rm CLAUDE.md`,
   `git -C \0 restore CLAUDE.md`, `git -C \0 mv CLAUDE.md x`, `git -C sub/\0/.. rm CLAUDE.md`,
   `bash -c 'git -C \0 rm CLAUDE.md'`, `cd \0 && rm CLAUDE.md`, `pushd \0; rm CLAUDE.md` are refused on
   current Python and allowed under the emulation. Fix: return `_UNRESOLVED` when `"\0"` is in the word
   OR in `cwd` (the joined path). Check every other place a folder from `cd`/`pushd`/`git -C` is
   joined before `realpath` and fail closed the same way.
2. Tests: make the 3.9.13 emulation faithful. Replace `realpath` with one that, on a NUL path, returns
   it made absolute (normpath of the join with cwd) without raising, and otherwise calls the real
   `realpath`, so links still resolve for non-NUL paths. Add every input above as a refused subtest
   under the emulation, keep `ls a\0b` and `git -C \0 rm foo` allowed or refused exactly as on current
   Python (decide each by running it on current Python first; the emulation must match it).
3. `guard.resolved`'s NUL check is never exercised (a mutation left every test green). Either add a
   test that fails without it, or remove it; no untested code.
4. Mutate: disable the new cwd part of the check and show the new subtests fail; revert, prove clean.
Gates: the suite and `./check`. Commit `fix: refuse a NUL in the folder a command runs from`.
Append "## Revision 5" to the audit. Clean tree, no push.
