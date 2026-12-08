"""Backstop: after a tool ran, at session start and at stop, look at the instruction files.

The guard judges the text of a command before it runs; a shell can always hide what it writes.
So this module looks at the result: CLAUDE.md, CLAUDE.local.md and .claude/rules/**/*.md. A
line that holds a secret and was not there before is reported by file and line number, never by
value, and Claude is told to remove it. The plugin never writes an instruction file itself.

Judging is guard.judge_text, the one judgement. Placeholders are filtered here, on its spans.
State lives in the data folder, never in the project: a random key (mode 0600), a per-project
file with the file stamps and the hits of the last scan, and, per session, the baseline, the
"told" set and the "blocked" set (all hashes).
"""

from __future__ import annotations

import binascii
import hashlib
import hmac
import json
import os
import re

from say_once import common, guard, paths, secrets, state

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

SKIP_DIRS = common.SKIP_DIRS  # one set for the .env walk (secrets) and this one
MAX_FOLDERS = secrets.MAX_FOLDERS
MAX_FILE_BYTES = 256 * 1024
MAX_FILES = 50
MAX_HOOK_BYTES = 1024 * 1024
MAX_HITS_SHOWN = 10
NAMES = ("claude.md", "claude.local.md")
# Tools that cannot write a file: no walk after them.
READ_ONLY_TOOLS = {"Read", "Grep", "Glob", "WebFetch", "WebSearch", "TodoWrite", "ToolSearch",
                   "AskUserQuestion", "TaskList", "TaskGet", "TaskOutput", "NotebookRead",
                   "ExitPlanMode", "EnterPlanMode", "BashOutput"}
STRONG = {".env value", "private key", "api key (sk-)", "github token", "npm token", "aws key",
          "slack token", "url credentials", "bearer token", "high-entropy string"}

_PLACEHOLDER = re.compile(
    r"^(?:sk-(?:ant-)?[xX*._-]+|[xX*]{3,}|\$\{?[A-Za-z_][A-Za-z0-9_]*\}?|"
    r"your[-_ ][\w .-]*here|<[^<>]*>|change[-_ ]?me|see the \.env file|redacted|\[secret\])$",
    re.I)
_STATE_FILE = "backstop.json"
_KEY_FILE = "backstop.key"


# ---------------------------------------------------------------- files to look at

def _is_name(name):
    return name.lower() in NAMES


def _in_rules(parts):
    low = [p.lower() for p in parts]
    return any(low[i] == ".claude" and low[i + 1] == "rules" for i in range(len(low) - 1))


class Found(object):
    def __init__(self):
        self.paths = []
        self.capped = False
        self.env = []
        self.rules_roots = set()
        self.ids = set()
        self._seen = set()

    def add(self, path):
        real = os.path.realpath(path)
        if real in self._seen:
            return
        if len(self.paths) >= MAX_FILES:
            self.capped = True
            return
        self._seen.add(real)
        self.paths.append(real)
        try:
            st = os.stat(real)
            self.ids.add((st.st_dev, st.st_ino))
        except OSError:
            pass


def _is_rules_root(parts):
    low = [p.lower() for p in parts]
    return len(low) >= 2 and low[-2] == ".claude" and low[-1] == "rules"


def _walk_rules(top, found, folders, walked):
    """Every *.md under a rules folder, entering a folder link inside it (`walked` ends a loop)."""
    real_top = os.path.realpath(top)
    found.rules_roots.add(real_top)
    walked.add(real_top)
    for dirpath, dirnames, filenames in os.walk(top):
        folders[0] += 1
        if folders[0] > MAX_FOLDERS:
            found.capped = True
            return
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for d in dirnames:
            path = os.path.join(dirpath, d)
            if os.path.islink(path) and os.path.realpath(path) not in walked:
                _walk_rules(path, found, folders, walked)
        for name in sorted(filenames):
            if name.lower().endswith(".md"):
                found.add(os.path.join(dirpath, name))


