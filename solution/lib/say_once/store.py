"""The rule store: the only writer of <root>/.say-once/rules/<id>.json.

Every write validates the record against the fixed schema, scrubs each free-text field,
then scrubs the serialized record with the system fields exempted, before anything
touches disk. Error messages name fields, never values.
"""

from __future__ import annotations

import copy
import datetime
import hashlib
import json
import os
import re
import shutil
import stat
import tempfile

from say_once import secrets, state

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

ID_RE = re.compile(r"^r\d{8}-[0-9a-f]{6}$")
SESSION_RE = re.compile(
    r"^(?:unknown|[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12})$")
SHA_RE = re.compile(r"^[0-9a-f]{40}$")
DATE_RE = re.compile(r"^\d{4}-\d{2}-\d{2}$")
STAMP_RE = re.compile(r"^\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}Z$")

FIELDS = (
    "id", "text", "why", "said_by", "said_by_name", "said_at", "source", "scope", "fails",
    "until", "anchors", "check", "mode", "strikes", "status", "status_reason", "supersedes",
    "superseded_by",
)
STATUSES = ("active", "expired", "stale", "retired", "superseded")
UNTIL_KINDS = ("date", "path_exists", "path_absent", "branch", "text")
TEXT_MAX = 300
QUOTE_MAX = 200
BLOCK_MAX_LINES = 25
BLOCK_START = "<!-- say-once:start -->"
BLOCK_END = "<!-- say-once:end -->"
BLOCK_HEADING = "## Agreed rules (say-once)"
NOT_GIVEN = "not given"


_MISSING = object()


class RuleError(ValueError):
    """A record that does not fit the schema. The message names a field, never a value."""


def new_id(now: datetime.datetime) -> str:
    return "r" + now.strftime("%Y%m%d") + "-" + os.urandom(3).hex()


