"""Rules a person already wrote: lines in CLAUDE.md, CLAUDE.local.md and .claude/rules/*.md that
forbid a backticked command or path are enforced as rules with `w-` ids, without a copy.

Reads, at the project root only: CLAUDE.md, .claude/CLAUDE.md, CLAUDE.local.md, then
.claude/rules/*.md (top level, at most 20, sorted). Never a nested CLAUDE.md, never a file above
the root or in the home folder; a link out of the project, a file over 256 KiB and a rules file
whose front matter has `paths:` are skipped. `@` imports are not followed.

Stores two things, neither holding the text of a line:
- `<project>/.say-once/written/<w-id>.json`: `{"id", "mode", "strikes"}`, written only when a
  strike is counted and deleted when the rule is lifted or ends (store.watch keeps only this shape).
- `<data dir>/written.json`, a per-person cache: file stamps, the rules found (id, file, line,
  check, blame date), ids that ended with a reason, and the saved rule ids seen last.

The id is `w-` and 8 hex of a hash of the scrubbed, normalized line, so the rule survives the
line moving, re-wrapping its spaces or changing case; any other edit is a new line.
"""

import hashlib
import importlib
import json
import os
import re
import time

from say_once import common, gitrun, secrets, state
from say_once import store as store_mod

ID_RE = re.compile(r"^w-[0-9a-f]{8}$")
ID_IN_TEXT = re.compile(r"\bw-[0-9a-f]{8}\b")
LEDGER = "written.json"
DIR = os.path.join(".say-once", "written")
FILE_MAX = 256 * 1024
RULES_MAX = 20
BLAME_BUDGET = 0.15      # seconds of git blame in one SessionStart
NAMED_MAX = 5
_FILLER = frozenset(("in", "this", "the", "repo", "repository", "project", "codebase"))
_USE_NOT = re.compile(r"\buse\s+([\w.-]+)\s*,?\s+not\s+([\w.-]+)\b", re.I)
_AVOID = re.compile(r"\bavoid\s+(?=\w+ing\b)", re.I)
_PATH_END = re.compile(r"\.\w{1,5}$")
_MODES = ("remind", "block")


def _enforce():
    """enforce, loaded at call time: it imports this module."""
    # Loaded by name; the cycle enforce <-> written stays: a top-level import would load written
    # (and tidy) in every process that loads enforce, and change what secrets.own_text returns.
    return importlib.import_module("say_once.enforce")


def _tidy():
    # Loaded by name; the cycle remember -> written -> tidy -> remember stays, for the same reason.
    return importlib.import_module("say_once.tidy")


# ---------------------------------------------------------------- the files

def _candidates(root):
    """[(rel, path)] of the files that may hold written rules and pass the stat checks."""
    real_root = os.path.realpath(root)
    rel_list = ["CLAUDE.md", ".claude/CLAUDE.md", "CLAUDE.local.md"]
    try:
        names = sorted(n for n in os.listdir(os.path.join(root, ".claude", "rules"))
                       if n.endswith(".md"))[:RULES_MAX]
    except OSError:
        names = []
    rel_list += [".claude/rules/" + n for n in names]
    out = []
    for rel in rel_list:
        path = os.path.join(root, rel)
        try:
            real = os.path.realpath(path)
            if not (real == real_root or real.startswith(real_root + os.sep)):
                continue
            st = os.stat(path)
        except OSError:
            continue
        if not os.path.isfile(real) or st.st_size > FILE_MAX:
            continue
        out.append((rel, path))
    return out


def source_files(root):
    return [rel for rel, _ in _candidates(root)]


def _signature(root):
    sig = {}
    for rel, path in _candidates(root):
        try:
            st = os.stat(path)
        except OSError:
            continue
        sig[rel] = [st.st_size, st.st_mtime_ns, st.st_ino, st.st_ctime_ns]
    try:
        names = sorted(os.listdir(os.path.join(root, ".claude", "rules")))
    except OSError:
        names = []
    return {"files": sig, "names": names}


