"""Know when a rule stops applying.

`applies(rule, ctx)` answers whether a rule's `until` condition still holds; scope and failures
call it on tool calls, so it only reads (git checks cached on `ctx`, no search, no write).

Hooks:
- SessionStart: end rules whose condition is met (arming or disarming branch conditions on the
  way), ask once about conditions only the person can confirm, mark rules whose anchor path is
  gone as stale (or active again when it is back), and flag paths in the project's CLAUDE.md that
  no longer exist. Never edits CLAUDE.md.
- UserPromptSubmit: the same ending check, only when git HEAD or the default branch moved; and a
  one-line nudge when the prompt says a rule's condition happened.
- PostToolUse: after `say-once add`, one line when the saved rule's text says when it ends but no
  end condition was saved.

Fails open: any error means "applies", or no answer. Every outgoing line passes the scrubber.
The session state holds rule ids and salted hashes only.
"""

from __future__ import annotations

import datetime
import hashlib
import ntpath
import os
import re
import time

from say_once import common, gitrun, paths, secrets, state
from say_once import store as store_mod

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

# One git call may take up to GIT_TIMEOUT, but the budgeted git calls of one hook share
# GIT_BUDGET, so in practice a call is cut by the budget left. The history read has its own
# timeout (HISTORY_TIMEOUT).
GIT_TIMEOUT = 3.0
GIT_BUDGET = 2.0
TEXT_ASK_MAX = 3
CLAUDE_MD_MAX = 5
INDEX_MAX_GIT = 50000
WALK_MAX = 2000
WALK_DEPTH = 6
DELETED_LOOKBACK = 300
HISTORY_MAX = 20000
HISTORY_TIMEOUT = 0.8  # its own, apart from GIT_BUDGET
# Its own set, not common.SKIP_DIRS: the walk for a branch's files skips .next and still enters
# .tox, vendor and .worktrees, so switching it would change what expire finds.
SKIP_DIRS = {".git", "node_modules", ".say-once", ".venv", "venv", "dist", "build", "target",
             "__pycache__", ".next"}
COMPACT_RESETS = ("asked", "stale_md", "head", "nudged")

BRANCH_NAME = re.compile(r"^[A-Za-z0-9._/-]+$")
# A branch condition saved as text. Each pattern captures the candidate name; it is
# used only when a local branch of that name exists.
_NAME = r"(?P<name>[A-Za-z0-9._/-]+)"
TEXT_BRANCH = [
    re.compile(r"(?i)\b" + _NAME + r"(?:\s+branch)?\s+(?:is|gets)\s+merged\b"),
    re.compile(r"(?i)\b" + _NAME + r"(?:\s+branch)?\s+lands\b"),
    re.compile(r"(?i)\bmerge\s+of\s+(?:the\s+)?" + _NAME),
]
# A tag condition saved as text. "is tagged" and "tag X exists" take any safe name; "is
# released" and "ships" take only a version-like one, so "the redesign ships" is no tag lookup.
_TAG_NAME = r"(?P<name>[A-Za-z0-9._/-]+)"
_VERSION = r"(?P<name>(?:[vV]\d+(?:\.\d+)*|\d+(?:\.\d+)+)(?:[-+][A-Za-z0-9._-]+)?)"
_LEAD = r"(?<![A-Za-z0-9._/~:^@\\-])"
TEXT_TAG = [
    re.compile(r"(?i)" + _LEAD + _TAG_NAME + r"\s+(?:is|has\s+been|gets)\s+tagged\b"),
    re.compile(r"(?i)\btag\s+" + _TAG_NAME + r"\s+(?:exists|(?:is|gets)\s+(?:created|pushed))\b"),
    re.compile(r"(?i)" + _LEAD + _VERSION + r"\s+(?:is\s+(?:released|shipped)|ships)\b"),
]
# Names that never end a rule: the branch reading's stop words, and moving or common tag names.
TAG_STOP_WORDS = ("the", "branch", "it", "this", "that", "next", "nightly", "release", "latest",
                  "stable")
SHA = re.compile(r"^[0-9a-f]{40}$")
COMPLETION = re.compile(r"\b(?:merged|done|finished|shipped|landed|over|released|ended|"
                        r"no longer)\b", re.I)
WORD = re.compile(r"[A-Za-z0-9]{4,}")
NUMBER = re.compile(r"(?<![A-Za-z0-9])#?(\d+)(?![A-Za-z0-9])")
STOP_WORDS = {"this", "that", "with", "from", "have", "been", "when", "will", "then", "there",
              "until", "after", "before", "into", "what", "they", "them", "their", "merged",
              "done", "finished", "shipped", "landed", "over", "longer", "branch", "is",
              "were", "once", "about"}

# File extensions that make a word in CLAUDE.md look like a path.
EXTENSIONS = (".py", ".js", ".ts", ".tsx", ".jsx", ".mjs", ".cjs", ".json", ".toml", ".yaml",
              ".yml", ".md", ".sh", ".go", ".rs", ".rb", ".java", ".kt", ".php", ".cs", ".html",
              ".css", ".scss", ".sql", ".ini", ".cfg", ".lock")
# Product names that end in a source extension and are not files.
NOT_FILES = {"node.js", "next.js", "nuxt.js", "vue.js", "express.js", "react.js", "three.js",
             "d3.js", "chart.js", "p5.js", "deno.js", "ember.js", "backbone.js", "angular.js"}
_BACKTICK = re.compile(r"`([^`\n]+)`")
_LINK = re.compile(r"\]\(([^)\s]+)\)")
_FENCE = re.compile(r"^\s*(```|~~~)")
_BAD_CHARS = re.compile(r"[*?{}<>$|\\\s]")
_LINE_SUFFIX = re.compile(r":\d+(?::\d+)?$")


# ---------------------------------------------------------------- per-call cache and git

class _Cache(object):
    def __init__(self):
        self.spent = 0.0
        self.git = {}
        self.env = None
        self.index = None
        self.renames = None
        self.tops = None
        self.history = None