def _follow_claude(link, found, folders, walked):
    """A linked .claude: its CLAUDE.md, CLAUDE.local.md and rules tree, and nothing else."""
    real = os.path.realpath(link)
    if real in walked or not os.path.isdir(real):
        return
    walked.add(real)
    for name in sorted(os.listdir(real)):
        path = os.path.join(real, name)
        if _is_name(name) and os.path.isfile(path):
            found.add(path)
        elif name.lower() == "rules" and os.path.isdir(path) and name not in SKIP_DIRS:
            if os.path.realpath(path) not in walked:
                _walk_rules(path, found, folders, walked)


def _walk_project(root, found):
    """CLAUDE.md and CLAUDE.local.md at any depth, and .claude/rules/**/*.md. A folder link is
    entered in three places only: a `.claude`, a `rules` directly in a `.claude`, and any folder
    inside a rules tree. Found.rules_roots and Found.ids tell the guard where they really are."""
    folders, walked = [0], set()
    for dirpath, dirnames, filenames in os.walk(root):
        folders[0] += 1
        if folders[0] > MAX_FOLDERS:
            found.capped = True
            return
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        rel = os.path.relpath(dirpath, root)
        parts = [] if rel == "." else rel.split(os.sep)
        under_rules = _in_rules(parts)
        if _is_rules_root(parts):
            found.rules_roots.add(os.path.realpath(dirpath))
        after_claude = bool(parts) and parts[-1].lower() == ".claude"
        for d in dirnames:
            low = d.lower()
            if low == ".claude" or under_rules or (after_claude and low == "rules"):
                path = os.path.join(dirpath, d)
                if os.path.islink(path):
                    if low == ".claude":
                        _follow_claude(path, found, folders, walked)
                    elif os.path.realpath(path) not in walked:
                        _walk_rules(path, found, folders, walked)
        for name in sorted(filenames):
            if secrets.is_env_file(name) and len(found.env) < 200:
                try:
                    st = os.stat(os.path.join(dirpath, name))
                    found.env.append("%s:%d:%d" % (os.path.join(rel, name), st.st_size,
                                                   st.st_mtime_ns))
                except OSError:
                    pass
            if _is_name(name) or (under_rules and name.lower().endswith(".md")):
                found.add(os.path.join(dirpath, name))


def instruction_targets(root):
    """(real paths of the instruction files, real paths of the rules folders, (device, inode) of
    each file) for `root`. The guard asks it, so it and the backstop see the same files."""
    found = Found()
    _walk_project(root, found)
    return set(found.paths), set(found.rules_roots), set(found.ids)


def _config_dir():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.join(os.path.expanduser("~"), ".claude")


def _above_project(root, found):
    """The exact names in each folder above the project, and in the config folder: stat only."""
    folder = os.path.dirname(os.path.abspath(root))
    folders = [folder]
    while os.path.dirname(folder) != folder:
        folder = os.path.dirname(folder)
        folders.append(folder)
    for folder in folders:
        for name in ("CLAUDE.md", "CLAUDE.local.md"):
            path = os.path.join(folder, name)
            if os.path.isfile(path):
                found.add(path)
    path = os.path.join(_config_dir(), "CLAUDE.md")
    if os.path.isfile(path):
        found.add(path)


def _stamp(st):
    return [st.st_size, st.st_mtime_ns, st.st_ino, st.st_ctime_ns]


# ---------------------------------------------------------------- judging

def _line_starts(text):
    starts, pos = [0], 0
    while True:
        pos = text.find("\n", pos)
        if pos < 0:
            return starts
        pos += 1
        starts.append(pos)


def _line_of(starts, offset):
    lo, hi = 0, len(starts) - 1
    while lo < hi:
        mid = (lo + hi + 1) // 2
        if starts[mid] <= offset:
            lo = mid
        else:
            hi = mid - 1
    return lo


def _is_placeholder(value):
    return bool(_PLACEHOLDER.match(value.strip().strip("`'\"*")))