def stamp(now: datetime.datetime) -> str:
    return now.astimezone(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def scope_path_key(path: object) -> str:
    """A path scope with its spelling removed, to compare two scopes: `src`, `src/`, `./src` and
    `src/**` all give `src`. `src/*` and `srcx` stay different."""
    text = re.sub(r"/{2,}", "/", str(path).replace("\\", "/"))
    while text.startswith("./"):
        text = text[2:]
    while True:
        if text.endswith("/**"):
            text = text[:-3]
        elif text.endswith("/") and len(text) > 1:
            text = text[:-1]
        else:
            return text


def is_global(rule: dict[str, Any]) -> bool:
    scope = rule.get("scope") or {}
    return not (scope.get("paths") or scope.get("commands") or scope.get("keywords"))


# ---------------------------------------------------------------- validation

def _str(value, field, allow_empty=True):
    if not isinstance(value, str):
        raise RuleError("%s must be text" % field)
    if not allow_empty and not value.strip():
        raise RuleError("%s must not be empty" % field)
    return value


def _str_list(value, field):
    if value is None:
        return []
    if not isinstance(value, list):
        raise RuleError("%s must be a list" % field)
    out = []
    for item in value:
        item = _str(item, field).strip()
        if item and item not in out:
            out.append(item)
    return out


def _id_list(value, field):
    out = _str_list(value, field)
    for item in out:
        if not ID_RE.match(item):
            raise RuleError("%s holds an id in the wrong format" % field)
    return out


def _date(value, field):
    _str(value, field)
    if not DATE_RE.match(value):
        raise RuleError("%s must be a date, YYYY-MM-DD" % field)
    try:
        datetime.date.fromisoformat(value)
    except ValueError:
        raise RuleError("%s must be a real date" % field) from None
    return value


def _only_keys(value, allowed, field):
    if not isinstance(value, dict):
        raise RuleError("%s must be an object" % field)
    unknown = [k for k in value if k not in allowed]
    if unknown:
        raise RuleError("%s has %d unknown key(s)" % (field, len(unknown)))


FORBID_MIN, FORBID_MAX = 2, 80


def _forbid(value):
    """The literal code a check forbids: 2 to 80 characters, one line, no space at either end."""
    value = _str(value, "check.forbid", allow_empty=False)
    if not FORBID_MIN <= len(value) <= FORBID_MAX:
        raise RuleError("check.forbid must be %d to %d characters" % (FORBID_MIN, FORBID_MAX))
    if "\n" in value or "\r" in value:
        raise RuleError("check.forbid must be on one line")
    if value != value.strip():
        raise RuleError("check.forbid cannot start or end with a space")
    return value


def validate(rec: dict[str, Any]) -> dict[str, Any]:
    """Return a normalized copy of `rec`, or raise RuleError."""
    _only_keys(rec, FIELDS, "rule")
    missing = [f for f in FIELDS if f not in rec]
    if missing:
        raise RuleError("rule is missing: %s" % ", ".join(missing))
    r = {}
    r["id"] = _str(rec["id"], "id")
    if not ID_RE.match(r["id"]):
        raise RuleError("id is not in the format r<YYYYMMDD>-<6 hex>")
    r["text"] = _str(rec["text"], "text", allow_empty=False).strip()
    if len(r["text"]) > TEXT_MAX:
        raise RuleError("text is over %d characters: shorten it" % TEXT_MAX)
    r["why"] = _str(rec["why"], "why").strip() or NOT_GIVEN
    if rec["said_by"] not in ("person", "claude"):
        raise RuleError("said_by must be person or claude")
    r["said_by"] = rec["said_by"]
    r["said_by_name"] = _str(rec["said_by_name"], "said_by_name").strip()
    r["said_at"] = _str(rec["said_at"], "said_at")
    if not STAMP_RE.match(r["said_at"]):
        raise RuleError("said_at must be an ISO UTC time, YYYY-MM-DDTHH:MM:SSZ")

    _only_keys(rec["source"], ("session_id", "quote"), "source")
    sid = rec["source"].get("session_id", "unknown")
    if not isinstance(sid, str) or not SESSION_RE.match(sid):
        raise RuleError("source.session_id must be a UUID or unknown")
    quote = _str(rec["source"].get("quote", ""), "source.quote")
    if len(quote) > QUOTE_MAX:
        raise RuleError("source.quote is over %d characters" % QUOTE_MAX)
    r["source"] = {"session_id": sid, "quote": quote}

    _only_keys(rec["scope"], ("paths", "commands", "keywords"), "scope")
    r["scope"] = {k: _str_list(rec["scope"].get(k), "scope." + k)
                  for k in ("paths", "commands", "keywords")}
    r["fails"] = _str_list(rec["fails"], "fails")

    until = rec["until"]
    if until is None:
        r["until"] = None
    else:
        _only_keys(until, UNTIL_KINDS, "until")
        if len(until) != 1:
            raise RuleError("until holds exactly one condition")
        kind, value = next(iter(until.items()))
        if kind == "date":
            r["until"] = {"date": _date(value, "until.date")}
        elif kind == "branch":
            _only_keys(value, ("name", "tip"), "until.branch")
            name = _str(value.get("name", ""), "until.branch.name", allow_empty=False).strip()
            tip = value.get("tip")
            if tip is not None and (not isinstance(tip, str) or not SHA_RE.match(tip)):
                raise RuleError("until.branch.tip must be a 40-hex commit or null")
            r["until"] = {"branch": {"name": name, "tip": tip}}
        else:
            r["until"] = {kind: _str(value, "until." + kind, allow_empty=False).strip()}

    r["anchors"] = _str_list(rec["anchors"], "anchors")

    check = rec["check"]
    if check is None:
        r["check"] = None
    else:
        _only_keys(check, ("tool", "prefix", "glob", "forbid"), "check")
        if ("prefix" in check) == ("glob" in check):
            raise RuleError("check holds exactly one of prefix or glob")
        key = "prefix" if "prefix" in check else "glob"
        r["check"] = {"tool": _str(check.get("tool", ""), "check.tool", allow_empty=False),
                      key: _str(check[key], "check." + key, allow_empty=False)}
        if "forbid" in check:
            if key != "glob":
                raise RuleError("check.forbid needs a glob, not a prefix")
            r["check"]["forbid"] = _forbid(check["forbid"])

    if rec["mode"] not in ("remind", "block"):
        raise RuleError("mode must be remind or block")
    r["mode"] = rec["mode"]
    if not isinstance(rec["strikes"], int) or isinstance(rec["strikes"], bool) or rec["strikes"] < 0:
        raise RuleError("strikes must be a whole number, 0 or more")
    r["strikes"] = rec["strikes"]
    if rec["status"] not in STATUSES:
        raise RuleError("status must be one of: %s" % ", ".join(STATUSES))
    r["status"] = rec["status"]
    r["status_reason"] = _str(rec["status_reason"], "status_reason").strip()
    r["supersedes"] = _id_list(rec["supersedes"], "supersedes")
    sb = rec["superseded_by"]
    if sb is not None and (not isinstance(sb, str) or not ID_RE.match(sb)):
        raise RuleError("superseded_by holds an id in the wrong format")
    r["superseded_by"] = sb
    return r


# ---------------------------------------------------------------- scrubbing

# The path fields: the only ones a digest can vouch for. Commands, fails and check.prefix are
# not paths, and neither are the free-text fields. Each is (name, how to reach its strings).
PATH_FIELDS = ("scope.paths", "anchors", "until.path_exists", "until.path_absent", "check.glob")


def path_values(rec: object) -> list[tuple[Any, ...]]:
    """The (field, where, value) of every path string in a record (validated or only parsed).
    `where` is the key path to the string, so a caller can tell two equal strings apart. A shape
    that is not what the schema says yields nothing."""
    out = []  # type: ignore[var-annotated]  # a variable annotation would add a string to the function
    if not isinstance(rec, dict):
        return out
    scope = rec.get("scope")
    for name, holder, key in (("scope.paths", scope, "paths"), ("anchors", rec, "anchors")):
        items = holder.get(key) if isinstance(holder, dict) else None
        if isinstance(items, list):
            top = ("scope", "paths") if name == "scope.paths" else ("anchors",)
            out.extend((name, top + (i,), v) for i, v in enumerate(items) if isinstance(v, str))
    until = rec.get("until")
    if isinstance(until, dict):
        for kind in ("path_exists", "path_absent"):
            if isinstance(until.get(kind), str):
                out.append(("until." + kind, ("until", kind), until[kind]))
    check = rec.get("check")
    if isinstance(check, dict) and isinstance(check.get("glob"), str):
        out.append(("check.glob", ("check", "glob"), check["glob"]))
    return out


def _scrub_free_text(rec, env_values, hits, trusted=None):
    """Scrub every free-text field in place, with the entropy step. `trusted(field, value)`, when
    given, says a path value is byte for byte what say-once wrote: then only the random-name step
    is skipped for that value (secrets.trusting)."""
    def s(value, max_len=None, field=None):
        if field and trusted and trusted(field, value):
            with secrets.trusting():
                clean, found = secrets.scrub(value, env_values, max_len=max_len)
        else:
            clean, found = secrets.scrub(value, env_values, max_len=max_len)
        hits.update(found)
        return clean

    rec["text"] = s(rec["text"])
    rec["why"] = s(rec["why"])
    rec["said_by_name"] = s(rec["said_by_name"])
    rec["source"]["quote"] = s(rec["source"]["quote"], QUOTE_MAX)
    for k in ("paths", "commands", "keywords"):
        rec["scope"][k] = [s(v, field="scope.paths" if k == "paths" else None)
                           for v in rec["scope"][k]]
    rec["fails"] = [s(v) for v in rec["fails"]]
    rec["anchors"] = [s(v, field="anchors") for v in rec["anchors"]]
    until = rec.get("until")
    if until:
        for kind in ("path_exists", "path_absent", "text"):
            if kind in until:
                until[kind] = s(until[kind], field="until." + kind if kind != "text" else None)
        if "branch" in until:
            until["branch"]["name"] = s(until["branch"]["name"])
    if rec.get("check"):
        for k in ("tool", "prefix", "glob", "forbid"):
            if k in rec["check"]:
                rec["check"][k] = s(rec["check"][k], field="check.glob" if k == "glob" else None)
    rec["status_reason"] = s(rec["status_reason"])


def _is_env_value(value, env_values):
    """True when `value` equals a .env value, in any letter case."""
    if not isinstance(value, str) or not env_values:
        return False
    low = value.lower()
    return any(isinstance(v, str) and v.lower() == low for v in env_values)


def _pop_system(rec, env_values=(), hits=None):
    """Remove the system fields (validated by format) and return them.

    A session id or a branch tip that equals a .env value is replaced (unknown, null) and
    counted as a hit: the format check alone cannot tell a UUID key from a session id.
    """
    system = {k: rec.pop(k) for k in
              ("id", "said_at", "said_by", "mode", "strikes", "status", "supersedes",
               "superseded_by")}
    system["session_id"] = rec["source"].pop("session_id")
    if _is_env_value(system["session_id"], env_values):
        system["session_id"] = "unknown"
        if hits is not None:
            hits.add(".env value")
    until = rec.get("until") or {}
    if "date" in until:
        system["until_date"] = until.pop("date")
    if "branch" in until:
        system["tip"] = until["branch"].pop("tip")
        if _is_env_value(system["tip"], env_values):
            system["tip"] = None
            if hits is not None:
                hits.add(".env value")
    return system


def _put_system(rec, system):
    for k in ("id", "said_at", "said_by", "mode", "strikes", "status", "supersedes",
              "superseded_by"):
        rec[k] = system[k]
    rec["source"]["session_id"] = system["session_id"]
    if "until_date" in system:
        rec["until"]["date"] = system["until_date"]
    if "tip" in system:
        rec["until"]["branch"]["tip"] = system["tip"]


def scrub_record(rec: dict[str, Any], env_values: Any, trusted: Any = None) -> tuple[dict[str, Any], list[str]]:
    """Full scrub of a validated record. Returns (clean_record, hits). `trusted` is as in
    _scrub_free_text."""
    hits = set()  # type: ignore[var-annotated]  # same
    rec = copy.deepcopy(rec)
    _scrub_free_text(rec, env_values, hits, trusted)
    system = _pop_system(rec, env_values, hits)
    text = json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False)
    clean, found = secrets.scrub(text, env_values, use_entropy=False)
    if found:
        hits.update(found)
        try:
            rec = json.loads(clean)
        except ValueError:
            raise RuleError("a secret could not be removed cleanly: rephrase the rule") from None
    _put_system(rec, system)
    return validate(rec), sorted(hits)