def _cache(ctx, fresh=False):
    c = getattr(ctx, "_expire_cache", None)
    if fresh or c is None:
        c = _Cache()
        try:
            ctx._expire_cache = c
        except Exception:
            pass
    return c


def _git_run(ctx, args, input_text=None):
    """Run git in ctx.root: (returncode, stdout) or None on timeout, missing git or budget out."""
    c = _cache(ctx)
    remaining = GIT_BUDGET - c.spent
    if remaining <= 0.05:
        return None
    start = time.monotonic()
    try:
        return gitrun.run(ctx.root, args, min(GIT_TIMEOUT, remaining), input_text,
                          confined=True)
    finally:
        c.spent += time.monotonic() - start


def _git_alone(ctx, args, timeout):
    """Run git with its own timeout, outside the shared budget: (returncode, stdout) or None."""
    return gitrun.run(ctx.root, args, timeout, confined=True)


def _git(ctx, *args):
    """Cached git call: (returncode, stdout), or None."""
    c = _cache(ctx)
    if args not in c.git:
        c.git[args] = _git_run(ctx, args)
    return c.git[args]


def _refs(ctx):
    """{refname: sha} for local branches and origin's, plus origin/HEAD's target; None without git."""
    r = _git(ctx, "for-each-ref", "--format=%(objectname) %(refname) %(symref)",
             "refs/heads", "refs/remotes/origin")
    if r is None or r[0] != 0:
        return None
    refs, symref = {}, None
    for line in r[1].splitlines():
        bits = line.split(" ")
        if len(bits) < 2:
            continue
        refs[bits[1]] = bits[0]
        if bits[1] == "refs/remotes/origin/HEAD" and len(bits) > 2 and bits[2]:
            symref = bits[2]
    refs[None] = symref
    return refs


def default_branch(ctx):
    """(name, [refs that hold it]) or (None, []): origin/HEAD, init.defaultBranch, main, master."""
    refs = _refs(ctx)
    if refs is None:
        return None, []
    names = []
    sym = refs.get(None)
    if sym and sym.startswith("refs/remotes/origin/"):
        names.append(sym[len("refs/remotes/origin/"):])
    r = _git(ctx, "config", "--get", "init.defaultBranch")
    if r is not None and r[0] == 0 and r[1].strip():
        names.append(r[1].strip())
    names += ["main", "master"]
    for name in names:
        if not BRANCH_NAME.match(name) or name.startswith("-"):
            continue
        held = [ref for ref in ("refs/heads/" + name, "refs/remotes/origin/" + name)
                if ref in refs]
        if held:
            return name, held
    return None, []


def _is_ancestor(ctx, sha, refs):
    """True if `sha` is in any of `refs`; None when git could not say."""
    if not sha or not SHA.match(sha):
        return None
    answer = False
    for ref in refs:
        r = _git(ctx, "merge-base", "--is-ancestor", sha, ref)
        if r is None or r[0] not in (0, 1):
            return None
        if r[0] == 0:
            answer = True
            break
    return answer


_REFLOG_ENTRIES = 500
_REFLOG_TIME = re.compile(r"@\{(\d+)\}$")


def _epoch(said_at):
    """`said_at` (UTC, "2026-03-01T10:00:00Z") as epoch seconds, or None."""
    try:
        when = datetime.datetime.strptime(said_at, "%Y-%m-%dT%H:%M:%SZ")
    except (TypeError, ValueError):
        return None
    return int(when.replace(tzinfo=datetime.timezone.utc).timestamp())


def _reflog_then(ctx, ref, epoch):
    """The sha `ref` pointed at when the rule was said, from its reflog: the newest entry strictly
    before `epoch`. "" when the reflog holds only later entries (the ref did not exist yet);
    None when there is no usable reflog (none, a failed call, or more entries than were read)."""
    r = _git(ctx, "log", "-g", "-n", str(_REFLOG_ENTRIES), "--date=unix", "--format=%H %gd", ref)
    if r is None or r[0] != 0:
        return None
    lines = [ln for ln in r[1].splitlines() if ln.strip()]
    for line in lines:
        sha, _, rest = line.partition(" ")
        m = _REFLOG_TIME.search(rest)
        if not SHA.match(sha) or not m:
            return None
        if int(m.group(1)) < epoch:
            return sha
    if not lines or len(lines) >= _REFLOG_ENTRIES:
        return None
    return ""


def _default_then(ctx, refs, said_at):
    """The default branch's tip as the rule was said, per ref held.

    The reflog is read first: after a fast-forward merge the branch's own commits sit on the
    default branch's first-parent line, and when they are older than the rule a commit-date guess
    lands on the branch tip itself. A ref whose reflog starts after the rule did not exist then
    (origin/main, pushed later) and adds nothing. Only when no ref gave an answer (no reflog, a
    clone made after the rule, git failing) is the tip guessed by commit date."""
    epoch = _epoch(said_at)
    if epoch is not None:
        found = [sha for sha in (_reflog_then(ctx, ref, epoch) for ref in refs) if sha]
        if found:
            return found
    out = []
    for ref in refs:
        # First parent only: after a merge, the merged branch's own older commits are
        # reachable from the default branch but were never its tip.
        r = _git(ctx, "rev-list", "-1", "--first-parent", "--before=" + said_at, ref)
        if r is not None and r[0] == 0 and SHA.match(r[1].strip()):
            out.append(r[1].strip())
    return out


def _commit_exists(ctx, sha):
    r = _git(ctx, "cat-file", "-e", sha + "^{commit}")
    return r is not None and r[0] == 0


# ---------------------------------------------------------------- conditions

def _usable_name(name):
    return (isinstance(name, str) and bool(BRANCH_NAME.match(name)) and not name.startswith("-")
            and secrets.SECRET not in name and ".." not in name)


