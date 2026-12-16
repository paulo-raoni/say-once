"""Entry point run by bin/say-once. Run as a script, so only lib/ is on sys.path, never the cwd.

The version check comes first, in syntax any Python 3 parses (no f-strings, annotations or walrus),
because the wrapper no longer starts Python once just to ask its version (ADR 0019). A too-old
Python hands back to the wrapper, which skips it and tries the next candidate or goes off.
"""

import os
import sys

if sys.version_info < (3, 9):
    _py = os.environ.get("SAY_ONCE_INTERNAL_PY", "")
    _wrapper = os.environ.get("SAY_ONCE_INTERNAL_WRAPPER", "")
    _skip = os.environ.get("SAY_ONCE_INTERNAL_SKIP", "")
    if _wrapper == "1":
        # Started by the wrapper's Windows branch (the only one that sets "1"): os.execv does not
        # replace the process there, so there is no hand-back. The wrapper runs each candidate as
        # a child and 87 means "too old, try the next one" (ADR 0019). This holds for a Cygwin or
        # MSYS Python too, whose os.name is "posix".
        sys.exit(87)
    # Not already rejected: the bound that stops a hand-back loop.
    if _py and _wrapper and _py not in _skip.split(":"):
        os.environ["SAY_ONCE_INTERNAL_SKIP"] = _skip + ":" + _py if _skip else _py
        try:
            os.execv("/bin/sh", ["/bin/sh", _wrapper] + sys.argv[1:])
        except OSError:
            pass
    sys.exit(0)  # fail open: a hook never fails the session

for _name in ("SAY_ONCE_INTERNAL_PY", "SAY_ONCE_INTERNAL_WRAPPER", "SAY_ONCE_INTERNAL_SKIP"):
    os.environ.pop(_name, None)


def _skip(event, raw):
    """True when a PreToolUse read has no path rule to show: the hook answers nothing without
    loading say-once's modules (review finding 8). Any error means False: the full hook runs."""
    try:
        import json
        from say_once import fastpath
        return fastpath.skip_hook(event, json.loads(raw) if raw.strip() else {})
    except Exception:
        return False


if __name__ == "__main__":
    if sys.argv[1:3] == ["hook", "PreToolUse"]:
        import io
        _raw = sys.stdin.read()
        if _skip("PreToolUse", _raw):
            sys.exit(0)
        sys.stdin = io.StringIO(_raw)
    from say_once.main import run  # noqa: E402
    sys.exit(run(sys.argv[1:]))
