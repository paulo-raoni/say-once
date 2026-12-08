"""Guard (PreToolUse): the store has one writer, and no secret goes into instruction files."""

from __future__ import annotations

import glob
import json
import os
import re
import shlex

from say_once import scope, secrets

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

STORE_DIR = ".say-once"
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
INSTRUCTION_NAMES = ("CLAUDE.md", "CLAUDE.local.md")

STORE_REFUSAL = ("say-once: rules change only through `say-once` (add, forget), never by editing "
                 ".say-once/ directly.")

_INSTRUCTION_SECRET_REFUSAL = (
    "say-once: this command writes an instruction file and also reads an env file, the "
    "environment, or a $-expansion or substitution, which may put a secret there. Edit the file "
    "with the Edit tool instead, and say where a secret lives rather than its value.")
_TOO_NESTED = ("say-once: this command has too many nested commands (or one too long) to check "
               "for secrets. Split it into smaller commands and run them one at a time.")
_NAMES_INSTRUCTIONS = re.compile(r"CLAUDE\.md|CLAUDE\.local\.md|\.claude/rules", re.I)
_STORE_REF = r"""['"]?[^\s'"|;&]*\.say-once(?:[/\\]|['"\s]|$)"""
_REDIRECT_INTO_STORE = re.compile(r">>?\|?\s*" + _STORE_REF)
# Shell splitters in this module: _SEGMENT_SPLIT (this one), _quote_aware_segments and Parsed. They
# stay separate because each answers a different question and must not over- or under-split for
# another. The other modules have their own: remember._split_segments, scope.split_segments and
# failures.segments. This one splits on every `&`, `|`, `;` and newline,
# quotes or not, so a separator inside a quoted argument also splits. That is deliberate: it only
# feeds the "could this write the store?" search, where a wrong split can only refuse more.
# It should not be merged with the others: they must not over-split.
_SEGMENT_SPLIT = re.compile(r"&&|\|\||[|;&\n]")
_SED_INPLACE = re.compile(r"(?:^|\s)(?:-[A-Za-z]*i\S*|--in-place\S*)(?=\s|$)")
# `.say-once` ends at a slash, a space, a quote, a backtick or `)` (the end of a substitution such
# as $(echo .say-once)), or the end of the text.
_STORE_IN_TEXT = re.compile(r"\.say-once(?:[/\\]|\s|['\"`)]|$)")
_STORE_TOOLS = {"cp", "mv", "ln", "rm", "dd", "install", "rsync", "cd", "pushd", "truncate",
                "unlink", "touch", "shred", "chmod", "chown"}
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
# Tools that write what a store path names: patch, editors (ex/vi/vim run scripted edits), unzip,
# wget (-O, -P), curl with an output option, tar when it extracts.
_EDITORS = {"patch", "ex", "vi", "vim", "unzip", "wget"}
_CURL_OUT = re.compile(r"(?:^|\s)(?:-[A-Za-z]*[oO]\S*|--output\S*|--remote-name\S*|--dump-header)(?=\s|$|=)")
_TAR_EXTRACT = re.compile(r"(?:^|\s)(?:-[A-Za-z]*x[A-Za-z]*|[A-Za-z]*x[A-Za-z]*f?|--extract|--get)(?=\s|$)")
_GIT_WRITES = {"checkout", "restore", "clean", "rm", "mv", "reset", "stash"}
_FIND_ACTIONS = re.compile(r"(?:^|\s)-(?:delete|exec|execdir|ok|okdir|fprint\S*|fls)(?=\s|$)")
# Programs that only read their files, so `find .say-once -exec cat {} \;` may run them. Not
# xxd (xxd -r writes) or file (file -C writes), and no shell, tee, cp, mv, rm or sed.
_FIND_READERS = {"cat", "head", "tail", "wc", "grep", "egrep", "fgrep", "jq", "ls", "stat",
                 "md5sum", "sha1sum", "sha256sum", "od", "hexdump"}
_FIND_ALWAYS_WRITES = re.compile(r"-(?:delete|execdir|okdir|fls|fprint\S*)")
# sudo options that take a value: "sudo -u alice rm ...".
_SUDO_ARG_OPTIONS = {"-u", "-g", "-C", "-D", "-h", "-p", "-r", "-t", "-U", "-T"}
_DESTRUCTIVE = _STORE_TOOLS | {"find", "tee", "sed", "git"}
_STORE_ANYWHERE = re.compile(r"\.say-once(?![A-Za-z0-9_-])")
_PATH_EXPANSION = re.compile(r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?")
_SCRIPT_TOOLS = re.compile(r"^(?:python[0-9.]*|node|nodejs|perl|ruby)$")
_SCRIPT_FLAG = re.compile(r"(?:^|\s)-[A-Za-z]*[ce](?=\s|$|['\"])")
# A python, node, perl or ruby one-liner (-c or -e), judged for a mention of .say-once. Accepts a
# path prefix and a backtick before the interpreter, and no shells; _ONE_LINER (below) also takes
# shells and stdin scripts. Matches: "python3 -c", "/usr/bin/python3 -c", "x && node -e".
_STORE_ONE_LINER = re.compile(
    r"(?:^|[\s;|&(`])(?:[^\s;|&()`]*/)?(?:python[0-9.]*|node|nodejs|perl|ruby)\s+(?:\S+\s+)*?"
    r"-[A-Za-z]*[ce](?=$|\s|['\"])")
MAX_NESTING = 3
_PREFIX_WORDS = {"sudo", "env", "command", "exec", "nohup", "time", "nice", "timeout"}
# The options of a prefix that take a value in the next word (`nice -n 5`, `timeout -s KILL 5`).
_PREFIX_VALUED = {"sudo": _SUDO_ARG_OPTIONS, "env": {"-u", "-C", "--unset", "--chdir"},
                  "nice": {"-n", "--adjustment"}, "exec": {"-a"}, "timeout": {"-s", "-k", "--signal", "--kill-after"}}

_INSTRUCTION = r"""['"]?[^\s'"|;&<>]*(?:CLAUDE\.md|CLAUDE\.local\.md|\.claude/rules/[^\s'"|;&<>]*)"""
_WRITE_INSTRUCTION = re.compile(
    r">>?\|?\s*" + _INSTRUCTION + r"|\btee\b[^|;&]*" + _INSTRUCTION
    + r"|\b(?:cp|mv|install|rsync|dd|ln)\b[^|;&]*" + _INSTRUCTION
    + r"|\bsed\b[^|;&]*\s-[A-Za-z]*i[^|;&]*" + _INSTRUCTION, re.I)
# A secret source in a command that writes an instruction file (a coarse rule, accepted: CLAUDE.md
# is better edited with the Edit tool, whose new text the scrubber sees).
# An env file, after quotes and backslashes are removed: .env, .env*, ?env, *env, .e?v, [.]env.
# It also matches the glob forms that expand to ".env", so a shell cannot hide the name.
_ENV_REF = re.compile(r"(?:\.|\?|\*|\[\.\])[e?*\[][n?*\]][v?*]|\.e[?*]|\.en[?*]")
_ENV_READERS = re.compile(r"\bprintenv\b|(?:^|[\s;|&(`])env(?=$|[\s;|&)>`])|os\.environ|"
                          r"process\.env|\bENV\[")
_SUBSTITUTION = re.compile(r"\$[({A-Za-z_0-9@*#?!$-]|`")
# A script that is judged for a mention of CLAUDE.md: a one-liner (-c or -e), a script read from
# stdin (`python3 -`, `python3 <<EOF`, `... | python3`), or a bare interpreter. Like
# _STORE_ONE_LINER it accepts a path prefix and a backtick before the interpreter, and unlike it
# it also takes shells (bash -c, sh -c). "-" and "<<" must follow the interpreter and its options
# directly, so `python3 x.py -` is not a stdin script. The options that take a separate value
# (python's -X and -W) are named, not guessed: a general "option, value" rule would make
# `python3 -m json.tool -` a stdin script. Matches: "python3 -c", "/usr/bin/python3
# -c", "x=`node -e", "python3 - <<EOF", "echo ... | python3". Not: "python3 -m json.tool".
_ONE_LINER = re.compile(
    r"(?:^|[\s;|&(`])(?:[^\s;|&()`]*/)?(?:python[0-9.]*|node|nodejs|perl|ruby|bash|sh|zsh|dash)"
    r"(?:\s+(?:\S+\s+)*?-[A-Za-z]*[ce](?=$|\s|['\"])"
    r"|(?:\s+(?:-[XW]\s+\S+|-\S+))*"
    r"(?:\s+(?:-(?=$|\s)|/dev/stdin\b|/dev/fd/0\b|/proc/self/fd/0\b)|\s*<<)"
    r"|(?:\s+-\S+)*\s*(?:$|[;|&)\n]))")
# Ids that the entropy step would take for keys: commit hashes and UUIDs.
_IDS = re.compile(r"\b(?:[0-9a-f]{7,40}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})\b")


def _parts(path):
    return [p for p in re.split(r"[\\/]+", path or "") if p]


def resolved(path, root=None):
    """The real path of `path` (symlinks followed), relative paths taken from the project."""
    try:
        if root and not os.path.isabs(path):
            path = os.path.join(root, path)
        return os.path.realpath(path)
    except (OSError, ValueError):
        return path


def _paths(path, root=None):
    """The path as written and, when it differs, where it really points."""
    real = resolved(path, root)
    return (path, real) if real != path else (path,)


def _in_store(path, root=None):
    return any(STORE_DIR in _parts(p) for p in _paths(path, root))


_INSTRUCTION_LOWER = tuple(n.lower() for n in INSTRUCTION_NAMES)


def is_instructions(path, root=None, targets=None):
    """True for CLAUDE.md, CLAUDE.local.md and .claude/rules by name. With `targets` (what
    backstop.instruction_targets found) also for any path that really is one of them: the same
    real path, the same file (a hard link), or a *.md under a rules folder."""
    for candidate in _paths(path, root):
        parts = [p.lower() for p in _parts(candidate)]
        if not parts:
            continue
        if parts[-1] in _INSTRUCTION_LOWER:
            return True
        for i in range(len(parts) - 1):
            if parts[i] == ".claude" and parts[i + 1] == "rules":
                return True
    return bool(targets) and _is_target(path, root, targets)


def _is_target(path, root, targets):
    paths, rules_roots, ids = targets
    real = resolved(path, root)
    if real in paths:
        return True
    if real.lower().endswith(".md") and _under(real, rules_roots):
        return True
    try:
        st = os.stat(real)
    except (OSError, ValueError):
        return False
    return (st.st_dev, st.st_ino) in ids


def _under(real, roots):
    return any(real == r or real.startswith(r + os.sep) for r in roots)


def instruction_targets(root):
    """(real paths, rules roots, (dev, ino) pairs) of the instruction files the backstop walk finds
    in `root`. One walk per call, nothing kept between calls."""
    if not root:
        return (), (), ()
    # backstop imports guard, so the import is here and not at the top of the file. The cycle stays:
    # a top-level import changes which modules load, and so what secrets.own_text returns.
    from say_once import backstop
    return backstop.instruction_targets(root)


def _new_texts(tool_input):
    texts = [tool_input.get("content"), tool_input.get("new_string"), tool_input.get("new_source")]
    for edit in tool_input.get("edits") or []:
        if isinstance(edit, dict):
            texts.append(edit.get("new_string"))
    return [t for t in texts if isinstance(t, str) and t]


def _secret_kinds(texts, root, use_entropy):
    env_values = secrets.load_env_values(root) if root else []
    kinds = set()
    for text in texts:
        _, hits = secrets.scrub(text, env_values, use_entropy=use_entropy)
        kinds.update(hits)
    return sorted(kinds)


def _spans_of(text, clean):
    """Where `scrub` replaced something: (start, end) offsets in `text`, found by walking the
    pieces of `clean` between its [secret] marks. None when the pieces cannot be placed."""
    pieces = clean.split(secrets.SECRET)
    if len(pieces) == 1 or clean == text:
        return []
    if not text.startswith(pieces[0]) or not text.endswith(pieces[-1]):
        return None
    limit = len(text) - len(pieces[-1])
    pos, spans = len(pieces[0]), []
    for piece in pieces[1:-1]:
        idx = text.find(piece, pos + 1)
        if idx < 0 or idx > limit:
            return None
        spans.append((pos, idx))
        pos = idx + len(piece)
    if pos >= limit:
        return None
    spans.append((pos, limit))
    return spans


def _normalise_ids(text):
    """`text` with every commit hash and UUID turned into "ID", and the segments that map an
    offset in the result back to `text`."""
    out, segments, pos, npos = [], [], 0, 0
    for m in _IDS.finditer(text):
        if m.start() > pos:
            out.append(text[pos:m.start()])
            segments.append((npos, pos, m.start() - pos, m.start() - pos))
            npos += m.start() - pos
        out.append("ID")
        segments.append((npos, m.start(), 2, m.end() - m.start()))
        npos += 2
        pos = m.end()
    out.append(text[pos:])
    segments.append((npos, pos, len(text) - pos, len(text) - pos))
    return "".join(out), segments


def to_original(segments, offset, is_end):
    """Map an offset in the normalised text back to the original text, through `segments`."""
    for nstart, ostart, nlen, olen in segments:
        if nstart <= offset < nstart + nlen or (is_end and offset == nstart + nlen):
            if nlen == olen:
                return ostart + offset - nstart
            return ostart + olen if is_end else ostart
    return segments[-1][1] + segments[-1][3]


def _merge(spans):
    merged = []
    for a, b in sorted(spans):
        if merged and a <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(b, merged[-1][1]))
        else:
            merged.append((a, b))
    return merged