def _branch(rule, ctx):
    """(met, reason, new_tip): new_tip is the tip to store, or the stored one when unchanged.

    Armed means the branch had commits of its own: its tip was not in the default branch as it
    stood when the rule was said. Only an armed tip that is now in the default branch, or an
    armed branch that is gone everywhere, meets the condition.
    """
    cond = rule["until"]["branch"]
    name, stored = cond.get("name"), cond.get("tip")
    if not _usable_name(name):
        return False, "", stored
    refs = _refs(ctx)
    if refs is None:
        return False, "", stored
    default_name, default_refs = default_branch(ctx)
    if not default_refs:
        return False, "", stored
    then = _default_then(ctx, default_refs, rule["said_at"])
    tip = stored
    if tip and then and _is_ancestor(ctx, tip, then):
        tip = None  # recorded on a branch with no commits of its own: not evidence (disarm)
    current = refs.get("refs/heads/" + name) or refs.get("refs/remotes/origin/" + name)
    candidate = tip or current
    if not candidate:
        return False, "", tip
    if then:
        fresh = _is_ancestor(ctx, candidate, then)
        if fresh is None:
            return False, "", stored
        if fresh:
            return False, "", tip
    merged = _is_ancestor(ctx, candidate, default_refs)
    if merged is None:
        return False, "", stored
    if merged:
        return True, "branch %s was merged into %s" % (name, default_name), candidate
    if not tip:
        return False, "", candidate  # arm: the branch has commits of its own now
    gone = ("refs/heads/" + name not in refs and "refs/remotes/origin/" + name not in refs)
    if gone and _commit_exists(ctx, tip):
        return True, "branch %s no longer exists" % name, tip
    return False, "", tip


_UNTIL_IN_TEXT = re.compile(r"(?i)\buntil\s+(.+)")
_ENDS_IN_TEXT = re.compile(r"(?i)\b(?:once|after)\s+(.+)")
# "until ..." is read by the prompt hook (the person saying it ended), so only "once" and "after"
# are left to the save-time nudge, and only when what follows is an event or a date, never a
# command: "(after npm run build)" is an order of steps.
_EVENT_START = {
    "the", "a", "an", "our", "my", "this", "that", "next", "we", "i", "it", "they", "everything",
    "all", "pr", "issue", "merge", "release", "launch", "deploy", "deployment", "freeze",
    "migration", "rollout", "review", "approval", "cutover", "sprint", "demo"}
_DATE_START = re.compile(r"^(?:\d|(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\b|"
                         r"(?:mon|tues?|wednes|thurs?|fri|satur|sun)day\b|today\b|tomorrow\b)",
                         re.I)
_TIME_UNITS = {"day", "days", "week", "weeks", "month", "months", "year", "years", "hour",
               "hours", "minute", "minutes", "time", "times", "each", "every", "per"}
_COMMANDS = {
    "npm", "npx", "yarn", "pnpm", "bun", "node", "deno", "python", "python3", "pip", "pip3",
    "uv", "poetry", "pytest", "make", "cmake", "cargo", "go", "git", "gh", "docker", "kubectl",
    "bash", "sh", "zsh", "run", "build", "test", "install", "setup", "sudo", "source", "cd",
    "gradle", "mvn", "dotnet", "bundle", "rake", "composer", "php", "ruby", "curl", "wget",
    "brew", "apt", "terraform", "pulumi", "tox", "nox", "just", "task"}


def _ends_in_text(text):
    """The condition of an "once ..." or "after ..." clause that names an event or a date."""
    for m in _ENDS_IN_TEXT.finditer(text or ""):
        rest = m.group(1)
        words = rest.replace("`", " ").split()
        first = words[0].lower().strip("(\"'.,") if words else ""
        if not first or rest.lstrip().startswith("`") or first in _COMMANDS or \
                first.startswith(("./", "/", "-", "$")) or "/" in first:
            continue
        second = words[1].lower().strip(".,") if len(words) > 1 else ""
        if first in ("a", "an") and second in _TIME_UNITS or first in _TIME_UNITS:
            continue
        if not (_DATE_START.match(first) or first in _EVENT_START or NUMBER.match(first)):
            continue
        end = _CLAUSE_END.search(rest)
        cond = (rest[:end.start()] if end else rest).strip()
        if cond:
            return cond
    return None
_CLAUSE_END = re.compile(r"[,;!?]|\.(?:\s|$)|\s+because\b", re.I)


def _clause(text, pattern):
    """The condition after the first match of `pattern`, cut at the end of its clause."""
    m = pattern.search(text or "")
    if not m:
        return None
    rest = m.group(1)
    end = _CLAUSE_END.search(rest)
    cond = (rest[:end.start()] if end else rest).strip()
    return cond or None


def _condition_text(rule):
    """The text condition to read: `until.text`, or, with no `until` saved, the words after
    "until" in the rule's own text (read only for a branch phrasing)."""
    until = rule.get("until")
    if until is None:
        return _clause(rule.get("text"), _UNTIL_IN_TEXT)
    return (until or {}).get("text")


def _text_branch(rule, ctx):
    """The local branch a text condition names ("the redesign branch is merged"), or None."""
    text = _condition_text(rule)
    if not isinstance(text, str):
        return None
    candidates = []
    for pattern in TEXT_BRANCH:
        for m in pattern.finditer(text):
            name = m.group("name").rstrip(".,;:!?")
            if name.lower() not in ("the", "branch", "it", "this", "that") and \
                    name not in candidates:
                candidates.append(name)
    if not candidates:
        return None
    refs = _refs(ctx)
    if refs is None:
        return None
    local = [r[len("refs/heads/"):] for r in refs if r and r.startswith("refs/heads/")]
    for name in candidates:
        if not _usable_name(name):
            continue
        if name in local:
            return name
        folded = [b for b in local if b.lower() == name.lower()]
        if len(folded) == 1:
            return folded[0]
    return None


def _safe_tag(name):
    """A name fit to put after refs/tags/: no revision syntax, no option, no odd ref shape."""
    return (_usable_name(name) and "//" not in name and not name.endswith((".lock", "/", "."))
            and not name.startswith((".", "/")) and "/." not in name)


