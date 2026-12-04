"""Per-session state in the plugin's data dir: ids, counters and hashes only.

One JSON file per session, replaced atomically. Without a data dir (the CLI from
Claude's Bash, tests) every call is a no-op.
"""

import json
import os
import re
import tempfile

_KEY = re.compile(r"^[a-z][a-z0-9_]{0,63}$")
MAX_STR = 64


def _path(ctx):
    data_dir = getattr(ctx, "data_dir", None)
    if not data_dir:
        return None
    return os.path.join(data_dir, "session-%s.json" % ctx.session_id)


def _load(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _save(path, data):
    folder = os.path.dirname(path)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=folder, prefix=".tmp-", suffix=".json")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, sort_keys=True)
            f.write("\n")
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


def _check(key, value):
    if not isinstance(key, str) or not _KEY.match(key):
        raise ValueError("state key must be a short lowercase name")
    if value is None or isinstance(value, (bool, int)):
        return
    if isinstance(value, str):
        if len(value) > MAX_STR:
            raise ValueError("state values are ids, counters and hashes: string over 64 characters")
        return
    raise ValueError("state values are ids, counters and hashes only")


def get(ctx, key, default=None):
    path = _path(ctx)
    if path is None:
        return default
    return _load(path).get(key, default)


def set(ctx, key, value):  # noqa: A001 - the API name is fixed by the slice plan
    _check(key, value)
    path = _path(ctx)
    if path is None:
        return
    data = _load(path)
    data[key] = value
    _save(path, data)


def reset(ctx, key):
    path = _path(ctx)
    if path is None or not os.path.exists(path):
        return
    data = _load(path)
    if key in data:
        del data[key]
        _save(path, data)