def judge_text(text, env_values=()):
    """The one judgement of raw text (a Bash command, an instruction file): (kinds, spans).

    kinds are the hit kinds, sorted, never values. spans are (start, end) offsets in `text` of what
    was judged secret, or [] when a hit cannot be placed. The .env values and the token shapes
    are matched on the raw text first: a hex or UUID value would otherwise be turned into "ID"
    before it could match. Only the entropy step sees the id-normalised text.
    """
    kinds = set()
    clean, hits = secrets.scrub(text, env_values, use_entropy=False)
    kinds.update(hits)
    spans = _spans_of(text, clean) if hits else []
    placed = spans is not None
    spans = spans or []
    normal, segments = _normalise_ids(text)
    clean, hits = secrets.scrub(normal, (), use_entropy=True)
    kinds.update(hits)
    if hits:
        found = _spans_of(normal, clean)
        if found is None:
            placed = False
        else:
            spans.extend((to_original(segments, a, False), to_original(segments, b, True))
                         for a, b in found)
    return sorted(kinds), (_merge(spans) if placed else [])


def _secret_refusal(kinds, where):
    return ("say-once: this would put a secret (%s) into %s. Leave the value out and write where "
            "it lives instead (for example: \"the token is in .env as API_TOKEN\")."
            % (", ".join(kinds), where))


def _command_words(segment, xargs=False):
    """The words of one command segment, without leading VAR=value, wrappers such as sudo, env,
    nice, timeout or command (with their options and the values of those), and a leading backslash
    (\\rm). With xargs, `xargs [options]` goes too: the fixed arguments that follow are the
    command it runs."""
    words = [w[1:] if w.startswith("\\") else w
             for w in (segment.split() if isinstance(segment, str) else segment)]
    while words:
        first = os.path.basename(words[0])
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        elif first in _PREFIX_WORDS:
            words = words[1:]
            valued = _PREFIX_VALUED.get(first, ())
            split = None
            while words and words[0].startswith("-"):
                option = words[0]
                if first == "env" and (option == "--split-string" or option.startswith("--split-string=")
                                       or (not option.startswith("--") and "S" in option[1:]
                                           and not option.startswith(("-u", "-C")))):
                    # env -S STR / -SSTR / --split-string=STR: STR is split into the command.
                    if option.startswith("--split-string="):
                        split = option.split("=", 1)[1]
                        words = words[1:]
                    elif option.startswith("-S") and len(option) > 2 and not option.startswith("--"):
                        split = option[2:]
                        words = words[1:]
                    elif len(words) > 1:
                        split = words[1]
                        words = words[2:]
                    else:
                        words = words[1:]
                    break
                words = words[2:] if option in valued else words[1:]
            if split is not None:
                if split[:1] in ("'", '"') and split[-1:] != split[:1]:
                    # a raw segment: the quoted value was cut at its spaces; join it back
                    k = 0
                    while k < len(words) and not words[k].endswith(split[:1]):
                        k += 1
                    split = " ".join([split] + words[:k + 1])
                    words = words[k + 1:]
                if len(split) > 1 and split[:1] in ("'", '"') and split[-1:] == split[:1]:
                    split = split[1:-1]
                try:
                    parts = shlex.split(split)
                except ValueError:
                    parts = [w.strip("'\"") for w in split.split()]
                words = ["env"] + parts + words  # read again: the string may hold options
                continue
            if first == "timeout" and words:
                words = words[1:]  # the duration
        elif xargs and first == "xargs":
            words = words[1:]
            while words and words[0].startswith("-"):
                option = words[0]
                words = words[2:] if option in ["-" + c for c in _XARGS_VALUED] else words[1:]
        else:
            break
    return words


def strip_prefixes(words):
    """The command a word list runs: _command_words, xargs included. Shared by the secret, store
    and written-line checks."""
    return _command_words(list(words), xargs=True)


def shell_texts(words):
    """The command texts a word list hands to a shell: `bash|sh|zsh|dash|ksh [options] -c [--]
    TEXT` (any options before -c, `-e`, `+e`, `-o pipefail`, `-lc`) and `eval ARGS`. `words` are
    unquoted; prefixes in front are stripped first."""
    words = strip_prefixes(words)
    if not words:
        return []
    prog = os.path.basename(words[0])
    if prog == "eval" and len(words) > 1:
        return [" ".join(words[1:])]
    if prog in _SHELLS:
        for k, word in enumerate(words[1:-1], 1):
            if _SHELL_C.match(word):
                j = k + 1
                if words[j] == "--" and j + 1 < len(words):
                    j += 1  # `bash -c -- 'cmd'`: the -- ends the options
                return [words[j]]
    return []


_SHELL_C = re.compile(r"^-[A-Za-z]*c[A-Za-z]*$")
_FEED_HINT = re.compile(r"<<|\|")
_HEREDOC_TOKEN = re.compile(r"^<<-?$")


def _is_shell(words):
    words = strip_prefixes(words)
    return bool(words) and os.path.basename(words[0]) in _SHELLS and not any(
        _SHELL_C.match(w) for w in words[1:])


class Budget:
    """The total work the wrapper reader may do for one command, across every nesting level:
    `texts` further commands read, `size` bytes of them. Past it `cut` is True and no more text is
    handed out: the checks judge what they have read, and the line guard refuses a command that
    names a blocked file and was not fully read."""

    def __init__(self, texts=64, size=65536):
        self.texts, self.size, self.cut = texts, size, False

    def take(self, text):
        if self.texts <= 0 or len(text) > self.size:
            self.cut = True
            return False
        self.texts -= 1
        self.size -= len(text)
        return True


def fed_texts(command, budget=None):
    """The texts a command feeds a shell on its standard input, read as further commands: a
    here-string (`bash <<< TEXT`), a heredoc (`bash <<E ... E`, also `cat <<E | bash`), and the
    literal text of `echo`/`printf` piped into a shell. A pipe from any other producer
    (`curl ... | sh`) is not read. A heredoc body is the lines up to its delimiter (an unclosed one
    runs to the end) and is read once: its lines are not read again as commands of their own."""
    if not _FEED_HINT.search(command):
        return []
    budget = budget or Budget()
    found = []
    lines = command.split("\n")
    index = 0
    while index < len(lines):
        line = lines[index]
        index += 1
        if "<<" not in line and "|" not in line:
            continue
        bodies = []  # (delimiter, strip tabs, feeds a shell), read after this line
        segments = scope.split_pipeline(line)
        for i, (toks, _sep) in enumerate(segments):
            nxt = segments[i + 1][0] if i + 1 < len(segments) and segments[i][1] == "|" else None
            into_shell = nxt is not None and _is_shell(nxt)
            for k, tok in enumerate(toks):
                if tok == "<<<" and k + 1 < len(toks) and _is_shell(toks[:k]):
                    found.append(toks[k + 1])
                elif _HEREDOC_TOKEN.match(tok) and k + 1 < len(toks):
                    prog = strip_prefixes(toks[:k])
                    feeds = _is_shell(toks[:k]) or (into_shell and prog and
                                                    os.path.basename(prog[0]) == "cat")
                    bodies.append((toks[k + 1], tok == "<<-", bool(feeds)))
            prog = strip_prefixes(toks)
            if into_shell and prog and os.path.basename(prog[0]) in _PRINTERS:
                args = [t for t in prog[1:] if not re.match(r"^-[neE]+$", t)]
                found.append(" ".join(args).replace("\\n", "\n").replace("\\t", " "))
        for delim, strip, feeds in bodies:
            body = []
            while index < len(lines):
                later = lines[index]
                index += 1
                if (later.strip() if strip else later) == delim:
                    break
                body.append(later.strip() if strip else later)
            if feeds:
                found.append("\n".join(body))
    return [t for t in dict.fromkeys(found) if budget.take(t)]


def _segment_writes_store(segment, whole):
    """One segment: a tool that writes, moves or deletes, aimed at .say-once/."""
    words = _command_words(segment)
    if not words:
        return False
    first = os.path.basename(words[0])
    names = [os.path.basename(w) for w in words]
    names_store = bool(_STORE_IN_TEXT.search(segment))
    # A path held in a variable: "D=.say-once; rm -rf $D".
    via_variable = (first in _DESTRUCTIVE and _PATH_EXPANSION.search(" ".join(words[1:]))
                    and _STORE_ANYWHERE.search(whole))
    if not names_store and not via_variable:
        return False
    if first in _STORE_TOOLS or first in _EDITORS or "tee" in names:
        return True
    if first == "curl" and _CURL_OUT.search(segment):
        return True
    if first == "tar" and _TAR_EXTRACT.search(" ".join(words[1:])):
        return True
    if first == "find" and _FIND_ACTIONS.search(segment):
        return True
    if first == "git" and len(words) > 1 and words[1] in _GIT_WRITES:
        return True
    if "sed" in names and _SED_INPLACE.search(segment):
        return True
    if (_SCRIPT_TOOLS.match(first) or first in _SHELLS) and _SCRIPT_FLAG.search(segment):
        return True
    return bool(via_variable)


def _find_words(segment):
    """The words of a `find` segment as the shell will see them: lines joined, quotes removed,
    braces expanded (`-{delete,true}` gives -delete and -true). None when the segment is not a
    find or cannot be parsed."""
    try:
        words = _command_words(shlex.split(segment.replace("\\\n", "")))
    except ValueError:
        return None
    if not words or os.path.basename(words[0]) != "find":
        return None
    return [form for word in words for form in _brace_forms(word)]