def _text_tag(rule, ctx):
    """The existing tag a text condition names ("v2.3.0 is tagged"), or None.

    Only a real tag ref counts: one `for-each-ref` over the name (and its v-less or v-prefixed
    twin for a version), compared exactly. Any other outcome (no tag, no git, not a repository,
    budget spent) is None, so the rule stays live with today's ask line."""
    text = _condition_text(rule)
    if not isinstance(text, str):
        return None
    candidates = []
    for pattern in TEXT_TAG:
        for m in pattern.finditer(text):
            name = m.group("name").rstrip(".,;:!?")
            if name.lower() in TAG_STOP_WORDS:
                continue
            if _safe_tag(name) and name not in candidates:
                candidates.append(name)
            # The v-less or v-prefixed twin, only for a real version (v2, 2.3), never a bare number.
            if re.match(r"(?i)v\d|\d+\.\d", name):
                bare = name[1:] if name[:1] in "vV" else name
                for twin in (bare, "v" + bare):
                    if _safe_tag(twin) and twin not in candidates and \
                            re.match(r"(?i)v\d|\d+\.\d", twin):
                        candidates.append(twin)
    if not candidates:
        return None
    r = _git(ctx, "for-each-ref", "--format=%(refname)",
             *["refs/tags/" + n for n in sorted(candidates)])
    if r is None or r[0] != 0:
        return None
    found = set(r[1].split())
    for name in candidates:
        if "refs/tags/" + name in found:
            return name
    return None


def _rel_exists(root, path):
    if not isinstance(path, str) or not path:
        return False
    return os.path.lexists(os.path.join(root, path))


def _evaluate(rule, ctx):
    """(met, reason, changes) for a rule's until condition; changes is a dict for store.update."""
    until = rule.get("until") or {}
    if "date" in until:
        day = datetime.date.fromisoformat(until["date"])
        now = ctx.now or datetime.datetime.now(datetime.timezone.utc)
        today = now.astimezone(datetime.timezone.utc).date()
        if today > day:
            return True, "date %s passed" % until["date"], {}
        return False, "", {}
    if "path_exists" in until:
        if _rel_exists(ctx.root, until["path_exists"]):
            return True, "%s now exists" % until["path_exists"], {}
        return False, "", {}
    if "path_absent" in until:
        if not _rel_exists(ctx.root, until["path_absent"]):
            return True, "%s is gone" % until["path_absent"], {}
        return False, "", {}
    if "branch" in until:
        met, reason, tip = _branch(rule, ctx)
        changes = {}
        if tip != until["branch"].get("tip"):
            changes = {"until": {"branch": {"name": until["branch"]["name"], "tip": tip}}}
        return met, reason, changes
    if "text" in until or rule.get("until") is None:
        name = _text_branch(rule, ctx)
        if name:
            # Read as a branch condition with no recorded tip; the rule file is not rewritten,
            # so the arming tip is not kept (the branch's current tip is used each time).
            as_branch = dict(rule, until={"branch": {"name": name, "tip": None}})
            met, reason, _ = _branch(as_branch, ctx)
            return met, reason, {}
        tag = _text_tag(rule, ctx)
        if tag:
            return True, "tag %s exists" % tag, {}
    return False, "", {}


def applies(rule, ctx):
    """False when the rule's until condition is met now; any doubt or error means True."""
    try:
        met, _, _ = _evaluate(rule, ctx)
        return not met
    except Exception:
        return True


_REF = re.compile(r"(?i)(?:#|\b(?:pr|pull request|issue|ticket|bug|mr|v|version)\s*)"
                  r"(\d+(?:\.\d+)*)(?![\w])")
_DATE_IN = re.compile(r"(?i)\b\d{4}-\d{2}-\d{2}\b|\b(?:jan|feb|mar|apr|may|jun|jul|aug|sep|oct|"
                      r"nov|dec)[a-z]*\.?\s+\d{1,2}\b|\b(?:mon|tues?|wednes|thurs?|fri|satur|"
                      r"sun)day\b|\btomorrow\b|\bnext\s+(?:week|month)\b")
_NAMED_DONE = re.compile(r"(?i)^(?:the\s+)?[\w.#/`-]+(?:\s+[\w.#/`-]+){0,3}\s+(?:is|gets|has been|"
                         r"have been|are|was)\s+(?:merged|done|finished|shipped|landed|released|"
                         r"ended|over|closed|cut|live|complete|completed)\b")
# A state that can come true again is a standing gate, never an end.
_GENERIC = re.compile(r"(?i)\b(?:green|passing|passes|pass|approved|reviewed|builds|works|"
                      r"working|ready|clean)\b")


def _is_end(cond):
    """True when an "until <condition>" names an event that happens once: a number or `#ref`, a
    date, a branch-like name, or "the <noun> is <completion word>". A generic state is not."""
    if not cond or _GENERIC.search(cond):
        return False
    return bool(_REF.search(cond) or _DATE_IN.search(cond) or "/" in cond or "`" in cond or
                _NAMED_DONE.search(cond.strip()))


_CLAUSE_WORD = re.compile(r"(?i)\b(?:when|if|once|until|before)\b")


def _said_completion(prompt):
    """True when the prompt holds a completion word outside a when/if/once/until/before clause,
    and is not a question."""
    if prompt.rstrip().endswith("?"):
        return False
    for sentence in re.split(r"[.!;\n]+", prompt):
        for m in COMPLETION.finditer(sentence):
            if not _CLAUSE_WORD.search(sentence[:m.start()]):
                return True
    return False


def _text_like(rule):
    if rule.get("until") is None:
        cond = _clause(rule.get("text"), _UNTIL_IN_TEXT)  # an "until <condition>" in the text
        return cond if _is_end(cond) else None
    until = rule.get("until") or {}
    if "text" in until:
        return until["text"]
    if "branch" in until:
        b = until["branch"]
        if not _usable_name(b.get("name")) and not b.get("tip"):
            return "branch %s is merged" % b.get("name", "")
    return None


