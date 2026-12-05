"""Per-session state in the plugin's data dir: ids, counters and hashes only.

A value is None, a bool, an int, a string of at most 64 characters, or a list of at most 500
such strings.

One JSON file per session, replaced atomically. Without a data dir (the CLI from
Claude's Bash, tests) every call is a no-op.
"""

import contextlib
import fcntl
import json
import os
import re
import tempfile

_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
MAX_STR = 64
MAX_ITEMS = 500


def _path(ctx):
    data_dir = getattr(ctx, "data_dir", None)
    if not data_dir:
        return None
    return os.path.join(data_dir, "session-%s.json" % ctx.session_id)


@contextlib.contextmanager
def _locked(path):
    """Exclusive lock on a lock file next to the session file, around a read-modify-write."""
    folder = os.path.dirname(path)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    fd = os.open(path[:-len(".json")] + ".lock", os.O_RDWR | os.O_CREAT, 0o600)
    try:
        fcntl.flock(fd, fcntl.LOCK_EX)
        yield
    finally:
        try:
            fcntl.flock(fd, fcntl.LOCK_UN)
        finally:
            os.close(fd)


def _load(path):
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


def _save(path, data):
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
    return _load(path).get(key, default)


def set(ctx, key, value):  # noqa: A001 - the name is part of the module's API
    _check(key, value)
    path = _path(ctx)
    if path is None:
        return
    with _locked(path):
        data = _load(path)
        data[key] = value
        _save(path, data)


def add_item(ctx, key, item):
    """Add `item` to the list at `key`, once."""
    _check(key, [item])
    path = _path(ctx)
    if path is None:
        return
    with _locked(path):
        data = _load(path)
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
        _save(path, data)


def has_item(ctx, key, item):
    items = get(ctx, key)
    return isinstance(items, list) and item in items


def reset(ctx, key):
    path = _path(ctx)
    if path is None or not os.path.exists(path):
        return
    with _locked(path):
        data = _load(path)
        if key in data:
            del data[key]
            _save(path, data)