# ---------------------------------------------------------------- block

def rule_line(rule: dict[str, Any]) -> str:
    text = " ".join(rule["text"].split())
    why = " ".join(rule["why"].split())
    if rule["said_by"] == "person":
        who = rule["said_by_name"] or "the person"
    else:
        who = "Claude"
    return "- %s (why: %s; %s, %s)" % (text, why, who, rule["said_at"][:10])


def block_rules(rules: list[dict[str, Any]]) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """Split active global rules into (in the block, left out): newest 25 are in."""
    active = [r for r in rules if r["status"] == "active" and is_global(r)]
    active.sort(key=lambda r: (r["said_at"], r["id"]))
    if len(active) <= BLOCK_MAX_LINES:
        return active, []
    return active[-BLOCK_MAX_LINES:], active[:-BLOCK_MAX_LINES]


def render_block(rules: list[dict[str, Any]]) -> str:
    shown, _ = block_rules(rules)
    lines = [BLOCK_START, BLOCK_HEADING, ""]
    lines += [rule_line(r) for r in shown]
    lines.append(BLOCK_END)
    return "\n".join(lines)


# A fence line as CommonMark reads it: at most three spaces of indent, then three or more backticks
# or tildes. A closing fence uses the same character, is at least as long, and has nothing after it.
_FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})(.*)$")


def block_spans(text: str) -> tuple[list[tuple[int, int]], Optional[str]]:
    """(spans, problem) for the managed blocks in `text` (review finding 4, ADR 0024 and 0026).

    A marker counts only when it stands on a line of its own, indented by at most three spaces,
    outside a fenced code block: one quoted inline, in backticks, in a fence or in an indented code
    block is text. A fence closes only on a line of the same character, at least as long, with
    nothing after it. Each span is (start, end) of a well-formed block, markers included, in order.
    `problem` names the first malformed marker (an end with no start, a start inside an open block,
    a start never closed) or a code fence never closed, with its line number; when it is set the
    caller must not write the file. A byte order mark that opens the text is not part of line 1."""
    spans: list[tuple[int, int]] = []
    start, start_line, fence, fence_line, pos = None, 0, None, 0, 0
    for number, line in enumerate(text.splitlines(True), 1):
        if number == 1 and line.startswith("\ufeff"):
            # A byte order mark (third review) is not text: an editor that re-saves the file with
            # one must not turn the start marker on line 1 into "no start marker". It stays as is.
            pos, line = 1, line[1:]
        body = line.rstrip("\r\n")
        m = _FENCE.match(body)
        if fence is not None:
            if m and m.group(1)[0] == fence[0] and len(m.group(1)) >= len(fence) \
                    and not m.group(2).strip():
                fence = None
            pos += len(line)
            continue
        if m and not (m.group(1)[0] == "`" and "`" in m.group(2)):
            fence, fence_line = m.group(1), number
            pos += len(line)
            continue
        indent = len(body) - len(body.lstrip(" "))
        bare = body.strip() if indent <= 3 and not body.lstrip(" ").startswith("\t") else None
        if bare == BLOCK_START:
            if start is not None:
                return spans, ("a second start marker on line %d inside the block opened on line %d"
                               % (number, start_line))
            start, start_line = pos + line.index(BLOCK_START), number
        elif bare == BLOCK_END:
            if start is None:
                return spans, "an end marker on line %d with no start marker before it" % number
            spans.append((start, pos + line.index(BLOCK_END) + len(BLOCK_END)))
            start = None
        pos += len(line)
    if fence is not None:
        return spans, ("a code fence opened on line %d and never closed, so say-once cannot tell "
                       "what is code" % fence_line)
    if start is not None:
        return spans, "a start marker on line %d with no end marker after it" % start_line
    return spans, None


def _read_claude_md(root):
    try:
        with open(os.path.join(root, "CLAUDE.md"), encoding="utf-8", newline="") as f:
            return f.read()
    except (OSError, UnicodeDecodeError):
        return None


def block_problem(root: str) -> Optional[str]:
    """What is malformed about the block markers in <root>/CLAUDE.md, or None."""
    text = _read_claude_md(root)
    return block_spans(text)[1] if text is not None else None


def block_on_disk(root: str) -> Optional[str]:
    """The managed block in <root>/CLAUDE.md, markers included, or None (also when the markers
    are malformed: no block is taken as the one on disk then)."""
    text = _read_claude_md(root)
    if text is None:
        return None
    spans, problem = block_spans(text)
    if problem or not spans:
        return None
    start, end = spans[0]
    return text[start:end]


def _norm(block):
    return "\n".join(line.rstrip() for line in block.strip().splitlines())