def _without(text, drop):
    """`text` with each (start, end) span in `drop` replaced by "in" (a value no judgement
    takes for a secret), and the segments that map an offset in the result back to `text`."""
    out, segments, pos, npos = [], [], 0, 0
    for a, b in drop + [(len(text), len(text))]:
        if a > pos:
            out.append(text[pos:a])
            segments.append((npos, pos, a - pos, a - pos))
            npos += a - pos
        if b > a:
            out.append("in")
            segments.append((npos, a, 2, b - a))
            npos += 2
        pos = b
    segments.append((npos, len(text), 0, 0))
    return "".join(out), segments


def _line_without(line, drop, start):
    """One line with the placeholder spans that fall in it cut out."""
    inside = [(max(a, start) - start, min(b, start + len(line)) - start) for a, b in drop
              if a < start + len(line) and b > start]
    return _without(line, inside)[0] if inside else line


def _kind(kinds):
    """The kind of secret to name: a strong one first."""
    ordered = sorted(kinds, key=lambda k: k not in STRONG)
    return ordered[0] if ordered else "secret"


def judge_file(text, env_values):
    """[(line number, strong, text of the line's spans, kind)] for one file's text."""
    kinds, spans = guard.judge_text(text, env_values)
    if not kinds:
        return []
    lines = text.split("\n")
    if not spans:
        # A hit that could not be placed: judge line by line, only now.
        out = []
        for i, line in enumerate(lines[:5000]):
            k, s = guard.judge_text(line, env_values)
            real = [line[a:b] for a, b in s if not _is_placeholder(line[a:b])]
            if k and (real or not s):
                out.append((i + 1, bool(STRONG.intersection(k)), "".join(real) or line.strip(),
                            _kind(k)))
        return out
    masked, segments = text, None
    placeholders = [(a, b) for a, b in spans if _is_placeholder(text[a:b])]
    if placeholders:
        masked, segments = _without(text, placeholders)
        kinds, spans = guard.judge_text(masked, env_values)
        if not spans:
            return []
        spans = [(guard.to_original(segments, a, False), guard.to_original(segments, b, True))
                 for a, b in spans]
    starts = _line_starts(text)
    by_line = {}
    for a, b in spans:
        by_line.setdefault(_line_of(starts, a), []).append(text[a:b])
    out = []
    for index in sorted(by_line):
        k, _ = guard.judge_text(_line_without(lines[index], placeholders, starts[index]),
                                env_values)
        found = k or kinds
        out.append((index + 1, bool(STRONG.intersection(found)),
                    "\0".join(by_line[index] + [lines[index].strip()]), _kind(found)))
    return out


# ---------------------------------------------------------------- stored state

def _read_json(path):
    try:
        with open(path, encoding="utf-8") as f:
            data = json.load(f)
        return data if isinstance(data, dict) else {}
    except (OSError, ValueError):
        return {}


def _write_json(path, data):
    folder = os.path.dirname(path)
    os.makedirs(folder, mode=0o700, exist_ok=True)
    state.atomic_write(path, json.dumps(data, sort_keys=True))


def _key(data_dir):
    """The random hash key, created once with mode 0600."""
    path = os.path.join(data_dir, _KEY_FILE)
    try:
        with open(path, encoding="ascii") as f:
            key = f.read().strip()
        if len(key) >= 32:
            return key.encode("ascii")
    except OSError:
        pass
    os.makedirs(data_dir, mode=0o700, exist_ok=True)
    key = binascii.hexlify(os.urandom(32))
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "wb") as f:
        f.write(key + b"\n")
    return key


