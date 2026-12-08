# 0019. One Python launch per call; a too-old Python is handed back

**Status:** Accepted, 2026-12-07, by the owner ("make the wrapper start faster, on main first").

## Context

`bin/say-once` used to start Python twice on every call: once to ask whether it was 3.9 or newer,
once to run `lib/say_once_run.py`. Every hook pays that start in real use, and the suite makes
about 409 wrapper calls. The extra start is 8 to 19 ms of a call of about 90 to 170 ms.

## Decision

The wrapper picks the first usable candidate (executable, not on the skip list) and `exec`s it. The
entry `lib/say_once_run.py` checks the version first, in syntax any Python 3 parses, before it reads
stdin or imports anything of say-once. If the Python is too old, the entry replaces itself
(`os.execv`) with `/bin/sh` running the wrapper, with the rejected interpreter added to
`SAY_ONCE_INTERNAL_SKIP` (colon-joined). The wrapper skips every listed path, so the next candidate,
or the "say-once is off" output, is reached exactly as before. The wrapper exports
`SAY_ONCE_INTERNAL_PY`, `SAY_ONCE_INTERNAL_WRAPPER` and `SAY_ONCE_INTERNAL_SKIP`; the entry removes
all three before it imports say-once, so git and other children never see them. The candidate path
comes from the wrapper, not from `sys.executable`, which on macOS is often another path (the
Command Line Tools shim, pyenv and Homebrew links). The loop bound: the entry hands back only a
path that is not already on the list; otherwise it exits 0 silently. If `execv` fails it does the
same (fail open). No say-once process waits on another: the wrapper becomes Python, and Python
becomes the wrapper, so the process tree is as before and stdin is never read before the final
Python.

> **On Windows (Git Bash), added in S8 step W2.** Native Windows Python cannot hand back the
> POSIX way: `os.execv` does not replace the process, and Git Bash rewrites the `SAY_ONCE_INTERNAL_*`
> values on the way in. So on Windows only, the wrapper runs each candidate as a child process and
> waits for it. When the wrapper started it, a too-old Python exits with code 87, and the wrapper
> tries the next candidate, then gives the same off output as elsewhere. Any other exit code is
> passed to the caller unchanged. On Windows, then, the wrapper process stays alive while say-once
> runs; on macOS and Linux nothing changes.

Behaviour change, accepted by the owner: a candidate that is executable but crashes before the entry
runs (a broken install) is no longer skipped. Its error and exit code reach the caller; hooks still
exit 0 through `; exit 0` in `hooks.json`. A too-old or non-executable candidate is skipped as before.

## Alternatives considered

- A cache of the chosen interpreter on disk: it would have to be re-validated on every use, which
  costs the launch it saves, and a stale path is a failure that survives a Python upgrade.
- The entry prints the off output itself: two byte-exact strings in two languages, and a hand-back
  is still needed on macOS to try the next candidate.
- Keep the check on macOS only: Linux changes anyway, and there would be two code paths.
- Run Python as a child and fall through on a reserved exit code: breaks the `exec` shape and still
  cannot see a crash before the entry.

## Consequences

- The entry must stay parseable by any Python 3 above the version check: no f-strings, annotations or
  walrus there. A test walks its syntax tree and checks the check comes first.
- The Darwin branch is tested on a test-only copy of the wrapper with its four absolute paths
  replaced; shipped code has no test seam for it.

## Decided in

- The owner's answer of 2026-12-07, and `plan/s8/wrapper-speed/critique.md` (finding 1, accepted by
  the author in `plan/status.md`).
