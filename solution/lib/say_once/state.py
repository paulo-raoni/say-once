"""Per-session state in the plugin's data dir: ids, counters and hashes only.

A value is None, a bool, an int, a string of at most 64 characters, or a list of at most 500
such strings.

One JSON file per session, replaced atomically. Without a data dir (the CLI from
Claude's Bash, tests) every call is a no-op.
"""

import contextlib
import errno
import json
import os
import re
import stat
import tempfile
import time

try:
    import fcntl  # POSIX
except ImportError:  # native Windows has no fcntl; locked() takes the msvcrt path there
    fcntl = None

_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
MAX_STR = 64
MAX_ITEMS = 500


def _path(ctx):
    data_dir = getattr(ctx, "data_dir", None)
    if not data_dir:
        return None
    return os.path.join(data_dir, "session-%s.json" % ctx.session_id)


_NT_LOCK_BYTES = 1  # the lock covers the first byte; locking past the end of an empty file is allowed
_NT_BUSY = (errno.EACCES, 36)  # what msvcrt raises while another process holds it (36 is EDEADLOCK on Windows)
_NT_POLL = 0.02


def _lock_nt(fd, msvcrt, sleep=time.sleep):
    """Take the byte-range lock on `fd` (Windows), waiting for as long as another process holds it.

    LK_LOCK gives up after about 10 tries, so this loops on LK_NBLCK; any error other than
    contention is raised at once. The region starts at the file position, so it is set to 0 first.
    """
    while True:
        os.lseek(fd, 0, os.SEEK_SET)
        try:
            msvcrt.locking(fd, msvcrt.LK_NBLCK, _NT_LOCK_BYTES)
            return
        except OSError as e:
            if e.errno not in _NT_BUSY:
                raise
        sleep(_NT_POLL)


def _unlock_nt(fd, msvcrt):
    """Release the lock taken by _lock_nt: the same position and length."""
    os.lseek(fd, 0, os.SEEK_SET)
    msvcrt.locking(fd, msvcrt.LK_UNLCK, _NT_LOCK_BYTES)


@contextlib.contextmanager
def locked(path):
    """Exclusive lock on a lock file next to the session file, around a read-modify-write.

    flock on POSIX, msvcrt.locking on Windows; either waits without a time limit.
    """
    with lock_file(path[:-len(".json")] + ".lock"):
        yield


@contextlib.contextmanager
def lock_file(lock_path):
    """Exclusive lock on the file `lock_path` (made, with its folder, when missing), held for the
    with block: flock on POSIX, msvcrt.locking on Windows; either waits without a time limit."""
    folder = os.path.dirname(lock_path)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    fd = os.open(lock_path, os.O_RDWR | os.O_CREAT, 0o600)
    held = False  # Windows refuses to unlock a region that was never locked
    try:
        if os.name == "nt":
            import msvcrt
            _lock_nt(fd, msvcrt)
            held = True
        else:
            fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            if os.name == "nt":
                if held:
                    _unlock_nt(fd, msvcrt)
            else:
                fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def load(path):
    """The dict in the state file `path`; an empty dict when it is missing or unreadable."""
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def atomic_write(path, text):
    """Replace the file at `path` with `text`, all at once: write a temp file beside it, then
    rename it over the target, so a reader sees the old file or the new one, never half.

    The temp file is named .tmp-<random>.json and has mode 0600 (store.watch deletes leftovers
    by that name). The caller makes the folder.
    """
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(text)
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def save(path, data):
    """Write `data` to the state file `path` atomically, creating its folder."""
    os.makedirs(os.path.dirname(path), mode=0o700, exist_ok=True)
    atomic_write(path, json.dumps(data, sort_keys=True) + "\n")


def _check_str(value):
    if not isinstance(value, str):
        raise ValueError("state lists hold strings only")
    if len(value) > MAX_STR:
        raise ValueError("state values are ids, counters and hashes: string over 64 characters")


