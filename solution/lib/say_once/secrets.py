"""Secret scrubber: the one place that decides what counts as a secret.

scrub(text, env_values) -> (clean_text, hits). `hits` holds kinds only, never values.
Every hit is replaced with SECRET. Values read from .env files are held in memory only.
"""

import math
import os
import re
from urllib.parse import quote, quote_plus

SECRET = "[secret]"

# Token shapes, the ./check family. Each entry: (kind, compiled pattern, replacement).
_TOKENS = [
    ("private key", re.compile(
        r"-----BEGIN [A-Z ]*PRIVATE KEY-----[\s\S]*?(?:-----END [A-Z ]*PRIVATE KEY-----|\Z)"), SECRET),
    ("api key (sk-)", re.compile(r"sk-(?:ant-)?[A-Za-z0-9_-]{20,}"), SECRET),
    ("github token", re.compile(r"\b(?:ghp|gho|ghs|ghu|ghr)_[A-Za-z0-9]{20,}"), SECRET),
    ("github token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}"), SECRET),
    ("npm token", re.compile(r"\bnpm_[A-Za-z0-9]{30,}"), SECRET),
    ("aws key", re.compile(r"\bAKIA[0-9A-Z]{16}"), SECRET),
    ("slack token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), SECRET),
    ("url credentials", re.compile(r"\b([a-zA-Z][a-zA-Z0-9+.-]*://)[^/\s:@\"']+:[^/\s@\"']+@"),
     r"\1" + SECRET + "@"),
    ("bearer token", re.compile(r"\b([Bb]earer\s+)[A-Za-z0-9._~+/-]{20,}=*"), r"\1" + SECRET),
]

# A name that marks its value as secret, in .env files and in NAME=value assignments. A name is
# split into parts on "_", "-", "." and camelCase. A part is secret when it is one of the words
# below (or its plural); when it ends in a long word after any prefix (PGPASSWORD, JWTSECRET,
# GITHUBTOKEN, Authorization); or when it ends in a short word after a known prefix (apikey,
# authtoken, OPENAIKEY, MAILPASS), since "monkey", "compass" and "author" must not count.
_SECRET_WORDS = ("key", "secret", "token", "pass", "password", "passwd", "passphrase", "pwd",
                 "auth", "credential", "private", "salt", "cookie", "session", "dsn")
_LONG_WORDS = ("password", "passwd", "secret", "token", "credential", "authorization")
_SHORT_WORDS = ("key", "pass", "pwd", "auth")
_SECRET_PREFIXES = ("api", "access", "auth", "client", "secret", "private", "master", "admin",
                    "db", "app", "refresh", "session", "signing", "encryption", "ssh", "root",
                    "user", "account", "service", "bearer", "id", "openai", "stripe", "xapi")
_EXTRA_PREFIXES = {"pass": ("mail",)}
_NAME_PART = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def _secret_part(part):
    part = part.lower()
    if part in _SECRET_WORDS or (part.endswith("s") and part[:-1] in _SECRET_WORDS):
        return True
    for word in {part, part[:-1] if part.endswith("s") else part}:
        if any(word.endswith(w) for w in _LONG_WORDS):
            return True
        for w in _SHORT_WORDS:
            if word.endswith(w):
                prefix = word[:-len(w)]
                if prefix in _SECRET_PREFIXES or prefix in _EXTRA_PREFIXES.get(w, ()):
                    return True
    return False


def is_secret_name(name):
    """True when a part of `name` is a secret word: api_key, authToken, DB_PASSWORD."""
    parts = []
    for chunk in re.split(r"[_.\-\s]+", name or ""):
        parts += _NAME_PART.findall(chunk)
    return any(_secret_part(p) for p in parts)


# Under any other .env key, a value is kept only when it is clearly harmless: true or false, a
# number (ports included), or a short word of letters only.
_HARMLESS_VALUE = re.compile(r"^(?:true|false|[+-]?\d+(?:\.\d+)?|[A-Za-z]{1,16})$", re.I)
# Harmless under any key, secret-looking or not (owner's decision): flags and 1-3 digit numbers.
_ALWAYS_HARMLESS = re.compile(r"^(?:true|false|\d{1,3})$", re.I)
_URL_WITH_USER = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://[^/\s@]+@")
# Values shorter than this are matched as whole tokens, not inside longer words or numbers.
_SHORT_VALUE = 4