def _condition(rule):
    until = rule.get("until") or {}
    if "date" in until:
        return until["date"]
    if "path_exists" in until:
        return "`%s` exists" % until["path_exists"]
    if "path_absent" in until:
        return "`%s` is gone" % until["path_absent"]
    if "branch" in until:
        return "branch %s is merged" % until["branch"].get("name", "")
    return until.get("text", "")


# ---------------------------------------------------------------- helpers

def _env(ctx):
    c = _cache(ctx)
    if c.env is None:
        c.env = secrets.load_env_values(ctx.root)
    return c.env


def _salted(ctx, *parts):
    text = "\0".join((ctx.session_id or "unknown",) + parts)
    return hashlib.sha256(text.encode("utf-8", "surrogateescape")).hexdigest()[:32]


def _once(ctx, key, item):
    """True the first time `item` is seen under `key` this session (always true without state)."""
    try:
        if state.has_item(ctx, key, item):
            return False
        state.add_item(ctx, key, item)
    except ValueError:
        pass
    return True


def _scrub(ctx, lines):
    out = []
    for line in lines:
        clean, _ = secrets.scrub(line, _env(ctx), use_entropy=True)
        out.append(clean)
    return out


def _head_hash(ctx):
    name, refs = default_branch(ctx)
    args = ("rev-parse", "HEAD") + ((refs[0],) if refs else ())
    r = _git(ctx, *args)
    if r is None or r[0] != 0:
        return None
    return _salted(ctx, "head", r[1].strip())


# ---------------------------------------------------------------- ending rules

def _still_in_block(ctx, store, rule):
    """After a rule ended: bring the CLAUDE.md block in step (ADR 0020), then say whether its
    line is still there (it is when the person turned the write off, or the file is a link)."""
    try:
        store_mod.sync_block(ctx.root, store.list())
    except Exception:
        pass
    return store_mod.in_block_on_disk(ctx.root, rule)


def _ended_line(rec, in_block):
    tail = "; it is still listed in CLAUDE.md." if in_block else "."
    return "say-once: rule ended: %s (%s)%s" % (rec["text"], rec["status_reason"], tail)


def _end_rules(ctx, store):
    """Expire every active rule whose condition is met; return (lines, ids ended)."""
    lines, ended = [], set()
    for rule in store.list("active"):
        until = rule.get("until") or {}
        if not until and not _clause(rule.get("text"), _UNTIL_IN_TEXT):
            continue
        try:
            met, reason, changes = _evaluate(rule, ctx)
        except Exception:
            continue
        if met:
            rec = store.update(rule["id"], dict(changes, status="expired", status_reason=reason))
            ended.add(rule["id"])
            lines.append(_ended_line(rec, _still_in_block(ctx, store, rule)))
        elif changes:
            store.update(rule["id"], changes)
    return lines, ended


def _ask_text(ctx, rules):
    lines, more = [], 0
    for rule in rules:
        cond = _text_like(rule)
        if cond is None or state.has_item(ctx, "asked", rule["id"]):
            continue
        if _text_branch(rule, ctx):
            continue  # read as a branch condition
        if len(lines) >= TEXT_ASK_MAX:
            more += 1
            continue
        _once(ctx, "asked", rule["id"])
        lines.append(paths.own_commands('say-once: rule %s holds until "%s". If the person says that has happened, '
                     'retire it with `say-once forget %s --why "<what happened>"`.',
                     rule["id"], cond, rule["id"]))
    if more:
        lines.append(paths.own_commands("say-once: and %d more rule(s) that hold until something the person must "
                     "confirm: `say-once list`.", more))
    return lines


# ---------------------------------------------------------------- paths: index and renames

def _index(ctx):
    """Relative file paths of the project: git ls-files, else a sorted capped walk."""
    c = _cache(ctx)
    if c.index is not None:
        return c.index
    r = _git(ctx, "ls-files", "-co", "--exclude-standard")
    if r is not None and r[0] == 0:
        c.index = r[1].splitlines()[:INDEX_MAX_GIT]
        return c.index
    out = []
    base = ctx.root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(ctx.root):
        depth = dirpath.rstrip(os.sep).count(os.sep) - base
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS and depth < WALK_DEPTH)
        for name in sorted(filenames):
            out.append(paths.to_rule_form(os.path.relpath(os.path.join(dirpath, name), ctx.root)))
            if len(out) >= WALK_MAX:
                c.index = out
                return out
    c.index = out
    return out


def _renames(ctx):
    """{old path: set(new paths)} from recent history and the index."""
    c = _cache(ctx)
    if c.renames is not None:
        return c.renames
    found = {}
    _, refs = default_branch(ctx)
    base = None
    if refs:
        r = _git(ctx, "rev-list", "-n", "21", refs[0])
        if r is not None and r[0] == 0 and r[1].split():
            base = r[1].split()[-1]
    if base:
        r = _git(ctx, "diff", "--name-status", "-M", base, "HEAD")
        if r is not None and r[0] == 0:
            for line in r[1].splitlines():
                bits = line.split("\t")
                if len(bits) == 3 and bits[0].startswith("R"):
                    found.setdefault(bits[1], set()).add(bits[2])
    r = _git(ctx, "status", "--porcelain")
    if r is not None and r[0] == 0:
        for line in r[1].splitlines():
            if line[:1] == "R" and " -> " in line[3:]:
                old, new = line[3:].split(" -> ", 1)
                if not old.startswith('"') and not new.startswith('"'):
                    found.setdefault(old, set()).add(new)
    c.renames = found
    return found


def _likely_new_place(ctx, path):
    """The one place a missing path most likely moved to, or None."""
    news = {p for p in _renames(ctx).get(path, ()) if _rel_exists(ctx.root, p)}
    if len(news) == 1:
        return next(iter(news))
    if news:
        return None
    name = os.path.basename(path.rstrip("/"))
    if not name:
        return None
    same = [p for p in _index(ctx) if os.path.basename(p) == name and p != path]
    return same[0] if len(same) == 1 else None


