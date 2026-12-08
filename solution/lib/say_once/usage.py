"""Which scoped rules never come up: a per-machine usage log in the plugin data folder.

The log is `usage.json` in `ctx.data_dir` (never in the project): when each session started, and
per rule the last day the plugin acted on it and how often. Only ids, hashes, stamps and counts
go into it: no rule text and no secret. Without a data folder every call does nothing.
"""

import datetime
import hashlib
import json
import os

from say_once import common, paths, state
from say_once import store as store_mod

MIN_AGE_DAYS = 14        # a rule must be at least this old to be judged
MIN_SESSIONS = 10        # and this many sessions must have started since it was saved
QUIET_DAYS = 30          # a rule acted on within this many days is in use
QUIET_SESSIONS = 10      # ... or within this many sessions
NUDGE_EVERY_DAYS = 7     # the nudge comes at most this often per project
MAX_BYTES = 64 * 1024    # the file is kept under this size
MAX_SESSIONS = 300       # the newest session starts that are kept
LIST_MAX = 5             # rules named in one nudge
TEXT_LEN = 80            # characters of a rule's text in the nudge

FILE = "usage.json"
_STAMP = "%Y-%m-%dT%H:%M:%SZ"


def _path(ctx):
    data_dir = getattr(ctx, "data_dir", None)
    return os.path.join(data_dir, FILE) if data_dir else None


def _now(ctx):
    return store_mod.stamp(ctx.now)


def _empty():
    return {"v": 1, "sessions": [], "rules": {}, "nudged": "", "nudged_ids": ""}


def _load(path):
    data = state.load(path)
    out = _empty()
    if isinstance(data.get("sessions"), list):
        out["sessions"] = [s for s in data["sessions"]
                           if isinstance(s, list) and len(s) == 2
                           and all(isinstance(x, str) for x in s)]
    if isinstance(data.get("rules"), dict):
        out["rules"] = {k: v for k, v in data["rules"].items()
                        if store_mod.ID_RE.match(str(k)) and isinstance(v, dict)
                        and isinstance(v.get("last"), str) and isinstance(v.get("n"), int)}
    for key in ("nudged", "nudged_ids"):
        if isinstance(data.get(key), str):
            out[key] = data[key]
    return out


def _size(data):
    return len(json.dumps(data, sort_keys=True))


def _trim(ctx, data):
    """Keep the file under the cap: inactive rules first, then the oldest sessions and rules."""
    data["sessions"] = data["sessions"][-MAX_SESSIONS:]
    if _size(data) <= MAX_BYTES:
        return
    try:
        live = set(r["id"] for r in common.rules(ctx, "active"))
    except Exception:
        live = set(data["rules"])
    for rid in [k for k in data["rules"] if k not in live]:
        del data["rules"][rid]
    while _size(data) > MAX_BYTES and len(data["sessions"]) > MIN_SESSIONS:
        data["sessions"] = data["sessions"][1:]
    for rid in sorted(data["rules"], key=lambda k: data["rules"][k]["last"]):
        if _size(data) <= MAX_BYTES:
            break
        del data["rules"][rid]


def _update(ctx, change):
    path = _path(ctx)
    if path is None:
        return
    try:
        with state.locked(path):
            data = _load(path)
            change(data)
            _trim(ctx, data)
            state.save(path, data)
    except Exception:  # the log is a convenience: it never breaks the hook that feeds it
        pass


def record(ctx, rule_id):
    """The plugin acted on this rule: keep the day and count it."""
    if not isinstance(rule_id, str) or not store_mod.ID_RE.match(rule_id):
        return

    def change(data):
        old = data["rules"].get(rule_id) or {"n": 0}
        data["rules"][rule_id] = {"last": _now(ctx), "n": min(old["n"] + 1, 1000000)}
    _update(ctx, change)


