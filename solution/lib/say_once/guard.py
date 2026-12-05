"""Guard (PreToolUse): the store has one writer, and no secret goes into instruction files."""

import os
import re
import shlex

from say_once import secrets

STORE_DIR = ".say-once"
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
INSTRUCTION_NAMES = ("CLAUDE.md", "CLAUDE.local.md")

STORE_REFUSAL = ("say-once: rules change only through `say-once` (add, forget), never by editing "
                 ".say-once/ directly.")

_INSTRUCTION_SECRET_REFUSAL = (
    "say-once: this command writes an instruction file and also reads an env file, the "
    "environment, or a $-expansion or substitution, which may put a secret there. Edit the file "
    "with the Edit tool instead, and say where a secret lives rather than its value.")
_NAMES_INSTRUCTIONS = re.compile(r"CLAUDE\.md|CLAUDE\.local\.md|\.claude/rules", re.I)
_STORE_REF = r"""['"]?[^\s'"|;&]*\.say-once(?:/|['"\s]|$)"""
_REDIRECT_INTO_STORE = re.compile(r">>?\|?\s*" + _STORE_REF)
# Shell splitter 1 of 5 (the others: guard._quote_aware_segments, remember._split_segments,
# scope.split_segments, failures.segments). This one splits on every `&`, `|`, `;` and newline,
# quotes or not, so a separator inside a quoted argument also splits. That is deliberate: it only
# feeds the "could this write the store?" search, where a wrong split can only refuse more.
# It should not be merged with the others: they must not over-split.
_SEGMENT_SPLIT = re.compile(r"&&|\|\||[|;&\n]")
_SED_INPLACE = re.compile(r"(?:^|\s)(?:-[A-Za-z]*i\S*|--in-place\S*)(?=\s|$)")
# `.say-once` ends at a slash, a space, a quote, a backtick or `)` (the end of a substitution such
# as $(echo .say-once)), or the end of the text.
_STORE_IN_TEXT = re.compile(r"\.say-once(?:/|\s|['\"`)]|$)")
_STORE_TOOLS = {"cp", "mv", "ln", "rm", "dd", "install", "rsync", "cd", "pushd", "truncate",
                "unlink", "touch", "shred", "chmod", "chown"}
_SHELLS = {"bash", "sh", "zsh", "dash", "ksh"}
_GIT_WRITES = {"checkout", "restore", "clean", "rm", "mv", "reset", "stash"}
_FIND_ACTIONS = re.compile(r"(?:^|\s)-(?:delete|exec|execdir|ok|okdir|fprint\S*|fls)(?=\s|$)")
# Programs that only read their files, so `find .say-once -exec cat {} \;` may run them. Not
# xxd (xxd -r writes) or file (file -C writes), and no shell, tee, cp, mv, rm or sed.
_FIND_READERS = {"cat", "head", "tail", "wc", "grep", "egrep", "fgrep", "jq", "ls", "stat",
                 "md5sum", "sha1sum", "sha256sum", "od", "hexdump"}
_FIND_ACTION_WORD = re.compile(r"-(?:delete|exec|execdir|ok|okdir|fprint\S*|fls)")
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
_PREFIX_WORDS = {"sudo", "env", "command", "exec", "nohup", "time", "nice"}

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


def _resolved(path, root=None):
    """The real path of `path` (symlinks followed), relative paths taken from the project."""
    try:
        if root and not os.path.isabs(path):
            path = os.path.join(root, path)
        return os.path.realpath(path)
    except (OSError, ValueError):
        return path


def _paths(path, root=None):
    """The path as written and, when it differs, where it really points."""
    real = _resolved(path, root)
    return (path, real) if real != path else (path,)


def _in_store(path, root=None):
    return any(STORE_DIR in _parts(p) for p in _paths(path, root))


_INSTRUCTION_LOWER = tuple(n.lower() for n in INSTRUCTION_NAMES)


def _is_instructions(path, root=None):
    for candidate in _paths(path, root):
        parts = [p.lower() for p in _parts(candidate)]
        if not parts:
            continue
        if parts[-1] in _INSTRUCTION_LOWER:
            return True
        for i in range(len(parts) - 1):
            if parts[i] == ".claude" and parts[i + 1] == "rules":
                return True
    return False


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


def _to_original(segments, offset, is_end):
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
            spans.extend((_to_original(segments, a, False), _to_original(segments, b, True))
                         for a, b in found)
    return sorted(kinds), (_merge(spans) if placed else [])


def _secret_refusal(kinds, where):
    return ("say-once: this would put a secret (%s) into %s. Leave the value out and write where "
            "it lives instead (for example: \"the token is in .env as API_TOKEN\")."
            % (", ".join(kinds), where))