def _ignored(ctx, paths):
    """The subset of `paths` git ignores (empty without git)."""
    if not paths:
        return set()
    r = _git_run(ctx, ["check-ignore", "--stdin"], input_text="\n".join(paths) + "\n")
    if r is None or r[0] not in (0, 1):
        return set()
    return set(r[1].splitlines())


def _in_default(ctx, path):
    """True/False whether the default branch's tree holds `path`; None without git."""
    _, refs = default_branch(ctx)
    if not refs:
        return None
    for ref in refs:
        r = _git(ctx, "cat-file", "-e", "%s:%s" % (ref, path))
        if r is None:
            return None
        if r[0] == 0:
            return True
    return False


# ---------------------------------------------------------------- stale anchors

def _enforced(rule):
    """True when the rule holds a stored check or is blocked: a rename must not lift a block or
    switch a check off. A command check that is only derived from the text is not seen here,
    because expire cannot import enforce (an import cycle the tests forbid)."""
    return bool(rule.get("check")) or rule.get("mode") == "block"


def _anchors(ctx, store, ended):
    lines = []
    for rule in store.list("stale"):
        anchors = rule.get("anchors") or []
        if anchors and rule["status_reason"].endswith("no longer exists") and \
                all(_rel_exists(ctx.root, a) for a in anchors):
            store.update(rule["id"], {"status": "active", "status_reason": ""})
            lines.append("say-once: rule %s is active again: the paths it talks about exist "
                         "again." % rule["id"])
    for rule in store.list("active"):
        if rule["id"] in ended:
            continue
        missing = [a for a in rule.get("anchors") or []
                   if not any(ch in a for ch in "*?[") and not _rel_exists(ctx.root, a)]
        if not missing:
            continue
        path = missing[0]
        if not _once(ctx, "asked", _salted(ctx, "anchor", rule["id"], path)):
            continue
        in_default = _in_default(ctx, path)
        enforced = _enforced(rule)
        if in_default is False and path not in _ignored(ctx, [path]) and not enforced:
            store.update(rule["id"], {"status": "stale",
                                      "status_reason": "%s no longer exists" % path})
        line = (paths.own_commands("say-once: rule %s talks about `%s`, which no longer exists: ask the person "
                "whether to update or retire it (`say-once forget %s`, then `say-once add` with "
                "the new path).", rule["id"], path, rule["id"]))
        found = _likely_new_place(ctx, path)
        if found:
            line += " It may now be `%s`." % found
        if enforced:
            line += (" The rule is still enforced until the person updates or retires it: a "
                     "rename does not lift a block or switch off a check.")
        lines.append(line)
    return lines


# ---------------------------------------------------------------- CLAUDE.md paths

def _clean_token(raw):
    tok = raw.strip()
    while tok and tok[0] in "([<\"'":
        if tok[0] == "<" and tok.endswith(">"):
            return None  # <placeholder>
        tok = tok[1:]
    while tok and tok[-1] in ")]>\"'.,;:!?":
        tok = tok[:-1]
    tok = _LINE_SUFFIX.sub("", tok)
    if "#" in tok:
        tok = tok.split("#", 1)[0]
    return tok or None


def _root_real(ctx):
    return os.path.realpath(ctx.root)


def _deleted_tops(ctx):
    """First path segments that existed in recent history (deleted files' top folders)."""
    c = _cache(ctx)
    if c.tops is not None:
        return c.tops
    tops = set()
    r = _git(ctx, "log", "--no-renames", "--diff-filter=D", "--name-only", "--format=",
             "-n", str(DELETED_LOOKBACK))
    if r is not None and r[0] == 0:
        for line in r[1].splitlines():
            if line.strip():
                tops.add(line.strip().split("/", 1)[0])
    c.tops = tops
    return tops


def _history(ctx):
    """Every path any commit on any ref touched, from one `git log` per session; None without git.

    Cached on the call's context. A run that git could not finish in its own 0.8 s is None as
    well: with no answer, only anchored paths count as having existed. It does not draw on the
    shared git budget, so what runs after it (`_head_hash`) still has all of it.
    """
    c = _cache(ctx)
    if c.history is None:
        r = _git_alone(ctx, ["-c", "core.quotepath=off", "log", "--all", "--no-renames",
                             "--name-only", "--format=", "-n", str(HISTORY_MAX)],
                       HISTORY_TIMEOUT)
        if r is not None and r[0] == 0:
            c.history = {line.strip() for line in r[1].splitlines() if line.strip()}
        else:
            c.history = False
    return c.history or None


def _all_anchors(store):
    """Every anchor path of every rule, any status (empty without a store)."""
    out = set()
    if store is None:
        return out
    try:
        for rule in store.list():
            out.update((x or "").rstrip("/") for x in rule.get("anchors") or [])
    except Exception:
        pass
    out.discard("")
    return out


def _anchored(anchors, tok):
    """True when an anchor names `tok`, a folder that holds it, or a file in it."""
    want = tok.rstrip("/")
    return any(a == want or want.startswith(a + "/") or a.startswith(want + "/")
               for a in anchors)


def _existed(ctx, anchors, tok):
    """True when `tok` was once part of the project: in git history, or a rule's anchor."""
    if _anchored(anchors, tok):
        return True
    history = _history(ctx)
    if not history:
        return False
    want = tok.rstrip("/")
    if want in history:
        return True
    prefix = want + "/"
    return any(p.startswith(prefix) for p in history)