class Book(object):
    """Hashing and the per-project file. Without a data folder nothing is kept."""

    def __init__(self, data_dir):
        self.data_dir = data_dir
        self.key = _key(data_dir) if data_dir else os.urandom(16)
        self.path = os.path.join(data_dir, _STATE_FILE) if data_dir else None
        data = _read_json(self.path) if self.path else {}
        self.seen = bool(data.get("seen"))
        self.files = data.get("files") if isinstance(data.get("files"), dict) else {}
        self.env = data.get("env") if isinstance(data.get("env"), str) else ""

    def digest(self, *parts):
        mac = hmac.new(self.key, "\0".join(parts).encode("utf-8", "surrogateescape"),
                       hashlib.sha256)
        return mac.hexdigest()[:16]

    def set_env(self, found):
        """True when the .env files changed since the last walk: every file must be judged
        again, a value may have been added to .env after it was written into an instruction file."""
        sig = hashlib.sha256("\n".join(found.env).encode("utf-8", "surrogateescape")).hexdigest()
        changed = sig != self.env
        self.env = sig
        return changed

    def known(self):
        """The hit hashes of the last scan."""
        out = set()
        for entry in self.files.values():
            for hit in entry.get("hits", []):
                out.add(hit[0])
        return out

    def save(self):
        if self.path:
            _write_json(self.path, {"seen": True, "files": self.files, "env": self.env})


class Hit(object):
    def __init__(self, path, line, strong, key, inside, kind="secret"):
        self.kind = kind
        self.path = path
        self.line = line
        self.strong = strong
        self.key = key
        self.inside = inside


class Scan(object):
    def __init__(self):
        self.hits = []
        self.capped = False


def _scan(ctx, book, paths, force, budget, scan, replace_all, above=False):
    """Judge `paths`; reuse the stored result of a file whose stamp did not change."""
    env = None
    files = {} if replace_all else dict(book.files)
    root = os.path.realpath(ctx.root)
    for path in paths:
        try:
            st = os.stat(path)
        except OSError:
            files.pop(book.digest(path), None)
            continue
        pk = book.digest(path)
        entry = book.files.get(pk)
        stamp = _stamp(st)
        if not force and entry and entry.get("stamp") == stamp:
            files[pk] = entry
            continue
        if budget[0] <= 0:
            scan.capped = True
            if entry:
                files[pk] = entry
            continue
        try:
            with open(path, encoding="utf-8", errors="replace") as f:
                text = f.read(min(MAX_FILE_BYTES, budget[0]))
        except OSError:
            continue
        budget[0] -= len(text)
        if st.st_size > MAX_FILE_BYTES:
            scan.capped = True
        if env is None:
            env = secrets.load_env_values(ctx.root) if ctx.root else []
        hits = []
        for line, strong, spanned, kind in judge_file(text, env):
            hits.append([book.digest(path, spanned), line, strong, kind])
        files[pk] = {"stamp": stamp, "path": path, "hits": hits}
    if replace_all and not above:
        # A walk of the project does not look above it: what was seen there stays as it was.
        for pk, entry in book.files.items():
            path = entry.get("path", "")
            if pk not in files and not _inside(path, root):
                files[pk] = entry
    book.files = files
    for _pk, entry in files.items():
        path = entry.get("path", "")
        inside = _inside(path, root)
        for hit in entry.get("hits", []):
            kind = hit[3] if len(hit) > 3 else "secret"
            scan.hits.append(Hit(path, hit[1], hit[2], hit[0], inside, kind))


def _gather(ctx, mode, payload):
    """The files to look at for this event, or None for none."""
    root = ctx.root
    found = Found()
    if mode == "file":
        found.add(payload["_path"])
        return found
    _walk_project(root, found)
    if mode == "tree-above":
        _above_project(root, found)
    return found


def _inside(path, root):
    """True when `path` is the project root or under it (`root` already resolved)."""
    return path == root or path.startswith(root + os.sep)


def _has_baseline(ctx):
    """True when SessionStart ran in this session. Without it (the plugin was turned on
    mid-session) nothing above the project is recorded as known, so the next SessionStart
    reports it once."""
    return isinstance(state.get(ctx, "bs_base"), list)


# ---------------------------------------------------------------- what is said

