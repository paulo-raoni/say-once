"""Learn from what went wrong.

When a Bash command fails in a way that says "this does not work here" (not found, missing
script, no such target), Claude is asked to save what works with `say-once add --fails`. In a
later session a command matching a lesson's `fails` prefix is refused once, with the lesson.

Only a command's signature (its leading words, scrubbed) is ever derived from a failure; the
error text is read in memory to classify it and is never stored, logged or echoed. The session
state holds only signature hashes (`failed`) and rule ids (`fails_refused`).
"""

from __future__ import annotations

import hashlib
import os
import re
import shlex

from say_once import common, expire, paths, scope, secrets, state, usage

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

FAILED = "failed"
REFUSED = "fails_refused"

_OPERATORS = set(";&|\n")
_ASSIGNMENT = re.compile(r"^[A-Za-z_][A-Za-z0-9_]*=")
_SKIP_SEGMENT = ("cd", "pushd", "popd", "export", "set", "unset", "source", ".")
_INTERPRETERS = ("python", "python2", "python3", "node", "ruby", "perl", "php", "bash", "sh",
                 "zsh", "deno", "bun")
_PY_VERSIONED = re.compile(r"^python3\.\d+$")
# Flags of common runners that take the next word as their value.
_VALUE_FLAGS = ("-C", "-f", "-c", "-w", "--prefix", "--project", "--config", "--cwd",
                "--workspace", "--filter", "--file", "--directory", "--manifest-path")
# A second word after which the next word is also part of the signature.
_RUN_WORDS = ("run", "run-script", "exec", "x", "compose")
_SOURCE_EXT = re.compile(r"\.(?:py|js|mjs|cjs|ts|tsx|jsx|rb|sh|go|rs|java|kt|php|pl|json|ya?ml|"
                         r"toml|cfg|ini|txt|md)$")
_MAX_WORDS = 4
# A signature keeps plain words only; a word with `@`, `=` or `://`, or a long one, is cut with
# all that follows.
_MAX_WORD = 24
_RUNNERS = ("npm", "npx", "yarn", "pnpm", "python", "python2", "python3", "make", "gmake")
# Flags whose value is a credential: the value is cut, and nothing after it is kept.
_SECRET_FLAGS = ("-p", "--password", "--pass", "--token", "--auth", "--api-key", "--secret",
                 "-u", "--user", "-H", "--header")
_ENV_FLAGS_WITH_VALUE = ("-u", "--unset", "-C", "--chdir", "-S", "--split-string")
_WRAPPER_FLAGS_WITH_VALUE = ("-s", "--signal", "-k", "--kill-after", "-n", "--adjustment")
_DURATION = re.compile(r"^\d+(?:\.\d+)?[smhd]?$")

# Read-only commands and probes: a failure here is an answer, not a broken workflow. This list
# is wider than scope.READ_COMMANDS on purpose: that one means "cannot write", this one means
# "its failure is an answer".
_READ_ONLY = ("cat", "head", "tail", "less", "more", "ls", "grep", "egrep", "fgrep", "rg", "find",
              "wc", "tree", "sed", "awk", "nl", "diff", "stat", "file", "test", "[", "[[",
              "which", "type", "command", "echo", "printf", "true", "false", "pwd")
# A version or help probe asks what a tool is, so its failure says nothing about the project.
_PROBE_FLAGS = ("--version", "-V", "--help", "-h")

_EXIT = re.compile(r"^\s*(?:Exit code|exit code|exit status)\s*:?\s*(\d+)")
_UNUSABLE = re.compile(
    r"command not found|:\s*not found\b|\bnot found:|missing script|no such file or directory|"
    r"is not recognized|unknown command|no rule to make target|no module named|"
    r"cannot find module|attempted relative import|no known parent package|can't open file|"
    r"could not find (?:a |the )?(?:command|executable|task|script|"
    r"config)|unknown (?:sub)?command|is not a .{0,20}command",
    re.I)