# A brace group the expansion does not resolve: a list `{a,b}` or a sequence `{x..y}`.
_BRACE_GROUP = re.compile(r"\{[^{}]*(?:,|\.\.)[^{}]*\}")


_QUOTED_FORM = re.compile(r"\$['\"]")


def _find_has_write(words):
    """True when the resolved words of a `find` hold a write action: -delete, -execdir, -okdir,
    -fprint*, -fls, or an -exec or -ok that runs something other than a plain reader."""
    i = 1
    while i < len(words):
        word = words[i]
        if _FIND_ALWAYS_WRITES.fullmatch(word):
            return True
        if word in ("-exec", "-ok"):
            end = i + 1
            while end < len(words) and words[end] not in (";", "+"):
                end += 1
            if end >= len(words) or end == i + 1 \
                    or os.path.basename(words[i + 1]) not in _FIND_READERS:
                return True
            i = end
        i += 1
    return False


def _find_unresolved(segment):
    """What a `find` segment holds that the guard cannot resolve to words, as a pair (found,
    may_hide_action): a `{a,b}` group left after the expansion (nested deeper than _brace_forms
    goes), an expansion cut at its 64-form limit, or `$'...'` or `$"..."` quoting, which shlex does
    not remove. The second is True when such a word could itself be an action: any `$'...'` or `$"..."`
    (an escape such as `$'\\x2ddelete'` hides the `-`), or a brace word that starts with `-` or `{`."""
    text = segment.replace("\\\n", "")
    found = hide = False
    if _QUOTED_FORM.search(text):
        found = hide = True
    try:
        words = shlex.split(text)
    except ValueError:
        return found, hide
    for word in words:
        forms = _brace_forms(word)
        if len(forms) >= 64 or any(_BRACE_GROUP.search(f) for f in forms):
            found = True
            hide = hide or word.startswith(("-", "{"))
    return found, hide


_FIND_PLAIN_ARG = {"-name", "-iname", "-path", "-type", "-mindepth", "-maxdepth", "-newer",
                   "-mtime", "-size"}
_FIND_PLAIN_FLAG = {"-print", "-print0", "-ls", "-prune", "-o", "-a", "!", "(", ")"}
_FIND_PLAIN_GLOBAL = {"-L", "-H", "-P"}


def _system_program(word, names):
    """True for a program given as a bare name in `names`, or as /bin/<name> or /usr/bin/<name>:
    not ./cat, bin/grep or /tmp/x/cat, which may be a script the agent wrote."""
    folder, name = os.path.split(word)
    return name in names and folder in ("", "/bin", "/usr/bin")


def _find_plain_read(segment, words):
    """True for a `find` on the store that is only plain words and read-only predicates. The shell
    has too many ways to build a word (braces, `$`, backticks, quoting, backslashes), so this is an
    allow-list, not a list of what to refuse: no `$`, backtick, `{` or `}` (but the `{}` of -exec),
    no backslash (but the `\\;` that ends -exec), and every predicate from _FIND_PLAIN_* or an
    -exec/-ok of a reader (_FIND_READERS) ended by `;` or `+`."""
    raw = segment.replace("\\\n", "")
    if "$" in raw or "`" in raw:
        return False
    rest = raw.replace("{}", "").replace("\\;", "")
    if any(c in rest for c in "{}\\"):
        return False
    try:
        written = shlex.split(raw)
    except ValueError:
        return False
    # No NAME=value or env prefix (a PATH set in front would swap the reader), and `find` itself
    # only by a bare name or from a system folder.
    if not written or not _system_program(written[0], {"find"}):
        return False
    i, in_paths = 1, True
    while i < len(words):
        word = words[i]
        if in_paths and (word in _FIND_PLAIN_GLOBAL or not (word.startswith("-")
                                                              or word in ("!", "(", ")"))):
            i += 1
            continue
        in_paths = False
        if word in _FIND_PLAIN_ARG:
            i += 2
            continue
        if word in _FIND_PLAIN_FLAG:
            i += 1
            continue
        if word in ("-exec", "-ok"):
            end = i + 1
            while end < len(words) and words[end] not in (";", "+"):
                end += 1
            if end >= len(words) or end == i + 1 \
                    or not _system_program(words[i + 1], _FIND_READERS):
                return False
            i = end + 1
            continue
        return False
    return True


def _exec_readers(segment):
    """For one segment that holds a `find` naming .say-once with -exec or -ok: the program words
    after each -exec and -ok (as the shell will pass them). None when the segment is not such a
    find. A leading `(` or `{` (a subshell or group around the find) is looked through."""
    try:
        tokens = shlex.split(segment.replace("\\\n", ""))
    except ValueError:
        return None
    tokens = [t for t in tokens if t not in ("(", "{")]
    if tokens:
        tokens[0] = tokens[0].lstrip("({")
    if not any(os.path.basename(t) == "find" for t in tokens):
        return None
    if not _STORE_IN_TEXT.search(" ".join(tokens)):
        return None
    readers = [tokens[k + 1] if k + 1 < len(tokens) else ""
               for k, t in enumerate(tokens) if t in ("-exec", "-ok")]
    return readers or None


# Commands that cannot set a variable and so cannot swap PATH before a find: they take no `=`.
_HARMLESS_BEFORE = {"ls", "echo", "pwd", "true", "date"}


def _store_find_runs_unpinned_reader(command, segments):
    """True when a find on the store runs a program with -exec or -ok, and something that comes
    before it on the line could swap that program (a PATH set, an alias). Bash builds a variable's
    name after quote removal and expansion, so no pattern for "sets PATH" is complete. The rule does
    not look. It is applied to every such find on the line: each is allowed only when every reader
    is given as /bin/<name> or /usr/bin/<name>, or when everything before it is a plain `ls`,
    `echo`, `pwd`, `true` or `date` (no `=`) or another find on the store (which the other checks
    already let through). A find that comes after PATH was changed is therefore refused even when an
    earlier find was fine."""
    grouped = command.lstrip().startswith(("(", "{"))
    for k, seg in enumerate(segments):
        readers = _exec_readers(seg)
        if not readers:
            continue
        if all(w.startswith(("/bin/", "/usr/bin/")) and _system_program(w, _FIND_READERS)
               for w in readers):
            continue
        before = [b for b in segments[:k] if b.strip()]
        if grouped or not all(_harmless_before(b) for b in before):
            return True
    return False


def _harmless_before(segment):
    """A segment that cannot change the PATH or the programs a later find runs."""
    if "=" not in segment and segment.split()[0] in _HARMLESS_BEFORE:
        return True
    return _find_names_store(segment)


def _find_names_store(segment):
    words = _find_words(segment)
    return bool(words) and bool(_STORE_IN_TEXT.search(" ".join(words)))


def _find_writes_store(segment):
    """True for a `find` the guard will not let near the store. One that names .say-once (after
    quote removal and line joining) must be plain (_find_plain_read), whatever it does. One that
    does not keeps the narrower rule: refused when it has a write action (or a word that could be
    one) and a word the guard cannot resolve, since that word may hide the store's name."""
    words = _find_words(segment)
    if not words:
        return False
    if _STORE_IN_TEXT.search(" ".join(words)):
        return not _find_plain_read(segment, words)
    found, hide = _find_unresolved(segment)
    return found and (hide or _find_has_write(words))


def _find_only_reads(segment):
    """True for one quote-aware segment that is a `find` naming .say-once/ and only reading: no
    -delete, -fprint*, -fls, -execdir or -okdir, and every -exec or -ok runs a plain reader
    (_FIND_READERS, by basename) to its own `;` or `+`. Whatever cannot be parsed is not read-only.
    The segment is judged whole: _SEGMENT_SPLIT would cut `-exec cat {} \\;` at its `;`."""
    if "`" in segment or "$(" in segment:
        return False
    words = _find_words(segment)
    if not words or not _STORE_IN_TEXT.search(segment):
        return False
    i = 1
    while i < len(words):
        word = words[i]
        if _FIND_ALWAYS_WRITES.fullmatch(word):
            return False
        if word in ("-exec", "-ok"):
            end = i + 1
            while end < len(words) and words[end] not in (";", "+"):
                end += 1
            if end >= len(words) or end == i + 1 \
                    or os.path.basename(words[i + 1]) not in _FIND_READERS:
                return False
            i = end
        i += 1
    return True


def _quote_aware_segments(command, with_pipes=False, ignore_quotes=False):
    """Split on `;`, `&`, `|` and newlines that stand outside quotes, so a separator inside a
    quoted argument stays in its command.

    Unlike _SEGMENT_SPLIT it respects quotes, because it decides where a
    script one-liner's code ends; unlike scope.split_segments it keeps the text, not tokens.

    With `with_pipes` it returns (segment, piped) pairs: `piped` is True for a segment that
    follows a single `|` or `|&` (not `||`) and so takes the pipe's output as its input. In that
    mode `>|` is a redirect and does not split. Without it, the result and the splits are those
    every other caller relies on. With `ignore_quotes` a quote character opens nothing (only for
    the pipe check, where an apostrophe in a heredoc body or a comment must not hide a pipe)."""
    segments, flags, current, quote, i = [], [], [], None, 0
    piped = False  # whether the segment being built follows a pipe
    while i < len(command):
        ch = command[i]
        if quote:
            current.append(ch)
            if ch == "\\" and quote == '"' and i + 1 < len(command):
                i += 1
                current.append(command[i])
            elif ch == quote:
                quote = None
        elif ch == "\\" and i + 1 < len(command):
            current.append(ch + command[i + 1])
            i += 1
        elif ch in "'\"" and not ignore_quotes:
            quote = ch
            current.append(ch)
        elif ch in ";&|\n":
            before = command[i - 1] if i else ""
            after = command[i + 1] if i + 1 < len(command) else ""
            if with_pipes and ch == "|" and before == ">":
                current.append(ch)
                i += 1
                continue
            text = "".join(current)
            segments.append(text)
            flags.append(piped)
            is_pipe = with_pipes and ch == "|" and before != "|" and after != "|"
            if is_pipe and after == "&":
                i += 1
            # A newline after a pipe keeps the pipe: the target is on the next line.
            piped = is_pipe or (piped and not text.strip())
            current = []
        else:
            current.append(ch)
        i += 1
    segments.append("".join(current))
    flags.append(piped)
    return list(zip(segments, flags)) if with_pipes else segments


def _one_liner_names_store(command):
    """A python, node, perl or ruby one-liner (-c or -e) whose code names .say-once, inside its
    own command segment: `node -e '...' && cat .say-once/x` is two commands. A separator inside
    the quoted code cannot split it."""
    for segment in _quote_aware_segments(command):
        for m in _STORE_ONE_LINER.finditer(segment):
            if _STORE_ANYWHERE.search(segment[m.start():]):
                return True
    return False


# What a command on a line that names the store may be when it takes a pipe's output, or is
# `xargs`: a reader (the allow-list the plugin already keeps for `find -exec`), a few filters that
# only read their input, and say-once itself. No uniq, less or more: uniq writes to a second
# operand, and a pager runs the program named in LESSOPEN. This is an allow-list, not a list of
# writers: everything else is refused. The `find` rule (stand alone, or use /bin) is not applied
# here: a pipe never stands alone, and a bare name keeps today's default for PATH.
_PIPE_READERS = _FIND_READERS | {"sort", "cut", "tr", "nl", "column", "basename", "dirname",
                                 "say-once"}
_XARGS_FLAGS = {"-0", "--null", "-r", "--no-run-if-empty", "-t"}
_XARGS_VALUED = "InLPda"  # -I s, -n N, -L N, -P N, -d c, -a file; glued (-n1, -I{}) too
_SORT_FLAGS = re.compile(r"-[nru]+$")


