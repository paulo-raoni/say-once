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

_SECRET_NAME = re.compile(r"KEY|TOKEN|SECRET|PASS|PWD|CREDENTIAL|DSN|AUTH", re.I)

# NAME=value and export NAME=value; the name is judged by _SECRET_NAME.
_ASSIGN = re.compile(
    r"(?<![A-Za-z0-9_])((?:export\s+)?([A-Za-z_][A-Za-z0-9_]*)=)"
    r"(\"[^\"\n]*\"|'[^'\n]*'|[^\s;&|\"'<>`]+)")

# Prose: "password is X", "api key: X", "token=X".
_PROSE = re.compile(
    r"(?i)(?<![A-Za-z0-9_])(password|passwd|pwd|secret|token|api[ _-]?key|apikey)"
    r"(\s*[:=]\s*|\s+is\s+)([^\s,;\"']+)")

# High entropy: no '/', so paths are judged segment by segment.
_ENTROPIC = re.compile(r"[A-Za-z0-9+_=-]{24,}")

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


def _looks_entropic(s):
    return (any(c.isalpha() for c in s) and any(c.isdigit() for c in s)
            and entropy(s) >= 3.5)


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
    """Secret-looking values from the project's .env files: in memory only, never written.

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
                limit = 4 if _SECRET_NAME.search(key) else 8
                if len(value) >= limit:
                    values.add(value)
    return sorted(values, key=len, reverse=True)


def _env_forms(value):
    forms = {value, quote(value, safe=""), quote_plus(value, safe="")}
    return sorted(forms, key=len, reverse=True)


def _scrub_once(text, env_values, use_entropy, hits):
    for value in env_values or ():
        for form in _env_forms(value):
            if form and form in text:
                text = text.replace(form, SECRET)
                hits.add(".env value")

    for kind, pattern, repl in _TOKENS:
        text, n = pattern.subn(repl, text)
        if n:
            hits.add(kind)

    def assign(m):
        name, value = m.group(2), m.group(3)
        bare = value[1:-1] if value[:1] in "\"'" and len(value) >= 2 else value
        if not _SECRET_NAME.search(name) or len(bare) < 4 or bare.startswith(SECRET):
            return m.group(0)
        hits.add("secret assignment")
        return m.group(1) + SECRET
    text = _ASSIGN.sub(assign, text)

    def prose(m):
        value = m.group(3)
        if value.startswith(SECRET) or value.startswith("["):
            return m.group(0)
        hits.add("secret in prose")
        return m.group(1) + m.group(2) + SECRET
    text = _PROSE.sub(prose, text)

    if use_entropy:
        def ent(m):
            if _looks_entropic(m.group(0)):
                hits.add("high-entropy string")
                return SECRET
            return m.group(0)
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