# Error codes are whole words and case-sensitive: `ModuleNotFoundError` holds "enotfound".
_NETWORK = re.compile(
    r"\b(?:ETIMEDOUT|ECONNREFUSED|ECONNRESET|ENOTFOUND|EAI_AGAIN)\b|"
    r"(?i:could not resolve host|connection (?:refused|reset|timed out)|network is unreachable|"
    r"temporary failure in name resolution|\b(?:401|403|404|5\d\d)\b.{0,20}(?:not found|"
    r"forbidden|unauthorized|error))")
_ERROR_SCAN = 4096
_BACKTICK = re.compile(r"`([^`\n]+)`")

_CORRECTION = re.compile(
    r"\bno,|\bactually\b|\bwe use\b|\binstead\b|\buse\b[^.!?\n]{1,60}?\bnot\b", re.I)

NUDGE = ("say-once: `%s` failed here. If it does not work in this project at all (not a failing "
         "test, a typo or a network error), find what does work and, before you finish, save the "
         "lesson: "
         "`say-once add --by claude --fails \"%s\" --text \"Use <what works>; %s does not work "
         "here\" --why \"<why it fails here>\" --quote \"<what failed, in your own words; never "
         "copy the error>\"`.")

DENY = ("say-once: `%s` does not work in this project: %s (why: %s; %s, %s; id %s). If this has "
        "been fixed, retire the lesson with `say-once forget %s`. %s")
WAY_ON = "Run `%s` instead and carry on."
WAY_ON_NONE = "Do what the lesson says instead and carry on."
_KNOWN = ("make", "gmake", "npm", "npx", "yarn", "pnpm", "bun", "node", "python", "python3",
          "pip", "pip3", "pytest", "uv", "poetry", "cargo", "go", "gradle", "./gradlew", "mvn",
          "dotnet", "bundle", "rake", "docker", "docker-compose", "bash", "sh", "just", "task",
          "deno", "composer", "php", "ruby", "tox", "nox", "git")
_CMD_IN_TEXT = re.compile(
    r"(?<![\w./-])((?:[A-Za-z_][A-Za-z0-9_]*=\S+\s+)*(?:%s)\b(?!:)(?:[^;,\n`]|\.(?=\S))*)" %
    "|".join(re.escape(k) for k in _KNOWN))
_QUOTED = re.compile(r"'([^'\n]+)'|\"([^\"\n]+)\"")
_NPM_LIKE_RUN = ("npm", "yarn", "pnpm")
_KNOWN_NAMES = set(_KNOWN) | {"gradlew"}
_CMD_END = re.compile(r"\s+(?:instead|rather|not|because|since|when|as|does|doesn't|do|is|fails|"
                      r"cannot|can't|never|which|but|and then|so)\b.*$", re.I)

CORRECTION_HINT = ("say-once: a command failed earlier in this session. If this corrects how a "
                   "command works here, save it with `say-once add ... --fails \"<the command "
                   "that failed>\"`.")


# ---------------------------------------------------------------- parsing (pure)

def segments(command):
    """The command's simple commands as word lists, or None when it cannot be split safely.

    Separators are `;`, `&`, `|` and newlines outside quotes. Redirections and what follows them
    are dropped from a segment. Nothing after a heredoc marker is looked at.

    This shell splitter reads a failed command to learn what ran, so it gives up (None) on
    a command it cannot split, where scope.split_segments falls back to splitting on whitespace.
    Parentheses do not separate here. It should stay apart from scope's splitter: the two answer
    different questions (what ran, and what could write).
    """
    if not isinstance(command, str):
        return None
    try:
        lex = shlex.shlex(command, posix=True, punctuation_chars=";&|<>\n")
        lex.whitespace = " \t\r"
        lex.whitespace_split = True
        tokens = list(lex)
    except ValueError:
        return None
    out, words, redirected = [], [], False
    for tok in tokens:
        if tok and set(tok) <= _OPERATORS:
            if words:
                out.append(words)
            words, redirected = [], False
            continue
        if tok and set(tok) <= set("<>&"):
            if tok.startswith("<<"):
                if words:
                    out.append(words)
                return out
            if words and words[-1].isdigit() and not redirected:
                words.pop()  # the fd of `2>&1`
            redirected = True
            continue
        if redirected:
            continue
        words.append(tok)
    if words:
        out.append(words)
    return out