def record_session(ctx):
    """A session started: keep its time once per session id (never for the id "unknown")."""
    sid = getattr(ctx, "session_id", None)
    if not isinstance(sid, str) or sid == "unknown":
        return
    digest = hashlib.sha256(sid.encode("utf-8")).hexdigest()[:12]

    def change(data):
        if all(s[1] != digest for s in data["sessions"]):
            data["sessions"].append([_now(ctx), digest])
    _update(ctx, change)


# ---------------------------------------------------------------- judging

def _days(a, b):
    """Whole days from stamp a to stamp b."""
    fa = datetime.datetime.strptime(a, _STAMP)
    fb = datetime.datetime.strptime(b, _STAMP)
    return (fb - fa).days


def _after(sessions, stamp, inclusive):
    return sum(1 for s in sessions if (s[0] >= stamp if inclusive else s[0] > stamp))


def candidate(rule):
    """Only rules that apply to something: project-wide, block and struck rules are never judged."""
    return (not store_mod.is_global(rule) and rule["status"] == "active"
            and rule["mode"] != "block" and rule["strikes"] == 0)


def unused(ctx, rules, data=None):
    """[(rule, age_days, sessions_since_use)] for the rules that never come up."""
    path = _path(ctx)
    if path is None:
        return []
    data = data or _load(path)
    now = _now(ctx)
    out = []
    for rule in rules:
        if not candidate(rule):
            continue
        try:
            age = _days(rule["said_at"], now)
        except ValueError:
            continue
        since_saved = _after(data["sessions"], rule["said_at"], True)
        if age < MIN_AGE_DAYS or since_saved < MIN_SESSIONS:
            continue
        use = data["rules"].get(rule["id"])
        if use is None:
            out.append((rule, age, since_saved))
            continue
        since_use = _after(data["sessions"], use["last"], False)
        if _days(use["last"], now) >= QUIET_DAYS and since_use >= QUIET_SESSIONS:
            out.append((rule, age, since_use))
    return out


def _ids_hash(items):
    return hashlib.sha256(" ".join(sorted(r["id"] for r, _, _ in items)).encode()).hexdigest()[:12]


def due_nudge(ctx, rules):
    """The unused rules to name now, or []: once per NUDGE_EVERY_DAYS, and only if the set changed.

    Records the nudge when it returns rules.
    """
    path = _path(ctx)
    if path is None:
        return []
    data = _load(path)
    if len(data["sessions"]) < MIN_SESSIONS:
        return []
    now = _now(ctx)
    if data["nudged"]:
        try:
            if _days(data["nudged"], now) < NUDGE_EVERY_DAYS:
                return []
        except ValueError:
            pass
    items = unused(ctx, rules(), data)
    if not items:
        return []
    digest = _ids_hash(items)
    if digest == data["nudged_ids"]:
        return []

    def change(d):
        d["nudged"], d["nudged_ids"] = now, digest
    _update(ctx, change)
    return items


def short(text):
    """One line, cut to TEXT_LEN characters."""
    text = " ".join(str(text).split())
    return text if len(text) <= TEXT_LEN else text[:TEXT_LEN - 3].rstrip() + "..."


def nudge_text(items, scrub):
    """The SessionStart line: the rules never acted on, at most LIST_MAX, with the way to retire."""
    items = sorted(items, key=lambda t: (-t[2], t[0]["id"]))
    shown = items[:LIST_MAX]
    least = min(n for _, _, n in items)
    lines = ["say-once: %d rule%s never came up in the last %d sessions (use is counted on this "
             "machine only). Ask the person whether to retire %s. A rule for files that are "
             "rarely touched may still be worth keeping."
             % (len(items), "" if len(items) == 1 else "s", least,
                "it" if len(items) == 1 else "them")]
    for rule, age, n in shown:
        lines.append(paths.own_commands("- %s (%d days old): %s. To retire: say-once forget %s --why "
                     "\"never came up in %d sessions\"",
                     rule["id"], age, short(scrub(rule["text"])), rule["id"], n))
    if len(items) > len(shown):
        lines.append("and %d more." % (len(items) - len(shown)))
    return "\n".join(lines)
