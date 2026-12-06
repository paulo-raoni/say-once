"""The one place say-once runs git: a read-only call with a timeout.

Every call sets GIT_OPTIONAL_LOCKS=0, so a read such as `git status` never takes the index
lock and cannot make the person's own git command fail. The caller picks the timeout, and says
whether git may look for a repository above the project folder (`confined`).
"""

import os
import subprocess

_DROPPED = frozenset((
    "GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
    "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR", "GIT_NAMESPACE"))


def environment(root, confined):
    """The environment for a git call in `root`.

    Not confined (remember, enforce): the process environment, so git may find a repository
    above `root`, as the person's own git would. Confined (expire, the secret scrubber): git
    stops at the folder above `root`, never asks for a password, and ignores GIT_DIR,
    GIT_WORK_TREE and GIT_INDEX_FILE, so a rule's condition is always judged on this project's
    own repository. It also reads only this repository's own objects and config: it never
    fetches a missing object from a remote (GIT_NO_LAZY_FETCH, git 2.45 and later), never
    applies replace refs, and drops GIT_OBJECT_DIRECTORY, GIT_ALTERNATE_OBJECT_DIRECTORIES,
    GIT_COMMON_DIR, GIT_NAMESPACE and every GIT_CONFIG_* variable (injected config, other
    people's objects).
    """
    env = dict(os.environ)
    env["GIT_OPTIONAL_LOCKS"] = "0"
    if confined:
        env["GIT_CEILING_DIRECTORIES"] = os.path.dirname(os.path.abspath(root))
        env["GIT_TERMINAL_PROMPT"] = "0"
        for name in list(env):
            if name in _DROPPED or name.startswith("GIT_CONFIG_"):
                del env[name]
        env["GIT_NO_LAZY_FETCH"] = "1"
        env["GIT_NO_REPLACE_OBJECTS"] = "1"
    return env


def run(root, args, timeout, input_text=None, confined=False):
    """Run `git <args>` in `root`: (returncode, stdout text), or None when git is missing, times
    out or cannot start. stdout is not stripped; stderr is dropped."""
    try:
        out = subprocess.run(
            ["git"] + list(args), cwd=root, env=environment(root, confined),
            stdin=subprocess.DEVNULL if input_text is None else None,
            input=None if input_text is None else input_text.encode("utf-8", "surrogateescape"),
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, timeout=timeout, check=False)
    except (OSError, subprocess.SubprocessError, ValueError):
        return None
    return out.returncode, out.stdout.decode("utf-8", "replace")