def printed(text: str, root: str, env: Optional[list[str]] = None) -> str:
    """`text` as the plugin prints it: scrubbed with the project's .env values, then with the
    values the output pass uses (what `say` applies). Claude applies the printed form, so a line
    whose reason the scrubber redacted ("(why: [secret] ...") is on disk in this form. `env` is
    the .env values when the caller already loaded them."""
    if env is None:
        env = secrets.load_env_values(root)
    clean, _ = secrets.scrub(text, env)
    clean, _ = secrets.scrub(clean, secrets.output_env_values(root))
    return clean


def printed_block(root: str, rules: list[dict[str, Any]], env: Optional[list[str]] = None) -> str:
    """The block as `say-once block` prints it (see printed)."""
    return printed(render_block(rules), root, env)


def block_matches(root: str, rules: list[dict[str, Any]]) -> bool:
    disk = block_on_disk(root)
    shown, _ = block_rules(rules)
    if disk is None:
        return not shown
    have = _norm(disk)
    return have == _norm(render_block(rules)) or have == _norm(printed_block(root, rules))


def in_block_on_disk(root: str, rule: dict[str, Any]) -> bool:
    disk = block_on_disk(root)
    if disk is None:
        return False
    lines = disk.splitlines()
    raw = rule_line(rule)
    return raw in lines or printed(raw, root) in lines


SYNC_OFF_ENV = "SAY_ONCE_CLAUDE_MD"  # "off": the plugin leaves CLAUDE.md to Claude and the person
WROTE = ("created", "appended", "replaced")
MALFORMED = "malformed"  # the markers are unmatched or nested: the file is left as it is


def _lock_folder() -> Optional[str]:
    """A folder for lock files that only this user can use, or None. The system temp folder is
    shared on Linux, so locks go in a say-once-<uid> folder in it, made with mode 0700 and used
    only when it is a real folder this user owns with no group or other bits (anyone else could
    otherwise hold the lock forever). Windows' temp folder is the user's own."""
    base = tempfile.gettempdir()
    if os.name == "nt" or not hasattr(os, "getuid"):
        return os.path.join(base, "say-once-locks")
    folder = os.path.join(base, "say-once-%d" % os.getuid())
    try:
        os.mkdir(folder, 0o700)
    except FileExistsError:
        pass
    except OSError:
        return None
    try:
        st = os.lstat(folder)
    except OSError:
        return None
    if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
        return None
    return folder


def claude_md_lock(root: str) -> Optional[str]:
    """The lock file held while a project's CLAUDE.md is read and written (review finding 9), or
    None when no safe folder for it exists. Outside the project: `.say-once/` holds rules only, and
    the command line has no data folder. One file serves every project, so nothing piles up in the
    temp folder (second review, ADR 0026); a write holds it for a few milliseconds. `root` is kept
    for the callers."""
    folder = _lock_folder()
    if folder is None:
        return None
    return os.path.join(folder, "claude-md.lock")


def sync_block(root: str, rules: list[dict[str, Any]], env: Optional[list[str]] = None) -> Optional[str]:
    """`_sync_block` under the CLAUDE.md lock, so two writers at once cannot lose a block line
    (review finding 9). Without a safe lock folder it runs unlocked, as before."""
    if os.environ.get(SYNC_OFF_ENV, "").strip().lower() in ("off", "0", "no", "false"):
        return "off"
    lock = claude_md_lock(root)
    if lock is None:
        return _sync_block(root, rules, env)
    with state.lock_file(lock):
        return _sync_block(root, rules, env)


def _sync_block(root: str, rules: list[dict[str, Any]], env: Optional[list[str]] = None) -> Optional[str]:
    """Write the managed block into <root>/CLAUDE.md so it holds the current unscoped rules
    (ADR 0020). Returns "created", "appended" or "replaced" after a write, "off" when the person
    turned it off (SAY_ONCE_CLAUDE_MD=off), "skipped" when the file is a link, not a regular file
    or not UTF-8 text, MALFORMED when a marker is unmatched or nested (ADR 0024: the file is left
    byte for byte; `block_problem` says which), and None when the file already holds this block.

    Only the text between the markers changes: the first block is replaced in place and any later
    copy is removed, so a rule line is never written twice. With no block on disk, one is added at
    the end only when some rule belongs in it. The block is the printed (scrubbed) form, so no
    .env value or secret shape reaches the file. A link is never written through."""
    if os.environ.get(SYNC_OFF_ENV, "").strip().lower() in ("off", "0", "no", "false"):
        return "off"
    path = os.path.join(root, "CLAUDE.md")
    try:
        st = os.lstat(path)
    except FileNotFoundError:
        st = None
    except OSError:
        return "skipped"
    if st is not None and (stat.S_ISLNK(st.st_mode) or not stat.S_ISREG(st.st_mode)):
        return "skipped"
    text = ""
    if st is not None:
        try:
            with open(path, "rb") as f:
                text = f.read().decode("utf-8")
        except (OSError, UnicodeDecodeError):
            return "skipped"
    block = printed_block(root, rules, env)
    newline = "\r\n" if "\r\n" in text else "\n"
    block = block.replace("\n", newline)
    spans, problem = block_spans(text)
    if problem:
        return MALFORMED
    if spans:
        (first_start, first_end), rest = spans[0], spans[1:]
        new = text[:first_start] + block
        pos = first_end
        for start, end in rest:
            between = text[pos:start]
            new += between.rstrip("\r\n") + newline if between.strip() else ""
            pos = end
            if text[pos:pos + len(newline)] == newline:
                pos += len(newline)
        new += text[pos:]
        how = "replaced"
    else:
        if not block_rules(rules)[0]:
            return None
        body = text.rstrip("\r\n")
        new = (body + newline + newline if body else "") + block + newline
        how = "appended" if st is not None else "created"
    if new == text:
        return None
    if st is not None:
        mode = stat.S_IMODE(st.st_mode)
    else:
        mask = os.umask(0)
        os.umask(mask)
        mode = 0o666 & ~mask
    _write_text(path, new, mode)
    return how


def _write_text(path, text, mode):
    """Replace `path` with `text` byte for byte (no newline translation), all at once, with `mode`."""
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path), prefix=".say-once-", suffix=".tmp")
    try:
        with os.fdopen(fd, "wb") as f:
            f.write(text.encode("utf-8"))
        try:
            os.chmod(tmp, mode)
        except OSError:
            pass
        os.replace(tmp, path)
    except BaseException:
        try:
            os.unlink(tmp)
        except OSError:
            pass
        raise


