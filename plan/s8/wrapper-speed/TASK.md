# S8 lane "wrapper-speed": one Python launch per say-once call, same behaviour

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).

Source: the owner's answer of 2026-12-07: "make the wrapper start faster, on main first; the Windows
branch merges main afterwards and W2 builds on it. Same behaviour, measured before and after on a hook
and on the suite; no interpreter path cached on disk unless it is re-validated on use."

Why: every call of `solution/bin/say-once` starts Python twice: once in `good()` to check the version,
once to run `lib/say_once_run.py`. The suite makes about 409 wrapper calls (critique of the old
suite-speed lane, `plan/s8/suite-speed/critique.md` in the main checkout, read-only: one call is 84 to
110 ms, of which the extra launch is about 10 to 25 ms). Every hook pays the same cost in real use.

## Setup
Branch `perf/s8-wrapper-speed`, worktree `.worktrees/wrapper-speed`, from main. Audit
`plan/s8/wrapper-speed/audit.md`, committed, model recorded. Owns `solution/bin/say-once`,
`solution/lib/say_once_run.py`, a new ADR `docs/adr/0019-*.md` and its line in `docs/adr/README.md`,
new test files, and lines in `docs/*.md` that describe the wrapper only if they become false. Not
`tests/` files of other lanes, not `.github/`, not README.md. Never `git stash`. Do not push.

## The behaviour that must not change
Read the wrapper in full first. All of this stays exactly as it is, byte for byte where output is
concerned:
- the candidate order and rules: on Darwin, `/opt/homebrew/bin/python3`, then `/usr/local/bin/python3`,
  then `/usr/bin/python3` only when `xcode-select -p` succeeds (never touch the shim otherwise); a
  candidate that is too old (< 3.9) or does not run is skipped and the next one is tried; elsewhere,
  `command -v python3`; `SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1` as today;
- with no usable Python, or no `lib/say_once_run.py`: the SessionStart JSON line, the `status` line,
  exit 0, nothing else;
- `PYTHONDONTWRITEBYTECODE=1`, `-s -E -B`, run as a script so the cwd is never on `sys.path`;
- the process that Claude Code started ends up being the Python process (today `exec`), so a hook
  timeout that kills that process stops say-once, and stdin reaches say-once unread;
- POSIX `sh` only (dash on Ubuntu), no bashisms.

## Change
Make the normal path one Python launch. Suggested design (you may choose another that keeps every
point above; say why in the audit): the wrapper `exec`s the first candidate directly; the entry
`say_once_run.py` checks the version first, in syntax that any Python 3 parses (no f-strings, no
walrus, no annotations), before reading stdin or importing anything of say-once. When the version is
too old, the entry hands back to the wrapper (for example `os.execv` of `/bin/sh` on the wrapper with
an environment variable naming the rejected interpreter, which the wrapper skips and which the entry
removes on the normal path), so the next candidate, or the "off" path, is reached exactly as today.
No interpreter path is cached on disk. If you find a cache that is re-validated on every use and is
clearly better, stop and write why in the audit instead of building it.

Tests, fail-first on main where they can be: a too-old interpreter (a fake `python3` script on PATH
that reports 3.8 through `sys.version_info` the way the real check reads it, or prints nothing and
exits 1) gives the same "off" output as today for SessionStart and `status`; on a fake Darwin
(`uname` stub) a too-old first candidate falls through to the next; the normal path launches Python
exactly once (count launches with a wrapper `python3` on PATH that logs each start); stdin reaches
the hook unchanged. The existing wrapper tests stay green unchanged.

Measure, three runs each, before and after, with load average: one hook call (`hook PreToolUse` with
a small JSON on stdin) timed over 50 calls; and the serial suite `python3 -B -m unittest discover -s
tests`. Record the table in the audit.

ADR 0019, short: why one launch, the hand-back for a too-old interpreter, why no cache.

Mutations, prediction first: make the entry skip the version check; make the wrapper keep the old
`good()` launch on the normal path (the launch-count test must fail).

## Gates
The suite (timed), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `claude plugin validate solution`,
`./check`, `sh -n` and `dash -n` on the wrapper, `git merge-tree` against origin/main. Conventional
Commits (`perf:`, `test:`, `docs:`), no attribution, clean tree. Aim for 3 hours.

---

## Revision 1 (author, after `plan/s8/wrapper-speed/critique.md`, verdict accept with changes; this section wins)

Read the critique in full at `/home/raoni/projects/say-once/plan/s8/wrapper-speed/critique.md` (main
checkout, read-only). Apply findings 2 to 10 as written there. On finding 1, the author decided
(recorded in `plan/status.md`, "Decided while Paulo was away"): accept the change. The invariant now
reads: a candidate that is too old (< 3.9) is skipped, as today; a candidate that is not executable is
skipped, as today; a candidate that is executable but crashes before the entry runs is no longer
skipped: its error and exit code reach the caller (hooks still exit 0 through `; exit 0` in
hooks.json). Keep the "exits 1" fake as a test that pins this new behaviour, with a comment naming
this revision. Say it in ADR 0019 and in any `docs/` line about a missing or broken Python.

Concretely, from the critique:
- the `exec` invariant is the wording of finding 2;
- the hand-back uses `SAY_ONCE_INTERNAL_PY` and `SAY_ONCE_INTERNAL_SKIP` (colon-joined), exported by
  the wrapper, the wrapper path also exported by the wrapper; a loop bound; fail open (exit 0, silent)
  if `execve` fails; both variables removed on the normal path before say-once is imported
  (finding 3);
- the Darwin branch is tested on a test-only copy of the wrapper with the four absolute paths
  replaced, `lib/` beside it as a symlink, a `uname` stub on PATH, and a subprocess timeout on every
  such test; no test seam in shipped code (finding 4);
- the 3.8 fake handles the script form through `runpy.run_path`; the launch-count shim runs with
  `SAY_ONCE_TEST_ONLY_NO_FIXED_PYTHON_PATHS=1`; the audit says which new tests pass on main and which
  must fail there (finding 5);
- the AST gate on the entry, and the version check as the first statements (finding 6);
- interleaved before/after timing against a scratch `git archive` of main, medians, load averages
  (finding 7);
- the reviewer's third mutation is "the wrapper ignores the skip list" (finding 8); the executor
  does the two in the task.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/wrapper-speed/audit.md`, "## Landing review". Product code does not change. Fix
findings 1 and 2 as the review words them: the AST test also rejects positional-only parameters
(and annotations on them), `except*` (`TryStar`), `type` aliases (`TypeAlias`) and generic type
parameters, guarded with `getattr(ast, ...)` so the test still runs on Python 3.9, and its docstring
says that a bracketed `with` cannot be caught this way; `Entry.test_normal_path_removes_the_variables`
passes `-B` (the cause of the `__pycache__`). In the audit, add "## Fix round" and correct the hook
saving to the reviewer's interleaved figure (about 7 %, 100.9 ms to 93.5 ms), keeping your own
numbers as measured under load. One fix round: commit, clean tree, gates as before, plus
`tests/run-py39`, `claude plugin validate solution` and `./check`.