# NAME=value, export NAME=value, NAME = value, NAME: value, "name": "value" (JSON and YAML).
# The name is judged by is_secret_name.
_ASSIGN = re.compile(
    r"(?<![A-Za-z0-9_])((?:export\s+)?([\"']?)([A-Za-z_][A-Za-z0-9_.-]*)\2[ \t]*[:=][ \t]*)"
    r"(\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|\"'<>`,}\\]+)")

# Prose: "password is X", "the password for staging is X", "api key: X", "pw=X",
# "password was X", "the token is now X", "password is set to X", 'password is "X"'.
# Long keywords allow up to 40 characters of the same sentence before the separator;
# the short ones (pass, pw) must be followed by it directly. Connecting words ("set to", "now",
# "stored as") are skipped to reach the value; a quoted value is redacted up to its closing quote.
_PROSE_LONG = r"password|passwd|passphrase|pwd|secret|token|api[ _-]?key|apikey"
_PROSE_SHORT = r"pass|pw"
_CONNECTORS = (r"(?:(?:set|changed|updated|rotated)\s+to|stored\s+as|kept\s+as|now|still|"
               r"currently|also|just|actually|the|a|an)")
# After "is" or "was" and any connecting words (articles included), these words mean "no value
# here": "the token is required", "the password is not stored anywhere", "the secret is the same
# in staging".
_STATE_WORDS = {
    "not", "never", "required", "needed", "missing", "empty", "same", "optional", "unset",
    "blank", "always", "rotated", "available", "valid", "invalid", "expired",
}
_PROSE = re.compile(
    r"(?i)(?<![A-Za-z0-9_\[])(?:(" + _PROSE_LONG + r")s?\b([^.!?\n:=\"']{0,40}?)|("
    + _PROSE_SHORT + r")())(\s*[:=]\s*|\s+(?:is|was)\s+)((?:" + _CONNECTORS + r"\s+)*)"
    r"(\"[^\"\n]*\"|'[^'\n]*'|[^\s,;\"'\\]+)")
# Words that say where a secret lives: "the token is in .env", "the password is stored in ...".
# Only such a location stops the prose rule; any other word after the separator is a value.
_LOCATION = re.compile(
    r"(?i)^(?:(?:stored|kept|held|saved|located|managed|available|loaded|read)\s+)?"
    r"(?:in|at|on|under|inside|from|via|by)\b")

# High entropy. A run holding '/' is judged whole only when it has no path shape (no leading
# '/', './' or '~', and no segment that is a plain word); a path is judged segment by segment.
_ENTROPIC = re.compile(r"[A-Za-z0-9+/_=-]{24,}")
_PLAIN_WORD = re.compile(r"^(?:[a-z]+|[A-Z][a-z]+|[A-Z]+|\d+)$")

_ENV_SKIP_DIRS = {".git", "node_modules", ".say-once"}
_ENV_SKIP_FILES = {".env.example", ".env.sample", ".env.template"}
_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_.-]*)\s*=\s*(.*)$")
_ENV_MAX_DEPTH = 4


def entropy(s):
    """Shannon entropy in bits per character."""
    if not s:
        return 0.0
    counts = {}
    for ch in s:
        counts[ch] = counts.get(ch, 0) + 1
    n = float(len(s))
    return -sum(c / n * math.log(c / n, 2) for c in counts.values())


def _is_wordy(s):
    """True for kebab or snake runs of plain words and numbers: 0003-use-postgres-for-storage."""
    parts = [p for p in re.split(r"[-_]+", s) if p]
    return len(parts) >= 2 and all(_PLAIN_WORD.match(p) for p in parts)


def _looks_entropic(s):
    return (len(s) >= 24 and any(c.isalpha() for c in s) and any(c.isdigit() for c in s)
            and not _is_wordy(s) and entropy(s) >= 3.5)


def _entropic_run(run, before):
    """Return the run with high-entropy parts replaced, and whether any were."""
    if "/" in run:
        segments = run.split("/")
        path_shape = (run.startswith("/") or before in (".", "~")
                      or any(_PLAIN_WORD.match(seg) or _is_wordy(seg) for seg in segments if seg))
        if path_shape:
            out = [SECRET if _looks_entropic(seg) else seg for seg in segments]
            return "/".join(out), out != segments
    if _looks_entropic(run):
        return SECRET, True
    return run, False


def _is_env_file(name):
    if name in _ENV_SKIP_FILES:
        return False
    return name == ".env" or name == ".envrc" or name.startswith(".env.")


def _parse_env_value(raw):
    raw = raw.strip()
    if not raw:
        return ""
    if raw[0] in "\"'":
        q = raw[0]
        end = raw.find(q, 1)
        return raw[1:end] if end > 0 else raw[1:]
    # Unquoted: a ' #' starts a comment.
    m = re.search(r"\s#", raw)
    if m:
        raw = raw[:m.start()]
    return raw.strip()