# ---------------------------------------------------------------- the store

# One count of every change to the rules folder, from any Store or from the watcher. The per-dispatch
# rule list (common.rules) is valid only while it matches, so a read after a write sees the write.
_WRITES = 0


def writes() -> int:
    return _WRITES


def _changed():
    global _WRITES
    _WRITES += 1


class Store(object):
    def __init__(self, root, now=None, env_values=None, data_dir=None):
        self.root = root
        self.data_dir = data_dir
        self._digests_cache = None
        self.dir = os.path.join(root, ".say-once", "rules")
        self.now = now or datetime.datetime.now(datetime.timezone.utc)
        self._env = env_values

    @property
    def env_values(self):
        if self._env is None:
            self._env = secrets.load_env_values(self.root)
        return self._env

    def _file(self, rule_id):
        if not isinstance(rule_id, str) or not ID_RE.match(rule_id):
            raise RuleError("rule id is not in the format r<YYYYMMDD>-<6 hex>")
        return os.path.join(self.dir, rule_id + ".json")

    # ------------------------------------------------ the path digests (owner's answer, 2026-12-07)
    # A path field may skip the random-name check on a rescan only if it is byte-identical to what
    # say-once last wrote. The proof is a sha256 kept in the per-person data folder, never in the
    # rule file. Without a data folder (or with a file that does not read), nothing is trusted and
    # every field is scrubbed in full, as before.

    def _digest(self, rule_id, field, value):
        text = "\0".join((self.root, rule_id, field, value))
        return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()

    def _load_digests(self):
        path = os.path.join(self.data_dir, PATHS_FILE) if self.data_dir else None
        if not path:
            return {}
        try:
            with open(path, encoding="utf-8") as f:
                rules = json.load(f)["rules"]
            if not isinstance(rules, dict):
                return {}
            return {i: frozenset(v) for i, v in rules.items()
                    if isinstance(v, list) and all(isinstance(d, str) and _DIGEST_RE.match(d)
                                                   for d in v)}
        except (OSError, ValueError, KeyError, TypeError, AttributeError):
            return {}

    def _digests(self):
        if self._digests_cache is None:
            self._digests_cache = self._load_digests()
        return self._digests_cache

    def _is_trusted(self, rule_id, field, value):
        if not self.data_dir or not isinstance(rule_id, str) or not isinstance(value, str):
            return False
        return self._digest(rule_id, field, value) in self._digests().get(rule_id, ())

    def _trust_for(self, rule_id):
        if not self.data_dir:
            return None
        return lambda field, value: self._is_trusted(rule_id, field, value)

    def _record_digests(self, rule, given):
        """Keep the digests of `rule`'s path values that were just given to say-once to write
        (`given(field, value)`), and those that already matched; drop the rest, and drop every
        entry of a rule that no longer has a file. Never from bytes only read off the disk."""
        if not self.data_dir:
            return
        try:
            current = self._load_digests()
            self._digests_cache = current
            rule_id = rule["id"]
            mine = set()
            for field, _, value in path_values(rule):
                if (given is not None and given(field, value)) or \
                        self._digest(rule_id, field, value) in current.get(rule_id, ()):
                    mine.add(self._digest(rule_id, field, value))
            live = {n[:-5] for n in self.files()} | {rule_id}
            new = {i: sorted(v) for i, v in current.items() if i in live and i != rule_id}
            if mine:
                new[rule_id] = sorted(mine)
            if new == {i: sorted(v) for i, v in current.items()}:
                return
            os.makedirs(self.data_dir, mode=0o700, exist_ok=True)
            state.atomic_write(os.path.join(self.data_dir, PATHS_FILE),
                               json.dumps({"rules": new}, sort_keys=True))
            self._digests_cache = {i: frozenset(v) for i, v in new.items()}
        except OSError:
            pass  # no digest is kept: the next scrub is a full one

    def _write(self, rec, given=None):
        """Scrub and write a record. `given(field, value)` names the path values say-once was
        handed to write (add, update); a rescan passes none, so it records nothing new."""
        valid = validate(rec)
        rec, hits = scrub_record(valid, self.env_values, self._trust_for(valid["id"]))
        os.makedirs(self.dir, exist_ok=True)
        try:
            state.atomic_write(self._file(rec["id"]),
                               json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n")
        finally:
            _changed()
        self._record_digests(rec, given)
        return rec, hits

    def add(self, fields):
        """Add a rule from caller fields; the store fills id, time and defaults."""
        rec = {
            "id": new_id(self.now), "text": "", "why": NOT_GIVEN, "said_by": "person",
            "said_by_name": "", "said_at": stamp(self.now),
            "source": {"session_id": "unknown", "quote": ""},
            "scope": {"paths": [], "commands": [], "keywords": []}, "fails": [], "until": None,
            "anchors": [], "check": None, "mode": "remind", "strikes": 0, "status": "active",
            "status_reason": "", "supersedes": [], "superseded_by": None,
        }
        for k in ("id", "said_at", "status", "superseded_by"):
            if k in fields:
                raise RuleError("%s is set by the store" % k)
        unknown = [k for k in fields if k not in FIELDS]
        if unknown:
            raise RuleError("rule has %d unknown key(s)" % len(unknown))
        rec.update(copy.deepcopy(fields))
        # Scrub and cap the quote before validation, so a long quote is cut, not refused.
        quote = rec.get("source", {}).get("quote")
        if isinstance(quote, str):
            rec["source"]["quote"], _ = secrets.scrub(quote, self.env_values, max_len=QUOTE_MAX)
        while os.path.exists(self._file(rec["id"])):
            rec["id"] = new_id(self.now)
        rule, self.last_hits = self._write(rec, given=lambda field, value: True)
        return rule

    def update(self, rule_id, changes):
        rec = self.get(rule_id)
        if rec is None:
            raise RuleError("no rule with that id")
        if "id" in changes:
            raise RuleError("id cannot change")
        unknown = [k for k in changes if k not in FIELDS]
        if unknown:
            raise RuleError("rule has %d unknown key(s)" % len(unknown))
        before = {(f, v) for f, _, v in path_values(rec)}
        top = {k for k in changes if k in ("scope", "anchors", "until", "check")}
        rec.update(copy.deepcopy(changes))
        # Only a value this call brought in is given to say-once to write; one carried over from
        # the file, which a hand edit may have changed, keeps a digest only if it already had one.
        rule, self.last_hits = self._write(
            rec, given=lambda field, value: field.split(".")[0] in top and
            (field, value) not in before)
        return rule

    def get(self, rule_id):
        path = self._file(rule_id)
        try:
            with open(path, encoding="utf-8") as f:
                return validate(json.load(f))
        except (OSError, ValueError):
            return None

    def files(self):
        try:
            names = sorted(os.listdir(self.dir))
        except OSError:
            return []
        return [n for n in names if n.endswith(".json") and not n.startswith(".")]

    def list(self, status=None):
        out = []
        for name in self.files():
            stem = name[:-5]
            if not ID_RE.match(stem):
                continue
            rule = self.get(stem)
            if rule is not None and (status is None or rule["status"] == status):
                out.append(rule)
        out.sort(key=lambda r: (r["said_at"], r["id"]))
        return out

    def overlapping(self, rule):
        """Active rules other than `rule` whose scope overlaps it, or both global."""
        out = []
        mine = rule["scope"]
        for other in self.list("active"):
            if other["id"] == rule["id"]:
                continue
            theirs = other["scope"]
            if is_global(rule) and is_global(other):
                out.append(other)
                continue
            if ({scope_path_key(x) for x in mine["paths"]}
                    & {scope_path_key(x) for x in theirs["paths"]}
                    or set(mine["commands"]) & set(theirs["commands"])
                    or {k.lower() for k in mine["keywords"]} & {k.lower() for k in theirs["keywords"]}):
                out.append(other)
        return out

    def render_block(self, rules=None):
        return render_block(self.list() if rules is None else rules)

    def _write_raw(self, path, text):
        """Atomically replace a file the re-scan skipped with its scrubbed text."""
        try:
            state.atomic_write(path, text)
        finally:
            _changed()

    @staticmethod
    def _take_system(rec, env_values=(), hits=None):
        """Remove the system fields that are valid by format from a raw record; return them.

        Those are never scrubbed (a session id is a UUID by design), except that a session id
        or a tip equal to a .env value is replaced by unknown or null. A system field that
        fails its format stays in the record and is scrubbed like any text.
        """
        def take(container, key, ok):
            if isinstance(container, dict) and key in container and ok(container[key]):
                return container.pop(key)
            return _MISSING

        def is_str(regex):
            return lambda v: isinstance(v, str) and bool(regex.match(v))

        plain = {
            "id": is_str(ID_RE), "said_at": is_str(STAMP_RE),
            "said_by": lambda v: v in ("person", "claude"),
            "mode": lambda v: v in ("remind", "block"),
            "strikes": lambda v: isinstance(v, int) and not isinstance(v, bool),
            "status": lambda v: v in STATUSES,
            "supersedes": lambda v: isinstance(v, list) and all(
                isinstance(i, str) and ID_RE.match(i) for i in v),
            "superseded_by": lambda v: v is None or (isinstance(v, str) and bool(ID_RE.match(v))),
        }
        out = {"plain": {}}
        for key, ok in plain.items():
            value = take(rec, key, ok)
            if value is not _MISSING:
                out["plain"][key] = value
        out["session_id"] = take(rec.get("source"), "session_id", is_str(SESSION_RE))
        if out["session_id"] is not _MISSING and _is_env_value(out["session_id"], env_values):
            out["session_id"] = "unknown"
            if hits is not None:
                hits.add(".env value")
        until = rec.get("until") if isinstance(rec.get("until"), dict) else None
        out["until_date"] = take(until, "date", is_str(DATE_RE))
        branch = until.get("branch") if until else None
        out["tip"] = take(branch, "tip", lambda v: v is None or (isinstance(v, str)
                                                                  and bool(SHA_RE.match(v))))
        if out["tip"] is not _MISSING and _is_env_value(out["tip"], env_values):
            out["tip"] = None
            if hits is not None:
                hits.add(".env value")
        return out

    @staticmethod
    def _put_back_system(rec, system):
        rec.update(system["plain"])
        if system["session_id"] is not _MISSING and isinstance(rec.get("source"), dict):
            rec["source"]["session_id"] = system["session_id"]
        until = rec.get("until") if isinstance(rec.get("until"), dict) else None
        if system["until_date"] is not _MISSING and until is not None:
            until["date"] = system["until_date"]
        if system["tip"] is not _MISSING and until and isinstance(until.get("branch"), dict):
            until["branch"]["tip"] = system["tip"]

    def _scrub_strings(self, value, hits, trusted=(), where=()):
        """Scrub every string in a parsed record, keys included, so the JSON always survives.
        A string at a position in `trusted` skips only the random-name step."""
        if isinstance(value, str):
            if where in trusted:
                with secrets.trusting():
                    clean, found = secrets.scrub(value, self.env_values, use_entropy=True)
            else:
                clean, found = secrets.scrub(value, self.env_values, use_entropy=True)
            hits.update(found)
            return clean
        if isinstance(value, list):
            return [self._scrub_strings(v, hits, trusted, where + (i,))
                    for i, v in enumerate(value)]
        if isinstance(value, dict):
            return {self._scrub_strings(k, hits): self._scrub_strings(v, hits, trusted, where + (k,))
                    for k, v in value.items()}
        return value

    def _placeholder(self, name):
        """The record that replaces a rule file too damaged to keep: same id, retired."""
        stem = name[:-len(".json")] if name.endswith(".json") else name
        return {
            "id": stem, "text": "(unreadable rule, redacted by say-once)", "why": NOT_GIVEN,
            "said_by": "claude", "said_by_name": "", "said_at": stamp(self.now),
            "source": {"session_id": "unknown", "quote": ""},
            "scope": {"paths": [], "commands": [], "keywords": []}, "fails": [], "until": None,
            "anchors": [], "check": None, "mode": "remind", "strikes": 0, "status": "retired",
            "status_reason": "redacted by say-once: unreadable", "supersedes": [],
            "superseded_by": None,
        }

    def _write_back(self, path, name, rec, clean_text):
        """Write a skipped file's scrubbed content; never leave a file without id or said_at."""
        if isinstance(rec, dict) and "id" in rec and "said_at" in rec:
            text = json.dumps(rec, indent=2, sort_keys=True, ensure_ascii=False) + "\n"
        elif rec is None and re.search(r'"id"\s*:\s*"[^"]+"', clean_text) and \
                re.search(r'"said_at"\s*:\s*"[^"]+"', clean_text):
            text = clean_text
        else:
            text = json.dumps(self._placeholder(name), indent=2, sort_keys=True,
                              ensure_ascii=False) + "\n"
        self._write_raw(path, text)

    def _rescan_file(self, name):
        """Re-scan one rule file. Returns (hit kinds, skipped, unknown keys removed, rewritten)."""
        path = os.path.join(self.dir, name)
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                raw = f.read()
        except OSError:
            return set(), True, 0, False
        try:
            parsed = json.loads(raw)
        except ValueError:
            parsed = None
        if not isinstance(parsed, dict):
            # Not a record: scrub the raw text, and keep it only if it still names its rule.
            clean, found = secrets.scrub(raw, self.env_values, use_entropy=True)
            if found:
                self._write_back(path, name, None, clean)
            return set(found), True, 0, bool(found)
        # System fields valid by format are set aside, so the entropy step cannot take a
        # session id or a commit for a secret; every other string, unknown keys included,
        # is scrubbed one by one, so the record always stays valid JSON.
        hits = set()
        system = self._take_system(parsed, self.env_values, hits)
        rule_id = system["plain"].get("id")
        trusted = {where for field, where, value in path_values(parsed)
                   if rule_id == name[:-5] and self._is_trusted(rule_id, field, value)}
        rec = self._scrub_strings(parsed, hits, trusted)
        self._put_back_system(rec, system)
        kinds = set(hits)

        extra = [k for k in rec if k not in FIELDS]
        known = {k: v for k, v in rec.items() if k in FIELDS}
        try:
            rule, more = scrub_record(validate(known), self.env_values,
                                      self._trust_for(known.get("id")))
            ok = name == rule["id"] + ".json"
        except RuleError:
            ok = False
        if not ok:
            if hits:
                self._write_back(path, name, rec, "")
            return kinds, True, 0, bool(hits)
        kinds.update(more)
        if hits or more or extra:
            self._write(rule)
            return kinds, False, len(extra), True
        return kinds, False, 0, False

    def rescan(self):
        """Re-scan every rule file with the full scrubber; redact in place.

        Returns (hit kinds, names of files skipped, count of unknown keys removed).
        A file that does not parse, validate or match its id is skipped and named, never its
        content. If it held a secret, its scrubbed content is still written back; a file that
        would then have no id or said_at is replaced by a retired placeholder with the same id.
        """
        kinds, skipped, unknown = set(), [], 0
        # A linked .say-once or rules folder is the watcher's to remove: never read or write
        # through it.
        if _is_link(os.path.join(self.root, ".say-once")) or _is_link(self.dir):
            return [], [], 0
        for name in self.files():
            found, skip, extra, _ = self._rescan_file(name)
            kinds.update(found)
            unknown += extra
            if skip:
                skipped.append(name)
        return sorted(kinds), skipped, unknown


# ---------------------------------------------------------------- the watcher

# The plugin writes exactly two kinds of file under .say-once/: rules/<id>.json and the
# temporary file a write is replaced from (state.atomic_write, prefix ".tmp-", suffix ".json").
TMP_RE = re.compile(r"^\.tmp-.*\.json$")
TMP_GRACE = 60            # seconds: a younger temp file may belong to a parallel `add`
WATCH_MAX_ENTRIES = 500   # rule files re-scanned per pass
WATCH_MAX_BYTES = 2 * 1024 * 1024
_FINGERPRINT = "storewatch.json"
# The digests of the path fields say-once wrote, in the data folder only (see Store._is_trusted).
PATHS_FILE = "rulepaths.json"
_DIGEST_RE = re.compile(r"^[0-9a-f]{64}$")
_REPARSE_POINT = 0x400    # Windows: a folder link or junction


class Watch(object):
    """What one pass did. Holds paths relative to the project, never content."""

    def __init__(self):
        self.count = 0          # files removed, plus rule files rewritten
        self.paths = []
        self.top_link = False   # .say-once itself was a link
        self.capped = False
        self.failed = []


def _is_link(path):
    """A symlink, or on Windows any reparse point (a junction is a folder link)."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    return stat.S_ISLNK(st.st_mode) or bool(getattr(st, "st_file_attributes", 0)
                                            & _REPARSE_POINT)


def _remove_link(path):
    """Remove the link, never its target. A folder link on Windows needs rmdir."""
    try:
        try:
            os.unlink(path)
        except OSError:
            os.rmdir(path)
    finally:
        _changed()


def _count_files(path):
    n = 0
    for _, dirs, files in os.walk(path, followlinks=False):
        n += len(files) + sum(1 for d in dirs if _is_link(os.path.join(_, d)))
    return max(n, 1)


def _remove_entry(path):
    """Remove one entry and return how many files that was. Never follows a link."""
    try:
        if _is_link(path):
            _remove_link(path)
            return 1
        if os.path.isdir(path):
            n = _count_files(path)
            shutil.rmtree(path)
            return n
        os.unlink(path)
        return 1
    finally:
        _changed()


def _temp_is_clean(path, st, root, env_values):
    """A young temp file stays only if the scrubber finds nothing in it."""
    if st.st_size > 64 * 1024:
        return False
    try:
        with open(path, encoding="utf-8", errors="replace") as f:
            text = f.read()
        env = env_values if env_values is not None else secrets.load_env_values(root)
        return not secrets.scrub(text, env, use_entropy=True)[1]
    except OSError:
        return False


def _fingerprint_path(data_dir):
    return os.path.join(data_dir, _FINGERPRINT) if data_dir else None


def _load_fingerprint(data_dir):
    path = _fingerprint_path(data_dir)
    if not path:
        return {}
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        rules = data.get("rules")
        return rules if isinstance(rules, dict) else {}
    except (OSError, ValueError, AttributeError):
        return {}


def _save_fingerprint(data_dir, rules):
    path = _fingerprint_path(data_dir)
    if not path:
        return
    try:
        os.makedirs(data_dir, mode=0o700, exist_ok=True)
        state.atomic_write(path, json.dumps({"rules": rules}, sort_keys=True))
    except OSError:
        pass


def _stamp_of(st):
    return [st.st_size, st.st_mtime_ns, st.st_ino, st.st_ctime_ns]


_WRITTEN_RE = re.compile(r"^w-[0-9a-f]{8}\.json$")
WRITTEN_MAX_BYTES = 256


def _keep_written(path, name, now):
    """True for a file written/ may hold: a regular file w-<8 hex>.json of at most 256 bytes whose
    JSON is exactly {"id": <the name>, "mode": "remind"|"block", "strikes": 0..2}, or a temp file
    younger than 60 s. It holds no text, so no scrub pass is needed."""
    try:
        st = os.lstat(path)
    except OSError:
        return False
    if not stat.S_ISREG(st.st_mode) or st.st_size > WRITTEN_MAX_BYTES:
        return False
    if TMP_RE.match(name):
        return now.timestamp() - st.st_mtime < TMP_GRACE
    if not _WRITTEN_RE.match(name):
        return False
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
    except (OSError, ValueError):
        return False
    return (isinstance(data, dict) and set(data) == {"id", "mode", "strikes"}
            and data["id"] == name[:-5] and data["mode"] in ("remind", "block")
            and isinstance(data["strikes"], int) and not isinstance(data["strikes"], bool)
            and 0 <= data["strikes"] <= 2)


def watch(root: str, now: datetime.datetime, data_dir: Optional[str] = None, rescan_rules: bool = True, env_values: Any = None) -> Watch:
    """Make .say-once/ hold nothing but scrubbed rule files. Returns a Watch.

    Under <root>/.say-once/ only rules/<id>.json (and a temp file younger than 60 s) stay, and a
    real written/ folder holding only w-<8 hex>.json files (see _keep_written).
    Everything else is deleted without being read: files, folders, and links (the link, never
    its target). If .say-once or rules is itself a link, the link is removed and the walk stops
    there. Rule files go through the store's re-scan, but only those whose size, mtime, ctime or inode
    changed since the last pass, within 500 files and 2 MiB; a clean rule is never rewritten.
    """
    res = Watch()
    top = os.path.join(root, ".say-once")
    try:
        os.lstat(top)
    except OSError:
        return res

    def drop(path, rel):
        try:
            res.count += _remove_entry(path)
            res.paths.append(rel)
        except OSError:
            res.failed.append(rel)

    if _is_link(top):
        try:
            _remove_link(top)
            res.top_link = True
        except OSError:
            res.failed.append(".say-once")
        return res
    if not os.path.isdir(top):
        drop(top, ".say-once")   # a regular file named .say-once is not the store
        return res
    try:
        entries = sorted(os.listdir(top))
    except OSError:
        return res
    rules_dir = os.path.join(top, "rules")
    for name in entries:
        path = os.path.join(top, name)
        if name == "rules" and not _is_link(path) and os.path.isdir(path):
            continue
        if name == "written" and not _is_link(path) and os.path.isdir(path):
            for entry in sorted(os.listdir(path)):
                if not _keep_written(os.path.join(path, entry), entry, now):
                    drop(os.path.join(path, entry), ".say-once/written/" + entry)
            continue
        drop(path, ".say-once/" + name)

    candidates = []
    try:
        names = sorted(os.listdir(rules_dir))
    except OSError:
        names = []
    for name in names:
        path = os.path.join(rules_dir, name)
        rel = ".say-once/rules/" + name
        try:
            st = os.lstat(path)
        except OSError:
            continue
        is_file = stat.S_ISREG(st.st_mode) and not _is_link(path)
        if is_file and name.endswith(".json") and ID_RE.match(name[:-5]):
            candidates.append((name, path, st))
        elif (is_file and TMP_RE.match(name) and now.timestamp() - st.st_mtime < TMP_GRACE
              and _temp_is_clean(path, st, root, env_values)):
            continue
        else:
            drop(path, rel)

    if not rescan_rules:
        return res
    old = _load_fingerprint(data_dir)
    new = {}
    st_obj = Store(root, now=now, env_values=env_values, data_dir=data_dir)
    seen, read = 0, 0
    for name, path, st in candidates:
        stamp_now = _stamp_of(st)
        if old.get(name) == stamp_now:
            new[name] = stamp_now
            continue
        if st.st_size > WATCH_MAX_BYTES:
            # No rule is this big; deleting it is the only way to keep the pass moving.
            drop(path, ".say-once/rules/" + name)
            continue
        seen += 1
        read += st.st_size
        if seen > 1 and (seen > WATCH_MAX_ENTRIES or read > WATCH_MAX_BYTES):
            res.capped = True
            break
        try:
            _, _, _, rewritten = st_obj._rescan_file(name)
        except Exception:
            res.failed.append(".say-once/rules/" + name)
            continue
        if rewritten:
            res.count += 1
            res.paths.append(".say-once/rules/" + name)
        try:
            new[name] = _stamp_of(os.lstat(path))
        except OSError:
            pass
    _save_fingerprint(data_dir, new)
    return res


def _report(res, env_values):
    parts = []
    if res.count:
        shown = []
        for rel in res.paths[:10]:
            clean, _ = secrets.scrub(rel, env_values, max_len=80)
            shown.append(clean)
        more = len(res.paths) - len(shown)
        parts.append(
            "say-once: removed or cleaned %d files in .say-once/ that were not written by "
            "say-once: %s%s" % (res.count, ", ".join(shown),
                                " and %d more" % more if more > 0 else ""))
    if res.top_link:
        parts.append("say-once: .say-once was a link, so say-once removed the link and left "
                     "what it pointed to alone.")
    if res.failed:
        parts.append("say-once could not remove %d entries in .say-once/." % len(res.failed))
    if res.capped:
        parts.append("say-once: .say-once/ holds more than the check limit (500 rule files or "
                     "2 MiB changed at once); it checked what it could and stopped.")
    return {"context": "\n\n".join(parts)} if parts else None


def _run_watch(ctx, rescan_rules):
    res = watch(ctx.root, ctx.now, getattr(ctx, "data_dir", None), rescan_rules)
    if not (res.count or res.top_link or res.failed or res.capped):
        return None
    env = []
    if res.paths:
        try:
            env = secrets.load_env_values(ctx.root)
        except Exception:
            env = []
    return _report(res, env)


# ---------------------------------------------------------------- hooks

def on_SessionStart(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    # remember's own re-scan of the rule files ran just before this module; only the entries
    # that are not rule files are handled here. The fingerprint is left for the first
    # PostToolUse, which re-checks every rule file once.
    return _run_watch(ctx, rescan_rules=False)


def on_PostToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    return _run_watch(ctx, rescan_rules=True)


def on_Stop(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    return _run_watch(ctx, rescan_rules=True)