def _shown(path, ctx, env):
    # What the person reads: the path from the project root, or from `~`, with `/` separators;
    # any other path is shown as it came. On Windows the compare is made on one separator and
    # without case, and only decides whether to shorten; on macOS and Linux nothing changes.
    nt = os.name == "nt"
    same = os.path.normpath(path) if nt else path
    fold = os.path.normcase if nt else (lambda p: p)
    root = os.path.realpath(ctx.root)
    if fold(same).startswith(fold(root + os.sep)):
        path = paths.to_rule_form(os.path.relpath(same, root))
    else:
        home = os.path.expanduser("~")
        for form in (home, os.path.realpath(home)):  # HOME may sit behind a link
            if nt:
                form = os.path.normpath(form)
            if fold(same).startswith(fold(form + os.sep)):
                path = "~" + paths.to_rule_form(same[len(form):])
                break
    clean, _ = secrets.scrub(path, env, max_len=120)
    return clean


def _with_article(kind):
    return ("an " if kind[:1] in "aeiou" else "a ") + kind


def _message(hits, ctx):
    env = []
    try:
        env = secrets.load_env_values(ctx.root)
    except Exception:
        pass
    parts = []
    for hit in hits[:MAX_HITS_SHOWN]:
        what = "%s line %d holds what looks like %s. Anything in this file is loaded into every " \
            "session and may be committed." % (_shown(hit.path, ctx, env), hit.line,
                                               _with_article(hit.kind))
        if hit.inside:
            parts.append("say-once: %s Finish the step you just took by replacing it with where "
                         "the secret lives (e.g. 'in .env as API_TOKEN'). If you leave it, tell "
                         "the person now which line holds it." % what)
        else:
            parts.append("say-once: %s Do not edit it yourself; tell the person which file and "
                         "line, and that it is loaded into every session." % what)
    if len(hits) > MAX_HITS_SHOWN:
        parts.append("say-once: %d more lines in instruction files hold secrets."
                     % (len(hits) - MAX_HITS_SHOWN))
    return "\n".join(parts)


def _already_there(hits, ctx):
    env = []
    try:
        env = secrets.load_env_values(ctx.root)
    except Exception:
        pass
    shown = ["%s line %d" % (_shown(h.path, ctx, env), h.line) for h in hits[:MAX_HITS_SHOWN]]
    more = len(hits) - len(shown)
    return ("say-once: already there before this session, and not touched: %s%s. They may hold "
            "secrets; the person can decide whether to remove them."
            % ("; ".join(shown), " and %d more" % more if more > 0 else ""))


def _cap_note(ctx):
    if state.has_item(ctx, "bs_told", "cap"):
        return None
    state.add_item(ctx, "bs_told", "cap")
    return ("say-once: the instruction-file check stopped at its limit (5,000 folders, 50 files, "
            "256 KiB a file or 1 MiB a hook); some files were not looked at.")


# ---------------------------------------------------------------- the hooks

def _session_set(ctx, key):
    value = state.get(ctx, key)
    return set(value) if isinstance(value, list) else set()


def _remember(ctx, key, keys):
    items = sorted(_session_set(ctx, key) | set(keys))
    state.set(ctx, key, items[-state.MAX_ITEMS:])


def _data_dir(ctx):
    return getattr(ctx, "data_dir", None)


def _touched(payload, ctx):
    """For Write, Edit, MultiEdit and NotebookEdit: (path, links) of the touched file."""
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None, 0
    path = tool_input.get("file_path") or tool_input.get("notebook_path")
    if not isinstance(path, str) or not path:
        return None, 0
    real = guard.resolved(path, ctx.root)
    try:
        links = os.stat(real).st_nlink
    except OSError:
        return None, 0
    return real, links


# ---------------------------------------------------------------- read-only shell commands