def _shell_built(segment):
    """True when the segment has a `$`, a backtick or a `<(`, `>(` that the shell would expand:
    outside single quotes (inside them the characters are plain)."""
    quote = None
    for i, ch in enumerate(segment):
        if i and segment[i - 1] == "\\" and quote != "'":
            continue
        if quote == "'":
            quote = None if ch == "'" else quote
        elif ch in "'\"":
            quote = None if quote == ch else (quote or ch)
        elif ch in "$`":
            return True
        elif ch in "<>" and quote is None and segment[i + 1:i + 2] == "(":
            return True
    return False


def _sort_args_read_only(args):
    i = 0
    while i < len(args):
        word = args[i]
        if word.startswith("-") and word != "-":
            if _SORT_FLAGS.match(word):
                pass
            elif word in ("-k", "-t"):
                i += 1
                if i >= len(args):
                    return False
            elif not (len(word) > 2 and word[:2] in ("-k", "-t")):
                return False
        i += 1
    return True


def _reader_ok(words):
    """words[0] is one of _PIPE_READERS, given as a bare name or under /bin or /usr/bin."""
    if not _system_program(words[0], _PIPE_READERS):
        return False
    return os.path.basename(words[0]) != "sort" or _sort_args_read_only(words[1:])


def _xargs_ok(words):
    i = 1
    while i < len(words) and words[i].startswith("-"):
        word = words[i]
        if word in _XARGS_FLAGS:
            i += 1
        elif word in ("-" + c for c in _XARGS_VALUED):
            i += 2
        elif len(word) > 2 and word[1] in _XARGS_VALUED and not word.startswith("--"):
            i += 1
        else:
            return False
    if i > len(words):
        return False
    return i == len(words) or _reader_ok(words[i:])


def _pipe_target_ok(segment, piped):
    """One command of a line that names the store, judged because it follows a pipe or is
    xargs: True when it is on the allow-list."""
    if _shell_built(segment):
        return False
    try:
        words = shlex.split(segment)
    except ValueError:  # a stray quote (from a heredoc body or a comment): read it without quotes
        words = re.sub(r"['\"]", "", segment).split()
    if not words:
        return True
    if _system_program(words[0], {"xargs"}):
        return _xargs_ok(words)
    if piped and _system_program(words[0], {"python3"}):
        return words[1:] == ["-m", "json.tool"]
    return _reader_ok(words)


def _runs_xargs(segment):
    """True when the segment's program is xargs, also after (, {, a VAR=value or a wrapper."""
    words = segment.split()
    if words:
        words[0] = words[0].lstrip("({")
    return any(os.path.basename(w) == "xargs" for w in _command_words(words)[:1])


def _names_store_unquoted(command):
    try:
        text = " ".join(shlex.split(command))
    except ValueError:
        text = re.sub(r"['\"\\]", "", command)
    return bool(_STORE_ANYWHERE.search(text) or _STORE_ANYWHERE.search(command))


def _pipes_into_non_reader(command):
    """True when a command line that names .say-once has a pipe target, or an xargs, that is not a
    reader: `find .say-once | xargs rm` must not get past the first word's check."""
    if not _names_store_unquoted(command):
        return False
    splits = [_quote_aware_segments(command, with_pipes=True)]
    if "<<" in command or re.search(r"(?:^|\s)#", command):
        # A heredoc body or a comment may hold an apostrophe that is no quote to the shell: the
        # lines after it are ordinary pipelines. Stricter, and only on such a line.
        splits.append(_quote_aware_segments(command, with_pipes=True, ignore_quotes=True))
    for split in splits:
        for segment, piped in split:
            if (piped or _runs_xargs(segment)) and not _pipe_target_ok(segment, piped):
                return True
    # `>(cmd)` takes the output of the command it is given to, as a pipe target does.
    for opener, inner in _typed_substitutions(command):
        if opener == ">(" and any(not _pipe_target_ok(seg, True)
                                  for seg in _quote_aware_segments(inner)):
            return True
    return False


def _substitutions(command):
    """The inner text of every $(...), `...`, <(...), >(...) and subshell (...) in the raw text,
    at every depth, each as its own command. It looks only at a command that names .say-once or
    an instruction file: any other command is not this guard's business, and the scan must cost
    nothing there. Quotes, heredocs and comments are ignored: judging more text than the shell
    would run is only stricter (a literal '$(rm -rf .say-once)' in single quotes is refused too)."""
    command = command.replace("\\\n", "")
    if ".say-once" not in command and not _NAMES_INSTRUCTIONS.search(command):
        return []
    inners = {inner for _, inner in _typed_substitutions(command)}
    # An inner text that names neither can write neither (a variable set outside it is not seen
    # by the checks on main either).
    return [i for i in inners if ".say-once" in i or _NAMES_INSTRUCTIONS.search(i)]