def _read_file(path):
    """The one function that opens a source file."""
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            return f.read(FILE_MAX + 1)
    except OSError:
        return None


def read_file(path):
    """The text of a source file, or None. Other modules call this one; it goes through
    `_read_file`, so a test that patches `_read_file` still sees every call."""
    return _read_file(path)


def readable(rel, text):
    """True when the reader would still read `text` as the content of the file `rel`: not over the
    size limit and, for a rules file, no `paths:` front matter."""
    if len(text.encode("utf-8", "replace")) > FILE_MAX:
        return False
    return not (rel.startswith(".claude/rules/") and _scoped_front_matter(text))


def _scoped_front_matter(text):
    if not text.startswith("---"):
        return False
    end = text.find("\n---", 3)
    return end != -1 and re.search(r"(?m)^paths\s*:", text[:end]) is not None


# ---------------------------------------------------------------- the extractor

def _plain(enforce, line):
    return " ".join(enforce.plain_words(line).split())


def _tail_ok(plain, prefix):
    """True when, after every mention of `prefix`, the rest of its clause holds only the words of
    a plain ban ("by hand", "in this repo"): "on main" or "from a laptop" make the line vague."""
    enforce = _enforce()
    pattern = r"(?<![\w.-])" + r"\s+".join(re.escape(w) for w in prefix.split()) + r"(?![\w-])"
    allowed = enforce.CMD_TAIL | _FILLER
    found = False
    for m in re.finditer(pattern, plain, re.I):
        end = enforce.CLAUSE_END.search(plain, m.end())
        rest = plain[m.end():end.start() if end else len(plain)]
        for word in rest.split():
            if word.strip(".,;:!?()\"'").lower() not in allowed:
                return False
        found = True
    return found


_DIRECT_VERBS = frozenset(("run", "use", "call", "execute", "invoke", "type", "ever"))


def _directly_banned(plain, span):
    """True when every mention of `span` is banned outright: a negation, or "instead of", with at
    most run / use / call / execute / invoke / type between it and the command. "Do not forget to
    run `npm test`" and "Never skip `npm run lint`" remind; they do not ban."""
    enforce = _enforce()
    pattern = r"(?<![\w.-])" + r"\s+".join(re.escape(w) for w in span.split()) + r"(?![\w-])"
    found = False
    for m in re.finditer(pattern, plain, re.I):
        start = 0
        for c in enforce.CLAUSE_END.finditer(plain, 0, m.start()):
            start = c.end()
        words = [w.strip(".()\"'").lower() for w in plain[start:m.start()].split()]
        while words and words[-1] in _DIRECT_VERBS:
            words.pop()
        direct = bool(words) and (words[-1] in enforce.NEGATIONS
                                  or words[-2:] == ["instead", "of"])
        if not (direct or enforce.BANNED_AFTER.search(plain[m.end():])):
            return False
        found = True
    return found


_GIT_VERBS = ("commit", "push", "rebase", "merge", "tag")
_FLAG_SPAN = re.compile(r"^--[a-z0-9][a-z0-9-]*$", re.I)


def _flag_check(line, plain, enforce):
    """A lone backticked long flag that a clause bans right after a git verb ("Never commit with
    `--no-verify`") gives `{"tool": "Bash", "prefix": "git commit", "flag": "--no-verify"}`. Only
    when the line gives no other command check. The short form (`-n`) is not read."""
    if enforce.CMD_CONDITIONAL.search(plain):
        return None
    for m in enforce.BACKTICKED.finditer(line):
        flag = m.group(1).strip()
        if not _FLAG_SPAN.match(flag):
            continue
        tail = r"(?<![\w.-])" + re.escape(flag) + r"(?![\w-])"
        mentions = list(re.finditer(tail, plain, re.I))
        verbs = list(re.finditer(r"(?<![\w.-])(" + "|".join(_GIT_VERBS)
                                 + r")\s+(?:(?:with|using|passing)\s+)?" + tail, plain, re.I))
        if not mentions or len(verbs) != len(mentions):
            continue
        for v in verbs:
            start = 0
            for c in enforce.CLAUSE_END.finditer(plain, 0, v.start()):
                start = c.end()
            if not enforce.negated_before(plain[start:v.start()]):
                break
        else:
            if _tail_ok(plain, flag):
                return {"tool": "Bash", "prefix": "git " + verbs[0].group(1).lower(),
                        "flag": flag}
    return None