def load_env_values(root):
    """Values from the project's .env files that must never be stored: in memory only.

    Under a secret-looking key (or when the value is a URL with a user in it) every value is
    taken, at any length; under any other key only values that are not clearly harmless.

    Reads .env, .env.*, .envrc at any depth up to 4, skipping .git and node_modules
    and the example/sample/template files.
    """
    values = set()
    if not root or not os.path.isdir(root):
        return []
    base_depth = root.rstrip(os.sep).count(os.sep)
    for dirpath, dirnames, filenames in os.walk(root):
        depth = dirpath.rstrip(os.sep).count(os.sep) - base_depth
        dirnames[:] = [d for d in dirnames if d not in _ENV_SKIP_DIRS and depth < _ENV_MAX_DEPTH]
        for name in filenames:
            if not _is_env_file(name):
                continue
            try:
                with open(os.path.join(dirpath, name), encoding="utf-8", errors="replace") as f:
                    lines = f.read().splitlines()
            except OSError:
                continue
            for line in lines:
                if line.lstrip().startswith("#"):
                    continue
                m = _ENV_LINE.match(line)
                if not m:
                    continue
                key, value = m.group(1), _parse_env_value(m.group(2))
                if not value or _ALWAYS_HARMLESS.match(value):
                    continue
                if (is_secret_name(key) or _URL_WITH_USER.match(value)
                        or not _HARMLESS_VALUE.match(value)):
                    values.add(value)
    return sorted(values, key=len, reverse=True)


def _env_forms(value):
    forms = {value, quote(value, safe=""), quote_plus(value, safe="")}
    return sorted(forms, key=len, reverse=True)


def _scrub_once(text, env_values, use_entropy, hits):
    for value in env_values or ():
        for form in _env_forms(value):
            if not form or form not in text:
                continue
            if len(form) < _SHORT_VALUE:
                pattern = r"(?<![A-Za-z0-9])" + re.escape(form) + r"(?![A-Za-z0-9])"
                text, n = re.subn(pattern, SECRET, text)
            else:
                text, n = text.replace(form, SECRET), 1
            if n:
                hits.add(".env value")

    for kind, pattern, repl in _TOKENS:
        text, n = pattern.subn(repl, text)
        if n:
            hits.add(kind)

    def assign(m):
        name, value = m.group(3), m.group(4)
        bare = value[1:-1] if value[:1] in "\"'" and len(value) >= 2 else value
        if not is_secret_name(name) or len(bare) < 4 or bare.startswith(SECRET):
            return m.group(0)
        if ":" in m.group(1) and _LOCATION.match(m.string[m.end(1):]):
            return m.group(0)
        hits.add("secret assignment")
        quote = value[0] if value[:1] in "\"'" and len(value) >= 2 else ""
        return m.group(1) + quote + SECRET + quote
    text = _ASSIGN.sub(assign, text)

    def prose(m):
        value = m.group(7)
        bare = value[1:-1] if value[:1] in "\"'" and len(value) >= 2 else value
        after_separator = m.string[m.end(5):]
        if bare.startswith(SECRET) or _LOCATION.match(after_separator):
            return m.group(0)
        if m.group(5).strip().lower() in ("is", "was") and value[:1] not in "\"'" and \
                value.rstrip(".,;:!?").lower() in _STATE_WORDS:
            return m.group(0)
        hits.add("secret in prose")
        quote = value[0] if value[:1] in "\"'" and len(value) >= 2 else ""
        return m.group(0)[:m.start(7) - m.start(0)] + quote + SECRET + quote
    text = _PROSE.sub(prose, text)

    if use_entropy:
        def ent(m):
            before = text[m.start() - 1] if m.start() else ""
            out, found = _entropic_run(m.group(0), before)
            if found:
                hits.add("high-entropy string")
            return out
        text = _ENTROPIC.sub(ent, text)
    return text


def scrub(text, env_values=(), max_len=None, use_entropy=True):
    """Return (clean_text, hits). Scrub, then truncate, then scrub again."""
    if text is None:
        return text, []
    if not isinstance(text, str):
        text = str(text)
    hits = set()
    text = _scrub_once(text, env_values, use_entropy, hits)
    if max_len is not None and len(text) > max_len:
        text = text[:max_len]
        text = _scrub_once(text, env_values, use_entropy, hits)
    return text, sorted(hits)