def _typed_substitutions(command):
    """(opener, inner text) pairs: the opener is "$(", "`", "<(", ">(" or "(". One linear pass
    with a stack. Each opener is judged only up to its own close; an opener that never closes is
    judged to the end of the text, the outermost one only (it holds the others)."""
    found, stack, tick, i, n = [], [], None, 0, len(command)
    while i < n:
        ch = command[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "(":
            opener = command[i - 1] + "(" if i and command[i - 1] in "$<>" else "("
            stack.append((opener, i + 1))
        elif ch == ")":
            if stack:
                opener, start = stack.pop()
                found.append((opener, command[start:i]))
        elif ch == "`":
            # Every text between two consecutive backticks is judged, not a pairing: a backtick in
            # quotes (a markdown fence) must not shift the pairs and hide a real substitution.
            if tick is not None:
                found.append(("`", command[tick + 1:i]))
            tick = i
        i += 1
    if stack:
        opener, start = stack[0]
        found.append((opener, command[start:]))
    if tick is not None:
        found.append(("`", command[tick + 1:]))
    return found


def inner_commands(command):
    """Every command run inside a substitution or subshell of `command`, at any depth."""
    return _substitutions(command)


def bash_writes_store(command):
    """True when a Bash command, or anything inside a substitution or subshell of it, could
    write, move or delete anything under .say-once/."""
    return _writes_store(command) or any(_writes_store(inner) for inner in _substitutions(command)) \
        or _wrapped_writes_store(command, 0)


def wrapped_texts(command, budget=None):
    """Every command text a command hands to a shell: `bash -c`, `eval`, a here-string, a heredoc,
    literal `echo` piped into a shell (the one reader the written-line, store and secret checks
    share)."""
    budget = budget or Budget()
    found = []
    for tokens in scope.split_segments(command):
        found += shell_texts(tokens)
    found = [t for t in dict.fromkeys(found) if budget.take(t)]
    return list(dict.fromkeys(found + fed_texts(command, budget)))


def _wrapped_writes_store(command, depth, budget=None):
    if depth >= MAX_NESTING or not _STORE_ANYWHERE.search(command):
        return False
    budget = budget or Budget()
    return any(_writes_store(t) or any(_writes_store(i) for i in _substitutions(t))
               or _wrapped_writes_store(t, depth + 1, budget)
               for t in wrapped_texts(command, budget))


def _editor_names_store(segment):
    """An editor or patch tool aimed at the store; its script may hold `|`, so the whole segment."""
    words = _command_words(segment)
    return bool(words) and os.path.basename(words[0]) in _EDITORS and bool(
        _STORE_IN_TEXT.search(segment))


def _writes_store(command):
    """True when a Bash command could write, move or delete anything under .say-once/."""
    command = command.replace("\\\n", "")
    if _REDIRECT_INTO_STORE.search(command) or _one_liner_names_store(command):
        return True
    segments = _quote_aware_segments(command)
    if any(_find_writes_store(seg) for seg in segments):
        return True
    if _store_find_runs_unpinned_reader(command, segments):
        return True
    if _pipes_into_non_reader(command):
        return True
    rest = [seg for seg in segments if not _find_only_reads(seg)]
    if any(_editor_names_store(seg) for seg in rest):
        return True
    return any(_segment_writes_store(part, command)
               for seg in rest for part in _SEGMENT_SPLIT.split(seg))


def bash_writes_instruction(command):
    """True when a command writes CLAUDE.md, CLAUDE.local.md or .claude/rules: a redirect, tee,
    sed -i, a copy, or a script one-liner that names one of them."""
    if _WRITE_INSTRUCTION.search(command):
        return True
    return bool(_ONE_LINER.search(command) and _NAMES_INSTRUCTIONS.search(command))


def _brace_forms(text, limit=64):
    """Brace expansions of `text` ({e,}nv -> env, nv), up to `limit` forms."""
    forms = [text]
    for _ in range(4):
        grown = []
        for form in forms:
            m = re.search(r"\{([^{}]*,[^{}]*)\}", form)
            if not m:
                grown.append(form)
                continue
            for alt in m.group(1).split(","):
                grown.append(form[:m.start()] + alt + form[m.end():])
        forms = grown[:limit]
    return forms


# A bracket class: `[ef]`, `[!x]`, `[^x]`, `[a-z]`, `[[:alpha:]]`, and `[]e]` (a leading `]` is
# a member).
_BRACKET_CLASS = r"\[[!^]?\]?(?:\[:[a-z]+:\]|[^\]])*\]"


def names_env_file(command):
    """True when a command names an env file, also as a shell glob or brace form:
    .env, .e?v, .[e]nv, .{e,}nv, *.env."""
    unquoted = re.sub(r"['\"\\]", "", command)
    unquoted = re.sub(r"\[([^\]\[])\]", r"\1", unquoted)
    # Any other bracket class, `[!x]`, `[a-z]`, `[[:alpha:]]`, `[]e]`, stands for one character: `?`.
    unquoted = re.sub(_BRACKET_CLASS, "?", unquoted)
    return any(_ENV_REF.search(form) for form in _brace_forms(unquoted))


def bash_writes_secret_source(command):
    """True when a command writing an instruction file also holds a secret source: an env file,
    an environment reader, or any $-expansion or command substitution."""
    if not bash_writes_instruction(command):
        return False
    return bool(names_env_file(command) or _ENV_READERS.search(command)
                or _SUBSTITUTION.search(command))


_COPY_REFUSAL = (
    "say-once: %s holds what looks like a secret (%s), and this command would put it into an "
    "instruction file. Leave the value out and write where it lives instead (for example: \"the "
    "token is in .env as API_TOKEN\").")
_UNREAD_REFUSAL = (
    "say-once: this command writes an instruction file from %s, and that word could not be read: "
    "it holds a $'...' escape (\\c) that the guard does not decode, so "
    "it cannot tell what the file holds. Write the file name plainly, or edit the instruction "
    "file with the Edit tool.")
# A word keeps a quoted run whole: an operator inside quotes never splits it.
_TOKENS = re.compile(
    r"""\n|[|;&<>()`]+|(?:\$'(?:\\.|[^'\\])*'|'[^']*'|"(?:\\.|[^"\\])*"|[^\s|;&<>()`'"])+|['"]""")
# The same, where a backslash before a space, a tab, a quote or a backslash keeps the word whole,
# as the shell does. A backslash before an operator still ends the word, as in _TOKENS (stricter:
# both readings are checked).
_TOKENS_ESC = re.compile(
    r"""\n|[|;&<>()`]+|(?:\$'(?:\\.|[^'\\])*'|'[^']*'|"(?:\\.|[^"\\])*"|\\[\\ \t'"]"""
    r"""|[^\s|;&<>()`'"])+|['"]""")
# The third reading: a backslash keeps whatever follows it in the word, an operator too (`a\;b.txt`),
# as the shell does. A backslash-newline is joined before this reading (see _reading_verdict).
_TOKENS_ALL = re.compile(
    r"""\n|[|;&<>()`]+|(?:\$'(?:\\.|[^'\\])*'|'[^']*'|"(?:\\.|[^"\\])*"|\\[^\n]"""
    r"""|[^\s|;&<>()`'"])+|['"]""")
_HEREDOC_OP = re.compile(r"(?<!<)<<(?!<)-?[ \t]*(['\"]?)([A-Za-z_][A-Za-z0-9_]*)\1")
_KEY_VALUE = re.compile(r"^(-{0,2}[A-Za-z][-\w]*)=(.*)$")
_UNRESOLVED = re.compile(r"[$`*?\[]")
_WRITERS = {"tee", "cp", "mv", "install", "rsync", "dd", "ln"}
_COPIERS = {"cp", "mv", "install", "rsync", "ln"}
_PRINTERS = {"echo", "printf"}
_NO_TARGET_DIR = re.compile(r"^-[A-Za-z]*[Tn]|^--no-target-directory$")
MAX_WORDS = 200


_ANSI_SIMPLE = {"a": "\a", "b": "\b", "e": "\x1b", "E": "\x1b", "f": "\f", "n": "\n",
                "r": "\r", "t": "\t", "v": "\v", "\\": "\\", "'": "'", '"': '"', "?": "?"}
_OCTAL = re.compile(r"[0-7]{1,3}")
_HEX = {"x": re.compile(r"[0-9A-Fa-f]{1,2}"), "u": re.compile(r"[0-9A-Fa-f]{1,4}"),
        "U": re.compile(r"[0-9A-Fa-f]{1,8}")}


def _ansi_c(body):
    """(text, readable) for the inside of $'...', as bash decodes it: \\a \\b \\e \\E \\f \\n \\r \\t \\v
    \\\\ \\' \\" \\?, \\nnn and \\xHH as one byte, \\uHHHH and \\UHHHHHHHH as the character (UTF-8),
    an unknown escape keeping its backslash, and a NUL ending the string. The bytes are turned into
    text as a file name is (os.fsdecode). Not read, so readable is False: \\cX, and a \\U beyond the
    last character."""
    out, i, n, readable = bytearray(), 0, len(body), True

    def put(text):
        out.extend(text.encode("utf-8", "surrogateescape"))

    while i < n:
        c = body[i]
        if c != "\\" or i + 1 >= n:
            put(c)
            i += 1
            continue
        e = body[i + 1]
        if e in _ANSI_SIMPLE:
            put(_ANSI_SIMPLE[e])
            i += 2
            continue
        m = _OCTAL.match(body, i + 1) if e in "01234567" else (
            _HEX[e].match(body, i + 2) if e in _HEX else None)
        if m:
            code = int(m.group(0), 8 if e in "01234567" else 16)
            if e in "01234567":
                code &= 0xFF
            if code == 0:
                break
            if e in "uU":
                try:
                    out.extend(chr(code).encode("utf-8", "surrogatepass"))
                except (ValueError, OverflowError):
                    readable = False
                    put(body[i:m.end()])
            else:
                out.append(code)
            i = m.end()
            continue
        if e == "c":
            readable = False
        put(body[i:i + 2])
        i += 2
    return os.fsdecode(bytes(out)), readable


def unquote(word):
    """The word as the shell reads it. Inside single quotes everything is literal. Inside double
    quotes a backslash escapes only $, a backquote, ", a backslash and a newline (the newline is
    removed). Outside quotes a backslash escapes the next character (a newline is removed). $'...'
    is decoded as bash does (_ansi_c) and $"..." is a double-quoted string. A word the shell would
    not accept as one (an unclosed quote, or a lone backslash at the end) has every quote and
    backslash removed instead, so nothing checked before stops being checked."""
    return unquote_checked(word)[0]


def unquote_checked(word):
    """(text, readable): `unquote`, and False when a $'...' in it holds an escape that is not
    decoded (see _ansi_c)."""
    out, i, n, readable = [], 0, len(word), True
    while i < n:
        c = word[i]
        if c == "$" and i + 1 < n and word[i + 1] == "'":
            j = i + 2
            while j < n and word[j] != "'":
                j += 2 if word[j] == "\\" else 1
            if j >= n:
                return _strip_quotes(word), readable
            text, ok = _ansi_c(word[i + 2:j])
            out.append(text)
            readable = readable and ok
            i = j + 1
        elif c == "'":
            j = word.find("'", i + 1)
            if j < 0:
                return _strip_quotes(word), readable
            out.append(word[i + 1:j])
            i = j + 1
        elif c == '"' or (c == "$" and i + 1 < n and word[i + 1] == '"'):
            i += 2 if c == "$" else 1
            while True:
                if i >= n:
                    return _strip_quotes(word), readable
                c = word[i]
                if c == '"':
                    i += 1
                    break
                if c == "\\" and i + 1 < n and word[i + 1] in '$`"\\\n':
                    if word[i + 1] != "\n":
                        out.append(word[i + 1])
                    i += 2
                else:
                    out.append(c)
                    i += 1
        elif c == "\\":
            if i + 1 >= n:
                return _strip_quotes(word), readable
            if word[i + 1] != "\n":
                out.append(word[i + 1])
            i += 2
        else:
            out.append(c)
            i += 1
    return "".join(out), readable


def _strip_quotes(word):
    return re.sub(r"['\"\\]", "", word)


def _masked_spans(command):
    """The (start, end) offsets of every heredoc body: its words are text, not files."""
    spans, pos = [], 0
    while True:
        m = _HEREDOC_OP.search(command, pos)
        if not m:
            return spans
        eol = command.find("\n", m.end())
        if eol < 0:
            return spans
        start, end, cur = eol + 1, len(command), eol + 1
        while cur <= len(command):
            nl = command.find("\n", cur)
            line_end = len(command) if nl < 0 else nl
            if command[cur:line_end].strip() == m.group(2):
                end = line_end
                break
            if nl < 0:
                break
            cur = nl + 1
        spans.append((start, end))
        pos = end


class _Segment(object):
    def __init__(self):
        self.words, self.out, self.inn = [], [], []
        self.pipes = False  # its output goes into the next segment


class Parsed(object):
    """A command as words with their offsets, in segments: the words of each simple command, its
    redirect targets, its input files. Heredoc bodies are left out."""

    def __init__(self, command, escapes=False):
        self.words, self.segments = [], []
        masks = _masked_spans(command)
        seg, pending = _Segment(), None
        pattern = _TOKENS_ALL if escapes == "all" else _TOKENS_ESC if escapes else _TOKENS
        for m in pattern.finditer(command):
            if any(a <= m.start() < b for a, b in masks):
                continue
            tok = m.group(0)
            if tok == "\n" or tok[0] in "|;&<>()`":
                tok = tok.replace(">|", ">")
                has_redirect = "<" in tok or ">" in tok
                if re.search(r"[|;()`\n]", tok) or ("&" in tok and not has_redirect):
                    seg.pipes = "|" in tok and "||" not in tok
                    self.segments.append(seg)
                    seg, pending = _Segment(), None
                if has_redirect and not re.search(r"[|;()`\n]", tok):
                    if "<<" in tok:
                        pending = "skip"
                    elif ">" in tok:
                        pending = "ignore" if tok.endswith("&") else "out"
                    else:
                        pending = "in"
                continue
            word = (tok, m.start(), m.end())
            if pending not in ("skip", "ignore"):
                self.words.append(word)
                {"out": seg.out, "in": seg.inn}.get(pending, seg.words).append(word)
            pending = None
        self.segments.append(seg)


def _home():
    """The home folder as Git Bash (where Claude's Bash runs) reads it: HOME when set. On Windows
    `os.path.expanduser` reads USERPROFILE first, which can name another folder."""
    return os.environ.get("HOME") or os.path.expanduser("~")


def _expand_home(word):
    if word == "~" or word.startswith(("~/", "~\\")):
        return _home() + word[1:]
    return os.path.expanduser(word)


def _word_path(raw):
    """(path, offset) for a word that names one path plainly, or None. The offset is where the path
    starts inside the raw word: `of=AGENTS.md` gives AGENTS.md."""
    offset = 0
    m = _KEY_VALUE.match(raw)
    if m:
        offset = m.start(2)
        raw = m.group(2)
    word = unquote(raw)
    if not word or word.startswith("-") or len(word) > 1024 or _UNRESOLVED.search(word):
        return None
    return _expand_home(word), offset


class _Info(object):
    """What one command segment does with its words."""

    def __init__(self, seg):
        words = _command_words([unquote(w[0]) for w in seg.words], xargs=True)
        raw = seg.words[len(seg.words) - len(words):] if 0 < len(words) <= len(seg.words) else []
        words = words if raw else []
        self.prog_word = raw[0] if raw else None
        self.prog = os.path.basename(words[0]) if words else ""
        self.dests, self.sources, self.dest, self.no_dir = [], [], None, False
        self.dests.extend(seg.out)
        self.sources.extend(seg.inn)
        self.sources.extend(_xargs_files_of(seg))
        args = list(zip(words[1:], raw[1:]))
        operands, t_value = [], None
        i = 0
        while i < len(args):
            text, word = args[i]
            m = _KEY_VALUE.match(text)
            if self.prog == "dd" and m and m.group(1) in ("of", "if"):
                (self.dests if m.group(1) == "of" else self.sources).append(word)
            elif text == "-t" and self.prog in _COPIERS and i + 1 < len(args):
                t_value = args[i + 1][1]
                i += 1
            elif m and m.group(1) == "--target-directory":
                t_value = word
            elif text.startswith("-") and len(text) > 1:
                self.no_dir = self.no_dir or bool(_NO_TARGET_DIR.match(text))
            else:
                operands.append(word)
            i += 1
        if self.prog in _PRINTERS or self.prog == "dd":
            return
        if self.prog in _COPIERS:
            if t_value is not None:
                self.dest, self.sources = t_value, self.sources + operands
            elif operands:
                self.dest, self.sources = operands[-1], self.sources + operands[:-1]
            if self.dest:
                self.dests.append(self.dest)
        elif self.prog == "tee" or (self.prog == "sed" and _SED_INPLACE.search(
                " ".join(w for w, _ in args))):
            self.dests.extend(operands)
        else:
            self.sources.extend(operands)


def _xargs_files_of(seg):
    """The raw words naming the files `xargs -a FILE` reads its arguments from."""
    full = [unquote(w[0]) for w in seg.words]
    plain = _command_words(full)
    if not plain or os.path.basename(plain[0]) != "xargs":
        return []
    start = len(seg.words) - len(plain)
    found = []
    i = start + 1
    while i < len(full) and full[i].startswith("-"):
        text = full[i]
        if text == "-a" and i + 1 < len(full):
            found.append(seg.words[i + 1])
            i += 1
        elif text.startswith("-a") and len(text) > 2:
            found.append(seg.words[i])
        elif text.startswith("--arg-file="):
            found.append(seg.words[i])
        elif text[:2] in ("-I", "-n", "-L", "-P", "-d") and len(text) == 2 and i + 1 < len(full):
            i += 1
        i += 1
    return found


class Bash(object):
    """One Bash command seen through where its words really point."""

    def __init__(self, command, ctx, cwd, escapes=False):
        self.command, self.root = command, ctx.root
        self.base = cwd if isinstance(cwd, str) and os.path.isdir(cwd) else ctx.root
        self.parsed = Parsed(command, escapes)
        self.infos = [_Info(seg) for seg in self.parsed.segments]
        self._targets = None
        self.unread = None
        self._globs = {}

    def targets(self):
        if self._targets is None:
            self._targets = instruction_targets(self.root)
        return self._targets

    def could_write(self):
        for seg, info in zip(self.parsed.segments, self.infos):
            if any(unquote(w[0]) != "/dev/null" for w in seg.out) or info.prog in _WRITERS:
                return True
            if info.prog == "sed" and _SED_INPLACE.search(
                    " ".join(unquote(w[0]) for w in seg.words)):
                return True
        return bool(_ONE_LINER.search(self.command))

    def is_instruction(self, path, base=None):
        return is_instructions(path, base or self.base, self.targets())

    def alias(self):
        return self.aliases()[0]

    def aliases(self):
        """The command with every word that really is an instruction file written as CLAUDE.md,
        so each rule that looks for that name sees it. Only a command that could write. Two edits
        never cover the same text: the later one is left out of the first form, and a further form
        holds the ones that were left out, so each edit is checked on its own."""
        if not self.root or not self.could_write():
            return [self.command]
        edits = []
        for raw, start, end in self.parsed.words[:MAX_WORDS]:
            found = _word_path(raw)
            if not found:
                continue
            path, offset = found
            plain = _NAMES_INSTRUCTIONS.search(path) and _NAMES_INSTRUCTIONS.search(raw[offset:])
            if not plain and self.is_instruction(path):
                edits.append((start + offset, end, "CLAUDE.md"))
        # A command name written with a quote or a backslash (c\p, 'cp') is written plainly, so
        # the raw-text rules that look for cp, mv, tee... see it.
        for info in self.infos:
            if info.prog_word:
                raw, start, end = info.prog_word
                name = unquote(raw)
                if name != raw and re.match(r"^[\w./+-]+$", name):
                    edits.append((start, end, name))
        forms = []
        while edits:
            kept, rest, last = [], [], -1
            for edit in sorted(edits):
                if edit[0] >= last:
                    kept.append(edit)
                    last = edit[1]
                else:
                    rest.append(edit)
            form = self.command
            for a, b, text in sorted(kept, reverse=True):
                form = form[:a] + text + form[b:]
            forms.append(form)
            edits = rest
        return forms or [self.command]

    def instruction_folder(self, path):
        for candidate in (path, resolved(path, self.base)):
            low = [p.lower() for p in _parts(candidate)]
            if low and low[-1] == ".claude":
                return True
            if any(low[i] == ".claude" and low[i + 1] == "rules" for i in range(len(low) - 1)):
                return True
        return _under(resolved(path, self.base), self.targets()[1])

    def _bases(self, info):
        bases = [self.base]
        if info.prog == "ln" and info.dest:
            dest = _word_path(info.dest[0])
            if dest:
                joined = os.path.join(self.base, dest[0])
                bases.append(joined if os.path.isdir(joined) and not info.no_dir
                             else os.path.dirname(joined))
        return bases

    def _candidates(self, path, info):
        return [os.path.realpath(os.path.join(b, path)) for b in self._bases(info)]

    def writes_instruction(self):
        """True when a segment of the command writes an instruction file by a word of its own: a
        redirect, tee, sed -i or copy destination that is one. It holds where the raw-text rule
        cannot look, because an operator sits in a file name (`cp 'a;b.txt' CLAUDE.md`)."""
        for info in self.infos:
            for word in info.dests:
                if not unquote_checked(word[0])[1]:
                    return True  # a destination that cannot be read might be one
                found = _word_path(word[0])
                if found and (_NAMES_INSTRUCTIONS.search(found[0])
                              or self.is_instruction(found[0])):
                    return True
        return False

    def _glob(self, word, info):
        """The files a glob word of a source (`secr*.txt`, `a?.md`, `[ab].md`) matches in the
        project, as real paths, at most MAX_WORDS. Nothing for a word with a `$` or a backtick."""
        text = unquote(word[0])
        # Copiers only: tests/test_backstop.py test_b1_glob_forms pins that `cat .e* | ... >> CLAUDE.md`
        # is left to the backstop, so a glob in a redirect or a pipe is not expanded here.
        if info.prog not in _COPIERS or not text or text.startswith("-") or len(text) > 1024 or re.search(r"[$`]", text) \
                or not re.search(r"[*?\[]", text):
            return []
        bases = tuple(self._bases(info))
        if (text, bases) in self._globs:
            return self._globs[(text, bases)]
        found = []
        for base in bases:
            try:
                hits = glob.glob(os.path.join(base, _expand_home(text)))
            except (OSError, ValueError):
                continue
            found.extend(os.path.realpath(h) for h in sorted(hits)[:MAX_WORDS])
        self._globs[(text, bases)] = found[:MAX_WORDS]
        return self._globs[(text, bases)]

    def sources(self, form):
        """[(word as written, real path)] of the files whose content this command would put into an
        instruction file. Only the segments that write one (a copy, a link, a redirect, tee) or
        feed one through a pipe are read: a file named elsewhere in a compound command is not. A
        glob in a source is expanded against the project. self.unread is set to the first source
        word that holds a $'...' escape the guard does not decode."""
        files, seen = [], set()
        made = set()  # real paths of links to an instruction file that an earlier segment makes
        writes, seg_targets, seg_dirs = [], [], []
        self.unread = None
        for info in self.infos:
            hit = False
            targets, dest_dirs = set(), set()  # this segment's own, never another's
            for word in info.dests:
                if not unquote_checked(word[0])[1]:
                    hit = True  # a destination that cannot be read might be an instruction file
                found = _word_path(word[0])
                if not found:
                    continue
                real = resolved(found[0], self.base)
                targets.add(real)
                if os.path.isdir(real):
                    dest_dirs.add(real)
                if (_NAMES_INSTRUCTIONS.search(found[0]) or real in made
                        or self.is_instruction(found[0])):
                    hit = True
            to_folder = False
            if info.prog in _COPIERS and info.dest:
                found = _word_path(info.dest[0])
                to_folder = bool(found and self.instruction_folder(found[0]))
                hit = hit or to_folder
            if info.prog == "ln" and info.dest and any(
                    _word_path(w[0]) and (_NAMES_INSTRUCTIONS.search(_word_path(w[0])[0])
                                          or self.is_instruction(_word_path(w[0])[0]))
                    for w in info.sources):
                made.add(resolved(_word_path(info.dest[0])[0], self.base)
                         if _word_path(info.dest[0]) else "")
            writes.append((hit, to_folder))
            seg_targets.append(targets)
            seg_dirs.append(dest_dirs)
        feeds, flags = False, []
        for (hit, _), seg in zip(reversed(writes), reversed(self.parsed.segments)):
            feeds = hit or (seg.pipes and feeds)
            flags.append(feeds)
        flags.reverse()
        for info, (_, to_folder), reads, targets, dest_dirs in zip(
                self.infos, writes, flags, seg_targets, seg_dirs):
            if info.prog in _PRINTERS or not reads:
                continue
            for word in info.sources[:MAX_WORDS]:
                if self.unread is None and not unquote_checked(word[0])[1]:
                    self.unread = word
                found = _word_path(word[0])
                if found:
                    reals = self._candidates(found[0], info)
                else:
                    found, reals = (unquote(word[0]),), self._glob(word, info)
                for real in reals:
                    if os.path.isdir(real) and to_folder:
                        paths = _folder_files(real, info.dest)
                    elif os.path.isfile(real):
                        paths = [real]
                    else:
                        continue
                    for path in paths:
                        if path in seen or path in targets or os.path.dirname(path) in dest_dirs:
                            continue
                        if _NAMES_INSTRUCTIONS.search(found[0]) or self.is_instruction(path):
                            continue
                        seen.add(path)
                        files.append((unquote(word[0]), path))
        return files


def _folder_files(folder, dest):
    """The files under `folder` that would become instruction files when it is linked or copied to
    `dest`: *.md for a rules folder; for a .claude folder, CLAUDE.md, CLAUDE.local.md and rules."""
    out = []
    dest_name = _parts(unquote(dest[0]))[-1].lower() if _parts(unquote(dest[0])) else ""
    tops = []
    if dest_name == ".claude":
        for name in sorted(os.listdir(folder)):
            if name.lower() in _INSTRUCTION_LOWER and os.path.isfile(os.path.join(folder, name)):
                out.append(os.path.realpath(os.path.join(folder, name)))
            elif name.lower() == "rules" and os.path.isdir(os.path.join(folder, name)):
                tops.append(os.path.join(folder, name))
    else:
        tops.append(folder)
    for top in tops:
        for dirpath, dirnames, filenames in os.walk(top):
            dirnames[:] = sorted(d for d in dirnames if d not in (".git", "node_modules"))
            out.extend(os.path.realpath(os.path.join(dirpath, n)) for n in sorted(filenames)
                       if n.lower().endswith(".md"))
            if len(out) > 200:
                return out
    return out


def _copied_secret(bash, form, ctx):
    """The refusal for a command that puts the content of a file it names into an instruction file
    (a copy, a link, a move, a redirect from it), judged as the backstop would judge the result.
    None when it does not, or when nothing it names holds a secret."""
    if not (bash_writes_instruction(form) or bash.writes_instruction() or any(
            info.prog in _COPIERS and info.dest and (_word_path(info.dest[0]) or ("",))[0]
            and bash.instruction_folder(_word_path(info.dest[0])[0]) for info in bash.infos)):
        return None
    # backstop imports guard, so the import is here and not at the top of the file. The cycle stays:
    # a top-level import changes which modules load, and so what secrets.own_text returns.
    from say_once import backstop
    env_values = secrets.load_env_values(ctx.root) if ctx.root else []
    read = 0
    sources = bash.sources(form)
    if bash.unread is not None:
        return {"deny": _UNREAD_REFUSAL % unquote(bash.unread[0])}
    for written, real in sources[:backstop.MAX_FILES]:
        if secrets.is_env_file(os.path.basename(real)):
            return {"deny": _COPY_REFUSAL % (written, "env file")}
        try:
            with open(real, "rb") as f:
                data = f.read(min(backstop.MAX_FILE_BYTES, backstop.MAX_HOOK_BYTES - read))
        except OSError:
            continue
        read += len(data)
        if b"\0" in data[:8192]:
            continue
        kinds = sorted({hit[3] for hit in backstop.judge_file(
            data.decode("utf-8", "replace"), env_values)})
        if kinds:
            return {"deny": _COPY_REFUSAL % (written, ", ".join(kinds))}
        if read >= backstop.MAX_HOOK_BYTES:
            break
    return None


# ------------------------------------------------ the plugin's own data folder and code
# Claude must not lift a block by forging a prompt through `say-once hook` or by writing the session
# file, and must not rewrite the plugin's code. The data folder and the plugin root are guarded like
# .say-once/: each named form of them in a command is read as `.say-once`, and the store checks
# above decide whether the command writes. Only the forms it can read are refused (docs/limits.md).

SELF_REFUSAL = ("say-once: the plugin's own data folder and code change only through the person "
                "and `say-once`, never by editing them directly.")
HOOK_REFUSAL = ("say-once: hooks run only from Claude Code itself, never from a Bash command. "
                "Only the person lifts a block, with /say-once:unblock.")
_EVENT_NAMES = frozenset(n.lower() for n in (
    "UserPromptSubmit", "UserPromptExpansion", "PreToolUse", "PostToolUse", "PostToolUseFailure",
    "PermissionRequest", "PermissionDenied", "Notification", "SubagentStart", "SubagentStop", "Stop",
    "StopFailure", "TeammateIdle", "TaskCreated", "TaskCompleted", "SessionStart", "SessionEnd",
    "PreCompact", "PostCompact", "Setup", "InstructionsLoaded", "ConfigChange", "CwdChanged",
    "FileChanged", "WorktreeCreate", "WorktreeRemove", "Elicitation", "ElicitationResult"))
_ENTRY_NAMES = ("say-once", "say_once_run.py")
# A Python call that runs the entry point with `hook` is read on the raw text.
_HOOK_CALL = re.compile(r"\b(?:run|main|run_hook|dispatch)\(\s*\[?\s*['\"]hook['\"]")
_QUOTE = r"""\\*['"]"""  # a quote, possibly escaped by a shell layer around it
_LIST_HOOK = re.compile(_QUOTE + r"hook" + _QUOTE + r"\s*,\s*" + _QUOTE + r"([A-Za-z]+)" + _QUOTE)
_LIST_UNBLOCK = re.compile(_QUOTE + r"""(?:[^'"\s]*[/\\])?say-once""" + _QUOTE + r"\s*,\s*"
                           + _QUOTE + "unblock" + _QUOTE)
_WORD_END = r"""(?=['"\s;|&)]|$)"""
_VAR_DATA = re.compile(r"\$(?:\{(?:SAY_ONCE_DATA|CLAUDE_PLUGIN_DATA)\}|(?:SAY_ONCE_DATA|"
                       r"CLAUDE_PLUGIN_DATA)(?![A-Za-z0-9_]))")
_VAR_ROOT = re.compile(r"\$(?:\{CLAUDE_PLUGIN_ROOT\}|CLAUDE_PLUGIN_ROOT(?![A-Za-z0-9_]))")
_STATE_FILE = re.compile(r"(?<![A-Za-z0-9_-])(?:session-(?:[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}"
                         r"-[0-9a-fA-F]{12}))\.json" + _WORD_END)
_HOME_FORM = re.compile(r"(?:(?<=[\s'\"=:(`])~|\$\{HOME\}|\$HOME(?![A-Za-z0-9_]))(?=/|['\"\s;|&)]|$)")
_PROG_BEFORE = r"""(?:^|[;&|`\n]|\$\()\s*(?:[A-Za-z_][A-Za-z0-9_]*=\S*\s+)*['"]?"""


def plugin_root():
    """The plugin's folder, from this file's own real path."""
    return os.path.realpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))