def _command_check(line, enforce):
    plain = _plain(enforce, line)
    found = []
    for m in enforce.BACKTICKED.finditer(line):
        span = " ".join(m.group(1).split())
        if span and enforce.CMD_WORD.match(span.split()[0]) \
                and span.split()[0].lower() in enforce.TOOLS:
            found.append((m.start(), span))
    for m in _USE_NOT.finditer(plain):
        a, b = m.group(1).lower(), m.group(2).lower()
        if a in enforce.TOOLS and b in enforce.TOOLS:
            found.append((m.start(2), m.group(2)))
    for _, span in sorted(found):
        if enforce.forbids_command(plain, span) and _directly_banned(plain, span) \
                and _tail_ok(plain, span):
            return {"tool": "Bash", "prefix": span}
    return _flag_check(line, plain, enforce)


def _path_check(line, root, enforce):
    from say_once import scope
    text = _AVOID.sub("never ", line)
    for m in enforce.BACKTICKED.finditer(line):
        span = m.group(1).strip()
        if not span or " " in span or span.startswith(("/", "~")) or ".." in span \
                or "://" in span:
            continue
        if "/" not in span and not _PATH_END.search(span):
            continue
        base = os.path.basename(span.rstrip("/"))
        if base in ("CLAUDE.md", "CLAUDE.local.md") or span.startswith(".claude/"):
            continue
        glob = scope.normalize_pattern(span, root)
        check = enforce.derive_check({"text": text, "scope": {"paths": [glob]}, "check": None})
        if check:
            return check
    return None


def extract_line(line, root, env=None):
    """The check a line gives (`{"tool": "Bash", "prefix": ...}` or `{"tool": "Edit", "glob":
    ...}`), or None. Commands first, then paths; a check holding a secret gives none."""
    enforce = _enforce()
    check = _command_check(line, enforce) or _path_check(line, root, enforce)
    if not check:
        return None
    if env is None:
        env = secrets.load_env_values(root)
    if enforce.holds_secret(check.get("prefix") or check.get("glob"), env):
        return None
    return check


def _hash_id(norm):
    return "w-" + hashlib.sha256(b"say-once written\0" + norm.encode("utf-8", "replace")
                                 ).hexdigest()[:8]


def _norm(text):
    return " ".join(text.split()).casefold()


def _key(check, root=None):
    """What a check bans, for comparing: a path pattern goes through scope.normalize_pattern, so
    `migrations`, `migrations/` and `migrations/**` are one."""
    if not isinstance(check, dict) or check.get("forbid"):
        return None
    if check.get("prefix"):
        if check.get("flag"):
            return ("cmd", check["prefix"], check["flag"])
        return ("cmd", check["prefix"])
    if check.get("glob"):
        from say_once import scope
        return ("path", scope.normalize_pattern(check["glob"], root))
    return None


def _lines(text, root, env):
    """(number, id, check, scrubbed line) for each line of `text` that gives a rule."""
    for n, line in _tidy().instruction_lines(text):
        check = extract_line(line, root, env)
        if check:
            shown = " ".join(secrets.scrub(line, env)[0].split())
            yield n, _hash_id(_norm(shown)), check, shown


def line_ids(text, root, env):
    return {i for _, i, _, _ in _lines(text, root, env)}