def path_token(ctx, raw, quoted, flavour=None):
    """The project-relative path a CLAUDE.md token names, or None when it is not a path.

    `quoted` is True for a backticked span or a link target, False for a bare word. On Windows
    (`flavour` is `os.path` unless a test passes `ntpath`) a path with a drive letter counts when
    it lies inside the project, and the token is returned with `/` separators.
    """
    flavour = flavour or os.path
    if "://" in raw or "..." in raw:
        return None
    tok = _clean_token(raw)
    if flavour is ntpath and tok and re.match(r"[A-Za-z]:[\\/]", tok):
        tok = paths.relpath_of(tok, ctx.root, flavour=ntpath)
    if not tok or _BAD_CHARS.search(tok) or "..." in tok or ":" in tok:
        return None
    if tok.startswith("@") or tok.startswith("~"):
        return None
    if tok.startswith("/"):
        real = os.path.realpath(tok)
        root = _root_real(ctx)
        if not real.startswith(root + os.sep):
            return None
        tok = paths.to_rule_form(os.path.relpath(real, root))
    while tok.startswith("./"):
        tok = tok[2:]
    if not tok or tok.startswith("../") or tok == "..":
        return None
    if "/" in tok:
        first = tok.split("/", 1)[0]
        if not first:
            return None
        if not os.path.isdir(os.path.join(ctx.root, first)) and \
                first not in _deleted_tops(ctx):
            return None
        return tok
    if not quoted:
        return None
    low = tok.lower()
    if low in NOT_FILES or not low.endswith(EXTENSIONS) or low.startswith("."):
        return None
    return tok


def _md_candidates(text):
    """(line number, token, quoted) for every path-like candidate outside the say-once block."""
    out = []
    in_block = False
    for n, line in enumerate(text.splitlines(), 1):
        if store_mod.BLOCK_START in line:
            in_block = True
        if in_block:
            if store_mod.BLOCK_END in line:
                in_block = False
            continue
        if _FENCE.match(line):
            continue
        rest = line
        for m in _BACKTICK.finditer(line):
            out.append((n, m.group(1), True))
        rest = _BACKTICK.sub(" ", rest)
        for m in _LINK.finditer(rest):
            out.append((n, m.group(1), True))
        rest = _LINK.sub(" ", rest)
        for word in rest.split():
            if "/" in word:
                out.append((n, word, False))
    return out


def _missing(ctx, tok):
    if "/" in tok:
        return not _rel_exists(ctx.root, tok.rstrip("/") or tok)
    if _rel_exists(ctx.root, tok):
        return False
    return not any(os.path.basename(p) == tok for p in _index(ctx))