def _base(word):
    """The last part of a path word, whichever separator it uses, without quotes."""
    return re.split(r"[/\\]", str(word).strip("'\""))[-1]


def _folder_forms(folder):
    forms = {folder, os.path.realpath(folder)}
    return sorted((f.rstrip("/\\") for f in forms if f), key=len, reverse=True)


def _contains(parent, child):
    """Whether `child` is `parent` or inside it, read the same on both sides: either separator,
    any case (Windows and macOS folders do not tell cases apart)."""
    a = [p.lower() for p in _parts(parent)]
    b = [p.lower() for p in _parts(child)]
    return b[:len(a)] == a and (bool(a) or child.startswith(("/", "\\")))


def _folder_regex(folder, end=None):
    """A pattern for the folder as written, whichever separator each side uses, any case, ended
    where the word ends or a separator follows (or by `end`, a pattern, when given)."""
    parts = _parts(folder)
    lead = r"[/\\]+" if folder.startswith(("/", "\\")) else ""
    body = lead + r"[/\\]+".join(re.escape(p) for p in parts)
    if end:
        return re.compile(body + end, re.I)
    return re.compile(body + r"((?:[/\\][^\s'\";|&)`]*)?)(?=['\"\s;|&)`]|$)", re.I)


_STATE_NAMES = re.compile(r"unblock_ok|SAY_ONCE_DATA|CLAUDE_PLUGIN_DATA", re.I)
_QUIET_REDIRECT = re.compile(r"\d*>&\d+|&>\s*/dev/null|\d*>>?\s*/dev/null")
_WRITE_OR_SCRIPT = re.compile(
    r"(?<![\w./-])(?:python[\d.]*|node(?:js)?|perl|ruby|php|tee|cp|mv|install|ln|dd|truncate)"
    r"(?![\w-])|(?<![\w-])(?:ba|z|da)?sh\s+(?:-\w+\s+)*-\w*c|(?<![\w-])eval(?![\w-])"
    r"|(?<![\w-])sed\s+(?:-\w+\s+)*(?:-\w*i|--in-place)|<<|>")