def _check(key, value):
    if not isinstance(key, str) or not _KEY.match(key):
        raise ValueError("state key must be a short lowercase name")
    if value is None or isinstance(value, (bool, int)):
        return
    if isinstance(value, str):
        _check_str(value)
        return
    if isinstance(value, list):
        if len(value) > MAX_ITEMS:
            raise ValueError("state lists hold at most 500 items")
        for item in value:
            _check_str(item)
        return
    raise ValueError("state values are ids, counters and hashes only")


def get(ctx, key, default=None):
    path = _path(ctx)
    if path is None:
        return default
    return load(path).get(key, default)


def set(ctx, key, value):  # noqa: A001 - the name is part of the module's API
    _check(key, value)
    path = _path(ctx)
    if path is None:
        return
    with locked(path):
        data = load(path)
        data[key] = value
        save(path, data)


def add_item(ctx, key, item):
    """Add `item` to the list at `key`, once."""
    _check(key, [item])
    path = _path(ctx)
    if path is None:
        return
    with locked(path):
        data = load(path)
        items = data.get(key)
        if items is None:
            items = []
        if not isinstance(items, list):
            raise ValueError("state key does not hold a list")
        if item in items:
            return
        items = items + [item]
        _check(key, items)
        data[key] = items
        save(path, data)


def has_item(ctx, key, item):
    items = get(ctx, key)
    return isinstance(items, list) and item in items


def reset(ctx, key):
    path = _path(ctx)
    if path is None or not os.path.exists(path):
        return
    with locked(path):
        data = load(path)
        if key in data:
            del data[key]
            save(path, data)


_SESSION_FILE = re.compile(r"^session-(?:[0-9a-fA-F-]{36}|unknown)\.(json|lock)$")
_TMP_FILE = re.compile(r"^\.tmp-.*\.json$")
SESSION_MAX_AGE = 7 * 86400
TMP_MAX_AGE = 86400
PRUNE_LIMIT = 1000


def _regular(path):
    """The lstat of `path` when it is a regular file (never a link), else None."""
    try:
        st = os.lstat(path)
    except OSError:
        return None
    return st if stat.S_ISREG(st.st_mode) else None


def _remove(path):
    try:
        os.unlink(path)
        return 1
    except OSError:
        return 0


def prune(ctx, now=None):
    """Delete old session files from the data dir, at most PRUNE_LIMIT per call; returns how many.

    Only these, by name: session-<id>.json over 7 days old (with its .lock), a .lock over 7
    days old with no .json, and .tmp-*.json over 1 day old. Never the current session's files,
    never a link or anything that is not a regular file, never usage.json, storewatch.json,
    rulepaths.json (the path digests), backstop.json or backstop.key. A session idle for 7 days
    and then resumed starts without its marks, so its rules are shown again.
    """
    folder = getattr(ctx, "data_dir", None)
    if not folder:
        return 0
    try:
        names = os.listdir(folder)
    except OSError:
        return 0
    now = time.time() if now is None else now
    present = frozenset(names)  # not set(): this module defines set()
    own = "session-%s." % ctx.session_id
    removed = 0
    for name in names:
        if removed >= PRUNE_LIMIT:
            break
        if name.startswith(own):
            continue
        path = os.path.join(folder, name)
        if _TMP_FILE.match(name):
            st, limit = _regular(path), TMP_MAX_AGE
        elif _SESSION_FILE.match(name):
            st, limit = _regular(path), SESSION_MAX_AGE
        else:
            continue
        if st is None or now - st.st_mtime <= limit:
            continue
        kind = _SESSION_FILE.match(name)
        if kind and kind.group(1) == "lock" and name[:-len(".lock")] + ".json" in present:
            continue  # its session file decides: it goes with the file, or stays with it
        removed += _remove(path)
        if kind and kind.group(1) == "json":
            lock = path[:-len(".json")] + ".lock"
            if _regular(lock) is not None:
                removed += _remove(lock)
    return removed