# A Bash command that can write no file needs no walk after it (an allow-list: anything not
# named here walks, and so does a command that does not parse plainly). Left off on purpose: git
# (the repository's own config, attributes and hooks run programs under a plain `git diff`), rg
# (`--pre` runs a program on each file) and grep (it may be ugrep: `--filter`, `--pager`, `--view`,
# `--save-config`, `--index`), and printf (`-v NAME` assigns a shell variable: a subscript in NAME runs
# arithmetic, and `-v PATH` makes a later command run a planted program). Nothing on an
# argument list can rule those out.
_READ_PROGRAMS = {"ls", "cat", "head", "tail", "wc", "pwd", "which", "stat", "echo"}
_CHECKED_PROGRAMS = {"find"}  # listed, but only with the right arguments
_FIND_ACTIONS = {"-delete", "-rm", "-exec", "-execdir", "-ok", "-okdir"}
# Redirects that write nothing: to /dev/null, or to another file descriptor.
_NULL_REDIRECT = re.compile(r"(?:\d*>>?|&>>?)\s*/dev/null(?=$|[\s;&|])"
                            r"|\d*>&(?:\d+|-)(?=$|[\s;&|])")
# Anything that makes the text more than plain words, pipes and `;`/`&&`: substitutions, a
# subshell or group, a heredoc, a continued line.
_NOT_PLAIN = re.compile(r"`|\$\(|[<>]\(|[(){}]|<<|\\\n")


def _expands(raw):
    """True when the shell would rewrite this raw word: an unquoted `$`, glob character or leading
    `~`, or a `$` inside double quotes. The result can be any option, so the word is not read."""
    quote = ""
    i = 0
    while i < len(raw):
        c = raw[i]
        if quote == "'":
            quote = "" if c == "'" else quote
        elif c == "\\":
            i += 1
        elif c == "$" or (c == "`" and quote):
            return True
        elif quote == '"':
            quote = "" if c == '"' else quote
        elif c in "'\"":
            quote = c
        elif c in "*?[" or (c == "~" and i == 0):
            return True
        i += 1
    return False


def _args_read_only(prog, args):
    """True when `prog` run with `args` writes no file."""
    if prog == "find":
        return not any(a in _FIND_ACTIONS or a.startswith(("-fprint", "-fls")) for a in args)
    return True


def command_is_read_only(command, ctx, cwd=None):
    """True only when no part of the Bash `command` can write a file: every segment (split by
    guard's parser) starts with a listed read-only program used read-only, and no redirect goes
    anywhere but /dev/null or a file descriptor. Anything else, or any doubt, is False."""
    if not isinstance(command, str) or _NOT_PLAIN.search(command):
        return False
    if ">" in _NULL_REDIRECT.sub("", command):
        return False
    try:
        if guard.Bash(command, ctx, cwd).could_write():
            return False
        parsed = guard.Parsed(command)
    except Exception:
        return False
    for seg in parsed.segments:
        if seg.out and any(guard.unquote(w[0]) != "/dev/null" for w in seg.out):
            return False
        if not seg.words:
            continue
        words = [guard.unquote(w[0]) for w in seg.words]
        prog = words[0]
        if prog not in _READ_PROGRAMS | _CHECKED_PROGRAMS or not _args_read_only(prog, words[1:]):
            return False
        if any(_expands(w[0]) for w in seg.words[1:]):
            return False
    return True


def _after_tool(payload, ctx):
    tool = payload.get("tool_name")
    if tool in READ_ONLY_TOOLS:
        return None
    if tool == "Bash":
        tool_input = payload.get("tool_input")
        if isinstance(tool_input, dict) and command_is_read_only(
                tool_input.get("command"), ctx, payload.get("cwd")):
            return None  # nothing it ran can have written an instruction file
    mode = "tree"
    if tool in guard.FILE_TOOLS:
        real, links = _touched(payload, ctx)
        if real is None:
            return None
        if links > 1:
            mode = "tree"
        elif guard.is_instructions(real, ctx.root) or guard.is_instructions(
                real, ctx.root, guard.instruction_targets(ctx.root)):
            mode = "file"
        else:
            return None
    book = Book(_data_dir(ctx))
    scan = Scan()
    has_baseline = _has_baseline(ctx)
    if mode == "file" and not has_baseline and not _inside(real, os.path.realpath(ctx.root)):
        book.save()  # the book is still marked as seen: the next SessionStart reports what is above
        return None
    if mode == "file":
        found = Found()
        found.add(real)
        # One file: the other entries of the file are kept as they are.
        _scan(ctx, book, found.paths, True, [MAX_HOOK_BYTES], scan, False)
        scan.hits = [h for h in scan.hits if h.path == real]
    else:
        found = _gather(ctx, "tree-above" if has_baseline else "tree", payload)
        _scan(ctx, book, found.paths, book.set_env(found), [MAX_HOOK_BYTES], scan, True,
              above=has_baseline)
        scan.capped = scan.capped or found.capped
    book.save()
    return scan