def _names_state_with_write(command):
    """A command naming the plugin's session state (the variables of the data folder or the session
    id, or the lift key) together with a write or a script. A plain read (`echo $SAY_ONCE_DATA`,
    `ls "$SAY_ONCE_DATA"`) is not."""
    if not _STATE_NAMES.search(command):
        return False
    command = _without_reader_redirects(_without_own_calls(command))
    if not _STATE_NAMES.search(command):
        return False
    return bool(_WRITE_OR_SCRIPT.search(_QUIET_REDIRECT.sub(" ", command)))


def _word_lists(command, depth=0):
    """The shell words of each command in the text, and of each command it hands to a shell."""
    lists = []
    for tokens in scope.split_segments(command):
        lists.append([t for t in tokens if isinstance(t, str)])
    if depth < MAX_NESTING:
        for inner in wrapped_texts(command):
            lists += _word_lists(inner, depth + 1)
    return lists


def _runs_a_hook(command):
    if _HOOK_CALL.search(command):
        return True
    if any(m.group(1).lower() in _EVENT_NAMES for m in _LIST_HOOK.finditer(command)):
        return True
    for words in _word_lists(command):
        for first, second in zip(words, words[1:]):
            if second.lower() in _EVENT_NAMES and first == "hook":
                return True
            if first == "hook":
                continue
            if second == "hook" and _base(first) in _ENTRY_NAMES:
                return True
    return False


_PLUGIN_PATH = re.compile(
    r"""(?:\.claude|\$\{?CLAUDE_CONFIG_DIR\}?)['"]?[/\\]+['"]?plugins""", re.I)
_PY_CLAUDE = re.compile(r"""['"]\.claude['"/\\]""", re.I)
_PY_PLUGINS = re.compile(r"""['"/\\]plugins['"/\\]""", re.I)
_PY_DATA = re.compile(r"""['"/\\]data['"/\\]""", re.I)
_PY_WRITE = re.compile(
    r"""\bopen\s*\([^\n]*?['"][wax][bt+]*['"]|\.open\s*\(\s*['"][wax]|\.write_(?:text|bytes)\b"""
    r"""|\bshutil\b|\bos\.(?:replace|rename|remove|unlink|rmdir|removedirs|system|popen)\b"""
    r"""|\.(?:unlink|rmdir)\s*\(|\b(?:rmtree|copytree|copyfile|copy2)\s*\(|\bsubprocess\b"""
    r"""|\.(?:writeFile|appendFile|unlink|rm|rmdir|rename|copyFile|truncate|cp)(?:Sync)?\s*\("""
    r"""|\bchild_process\b""")
_PY_LOOKUP = re.compile(r"""\bwhich\(\s*['"]say-once['"]|['"][^'"\n]*(?:say_once|enforce\.py)[^'"\n]*['"]""")
_PY_ENV_CONFIG = re.compile(r"""(?:environ|getenv|process\.env|\bENV)[^\n]{0,40}CLAUDE_CONFIG_DIR""")
_FIND_BY_NAME = re.compile(r"""\bfind\s[^|;&]*-i?(?:path|name|wholename|regex)\s+\S*(?<!\.)say[-_]once""")
_FIND_ACT = re.compile(r"(?:^|\s)-(?:exec|execdir|ok|okdir|delete)(?=\s|$)")
_OWN_ARGS_KEEP = re.compile(r"""\d*>>?\|?\s*\S+|\$\([^)]*\)|`[^`]*`""")


def _config_dir_path(command):
    """The current CLAUDE_CONFIG_DIR (as set, and resolved) followed by `plugins`."""
    value = os.environ.get("CLAUDE_CONFIG_DIR") or ""
    if not value.strip("/\\"):
        return False
    forms = {value.rstrip("/\\"), os.path.realpath(value).rstrip("/\\")}
    home = _home().rstrip("/\\")
    for f in list(forms):
        if home and _contains(_drive_form(home), _drive_form(f)) \
                and _parts(_drive_form(f)) != _parts(_drive_form(home)):
            tail = _parts(f)[len(_parts(home)):]
            for head in ("~", "$HOME", "${HOME}"):
                forms.add("/".join([head] + tail))
    return any(_folder_regex(f, r"""['"]?[/\\]+['"]?plugins""").search(command) for f in forms)


def _drive_form(path):
    """A Git Bash drive path (`/c/Users/x`) as the Windows form (`C:\\Users\\x`), so both compare."""
    m = re.match(r"^/([A-Za-z])(?:/|$)(.*)", path or "")
    return "%s:\\%s" % (m.group(1).upper(), m.group(2).replace("/", "\\")) if m else path


def _py_builds_a_plugin_path(text):
    """A script that holds the parts of the plugin cache or data folder as separate literals
    (`'.claude'`, `'plugins'`, `'data'`) together with a write."""
    if not _PY_WRITE.search(text):
        return False
    return bool(_PY_PLUGINS.search(text) and (_PY_CLAUDE.search(text) or _PY_DATA.search(text))
                or _PY_LOOKUP.search(text) or _PY_ENV_CONFIG.search(text))


def _rewrite_segments(command, change):
    """The command with each of its segments replaced by `change(segment)`, the rest as written."""
    for segment in dict.fromkeys(_quote_aware_segments(command)):
        new = change(segment)
        if new != segment and segment:
            command = command.replace(segment, new)
    return command


def _without_own_calls(command):
    """The command without the arguments of each segment that runs say-once's own entry point
    (`say-once`, or a path ending in it): such a call is never a plugin-code write. What stays are
    its redirects and command substitutions, judged on their own, and every other segment."""
    def trim(segment):
        words = strip_prefixes(segment.split())
        first = unquote(words[0]) if words else ""
        if len(words) > 1 and words[0] == "git" and "commit" in words[1:3]:
            return " ".join(_OWN_ARGS_KEEP.findall(" ".join(words[1:])))
        if words and (_base(first) in _ENTRY_NAMES or _base(words[0]) in _ENTRY_NAMES):
            return " ".join(_OWN_ARGS_KEEP.findall(" ".join(words[1:])))
        return segment
    return _rewrite_segments(command, trim)


_LOOKUP = (r"""["']?(?:\$\(\s*(?:command\s+-v|which|type|realpath)\s[^()]*say-once[^()]*\)"""
           r"""|`\s*(?:command\s+-v|which|type|realpath)\s[^`]*say-once[^`]*`)["']?""")
_MORE_WRITES = re.compile(
    r"(?<![\w./-])(?:rm|chmod|chown|unlink|rmdir|rsync|patch|ex|vi|vim|unzip|wget)(?![\w-])"
    r"|(?<![\w-])find\s[^|;&]*-(?:exec|execdir|delete)(?![\w-])"
    r"|(?<![\w./-])curl(?=\s)[^|;&]*?(?<=\s)(?:-[A-Za-z]*[oO]|--output|--remote-name)"
    r"|(?<![\w./-])tar(?=\s)[^|;&]*?(?<=\s)(?:-[A-Za-z]*x|[A-Za-z]*x[A-Za-z]*(?=\s)|--extract|--get)")
