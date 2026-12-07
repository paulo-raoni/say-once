"""Scoped rules: a rule with paths, command prefixes or keywords comes up only in its scope.

A read (Read, Glob, Grep, a read-only Bash segment) of a path in scope adds the rule as context
once. The first write or command in scope, before the rule was shown, is refused once with the
rule and its why; the retry goes through. A prompt holding a rule's keyword adds it as context.

Only rule ids go into the session state; nothing from a tool's input or a prompt is stored.
Every outgoing string is scrubbed again, so a rule file edited by hand is never echoed raw.
"""

import os
import re
import shlex

from say_once import common, expire, secrets, state, usage
from say_once import store as store_mod

WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
READ_COMMANDS = {"cat", "head", "tail", "less", "ls", "grep", "rg", "find", "wc", "tree",
                 "awk", "nl", "diff", "stat", "file"}
# The git subcommands that only read. failures uses the same set.
GIT_READS = {"log", "show", "diff", "status", "grep", "blame"}
_FIND_ACTIONS = {"-delete", "-exec", "-execdir", "-ok", "-okdir", "-fprint", "-fprint0",
                 "-fprintf", "-fls"}
_SEPARATORS = {"&&", "||", ";", "|", "&", "|&", ";;", "(", ")"}
_ASSIGN = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.-]*://")
_HEREDOC = re.compile(r"<<-?\s*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_WILD = re.compile(r"[*?\[{]")

# `shown` decides whether a rule is shown again. `refused` is only a count of refusals this
# session: scope never reads it back; remember clears it when the context is compacted.
SHOWN = "shown"
REFUSED = "refused"


# ---------------------------------------------------------------- globs

def _expand_braces(pattern):
    """{a,b} alternatives, nested ones included; a brace with no comma stays literal."""
    start = pattern.find("{")
    while start != -1:
        depth, parts, last = 0, [], start + 1
        for i in range(start, len(pattern)):
            c = pattern[i]
            if c == "{":
                depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0:
                    parts.append(pattern[last:i])
                    if len(parts) > 1:
                        head, tail = pattern[:start], pattern[i + 1:]
                        out = []
                        for p in parts:
                            out += _expand_braces(head + p + tail)
                        return out
                    break
            elif c == "," and depth == 1:
                parts.append(pattern[last:i])
                last = i + 1
        start = pattern.find("{", start + 1)
    return [pattern]


def _translate(pattern):
    out, i, n = [], 0, len(pattern)
    while i < n:
        c = pattern[i]
        if pattern.startswith("**", i) and (i == 0 or pattern[i - 1] == "/"):
            if i + 2 == n:
                out.append(".*")
                i += 2
                continue
            if pattern[i + 2] == "/":
                out.append("(?:[^/]*/)*")
                i += 3
                continue
        if c == "*":
            while i < n and pattern[i] == "*":
                i += 1
            out.append("[^/]*")
            continue
        out.append("[^/]" if c == "?" else re.escape(c))
        i += 1
    return "".join(out)


def _clean(path):
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return re.sub(r"/{2,}", "/", path)


def normalize_pattern(pattern, root=None):
    """A pattern ending in `/`, or naming an existing folder, means everything under it."""
    pattern = _clean(pattern)
    if pattern.endswith("/"):
        return pattern + "**"
    if root and not _WILD.search(pattern) and os.path.isdir(os.path.join(root, pattern)):
        return pattern.rstrip("/") + "/**"
    return pattern


def glob_match(pattern, relpath, root=None):
    """True when `relpath` (relative to the root, `/` separators) matches `pattern`.

    `**` is any number of folders (zero included); `*` and `?` stay within one folder;
    `{a,b}` is alternatives. A path outside the root (None, or starting with `../` or `/`)
    never matches. Matching is case-sensitive.
    """
    if relpath is None or not isinstance(pattern, str) or not pattern:
        return False
    relpath = _clean(relpath).rstrip("/")
    if relpath in ("", ".") or relpath.startswith("../") or relpath == ".." \
            or relpath.startswith("/"):
        return False
    pattern = normalize_pattern(pattern, root)
    for alt in _expand_braces(pattern):
        if re.match(r"(?:%s)\Z" % _translate(alt), relpath):
            return True
    return False


def in_scope(pattern, relpath, root=None):
    """A path matches, or is a folder at or under the pattern's folder (`api` for `api/**`).

    The project root and folders above the pattern's folder are never in scope, so a repo-wide
    Grep or `find .` brings nothing up.
    """
    if glob_match(pattern, relpath, root):
        return True
    full = normalize_pattern(pattern, root)
    for alt in _expand_braces(full):
        if alt.endswith("/**") and glob_match(alt[:-3], relpath):
            return True
    return False


# ---------------------------------------------------------------- paths

def _bases(root):
    out = []
    for base in (root, os.path.realpath(root)):
        base = _clean(base).rstrip("/") or "/"
        if base not in out:
            out.append(base)
    return out


def relpath_of(path, root, cwd=None):
    """`path` relative to the root, with `/` separators, or None when it lies outside."""
    if not isinstance(path, str) or not path:
        return None
    path = _clean(os.path.expanduser(path))
    if not path.startswith("/"):
        path = _clean(cwd or root).rstrip("/") + "/" + path
    bases = _bases(root)
    # The direct compare comes first, so a link inside the project keeps its own name. Then the
    # same file through a symlinked folder (macOS: /var is /private/var) counts as inside: the
    # joined absolute path is resolved, never a raw relative one.
    for form in (os.path.normpath(path), os.path.realpath(path)):
        form = form.replace("\\", "/")
        for base in bases:
            if form == base:
                return ""
            if form.startswith(base.rstrip("/") + "/"):
                return form[len(base.rstrip("/")) + 1:]
    return None


def fixed_folders(pattern):
    """The leading folders of a glob pattern, up to its first wildcard."""
    parts = _clean(pattern).split("/")
    fixed = []
    for part in parts[:-1]:
        if _WILD.search(part):
            break
        fixed.append(part)
    return "/".join(fixed)


# ---------------------------------------------------------------- bash

def _lines_without_heredocs(command):
    lines, out, waiting = command.split("\n"), [], []
    for line in lines:
        if waiting:
            if line.strip() == waiting[0]:
                waiting.pop(0)
            continue
        out.append(line)
        waiting = [m.group(2) for m in _HEREDOC.finditer(line)]
    return out


def _tokens(line):
    lex = shlex.shlex(line, posix=True, punctuation_chars=";&|<>()")
    lex.whitespace_split = True
    lex.commenters = "#"
    try:
        return list(lex)
    except ValueError:
        return line.split()


def split_segments(command):
    """Token lists, one per segment, split on `&&`, `||`, `;`, `|`, `&`, `|&`, `;;` and
    parentheses, outside quotes. Heredoc bodies and `#` comments are dropped first.

    This shell splitter feeds the scope check and enforce's write check, so
    it follows the shell's own quoting. It differs from failures.segments, which also drops
    redirects and stops at a heredoc, and the two should not be merged without a test for each
    of their callers."""
    segments = []
    for line in _lines_without_heredocs(command):
        current = []
        for tok in _tokens(line):
            if tok in _SEPARATORS:
                if current:
                    segments.append(current)
                current = []
            else:
                current.append(tok)
        if current:
            segments.append(current)
    return segments


def strip_assignments(words):
    """Drop leading NAME=value words; a segment that is only `export ...` is dropped whole."""
    words = list(words)
    while words and _ASSIGN.match(words[0]):
        words = words[1:]
    if words and words[0] == "export":
        return []
    return words


def _split_redirects(tokens):
    """(words, redirect targets): `>`, `>>`, `&>`, `>|`, `>&` and their file operand."""
    words, targets, skip = [], [], False
    for i, tok in enumerate(tokens):
        if skip:
            skip = False
            continue
        if tok and set(tok) <= set("<>&|"):
            nxt = tokens[i + 1] if i + 1 < len(tokens) else None
            if ">" in tok:
                if nxt is not None and not (tok.endswith("&") and nxt.isdigit()) and nxt != "-":
                    targets.append(nxt)
                skip = nxt is not None
            elif tok.startswith("<"):
                skip = nxt is not None  # an input file or a heredoc delimiter
            continue
        if tok.isdigit() and i + 1 < len(tokens) and tokens[i + 1].startswith(">"):
            continue  # the fd number of `2>`
        words.append(tok)
    return words, targets


def _is_read(words):
    cmd = os.path.basename(words[0])
    if cmd == "git":
        return len(words) > 1 and words[1] in GIT_READS
    if cmd == "sed":
        return "-n" in words[1:] and not any(w.startswith("-i") or w.startswith("--in-place")
                                             for w in words[1:])
    if cmd == "find":
        return not any(w in _FIND_ACTIONS for w in words[1:])
    return cmd in READ_COMMANDS


def _path_words(words, cwd):
    out = []
    for w in words:
        if w.startswith("-"):
            if "=" not in w:
                continue
            w = w.split("=", 1)[1]
        if not w or _URL.match(w):
            continue
        if "/" in w or os.path.exists(os.path.join(cwd, w)):
            out.append(w)
    return out


def bash_touches(command, root, cwd=None):
    """[(kind, relpaths, words)] per segment; kind is "read", "write" or "cd"."""
    cwd = cwd or root
    out = []
    for tokens in split_segments(command):
        words, targets = _split_redirects(strip_assignments(tokens))
        if not words and not targets:
            continue
        targets = [t for t in targets if t != "/dev/null"]  # the exact device writes nothing
        if words and words[0] in ("cd", "pushd") and not targets:
            if len(words) > 1 and words[1] != "-":
                new = os.path.normpath(os.path.join(cwd, os.path.expanduser(words[1])))
                cwd = new
            out.append(("cd", [], words))
            continue
        paths = _path_words(words[1:], cwd) + targets
        rels = [r for r in (relpath_of(p, root, cwd) for p in paths) if r is not None]
        kind = "read" if words and _is_read(words) and not targets else "write"
        out.append((kind, rels, words))
    return out


def prefix_matches(prefix, words):
    try:
        want = shlex.split(prefix)
    except ValueError:
        want = prefix.split()
    if not want:
        return False
    if words[:len(want)] == want:
        return True
    # A flag in the prefix matches anywhere later in the command: `git commit --no-verify` also
    # stops `git commit -m x --no-verify`. Only a prefix of leading plain words and then flags
    # only; a flag with its value (`-n prod`) keeps the literal match.
    i = 0
    while i < len(want) and not want[i].startswith("-"):
        i += 1
    if i == 0 or i == len(want) or not all(w.startswith("-") for w in want[i:]) \
            or words[:i] != want[:i]:
        return False
    rest = words[i:]
    return all(w in rest for w in want[i:])


_POSITIVE = frozenset(("use", "run", "with", "via", "always", "prefer"))
_BEFORE_BAN = frozenset((
    "never", "not", "no", "don't", "dont", "doesn't", "avoid", "without", "instead", "than",
    "stop", "except", "nor", "before", "after", "until", "unless", "only", "if", "ask", "confirm",
    "approval", "requires", "permission"))
_AFTER_BAN = frozenset((
    "forbidden", "banned", "prohibited", "disallowed", "deprecated", "wrong", "broken", "fails",
    "never", "requires", "approval", "only", "before", "after", "until", "unless", "if"))
# At equal length (the command is the rule's whole `--command`) the rule must be a plain
# recommendation: none of these words may appear in its text, apart from the negation on the
# rejected alternative ("use X, not Y"). One set, so a new word is added in one place.
_CONDITION_WORDS = _BEFORE_BAN | _AFTER_BAN | frozenset((
    "ask", "asks", "approve", "approves", "approved", "approver", "once", "when", "whenever",
    "first", "needs", "need", "review", "reviewed", "sign", "signoff", "but", "friday", "fridays",
    "do", "should", "must", "unless", "while", "then", "provided", "pending", "okay", "okays"))
# Phrases of the same kind that no single word can carry ("as" alone is too common).
_CONDITION_PHRASES = ("as long as",)
# Words that condition a command only when they follow it: "run them with `npm test`" is plain,
# "run `npm test` with `--runInBand`" is not.
_CONDITION_AFTER = frozenset(("with", "on", "in", "for", "from", "at", "by"))
_ALTERNATIVE = re.compile(r"^[`'\"]*\s*[,;]?\s*(?:not|instead of|rather than)\b[^.,;!?]*", re.I)
_OPENERS = " `'\"("
_WORD = re.compile(r"[a-z']+")
_NEAREST = re.compile(r"([A-Za-z]+)$")


def _words_of(text):
    return _WORD.findall(text.lower().replace("\u2019", "'"))


def _recommended_at(text, start, end):
    """Whether the occurrence text[start:end] reads as a recommendation (A4 to A6)."""
    before = text[:start]
    nearest = _NEAREST.search(before.rstrip(_OPENERS))
    if not nearest or nearest.group(1).lower() not in _POSITIVE:
        return False
    cut = max([before.rfind(ch) for ch in ";:!?"] + [before.rfind(". ") + 1 or -1])
    if any(w in _BEFORE_BAN for w in _words_of(before[cut + 1:])):
        return False
    after = text[end:]
    stops = [i for i, ch in enumerate(after) if ch in ",;:!?"]
    stops.append(after.find(". ") if ". " in after else len(after))
    return not any(w in _AFTER_BAN for w in _words_of(after[:min(stops)]))


def recommends(text, prefix, words):
    """Whether the rule `text` recommends exactly this command: the segment `words` is the rule's
    own "use X" for the restricted `prefix` ("use X, not Y" allows X).

    The owner's decision of 2026-12-05: a rule that names a command to use lets that command
    through on its first use, shown as context; "npm publish requires approval" and every other
    restricted command still refuse once. True only when all hold. The segment is at least as long
    as `prefix` (the owner's ruling of 2026-12-06: a recommended command equal to the rule's own
    `--command` goes through on first use). The text holds it whole, after a space, a backtick, a quote or "(", ending at
    the text's end, before a backtick or a quote, before one of `,;:!?)`, or before ". ". The
    nearest word before it is a positive one (use, run, with, via, always, prefer). No word
    earlier in its sentence negates or conditions it (never, not, only, before, ask ...), and no
    word after it in its clause bans it (wrong, banned, requires ...). Every such occurrence
    passes. Words are lower-cased, a curly apostrophe read as a straight one."""
    try:
        want = shlex.split(prefix)
    except ValueError:
        want = prefix.split()
    segment = " ".join(words)
    if not segment or len(words) < len(want):
        return False
    text = " ".join(text.split())
    found = False
    start = text.find(segment)
    while start >= 0:
        end = start + len(segment)
        rest = text[end:end + 2]
        opens = start == 0 or text[start - 1] in _OPENERS
        closes = (not rest or rest[0] in "`'\",;:!?)"
                  or (rest[0] == "." and (len(rest) == 1 or rest[1] == " ")))
        if opens and closes:
            if not _recommended_at(text, start, end):
                return False
            found = True
        start = text.find(segment, start + 1)
    if found and len(words) == len(want):
        return _plain_recommendation(text, segment)
    return found


def _plain_recommendation(text, segment):
    """The equal-length rule: the whole text holds no condition word. What follows the command may
    only be its rejected alternative ("..., not Jest")."""
    kept, at = [], 0
    for part in text.split(segment):
        if at:
            part = _ALTERNATIVE.sub("", part)
            if any(w in _CONDITION_AFTER for w in _words_of(part)):
                return False
        kept.append(part)
        at += 1
    whole = " ".join(_words_of(" ".join(kept)))
    return not (any(w in _CONDITION_WORDS for w in whole.split())
                or any(" %s " % ph in " %s " % whole for ph in _CONDITION_PHRASES))


def keyword_in(keyword, text):
    if not keyword or not isinstance(text, str):
        return False
    return re.search(r"(?<!\w)%s(?!\w)" % re.escape(keyword), text, re.I) is not None


# ---------------------------------------------------------------- rules

def applies(rule, ctx):
    """`expire.applies(rule, ctx)`. Errors in a rule's own data are tolerated there (the rule
    applies); a missing or broken expire module is an error, not a silent pass."""
    return expire.applies(rule, ctx) is not False


def _rules(ctx):
    rules = common.rules(ctx, "active")
    return [r for r in rules if not store_mod.is_global(r) and applies(r, ctx)]


def was_shown(ctx, rule_id):
    try:
        return bool(state.has_item(ctx, SHOWN, rule_id))
    except Exception:
        return False


def _touches(tool, tool_input, root, cwd):
    """[(kind, relpaths, words)] for one tool call."""
    if tool in ("Read", "Write", "Edit", "MultiEdit", "NotebookEdit"):
        key = "notebook_path" if tool == "NotebookEdit" else "file_path"
        rel = relpath_of(tool_input.get(key), root, cwd)
        kind = "read" if tool == "Read" else "write"
        return [(kind, [rel] if rel is not None else [], [])]
    if tool == "Glob":
        base = tool_input.get("path") or cwd
        pattern = tool_input.get("pattern") or ""
        if pattern.startswith("/"):
            target = fixed_folders(pattern) or "/"
        else:
            fixed = fixed_folders(pattern)
            target = os.path.join(base, fixed) if fixed else base
        rel = relpath_of(target, root, cwd)
        return [("read", [rel] if rel is not None else [], [])]
    if tool == "Grep":
        rel = relpath_of(tool_input.get("path") or cwd, root, cwd)
        return [("read", [rel] if rel is not None else [], [])]
    if tool == "Bash" and isinstance(tool_input.get("command"), str):
        return bash_touches(tool_input["command"], root, cwd)
    return []


def _runs_say_once(words):
    """True when a segment's first word (assignments already stripped) runs the say-once CLI:
    any executable named `say-once`, or python/python3 whose next word is a script named
    `say_once_run.py`. The name anywhere else in the segment does not count."""
    if not words:
        return False
    cmd = os.path.basename(words[0])
    if cmd == "say-once":
        return True
    return (cmd in ("python", "python3") and len(words) > 1
            and os.path.basename(words[1]) == "say_once_run.py")


def _exempt_say_once(command, touches, root, cwd):
    """`touches` from bash_touches, with say-once's own segments judged only on their redirect
    targets: its arguments name rule scopes, not files it touches. A say-once segment holding a
    command or process substitution in any token, a redirect's operand included, is judged
    whole, since the shell runs what is inside it."""
    segments = []
    for tokens in split_segments(command):
        words, targets = _split_redirects(strip_assignments(tokens))
        if words or targets:
            segments.append((tokens, targets))
    if len(segments) != len(touches):
        return touches
    out = []
    for (tokens, targets), (kind, rels, words) in zip(segments, touches):
        if kind == "cd":
            if len(words) > 1 and words[1] != "-":
                cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(words[1])))
        elif _runs_say_once(words) and not any(
                re.search(r"`|\$\(|[<>]\(", t) for t in tokens):
            if targets:
                rels = [r for r in (relpath_of(t, root, cwd) for t in targets) if r is not None]
                out.append(("write", rels, []))
            continue
        out.append((kind, rels, words))
    return out


def rules_for_call(payload, ctx):
    """[(rule, scope, kind)] for a PreToolUse payload: kind "read" or "write"; a rule hit both
    ways is listed once, as "write". `scope` is the rule's own pattern or prefix that matched."""
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return []
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else ctx.root
    touches = _touches(tool, tool_input, ctx.root, cwd)
    if tool == "Bash" and touches:
        touches = _exempt_say_once(tool_input["command"], touches, ctx.root, cwd)
    if not touches:
        return []
    out = []
    for rule in _rules(ctx):
        hit = None
        for kind, rels, words in touches:
            if kind == "cd":
                continue
            for pattern in rule["scope"].get("paths") or []:
                if any(in_scope(pattern, rel, ctx.root) for rel in rels):
                    if hit is None or (kind == "write" and hit[1] == "read"):
                        hit = (pattern, kind)
            if words:
                for prefix in rule["scope"].get("commands") or []:
                    if not prefix_matches(prefix, words):
                        continue
                    if recommends(rule["text"], prefix, words):
                        hit = hit or (prefix, "read")
                    elif hit is None or hit[1] == "read":
                        hit = (prefix, "write")
        if hit is not None:
            out.append((rule, hit[0], hit[1]))
    return out


def plain(text):
    """The default scrubber: the text as it is."""
    return text


def body(rule, scrub=plain):
    """The rule as one line. `scrub` cleans each field apart (text, why, who): the scrubber reads
    "token (why: CI ..." as a secret phrase when it sees the joined line, so a caller that scrubs
    the fields first passes the line on without the prose pass."""
    return "%s (why: %s; %s, %s; id %s)" % (
        scrub(" ".join(rule["text"].split())), scrub(" ".join(rule["why"].split())),
        scrub(common.who_labeled(rule)), rule["said_at"][:10], rule["id"])


def refusal_line(rule, scope, scrub=plain):
    return ("say-once: before this, the rule for `%s`: %s. Retry if your change follows it."
            % (scrub(scope), body(rule, scrub)))


def context_line(rule, scope, scrub=plain):
    return "say-once: the rule for `%s`: %s." % (scrub(scope), body(rule, scrub))


def _mark_shown(ctx, rule_id):
    """True only when a data dir is set and the `shown` mark was written and reads back."""
    if not getattr(ctx, "data_dir", None):
        return False
    try:
        state.add_item(ctx, SHOWN, rule_id)
        if not state.has_item(ctx, SHOWN, rule_id):
            return False
        usage.record(ctx, rule_id)
        return True
    except Exception:  # the 500-item cap, an unwritable data dir
        return False


def field_scrubber(ctx):
    """A function that scrubs one value (a rule's text, why, scope or check) with the project's
    .env values, prose pass on. The values are read when it first scrubs something, so a
    hook with nothing to show never walks the project for them."""
    env = []

    def scrub(text):
        if not env:  # read the .env files on the first value to scrub, not when the hook starts
            env.append(secrets.load_env_values(ctx.root))
        return secrets.scrub(text, env[0])[0]
    return scrub


# ---------------------------------------------------------------- hooks

def on_PreToolUse(payload, ctx):
    try:
        contexts, denies = [], []
        scrub = field_scrubber(ctx)
        for rule, scope, kind in rules_for_call(payload, ctx):
            if was_shown(ctx, rule["id"]):
                continue
            marked = _mark_shown(ctx, rule["id"])
            if kind == "write" and marked:
                denies.append(refusal_line(rule, scope, scrub))
                try:
                    state.add_item(ctx, REFUSED, rule["id"])
                except Exception:
                    pass
            else:
                contexts.append(context_line(rule, scope, scrub))
        if denies and contexts:
            # A denied call may not carry its context to Claude: put every rule in the reason.
            denies, contexts = denies + contexts, []
        return common.answer(ctx, contexts, denies, fields_scrubbed=True)
    except Exception:
        return None


def on_UserPromptSubmit(payload, ctx):
    try:
        prompt = payload.get("prompt")
        if not isinstance(prompt, str) or not prompt:
            return None
        contexts = []
        scrub = field_scrubber(ctx)
        for rule in _rules(ctx):
            for kw in rule["scope"].get("keywords") or []:
                if keyword_in(kw, prompt):
                    if not was_shown(ctx, rule["id"]):
                        _mark_shown(ctx, rule["id"])
                        contexts.append(context_line(rule, kw, scrub))
                    break
        return common.answer(ctx, contexts, [], fields_scrubbed=True)
    except Exception:
        return None