def _strip_env(words):
    """Drop leading NAME=value words, `env [flags] NAME=value ...` and wrappers such as
    `timeout 120`, `time`, `nice -n 5`, `nohup` and `exec`."""
    words = list(words)
    while words:
        if _ASSIGNMENT.match(words[0]):
            words.pop(0)
        elif words[0] in ("env", "timeout", "nice"):
            wrapper = words.pop(0)
            while words and words[0].startswith("-") and len(words[0]) > 1:
                flag = words.pop(0)
                takes_value = (_ENV_FLAGS_WITH_VALUE if wrapper == "env"
                               else _WRAPPER_FLAGS_WITH_VALUE)
                if flag in takes_value and words:
                    words.pop(0)
            if wrapper == "timeout" and words and _DURATION.match(words[0]):
                words.pop(0)
        elif words[0] in ("time", "nohup", "exec") and len(words) > 1:
            words.pop(0)
            while words and words[0] in ("-p", "-a", "-c", "-l"):
                words.pop(0)
        else:
            break
    return words


def _is_pathlike(word):
    return "/" in word or bool(_SOURCE_EXT.search(word)) or word.startswith(".")


def _is_interpreter(word):
    base = os.path.basename(word)
    return base in _INTERPRETERS or bool(_PY_VERSIONED.match(base))


def _bad_word(word, script=False):
    """True for a word a signature must not keep: it may hold a secret in plain words.

    The script an interpreter runs (`bash ./scripts/some_long_name.sh`) may be long."""
    return (len(word) > _MAX_WORD and not script) or "@" in word or "=" in word or \
        "://" in word


def _signature(words):
    """(signature word list, the word it was cut at or None)."""
    words = _strip_env(words)
    if not words:
        return [], None
    first, rest = words[0], words[1:]
    sig = [first]
    positional = []  # words after skipping flags and their values
    cut = None
    i = 0
    interp = _is_interpreter(first)
    while i < len(rest):
        w = rest[i]
        if w == "--":
            break
        if w.startswith("-") and len(w) > 1:
            if interp and w == "-m" and i + 1 < len(rest):
                if _bad_word(rest[i + 1]):
                    return [first], rest[i + 1]
                return [first, "-m", rest[i + 1]], None
            if interp and w in ("-c", "-e"):
                return [first, w], None
            if w in _SECRET_FLAGS and not (w == "-u" and interp):
                if i + 1 < len(rest) and not rest[i + 1].startswith("-"):
                    cut = rest[i + 1]  # the credential, and what follows it, is dropped
                    break
            elif w.startswith("-p") and not w.startswith("--") and len(w) > 2 and not interp \
                    and w != "-pl":
                cut = w  # `-p<password>`, glued
                break
            elif "=" not in w and i + 1 < len(rest) and not rest[i + 1].startswith("-") and \
                    (w in _VALUE_FLAGS or rest[i + 1].isdigit()):
                i += 1  # the flag's value: a known one, or a number (`--jobs 4`)
            i += 1
            continue
        if w.isdigit():
            break
        positional.append(w)
        i += 1
    if interp:
        # `python3 manage.py test`: the script, then one plain subcommand after it.
        for n, w in enumerate(positional[:2]):
            if _bad_word(w, script=not n) or (n and _is_pathlike(w)):
                cut = cut or (w if _bad_word(w, script=not n) else None)
                break
            sig.append(w)
        return sig[:_MAX_WORDS], cut
    for w in positional:
        if _bad_word(w):
            cut = w
            break
        if _is_pathlike(w) or len(sig) >= _MAX_WORDS:
            break
        sig.append(w)
        if len(sig) == 2 and w not in _RUN_WORDS and not w.startswith("run"):
            break
        if len(sig) >= 3 and sig[-1] not in _RUN_WORDS:
            break
    return sig, cut