def _new_hits(scan, ctx, book_known):
    base = state.get(ctx, "bs_base")
    if not isinstance(base, list):
        # No baseline in this session: what stands above the project is not known to be new.
        return [h for h in scan.hits if h.inside and h.key not in book_known]
    return [h for h in scan.hits if h.key not in set(base)]


def on_PostToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    scan = _after_tool(payload, ctx)
    if scan is None:
        return None
    told = _session_set(ctx, "bs_told")
    fresh = [h for h in _new_hits(scan, ctx, set()) if h.key not in told]
    parts = []
    if fresh:
        parts.append(_message(fresh, ctx))
        _remember(ctx, "bs_told", [h.key for h in fresh])
    if scan.capped:
        note = _cap_note(ctx)
        if note:
            parts.append(note)
    return {"context": "\n\n".join(parts)} if parts else None


def on_PostToolUseFailure(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    return on_PostToolUse(payload, ctx)


def on_SessionStart(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    data_dir = _data_dir(ctx)
    book = Book(data_dir)
    first_time = not book.seen
    previous = book.known()
    found = Found()
    _walk_project(ctx.root, found)
    _above_project(ctx.root, found)
    scan = Scan()
    book.set_env(found)
    _scan(ctx, book, found.paths, True, [MAX_HOOK_BYTES], scan, True, above=True)
    scan.capped = scan.capped or found.capped
    book.save()
    base = state.get(ctx, "bs_base")
    parts = []
    if not isinstance(base, list):
        state.set(ctx, "bs_base", sorted(h.key for h in scan.hits)[:state.MAX_ITEMS])
        base = [h.key for h in scan.hits]
    baseline = set(base)
    told = _session_set(ctx, "bs_told")
    old = []
    new = []
    for hit in scan.hits:
        if hit.key in told:
            continue
        if first_time and hit.inside:
            if hit.key in baseline:
                old.append(hit)
            continue
        if hit.key not in previous and (not first_time) and hit.key not in told:
            new.append(hit)
    if old:
        parts.append(_already_there(old, ctx))
        _remember(ctx, "bs_told", [h.key for h in old])
    if new:
        parts.append(_message(new, ctx))
        _remember(ctx, "bs_told", [h.key for h in new])
    if scan.capped:
        note = _cap_note(ctx)
        if note:
            parts.append(note)
    return {"context": "\n\n".join(parts)} if parts else None


def on_Stop(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    if payload.get("stop_hook_active"):
        return None
    if not _data_dir(ctx):
        return None
    book = Book(_data_dir(ctx))
    scan = Scan()
    found = Found()
    _walk_project(ctx.root, found)
    has_baseline = _has_baseline(ctx)
    if has_baseline:
        _above_project(ctx.root, found)
    _scan(ctx, book, found.paths, book.set_env(found), [MAX_HOOK_BYTES], scan, True,
          above=has_baseline)
    book.save()
    blocked = _session_set(ctx, "bs_blocked")
    fresh = [h for h in _new_hits(scan, ctx, book.known()) if h.strong and h.key not in blocked]
    if not fresh:
        return None
    _remember(ctx, "bs_blocked", [h.key for h in fresh])
    _remember(ctx, "bs_told", [h.key for h in fresh])
    return {"block": _message(fresh, ctx)}