def _command_words(segment):
    """The words of one command segment, without leading VAR=value, wrappers such as sudo,
    env or command (with their options), and a leading backslash (\\rm)."""
    words = [w[1:] if w.startswith("\\") else w
             for w in (segment.split() if isinstance(segment, str) else segment)]
    while words:
        first = os.path.basename(words[0])
        if re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        elif first in _PREFIX_WORDS:
            words = words[1:]
            while words and words[0].startswith("-"):
                option = words[0]
                words = words[2:] if first == "sudo" and option in _SUDO_ARG_OPTIONS else words[1:]
        else:
            break
    return words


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
    if first in _STORE_TOOLS or "tee" in names:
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

    Shell splitter 2 of 5. Unlike _SEGMENT_SPLIT it respects quotes, because it decides where a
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
    if ".say-once" not in command and not _NAMES_INSTRUCTIONS.search(command):
        return []
    inners = {inner for _, inner in _typed_substitutions(_without_literal_heredocs(command))}
    # An inner text that names neither can write neither (a variable set outside it is not seen
    # by the checks on main either).
    return [i for i in inners if ".say-once" in i or _NAMES_INSTRUCTIONS.search(i)]


_HEREDOC_QUOTED = re.compile(r"<<(-?)\s*(?:'([^'\n]+)'|\"([^\"\n]+)\"|\\(\w+))")
# A heredoc whose text the shell runs, or that feeds a program that runs it: its body is judged.
_HEREDOC_RUNS = re.compile(r"\b(?:sh|bash|zsh|dash|ksh|eval|source|xargs|python[0-9.]*|node|nodejs|"
                           r"perl|ruby)\b")


def _without_literal_heredocs(command):
    """`command` without the body of a quoted heredoc (`<<'EOF'`): the shell takes that text
    literally, so a `$(...)` in a commit message is no substitution. A heredoc that feeds a shell
    or an interpreter keeps its body."""
    if "<<" not in command:
        return command
    lines, out, delimiter, strip = command.split("\n"), [], None, False
    for line in lines:
        if delimiter is not None:
            if (line.lstrip("\t") if strip else line) == delimiter:
                delimiter = None
                out.append(line)
            continue
        out.append(line)
        m = _HEREDOC_QUOTED.search(line)
        if m and not _HEREDOC_RUNS.search(line):
            delimiter = m.group(2) or m.group(3) or m.group(4)
            strip = bool(m.group(1))
    return "\n".join(out)


def _typed_substitutions(command):
    """(opener, inner text) pairs: the opener is "$(", "`", "<(", ">(" or "(". One linear pass
    with a stack. Each opener is judged only up to its own close; an opener that never closes is
    judged to the end of the text, the outermost one only (it holds the others)."""
    found, stack, i, n = [], [], 0, len(command)
    while i < n:
        ch = command[i]
        if ch == "\\":
            i += 2
            continue
        if ch == "(":
            opener = command[i - 1] + "(" if i and command[i - 1] in "$<>" else "("
            stack.append((opener, i + 1))
        elif ch == ")":
            for k in range(len(stack) - 1, -1, -1):
                if stack[k][0] != "`":
                    opener, start = stack.pop(k)
                    found.append((opener, command[start:i]))
                    break
        elif ch == "`":
            if stack and stack[-1][0] == "`":
                _, start = stack.pop()
                found.append(("`", command[start:i]))
            else:
                stack.append(("`", i + 1))
        i += 1
    if stack:
        opener, start = stack[0]
        found.append((opener, command[start:]))
    return found


def inner_commands(command):
    """Every command run inside a substitution or subshell of `command`, at any depth."""
    return _substitutions(command)


def bash_writes_store(command):
    """True when a Bash command, or anything inside a substitution or subshell of it, could
    write, move or delete anything under .say-once/."""
    return _writes_store(command) or any(_writes_store(inner) for inner in _substitutions(command))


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


def on_PreToolUse(payload, ctx):
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if not isinstance(path, str):
            return None
        if _in_store(path, ctx.root):
            return {"deny": STORE_REFUSAL}
        if _is_instructions(path, ctx.root):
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
        if any(_NAMES_INSTRUCTIONS.search(c) and bash_writes_secret_source(c)
               for c in inner_commands(command)):
            return {"deny": _INSTRUCTION_SECRET_REFUSAL}
        if _NAMES_INSTRUCTIONS.search(command):
            if bash_writes_secret_source(command):
                return {"deny": _INSTRUCTION_SECRET_REFUSAL}
            # The .env values are matched on the raw command first: a hex or UUID value would
            # otherwise be turned into "ID" before it could match. Only the entropy step sees
            # the id-normalised text.
            kinds, _ = judge_text(command, secrets.load_env_values(ctx.root) if ctx.root else [])
            if kinds:
                return {"deny": _secret_refusal(kinds, "an instruction file")}
    return None