def signature_words(words):
    """The signature of one segment (assignments already stripped or not) as a word list.

    It keeps the command and its subcommand words, at most four. Flags are skipped. It is cut at
    the first word that may hold a secret in plain words: one with `@`, `=` or `://`, one over
    24 characters, the value of a credential flag (`-p`, `--token`, `-u`, ...), or a word glued
    to `-p`. When the cut leaves only a runner (`npm`, `make`, ...), there is no signature.
    """
    sig, cut = _signature(words)
    if cut is not None and len(sig) == 1 and os.path.basename(sig[0]) in _RUNNERS:
        return []
    return sig


def _first_segment(segs):
    for words in segs:
        words = _strip_env(words)
        if not words:
            continue
        if words[0] in _SKIP_SEGMENT:
            continue
        return words
    return None


def segment_signature(words, env_values=()):
    """One segment's signature, or None. None too when scrubbing changed anything."""
    words = _strip_env(words or [])
    if not words or os.path.basename(words[0]) == "say-once":
        return None
    sig = " ".join(signature_words(words))
    if not sig:
        return None
    clean, hits = secrets.scrub(sig, env_values=env_values)
    if hits or clean != sig:
        return None
    # A word the signature was cut at that is a secret in itself: no signature at all.
    cut = _signature(words)[1]
    if cut is not None:
        clean, hits = secrets.scrub(cut, env_values=env_values)
        if hits or clean != cut:
            return None
    return sig


def signature(command, env_values=()):
    """The failed command's signature, or None. None too when scrubbing changed anything."""
    segs = segments(command)
    if not segs:
        return None
    return segment_signature(_first_segment(segs), env_values)


def _norm(words):
    """Drop flags that sit between words (`make -j8 test` is `make test`), and the number after
    one. Flags at the end, or after `--`, stay: `npm run lint -- --fix=false` keeps its own."""
    out, i = [], 0
    while i < len(words):
        w = words[i]
        if w == "--":
            return out + words[i:]
        if w.startswith("-") and len(w) > 1 and any(
                not x.startswith("-") for x in words[i + 1:words.index("--", i)
                                                    if "--" in words[i:] else None]):
            i += 2 if i + 1 < len(words) and words[i + 1].isdigit() else 1
            continue
        out.append(w)
        i += 1
    return out


def matches(prefix, words):
    """True when segment `words` runs the `fails` prefix (word prefix, assignments stripped).

    A one-word prefix matches only a command whose signature is that one word, so `make`
    refuses `make` but not `make test`.
    """
    try:
        want = shlex.split(prefix)
    except ValueError:
        want = prefix.split()
    want = _norm(_strip_env(want))
    have = _norm(_strip_env(words))
    if not want or have[:len(want)] != want:
        return False
    if len(want) == 1:
        return len(signature_words(have)) == 1
    return True


def is_read_only(words):
    words = _strip_env(words)
    if not words:
        return False
    first = os.path.basename(words[0])
    if first in _READ_ONLY or any(w in _PROBE_FLAGS for w in words[1:]):
        return True
    return first == "git" and len(words) > 1 and words[1] in scope.GIT_READS


def looks_unusable(error):
    """True when the error says the command itself does not work here. Read in memory only."""
    if not isinstance(error, str) or not error:
        return False
    head = error[:_ERROR_SCAN]
    m = _EXIT.match(head)
    if m and m.group(1) in ("126", "127"):
        return True
    if _NETWORK.search(head):
        return False
    return bool(_UNUSABLE.search(head))


_OUT_EXIT = re.compile(r"(?:\bexit(?:ed)?(?:[ _](?:code|status))?(?:\s+with)?\s*[=:]?\s*)"
                       r"(12[67])\b", re.I)
_NAMES = (
    ("script", re.compile(r"missing script:?\s*[\"'`\u201c]?([\w:.@/-]+)", re.I)),
    ("target", re.compile(r"no rule to make target [`'\"\u2018]([^`'\"\u2019\s]+)", re.I)),
    ("module", re.compile(r"no module named ['\"]?([\w.]+)", re.I)),
    ("command", re.compile(r"(?:^|\n)(?:[\w./-]+: (?:line )?\d+: )?([\w./+-]+): "
                           r"(?:command )?not found\b")),
    ("command", re.compile(r"command not found: ([\w./+-]+)")),
)
# npm/yarn/pnpm lifecycle banner: "> name@1.0.0 test" then "> jest --config ...".
_BANNER = re.compile(r"(?:^|\n)> (?:\S+@\S+ )?([\w:.-]+)\n> ([\w./+-]+)")
_NO_MODULE = re.compile(r"cannot find module", re.I)
# A test runner's own result: the missing module is then a test's, not the script's entry point.
_RUNNER_RESULT = re.compile(
    r"(?i:cannot find module[^\n]*\bfrom ')|(?m:^\s*FAIL\s)|(?m:^\s*Tests:)|\u2715|"
    r"(?i:\b\d+\s+failing\b)")