def _claude_md(ctx, store=None):
    try:
        with open(os.path.join(ctx.root, "CLAUDE.md"), encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return []
    found, seen, anchors = [], set(), _all_anchors(store)
    for n, raw, quoted in _md_candidates(text):
        tok = path_token(ctx, raw, quoted)
        if tok is None or tok in seen:
            continue
        seen.add(tok)
        if _missing(ctx, tok) and _existed(ctx, anchors, tok):
            found.append((n, tok))
    if not found:
        return []
    ignored = _ignored(ctx, [t for _, t in found])
    found = [(n, t) for n, t in found if t not in ignored and t.rstrip("/") not in ignored]
    lines, more = [], 0
    for n, tok in found:
        key = _salted(ctx, "md", tok)
        if state.has_item(ctx, "stale_md", key):
            continue
        if len(lines) >= CLAUDE_MD_MAX:
            more += 1
            continue
        _once(ctx, "stale_md", key)
        hint = _likely_new_place(ctx, tok)
        lines.append("say-once: CLAUDE.md line %d names `%s`, which no longer exists%s. Propose "
                     "an edit to the person." % (n, tok, "; it may now be `%s`" % hint
                                                 if hint else ""))
    if more:
        lines.append("say-once: and %d more path(s) in CLAUDE.md that no longer exist." % more)
    return lines


# ---------------------------------------------------------------- hooks

def on_SessionStart(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        _cache(ctx, fresh=True)
        if payload.get("source") == "compact":
            for key in COMPACT_RESETS:
                state.reset(ctx, key)
        store = common.store(ctx)
        lines, ended = [], set()
        if os.path.isdir(store.dir):
            ended_lines, ended = _end_rules(ctx, store)
            lines += ended_lines
            lines += _ask_text(ctx, store.list("active"))
            lines += _anchors(ctx, store, ended)
        lines += _claude_md(ctx, store if os.path.isdir(store.dir) else None)
        digest = _head_hash(ctx)
        if digest:
            state.set(ctx, "head", digest)
        return common.answer_lines(_scrub(ctx, lines))
    except Exception:
        return None


def _key_words(value):
    """(words of four or more characters without the stop words, numbers) of a condition."""
    words = {w.lower() for w in WORD.findall(value)} - STOP_WORDS
    return words, set(NUMBER.findall(value))


def _nudges(ctx, store, prompt):
    """One line per rule whose end the prompt may be reporting.

    The condition is the rule's saved `until`, or the event named after "until" in a rule saved
    with none (see `_is_end`). The prompt must say something ended (a completion word outside a
    when/if/once/until/before clause) and not be a question. For a rule saved with none, every
    key word of the condition must be in the prompt and every `#ref` must match, a number never
    standing in for the words.
    """
    if not isinstance(prompt, str) or not _said_completion(prompt):
        return []
    said, said_numbers = _key_words(prompt)
    said_refs = set(_REF.findall(prompt))
    lines = []
    for rule in store.list("active"):
        until = rule.get("until")
        plain = None
        if until is None:
            plain = _text_like(rule)
            if not plain:
                continue
            words, _ = _key_words(plain)
            refs = set(_REF.findall(plain))
            if not (words or refs) or not words <= said or not refs <= said_refs:
                continue
        else:
            if not until or "date" in until:
                continue
            value = until.get("text") or until.get("path_exists") or \
                until.get("path_absent") or (until.get("branch") or {}).get("name") or ""
            words, numbers = _key_words(value)
            if numbers:
                if not numbers <= said_numbers:
                    continue
            elif not words & said:
                continue
        if not _once(ctx, "nudged", rule["id"]):
            continue
        if plain:
            lines.append(paths.own_commands("say-once: rule %s was to last until '%s'; the person may have just "
                         "said it ended. If so, run `say-once forget %s --why \"%s: done\"`.",
                         rule["id"], plain, rule["id"], plain.replace('"', "'")))
        else:
            lines.append(paths.own_commands("say-once: if %s no longer applies (it held until %s), retire it "
                         "with `say-once forget %s`.", rule["text"], _condition(rule),
                                                         rule["id"]))
    return lines


# A reference to a pull request. `!N` (GitLab) counts only where the rule's condition used it.
_PR_WORDS = r"(?:pr|pull\s+request|mr|merge\s+request)\s*#?\s*"
_PR_REF = re.compile(r"(?i)(?<![\w!#])(?:%s|#)(\d+)(?![\w])" % _PR_WORDS)
_PR_REF_BANG = re.compile(r"(?i)(?<![\w!#])(?:%s|#|!)(\d+)(?![\w])" % _PR_WORDS)
_MERGE_WORD = re.compile(r"(?i)\b(?:merge|merged|merges|lands|landed)\b")
_SAID_MERGED = re.compile(r"(?i)\b(?:merged|landed)\b")
# Not yet, or not at all: any of these, as a whole word, keeps a sentence from ending a rule.
_NOT_DONE = re.compile(r"(?i)\b(?:not|never|yet|will|would|should|could|can|may|might|must|going|"
                       r"about|soon|almost|nearly|revert|reverted|rolled|backed)\b|"
                       r"n['\u2019]t\b")
_SENTENCE = re.compile(r"(?:[^.!?;\n]|!(?=\d))+[.!?;\n]*")  # a `!42` ref is no terminator
_AND_OR = re.compile(r"(?i),|\band\b|\bor\b")


def _pr_numbers(text, bang=False):
    pattern = _PR_REF_BANG if bang else _PR_REF
    return [int(n) for n in pattern.findall(text)]


def _pr_condition(rule):
    """(condition, PR numbers) when the rule's end is the merge of pull requests, else None.

    Every part of the condition, split on `,`, `and` and `or`, must hold a PR reference, so a
    condition that joins a PR to something else never ends on the PR alone.
    """
    cond = _text_like(rule)
    if not isinstance(cond, str) or not _MERGE_WORD.search(cond):
        return None
    parts = [p for p in _AND_OR.split(cond) if p.strip()]
    if not parts or not all(_pr_numbers(p, True) for p in parts):
        return None
    return cond, sorted(set(_pr_numbers(cond, True))), bool(re.search(r"(?<!\w)!\d", cond))


def _merged_in(prompt, bang):
    """The PR numbers the person said were merged: in a sentence that is not a question, holds
    `merged` or `landed` outside a when/if/once/until/before clause, and says nothing of not yet."""
    done = set()
    for m in _SENTENCE.finditer(prompt):
        sentence = m.group(0)
        word = _SAID_MERGED.search(sentence)
        if "?" in sentence or not word or _CLAUSE_WORD.search(sentence[:word.start()]) \
                or _NOT_DONE.search(sentence):
            continue
        done.update(_pr_numbers(sentence, bang))
    return done


def _pr_merged(ctx, store, prompt):
    """End every active rule bound to pull requests that the person said were merged."""
    if not isinstance(prompt, str):
        return []
    lines = []
    for rule in store.list("active"):
        bound = _pr_condition(rule)
        if bound is None:
            continue
        cond, numbers, bang = bound
        if not numbers or not set(numbers) <= _merged_in(prompt, bang):
            continue
        names = ["PR #%d" % n for n in numbers]
        said = names[0] + " was" if len(names) == 1 else \
            "%s and %s were" % (", ".join(names[:-1]), names[-1])
        rec = store.update(rule["id"], {
            "status": "expired",
            "status_reason": "held until '%s'; the person said %s merged" % (cond, said)})
        lines.append(_ended_line(rec, _still_in_block(ctx, store, rule)))
    return lines


def on_UserPromptSubmit(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        _cache(ctx, fresh=True)
        store = common.store(ctx)
        if not os.path.isdir(store.dir):
            return None
        lines = []
        digest = _head_hash(ctx)
        if digest and state.get(ctx, "head") != digest:
            state.set(ctx, "head", digest)
            ended_lines, _ = _end_rules(ctx, store)
            lines += ended_lines
        lines += _pr_merged(ctx, store, payload.get("prompt"))
        lines += _nudges(ctx, store, payload.get("prompt"))
        return common.answer_lines(_scrub(ctx, lines))
    except Exception:
        return None


_SAY_ONCE_ADD = re.compile(r"(?:^|[\s;&|/])say-once\s+add\b")
_SAVED = re.compile(r"^saved (r\d{8}-[0-9a-f]{6})\s*$", re.M)


def _response_stdout(response):
    if isinstance(response, dict):
        out = response.get("stdout")
        return out if isinstance(out, str) else ""
    return response if isinstance(response, str) else ""


def on_PostToolUseFailure(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    """The same note for an add inside a failing call: the id comes from the `error` text."""
    return on_PostToolUse(payload, ctx, failed=True)


def on_PostToolUse(payload: dict[str, Any], ctx, failed: bool = False) -> Optional[dict[str, Any]]:
    """After `say-once add`: a rule whose text says when it ends, saved with no end condition."""
    try:
        if payload.get("tool_name") != "Bash":
            return None
        tool_input = payload.get("tool_input") or {}
        command = tool_input.get("command") if isinstance(tool_input, dict) else None
        if not isinstance(command, str) or not _SAY_ONCE_ADD.search(command):
            return None
        m = _SAVED.search(_response_stdout(
            payload.get("error") if failed else payload.get("tool_response")))
        if not m:
            return None
        rule_id = m.group(1)
        rule = common.store(ctx).get(rule_id)
        if rule is None or rule.get("until") is not None:
            return None
        cond = _ends_in_text(rule["text"])
        if not cond:
            return None
        return common.answer_lines(_scrub(ctx, [
            "say-once: rule %s says it ends '%s' but has no end condition saved; re-add it with "
            "`--supersedes %s` and `--until-branch <name>`, `--until-date YYYY-MM-DD` or "
            "`--until-text \"<condition>\"`." % (rule_id, cond, rule_id)]))
    except Exception:
        return None
