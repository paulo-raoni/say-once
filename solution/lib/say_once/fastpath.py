"""The early exit of a hook that has nothing to do, before say-once's modules load (review finding 8).

PreToolUse runs for Read, Glob and Grep only so that a path rule comes in before a file in its
folder is read (ADR 0013). Most projects have no such rule, and importing the modules costs most of
the hook's time, so the entry (say_once_run.py) asks `skip_hook` first. It imports only os and json,
and it errs towards running the hook: any rule file it cannot read counts as a path rule.
"""

import json
import os

READ_TOOLS = ("Read", "Glob", "Grep")


def project_root(start=None):
    """The one project-root function: walk up to the first folder holding .say-once/ or .git."""
    if start is None:
        start = (os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("SAY_ONCE_PROJECT")
                 or os.getcwd())
    start = os.path.abspath(start)
    folder = start
    while True:
        if os.path.isdir(os.path.join(folder, ".say-once")):
            return folder
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return start
        folder = parent


def _has_path_rule(root):
    folder = os.path.join(root, ".say-once", "rules")
    try:
        names = os.listdir(folder)
    except FileNotFoundError:
        return False
    except OSError:
        return True
    for name in names:
        if not name.endswith(".json"):
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                rule = json.load(f)
            if rule.get("status") != "active":
                continue
            paths = (rule.get("scope") or {}).get("paths")
        except Exception:
            return True
        if paths:
            return True
    return False


def skip_hook(event, payload, root=None):
    """True when the hook can return at once: a PreToolUse for Read, Glob or Grep in a project
    with no active rule scoped to a path. Anything else, or any doubt, is False."""
    try:
        if event != "PreToolUse" or not isinstance(payload, dict) \
                or payload.get("tool_name") not in READ_TOOLS:
            return False
        return not _has_path_rule(root if root is not None else project_root())
    except Exception:
        return False