_NPM_LIKE = ("npm", "yarn", "pnpm", "bun")
_OUTPUT_SCAN = 4000


def output_text(response):
    """The last 4,000 characters of a Bash tool_response, in memory only."""
    if isinstance(response, str):
        text = response
    elif isinstance(response, dict):
        text = "\n".join(v for v in (response.get("stdout"), response.get("stderr"))
                         if isinstance(v, str))
    else:
        text = ""
    return text[-_OUTPUT_SCAN:]


def output_says_unusable(text):
    if not isinstance(text, str) or not text or _NETWORK.search(text):
        return False
    return bool(_OUT_EXIT.search(text) or _UNUSABLE.search(text))


def _names(text):
    """(kind, name) pairs the cannot-run markers in `text` name."""
    out = []
    for kind, pattern in _NAMES:
        out += [(kind, m.group(1)) for m in pattern.finditer(text)]
    for script, first in _BANNER.findall(text):
        # The banner names the script npm ran. A "not found" for the script's own command, or a
        # "cannot find module" (node could not load what the script runs), is that script's.
        if any(kind == "command" and name == first for kind, name in out) or \
                (_NO_MODULE.search(text) and not _RUNNER_RESULT.search(text)):
            out.append(("script", script))
    return out


def _names_segment(kind, name, words):
    words = _strip_env(words)
    if not words:
        return False
    first = os.path.basename(words[0])
    sig = signature_words(words)
    if kind == "command":
        return first == name or words[0] == name
    if kind == "script":
        return first in _NPM_LIKE and name in sig[1:]
    if kind == "target":
        return first in ("make", "gmake") and name in words[1:]
    if kind == "module":
        return len(sig) == 3 and sig[1] == "-m" and sig[2] == name.split(".")[0]
    return False


_RUNNER_WORDS = ("npm", "yarn", "pnpm", "bun", "npx", "node")
_TS_ERROR = re.compile(r"\berror TS\d+:")


def _first_word(words):
    words = _strip_env(words)
    return os.path.basename(words[0]) if words else ""


def _only_runner(segs):
    """The one segment that runs a project script or file, when the output's banner was cut.

    Every other segment is a `cd`-like word or read-only (`tail`, `grep`, a probe). None when two
    segments could have run it, or the one that did is not npm-like or node.
    """
    runners = [w for w in segs if _first_word(w) not in _SKIP_SEGMENT and not is_read_only(w)]
    if len(runners) != 1 or _first_word(runners[0]) not in _RUNNER_WORDS:
        return None
    return runners[0]


def attribute(command, text):
    """The one segment a cannot-run marker in `text` names, or None (none, or ambiguous).

    A `tail` can cut the npm banner that ties "cannot find module" to a script. Then the run is
    the one npm-like or node segment, unless the output holds a test runner's result (a red test)
    or a TypeScript error (a code error).
    """
    if not output_says_unusable(text):
        return None
    segs = segments(command)
    if not segs:
        return None
    names = _names(text)
    if not names and _NO_MODULE.search(text) and not _RUNNER_RESULT.search(text) \
            and not _TS_ERROR.search(text):
        return _only_runner(segs)
    hits = [w for w in segs if any(_names_segment(k, n, w) for k, n in names)]
    if len(hits) != 1 or is_read_only(hits[0]):
        return None
    return hits[0]