# A read that only goes to a file: `cat x > f`. Its target is judged by the plugin folders alone.
_REDIRECT = re.compile(r"\d*>>?\|?\s*(['\"]?)(\S+?)\1(?=\s|$|[;|&)])")
_READERS_ONLY = _FIND_READERS | {"rg", "sort", "diff", "cut", "uniq", "nl", "column"}


def _writes_anything(command, redirects=True):
    command = _QUIET_REDIRECT.sub(" ", command)
    if not redirects:
        command = command.replace("<<", " ")
        command = _REDIRECT.sub(" ", command)
    return bool(_WRITE_OR_SCRIPT.search(command) or _MORE_WRITES.search(command))


def _names_guarded_path(target):
    return bool(_PLUGIN_PATH.search(target) or _STATE_NAMES.search(target)
                or _config_dir_path(target) or re.search(r"say[-_]once|unblock", target, re.I))


def _without_reader_redirects(command):
    """The command without the redirects of a segment that only runs a reading program
    (`cat x > f`, `ls d > f`, `grep p . > f`), when the target is no guarded name. Its other
    words stay, and so does any redirect of another program."""
    def trim(segment):
        words = strip_prefixes(segment.split())
        if words and _base(words[0]) in _READERS_ONLY:
            return _REDIRECT.sub(
                lambda m: m.group(0) if _names_guarded_path(m.group(2)) else " ", segment)
        return segment
    return _rewrite_segments(command, trim)


def _writes_plugin_code(command):
    """A command that writes and names the plugin's cache (`.claude/plugins`, however the home is
    written, globs included), or writes to the place `say-once` is found by a lookup. The person's
    own `$(command -v say-once) ...` program word is not a write target."""
    command = _without_reader_redirects(_without_own_calls(command))
    if (_PLUGIN_PATH.search(command) or _config_dir_path(command)) and _writes_anything(command):
        return True
    if _py_builds_a_plugin_path(command):
        return True
    if _FIND_BY_NAME.search(command) and (
            _FIND_ACT.search(command) or ("xargs" in command and _writes_anything(command, False))):
        return True
    rest = re.sub("(" + _PROG_BEFORE + ")" + _LOOKUP, lambda m: m.group(1) + "say-once", command)
    return bool(re.search(_LOOKUP, rest) and _writes_anything(rest))


def _unblocks(text):
    if _LIST_UNBLOCK.search(text):
        return True
    for words in _word_lists(text):
        for first, second in zip(words, words[1:]):
            if second == "unblock" and _base(first) in _ENTRY_NAMES:
                return True
    return False


def _strings(value, depth=0):
    if isinstance(value, str):
        return [value]
    if depth > 6:
        return []
    items = value.values() if isinstance(value, dict) else value if isinstance(
        value, (list, tuple)) else ()
    return [s for item in items for s in _strings(item, depth + 1)]


def _under_claude_home(root):
    parts = [p.lower() for p in re.split(r"[/\\]+", root)]
    return ".claude" in parts


def _project_is_a_work_tree(project):
    home = os.path.realpath(_home())
    return bool(project) and project != home and os.path.exists(os.path.join(project, ".git"))


def _safe(check, text):
    """A check of the text, where an error reads as "not a match"."""
    try:
        return check(text)
    except Exception:
        return False


def _guard_root(ctx, root=None):
    """False only when the plugin's code is the project's own (plugin development): the root lies
    inside the project's git work tree, the project is not the home folder, and the root is not in
    a `.claude` folder (the plugin cache). Any doubt guards."""
    try:
        root = root or plugin_root()
        project = os.path.realpath(ctx.root) if getattr(ctx, "root", None) else ""
        return not (_project_is_a_work_tree(project) and _contains(project, root)
                    and not _under_claude_home(root))
    except Exception:
        return True


def _is_own_development_file(path, ctx):
    """Whether `path` is inside a plugin root that is the project's own code (plugin development),
    where the code may hold the key `unblock_ok`. Any doubt says no."""
    try:
        if not isinstance(path, str) or not path or _guard_root(ctx):
            return False
        root = plugin_root()
        return any(_contains(root, c) for c in _paths(path, ctx.root))
    except Exception:
        return False


def _as_store(match):
    """`.say-once`, then what followed the folder, with `/` for every separator."""
    tail = match.group(1) if match.re.groups else ""
    return STORE_DIR + tail.replace("\\", "/")


def _self_marked(text, ctx, bash):
    """The text with each named form of the plugin's data folder and code read as `.say-once`, or
    None when it names neither. `bash` also reads the state file names, and leaves the person's
    own `<root>/bin/say-once` program word alone."""
    data = os.environ.get("CLAUDE_PLUGIN_DATA") or ""
    root = plugin_root()
    guard_root = _guard_root(ctx, root)
    if not data and not guard_root:
        return None
    home = _home()
    out = _HOME_FORM.sub(lambda _m: home, text) if home not in ("", "~") else text
    roots = [(root_form, STORE_DIR) for root_form in _folder_forms(root)] if guard_root else []
    if guard_root and os.environ.get("CLAUDE_PLUGIN_ROOT"):
        roots += [(f, STORE_DIR) for f in _folder_forms(os.environ["CLAUDE_PLUGIN_ROOT"])]
    if bash and guard_root:
        prog = "|".join(re.escape(f) for f in [f for f, _ in roots]
                        + ["${CLAUDE_PLUGIN_ROOT}", "$CLAUDE_PLUGIN_ROOT"])
        out = re.sub("(" + _PROG_BEFORE + ")(?:" + prog + r")[/\\]bin[/\\]say-once" + _WORD_END,
                     lambda m: m.group(1) + "say-once", out)
    changed = out != text
    patterns = []
    if data:
        patterns += [_VAR_DATA] + [_folder_regex(f) for f in _folder_forms(data)]
    if guard_root:
        patterns += [_VAR_ROOT] + [_folder_regex(f) for f, _ in roots]
    for rx in patterns:
        out, n = rx.subn(_as_store, out)
        changed = changed or n > 0
    if bash and data:
        out, n = _STATE_FILE.subn(STORE_DIR + "/state", out)
        changed = changed or n > 0
    return out if changed else None


def _self_marked_safe(text, ctx, bash):
    """`_self_marked`, but an error in its path work reads as "not a match", never as a raise that
    would stop the guards after it."""
    try:
        return _self_marked(text, ctx, bash)
    except Exception:
        return None


def self_verdict(tool, tool_input, ctx):
    """The refusal for a hook run from Bash, or a write to the plugin's data folder or code."""
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if "unblock_ok" in json.dumps({k: v for k, v in tool_input.items()
                                       if k not in ("file_path", "notebook_path")}).lower() \
                and not _is_own_development_file(path, ctx):
            return {"deny": SELF_REFUSAL}
        if isinstance(path, str) and path:
            for candidate in _paths(path, ctx.root):
                marked = _self_marked_safe(candidate, ctx, False)
                if marked is not None and _in_store(marked):
                    return {"deny": SELF_REFUSAL}
        if _guard_root(ctx):
            texts = _strings({k: v for k, v in tool_input.items()
                              if k not in ("file_path", "notebook_path")})
            if any(_safe(_runs_a_hook, t) for t in texts):
                return {"deny": HOOK_REFUSAL}
            if any(_safe(_unblocks, t) or _safe(_writes_plugin_code, t) or (
                    os.environ.get("CLAUDE_PLUGIN_DATA") and _safe(_names_state_with_write, t))
                    for t in texts):
                return {"deny": SELF_REFUSAL}
        return None
    command = tool_input.get("command")
    if tool != "Bash" or not isinstance(command, str):
        return None
    flat = command.replace("\\\n", "")
    if _runs_a_hook(flat):
        return {"deny": HOOK_REFUSAL}
    if _LIST_UNBLOCK.search(flat):
        return {"deny": SELF_REFUSAL}
    if os.environ.get("CLAUDE_PLUGIN_DATA") and _names_state_with_write(flat):
        return {"deny": SELF_REFUSAL}
    if _safe(_writes_plugin_code, flat):
        return {"deny": SELF_REFUSAL}
    marked = _self_marked_safe(flat, ctx, True)
    if marked is not None and bash_writes_store(marked):
        return {"deny": SELF_REFUSAL}
    return None


def on_PreToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    self_deny = self_verdict(tool, tool_input, ctx)
    if self_deny:
        return self_deny
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if not isinstance(path, str):
            return None
        if _in_store(path, ctx.root):
            return {"deny": STORE_REFUSAL}
        if is_instructions(path, ctx.root) or (
                ctx.root and is_instructions(path, ctx.root, instruction_targets(ctx.root))):
            kinds = _secret_kinds(_new_texts(tool_input), ctx.root, use_entropy=True)
            if kinds:
                return {"deny": _secret_refusal(kinds, os.path.basename(path))}
        return None
    if tool == "Bash":
        command = tool_input.get("command")
        if not isinstance(command, str):
            return None
        if bash_writes_store(command):
            return {"deny": STORE_REFUSAL}
        return _reading_verdict(command, ctx, payload.get("cwd"), 0)
    return None


def _reading_verdict(command, ctx, cwd, depth, budget=None):
    """The verdict on a command, read every way the shell could: as written, with each
    backslash-newline joined, with an escaped space or quote keeping a word whole, and with any
    backslash keeping a word whole, an operator too; and each command inside a `bash -c`, `sh -c`
    or `eval` word, up to MAX_NESTING deep. A refusal of any reading stands."""
    budget = budget or Budget()
    texts = [command]
    if "\\\n" in command:
        texts.append(command.replace("\\\n", ""))
    for text in texts:
        bashes = [Bash(text, ctx, cwd)]
        if "\\" in text:
            bashes.extend(Bash(text, ctx, cwd, escapes=e) for e in (True, "all"))
        for bash in bashes:
            verdict = _bash_verdict(bash, ctx)
            if verdict:
                return verdict
        if depth < MAX_NESTING:
            nested = [t for t in _nested_commands(bashes) if budget.take(t)]
            for inner in nested + fed_texts(text, budget):
                verdict = _reading_verdict(inner, ctx, cwd, depth + 1, budget)
                if verdict:
                    return verdict
    if depth == 0 and budget.cut:
        return {"deny": _TOO_NESTED}
    return None


def _nested_commands(bashes):
    """The command text inside each `sh -c TEXT` (any shell of _SHELLS, `-c` alone or among other
    letters: -lc, -ec) and `eval ARGS` segment, as the shell reads the words."""
    found = []
    for bash in bashes:
        for seg in bash.parsed.segments:
            found += shell_texts([unquote(w[0]) for w in seg.words])
    return list(dict.fromkeys(found))


def _bash_verdict(bash, ctx):
    for form in bash.aliases():
        verdict = _form_verdict(bash, ctx, form)
        if verdict:
            return verdict
    return None


def _form_verdict(bash, ctx, form):
    if any(_NAMES_INSTRUCTIONS.search(c) and bash_writes_secret_source(c)
           for c in inner_commands(form)):
        return {"deny": _INSTRUCTION_SECRET_REFUSAL}
    if _NAMES_INSTRUCTIONS.search(form):
        if bash_writes_secret_source(form):
            return {"deny": _INSTRUCTION_SECRET_REFUSAL}
        # The .env values are matched on the raw command first: a hex or UUID value would
        # otherwise be turned into "ID" before it could match. Only the entropy step sees
        # the id-normalised text.
        kinds, _ = judge_text(form, secrets.load_env_values(ctx.root) if ctx.root else [])
        if kinds:
            return {"deny": _secret_refusal(kinds, "an instruction file")}
    if ctx.root and bash.could_write():
        return _copied_secret(bash, form, ctx)
    return None