def _scan(root, env):
    """Every written rule in the files now, in reading order, with the line text (in memory)."""
    found, ids, keys, ticks = [], set(), set(), set()
    enforce = _enforce()
    for rel, path in _candidates(root):
        text = _read_file(path)
        if text is None or (rel.startswith(".claude/rules/") and _scoped_front_matter(text)):
            continue
        for _, line in _tidy().instruction_lines(text):
            for m in enforce.BACKTICKED.finditer(line):
                ticks.add(" ".join(m.group(1).split()))
        for n, rid, check, shown in _lines(text, root, env):
            key = _key(check)
            if rid in ids or key in keys:
                continue
            ids.add(rid)
            keys.add(key)
            found.append({"id": rid, "file": rel, "line": n, "check": check, "text": shown})
    return {"found": found, "ticks": ticks, "files": {rel for rel, _ in _candidates(root)}}


# ---------------------------------------------------------------- strikes and mode, in the project

def _states(root):
    out = {}
    folder = os.path.join(root, DIR)
    try:
        names = os.listdir(folder)
    except OSError:
        return out
    for name in names:
        if not (name.endswith(".json") and ID_RE.match(name[:-5])):
            continue
        try:
            with open(os.path.join(folder, name), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            continue
        if isinstance(data, dict) and data.get("id") == name[:-5] and data.get("mode") in _MODES \
                and isinstance(data.get("strikes"), int) and not isinstance(data["strikes"], bool):
            out[name[:-5]] = data
    return out


def record(ctx, rid, mode, strikes):
    """Strike or lift: write the three-key file, or delete it when the rule is a plain reminder."""
    folder = os.path.join(ctx.root, DIR)
    path = os.path.join(folder, rid + ".json")
    if mode == "remind" and not strikes:
        drop(ctx.root, rid)
        return
    os.makedirs(folder, exist_ok=True)
    state.atomic_write(path, json.dumps({"id": rid, "mode": mode, "strikes": strikes},
                                        sort_keys=True) + "\n")


def drop(root, rid):
    try:
        os.unlink(os.path.join(root, DIR, rid + ".json"))
    except OSError:
        pass


# ---------------------------------------------------------------- the ledger

def _empty():
    return {"sig": None, "rules": [], "ended": {}, "saved_seen": None}


def _read_ledger(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return _empty()
    if not isinstance(data, dict):
        return _empty()
    led = _empty()
    if isinstance(data.get("rules"), list):
        led["rules"] = [r for r in data["rules"] if isinstance(r, dict)
                        and isinstance(r.get("id"), str) and ID_RE.match(r["id"])
                        and isinstance(r.get("file"), str) and isinstance(r.get("line"), int)
                        and isinstance(r.get("check"), dict)]
    if isinstance(data.get("ended"), dict):
        led["ended"] = {k: v for k, v in data["ended"].items() if isinstance(v, dict)}
    if isinstance(data.get("saved_seen"), list):
        led["saved_seen"] = [i for i in data["saved_seen"] if isinstance(i, str)][:500]
    if isinstance(data.get("sig"), dict):
        led["sig"] = data["sig"]
    return led


def _write_ledger(path, led):
    state.atomic_write(path, json.dumps(led, sort_keys=True) + "\n")


def _saved_check(rule):
    enforce = _enforce()
    return rule.get("check") or enforce.derive_command_check(rule) or enforce.derive_check(rule)


def _covering(saved, root=None):
    """({id of a written line: saved id}, {check key: saved id}) for the active saved rules."""
    by_id, by_key = {}, {}
    for rule in saved:
        sid = rule.get("id")
        text = rule.get("text") or ""
        by_id.setdefault(_hash_id(_norm(text)), sid)
        try:
            key = _key(_saved_check(rule), root)
        except Exception:
            key = None
        if key:
            by_key.setdefault(key, sid)
    return by_id, by_key


def _blame_date(root, rel, n):
    r = gitrun.run(root, ["blame", "--porcelain", "-L", "%d,%d" % (n, n), "--", rel], 1,
                   confined=True)
    if r is None or r[0] != 0:
        return ""
    first = r[1].split("\n", 1)[0].split()
    if not first or set(first[0]) == {"0"}:
        return ""
    m = re.search(r"(?m)^author-time (\d+)$", r[1])
    if not m:
        return ""
    return time.strftime("%Y-%m-%d", time.gmtime(int(m.group(1))))


def _end_reason(old, scan):
    value = old["check"].get("flag") or _value(old["check"])
    if old["file"] not in scan["files"]:
        return "%s was removed" % old["file"]
    if value in scan["ticks"]:
        return "its line in %s changed" % old["file"]
    return "its line was removed from %s" % old["file"]


def _value(check):
    if check.get("prefix") and check.get("flag"):
        return "%s %s" % (check["prefix"], check["flag"])
    return check.get("prefix") or check.get("glob") or ""


def _rule(entry, state_, text=""):
    st = state_.get(entry["id"]) or {}
    date = entry.get("date") or ""
    return {
        "id": entry["id"], "text": text, "why": "written in %s line %d" % (entry["file"],
                                                                         entry["line"]),
        "said_at": date + "T00:00:00Z" if date else "", "said_by": "person", "said_by_name": "",
        "scope": {"paths": [], "commands": [], "keywords": []}, "check": entry["check"],
        "mode": st.get("mode", "remind"), "strikes": st.get("strikes", 0), "status": "active",
        "written": {"file": entry["file"], "line": entry["line"], "date": date},
    }


def _cover(entries, saved, states, old_ids, ended, root=None):
    """Mark each entry covered by a saved rule (unless it is blocked); True when anything moved."""
    by_id, by_key = _covering(saved, root)
    moved = False
    for e in entries:
        sid = None
        if (states.get(e["id"]) or {}).get("mode") != "block":
            sid = by_id.get(e["id"]) or by_key.get(_key(e["check"], root))
        if sid and not e.get("covered"):
            e["covered"] = sid
            moved = True
            if e["id"] in old_ids:
                ended[e["id"]] = {"check": _value(e["check"]),
                                  "reason": "a saved rule %s now covers it" % sid}
        elif not sid and e.get("covered"):
            del e["covered"]
            moved = True
    return moved


def _env_values(root):
    """The .env values for a scan, read only when there is a file to scan: with none, no line is
    scrubbed and the walk over the project would be for nothing."""
    return secrets.load_env_values(root) if _candidates(root) else []


def load(ctx, force=False, texts=False, blame=False, saved=None):
    """The active written rules. With a data dir the files are read again only when their stamps
    changed (or with `force`, `texts` or `blame`); the rest comes from the ledger. `texts` fills
    each rule's `text` (scrubbed), which the ledger does not hold. Rules the files no longer
    state move to `ended` with their reason."""
    root = ctx.root
    if saved is None:
        saved = common.rules(ctx, "active")
    states = _states(root)
    data_dir = getattr(ctx, "data_dir", None)
    if not data_dir:
        scan = _scan(root, _env_values(root))
        entries = [dict(f, date="") for f in scan["found"]]
        _cover(entries, saved, states, set(), {}, root)
        texts_by = {f["id"]: f["text"] for f in scan["found"]}
        return [_rule(e, states, texts_by.get(e["id"], "")) for e in entries
                if not e.get("covered")]
    path = os.path.join(data_dir, LEDGER)
    sig = _signature(root)
    led = _read_ledger(path)
    if not (force or texts or blame) and led["sig"] == sig:
        entries = led["rules"]
        if _cover(entries, saved, states, {e["id"] for e in entries}, led["ended"], root):
            try:
                _write_ledger(path, led)
            except OSError:
                pass
        return [_rule(e, states) for e in entries if not e.get("covered")]
    try:
        with state.locked(path):
            led = _read_ledger(path)
            return _refresh(ctx, path, led, sig, saved, states, blame)
    except OSError:
        return []


def _refresh(ctx, path, led, sig, saved, states, blame):
    """Read the files, move what is gone to `ended`, save the ledger. Under the ledger's lock."""
    root = ctx.root
    old = {e["id"]: e for e in led["rules"]}
    texts_by = {}
    scan = _scan(root, _env_values(root))
    new = []
    for f in scan["found"]:
        o = old.get(f["id"], {})
        entry = {"id": f["id"], "file": f["file"], "line": f["line"], "check": f["check"],
                 "date": o.get("date", "")}
        if o.get("covered"):
            entry["covered"] = o["covered"]
        if blame and (not entry["date"] or (o and (o["file"], o["line"])
                                            != (f["file"], f["line"]))):
            entry["moved"] = True
        new.append(entry)
        texts_by[f["id"]] = f["text"]
    now_ids = {e["id"] for e in new}
    for rid, o in old.items():
        if rid not in now_ids:
            led["ended"][rid] = {"check": _value(o["check"]), "reason": _end_reason(o, scan)}
            drop(root, rid)
    for rid in now_ids:
        led["ended"].pop(rid, None)
    deadline = time.monotonic() + BLAME_BUDGET
    for e in new:
        if e.pop("moved", False) and time.monotonic() < deadline:
            e["date"] = _blame_date(root, e["file"], e["line"])
    _cover(new, saved, states, set(old), led["ended"], root)
    for rid in list(states):
        if rid not in now_ids:
            drop(root, rid)
    led["rules"], led["sig"] = new, sig
    if led["rules"] or led["ended"] or sig["files"] or led["saved_seen"] is not None:
        _write_ledger(path, led)  # a project with no instruction file keeps no ledger
    return [_rule(e, states, texts_by.get(e["id"], "")) for e in led["rules"]
            if not e.get("covered")]


# ---------------------------------------------------------------- finding a copy, for `add`

def find(root, text=None, check=None):
    """The written rule (a dict with id, file, line) that `text` or `check` repeats, or None."""
    env = secrets.load_env_values(root)
    want_id = _hash_id(_norm(text)) if text else None
    want_key = _key(check, root)
    for f in _scan(root, env)["found"]:
        if f["id"] == want_id or (want_key and _key(f["check"], root) == want_key):
            return f
    return None


# ---------------------------------------------------------------- the session-start line

def session_line(ctx, active_saved, scrub):
    """One line naming what ended since the last session, or None. Clears `ended` and records the
    saved ids now active. `scrub` cleans one field."""
    data_dir = getattr(ctx, "data_dir", None)
    if not data_dir:
        return None
    path = os.path.join(data_dir, LEDGER)
    with state.locked(path):
        led = _read_ledger(path)
        seen = led["saved_seen"]
        names = []
        for rid, e in led["ended"].items():
            names.append("%s (`%s`): %s" % (rid, scrub(str(e.get("check", ""))),
                                            scrub(str(e.get("reason", "")))))
        if seen:
            now = {r["id"] for r in active_saved}
            store = common.store(ctx)
            for rid in seen:
                if rid in now:
                    continue
                rule = store.get(rid) if store_mod.ID_RE.match(rid) else None
                if rule is None:
                    names.append("%s: its rule file was removed" % rid)
                elif rule["status"] == "expired":
                    continue
                elif rule["status"] != "active":
                    why = rule["status"] + (": " + " ".join(rule["status_reason"].split())
                                            if rule["status_reason"] else "")
                    names.append("%s (%s): %s" % (rid, scrub(" ".join(rule["text"].split())),
                                                  scrub(why)))
        led["ended"] = {}
        led["saved_seen"] = sorted(r["id"] for r in active_saved)
        _write_ledger(path, led)
    if not names:
        return None
    shown = names[:NAMED_MAX]
    extra = len(names) - len(shown)
    return "say-once: since the last session %d rule%s ended: %s%s." % (
        len(names), "" if len(names) == 1 else "s", "; ".join(shown),
        " and %d more" % extra if extra else "")


def note_saved(ctx, active_saved):
    """At Stop: record the saved ids now active, only when the set changed."""
    data_dir = getattr(ctx, "data_dir", None)
    if not data_dir:
        return
    path = os.path.join(data_dir, LEDGER)
    ids = sorted(r["id"] for r in active_saved)
    seen = _read_ledger(path)["saved_seen"]
    if seen is not None and set(ids) <= set(seen):
        return
    with state.locked(path):
        led = _read_ledger(path)
        led["saved_seen"] = sorted(set(led["saved_seen"] or []) | set(ids))
        _write_ledger(path, led)