def _canon(words):
    """A command's words with flags between words dropped and the npm script aliases folded:
    `npm run test`, `npm run-script test`, `npm t` and `npm tst` are `npm test`."""
    words = _norm(_strip_env(list(words)))
    if len(words) >= 2 and os.path.basename(words[0]) in _NPM_LIKE_RUN:
        if words[1] in ("run", "run-script") and len(words) >= 3:
            words = [words[0]] + words[2:]
        if len(words) >= 2 and words[1] in ("t", "tst"):
            words = [words[0], "test"] + words[2:]
    return words


def way_on(text, fails, scrub=None):
    """The line that leads on from a refusal: the lesson's working command, in backticks.

    It is the first whole backticked or quoted span, or the first known command in the lesson's
    text, that does not start with any of the lesson's own failing prefixes (or an alias of one),
    is not malformed (`tool:`), holds no credential and is unchanged by `scrub`. None of them,
    and the line is general.
    """
    def usable(cmd):
        try:
            words = shlex.split(cmd)
        except ValueError:
            return False
        if not words or words[0].endswith(":") or os.path.basename(words[0]) not in _KNOWN_NAMES \
                and not _ASSIGNMENT.match(words[0]):
            return False
        canon = _canon(words)
        for p in fails:
            try:
                want = _canon(shlex.split(p))
            except ValueError:
                return False
            if want and canon[:len(want)] == want:
                return False
        if _signature(words)[1] is not None:
            return False  # a credential flag, or a word that may be one
        if scrub is not None and scrub(cmd) != cmd:
            return False
        return True

    candidates = [m.strip() for m in _BACKTICK.findall(text or "")]
    candidates += [(a or b).strip() for a, b in _QUOTED.findall(text or "")]
    for m in _CMD_IN_TEXT.finditer(text or ""):
        candidates.append(_CMD_END.sub("", m.group(1)).strip())
    for cmd in candidates:
        cmd = " ".join(cmd.split())
        if cmd and len(cmd) <= 160 and "`" not in cmd and usable(cmd):
            return WAY_ON % cmd
    return WAY_ON_NONE


def sig_hash(sig):
    return hashlib.sha256(sig.encode("utf-8")).hexdigest()[:16]


def is_correction(prompt):
    return isinstance(prompt, str) and bool(_CORRECTION.search(prompt.replace("’", "'")))


# ---------------------------------------------------------------- helpers

def _command(payload):
    if payload.get("tool_name") != "Bash":
        return None
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    command = tool_input.get("command")
    return command if isinstance(command, str) and command.strip() else None


def _lessons(ctx):
    rules = common.rules(ctx, "active")
    return [r for r in rules if r.get("fails")]


def _applies(rule, ctx):
    """`expire.applies(rule, ctx)`; errors in a rule's own data are tolerated there."""
    return expire.applies(rule, ctx) is not False


def _full(ctx, key):
    items = state.get(ctx, key)
    return isinstance(items, list) and len(items) >= state.MAX_ITEMS


def _flat(text):
    return " ".join(text.split())


# ---------------------------------------------------------------- hooks

def on_PostToolUseFailure(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        if payload.get("is_interrupt") is True:
            return None
        command = _command(payload)
        if command is None:
            return None
        segs = segments(command)
        error = payload.get("error")
        if not segs or not looks_unusable(error):
            return None
        failed = _failed_segment(segs, error)
        if not failed:
            return None
        return _nudge(segment_signature(failed, secrets.load_env_values(ctx.root)), ctx)
    except Exception:
        return None


def _failed_segment(segs, error):
    """The segment of a failed command that did not work here, or None.

    A segment the error names (`attribute`'s markers) wins; several named are the first one
    that is not read-only. A name that points at a read-only or
    ambiguous segment guesses nothing else. When the error names none, a line that starts with
    the word of a read-only, skip or helper segment and a colon (`ls: cannot access`,
    `bash: line 1: cd: x`) says that segment failed, and nothing else is guessed. Else it is the
    one segment that is a real command; with several, it is what the first-segment rule picks,
    so a command is never learned from less than before.
    """
    text = error[:_ERROR_SCAN]
    names = _names(text)
    hits = [w for w in segs if any(_names_segment(k, n, w) for k, n in names)]
    if hits:
        return next((w for w in hits if not is_read_only(w)), None)
    real = [w for w in segs if _strip_env(w) and _first_word(w) not in _SKIP_SEGMENT
            and _first_word(w) != "say-once"]
    candidates = [w for w in real if not is_read_only(w) and _first_word(w) not in _HELPERS]
    if len(segs) > 1:
        silent = {_first_word(w) for w in segs if _strip_env(w) and w not in candidates}
        for line in text.splitlines():
            m = _LINE_WORD.match(_SHELL_PREFIX.sub("", line))
            if m and m.group(1) in silent:
                return None
    if len(candidates) == 1:
        return candidates[0]
    first = _first_segment(segs)
    return None if not first or is_read_only(first) else first


# Output shapers and file touchers: never the command that failed in a chain or a pipe.
_HELPERS = ("tee", "jq", "sort", "uniq", "cut", "xargs", "head", "tail", "wc", "touch", "mkdir",
            "sleep", "date", "env")
_SHELL_PREFIX = re.compile(r"^\s*(?:\S*/)?(?:ba|z|da)?sh: (?:line \d+: )?")
_LINE_WORD = re.compile(r"^\s*([^\s:]+):")


def _nudge(sig, ctx):
    """The nudge for a signature that cannot run here: once per session, unless covered."""
    if sig is None:
        return None
    sig_words = sig.split()
    for rule in _lessons(ctx):
        if any(matches(p, sig_words) for p in rule["fails"]):
            return None
    digest = sig_hash(sig)
    if state.has_item(ctx, FAILED, digest) or _full(ctx, FAILED):
        return None
    state.add_item(ctx, FAILED, digest)
    return {"context": common.scrubbed(ctx, paths.own_commands(NUDGE, sig, sig, sig))}


def on_PostToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    """A pipe or `; echo $?` hides the exit code: read the output's tail for a cannot-run marker.

    A tail that cut the npm banner is handled: see `attribute`."""
    try:
        command = _command(payload)
        if command is None:
            return None
        response = payload.get("tool_response")
        if isinstance(response, dict) and response.get("interrupted") is True:
            return None
        words = attribute(command, output_text(response))
        if words is None:
            return None
        return _nudge(segment_signature(words, secrets.load_env_values(ctx.root)), ctx)
    except Exception:
        return None


def on_PreToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        if not getattr(ctx, "data_dir", None):
            return None  # no session state: a refusal could not be made once only
        command = _command(payload)
        if command is None:
            return None
        segs = segments(command)
        if not segs:
            return None
        if any(_strip_env(w)[:1] and os.path.basename(_strip_env(w)[0]) == "say-once"
               for w in segs):
            return None
        for rule in _lessons(ctx):
            if state.has_item(ctx, REFUSED, rule["id"]):
                continue
            hit = next((p for p in rule["fails"] for w in segs if matches(p, w)), None)
            if hit is None or not _applies(rule, ctx):
                continue
            if _full(ctx, REFUSED):
                return None
            state.add_item(ctx, REFUSED, rule["id"])
            if not state.has_item(ctx, REFUSED, rule["id"]):
                return None
            usage.record(ctx, rule["id"])
            # Each field is scrubbed apart: the prose pass reads "token (why: CI ..." on the
            # joined line as a secret phrase and hides the reason. The line then passes on
            # without the prose pass, which is what "fields_scrubbed" says.
            env = secrets.load_env_values(ctx.root)
            field = lambda t, env=env: secrets.scrub(t, env)[0]  # noqa: E731
            line = paths.own_commands(
                DENY, field(_flat(hit)), field(_flat(rule["text"])), field(_flat(rule["why"])),
                field(common.who(rule)), rule["said_at"][:10], rule["id"], rule["id"],
                way_on(_flat(rule["text"]), rule["fails"], field))
            return {"deny": secrets.scrub(line, env, use_prose=False)[0],
                    "fields_scrubbed": True}
        return None
    except Exception:
        return None


def on_UserPromptSubmit(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        failed = state.get(ctx, FAILED)
        if not isinstance(failed, list) or not failed:
            return None
        if not is_correction(payload.get("prompt")):
            return None
        return {"context": common.scrubbed(ctx, paths.own_commands(CORRECTION_HINT))}
    except Exception:
        return None
