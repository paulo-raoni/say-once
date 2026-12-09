"""Secret scrubber: the one place that decides what counts as a secret.

scrub(text, env_values) -> (clean_text, hits). `hits` holds kinds only, never values.
Every hit is replaced with SECRET. Values read from .env files are held in memory only.
"""

import base64
import binascii
import functools
import math
import os
import re
import sys
import time
from urllib.parse import quote, quote_plus

from say_once import common, gitrun

SECRET = "[secret]"


def _bearer_word(value):
    """True when the text after "Bearer" reads as plain words ("authentication", "token-based"):
    no digit, and every run of letters is lower case or Capitalized. Known limit: a random token
    of 8 to 19 letters in one case and no digit is read as a word and kept."""
    return not re.search(r"\d", value) and all(
        re.match(r"^(?:[a-z]+|[A-Z][a-z]+)$", run) for run in re.split(r"[^A-Za-z]+", value) if run)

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
    ("bearer token", re.compile(r"\b([Bb]earer\s+)([A-Za-z0-9._~+/-]{8,19})(?![A-Za-z0-9._~+/-])=*"),
     lambda m: m.group(0) if _bearer_word(m.group(2)) else m.group(1) + SECRET),
]

# A name that marks its value as secret, in .env files and in NAME=value assignments. A name is
# split into parts on "_", "-", "." and camelCase. A part is secret when it is one of the words
# below (or its plural); when it ends in a long word after any prefix (PGPASSWORD, JWTSECRET,
# GITHUBTOKEN, Authorization); or when it ends in a short word after a known prefix (apikey,
# authtoken, OPENAIKEY, MAILPASS), since "monkey", "compass" and "author" must not count.
_SECRET_WORDS = ("key", "secret", "token", "pass", "password", "passwd", "passphrase", "pwd",
                 "auth", "credential", "private", "salt", "cookie", "session", "dsn")
_LONG_WORDS = ("password", "passwd", "secret", "token", "credential", "authorization",
               "passphrase")
# Short words that are secret only as the whole key or its last part (DB_PW, GITHUB_PAT,
# ADMIN_PIN), never in the middle (PAT_SCOPES, CREDS_PROVIDER, SEED_FILE).
_SUFFIX_WORDS = ("pw", "pin", "passcode", "creds", "pat", "otp", "signature", "seed", "hmac")
# Of those, the names whose value is often a number, a version or a word, not a secret.
_WEAK_WORDS = ("seed", "signature", "pin", "passcode")
_SHORT_WORDS = ("key", "pass", "pwd", "auth")
_SECRET_PREFIXES = ("api", "access", "auth", "client", "secret", "private", "master", "admin",
                    "db", "app", "refresh", "session", "signing", "encryption", "ssh", "root",
                    "user", "account", "service", "bearer", "id", "openai", "stripe", "xapi", "basic", "npm")
_EXTRA_PREFIXES = {"pass": ("mail",)}
_NAME_PART = re.compile(r"[A-Z]+(?![a-z])|[A-Z]?[a-z]+|\d+")


def _name_parts(name):
    """The parts of a name, split on "_", "-", "." and camelCase: dbPassword_2 -> db Password 2."""
    parts = []
    for chunk in re.split(r"[_.\-\s]+", name or ""):
        parts += _NAME_PART.findall(chunk)
    return parts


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
    parts = _name_parts(name)
    if any(_secret_part(p) for p in parts):
        return True
    return bool(parts) and _suffix_secret(parts[-1])


def _suffix_secret(part):
    part = part.lower()
    return (part in _SUFFIX_WORDS or (part.endswith("s") and part[:-1] in _SUFFIX_WORDS)
            or part.endswith(("signature", "passcode"))
            or (part.endswith("pw") and part[:-2] in _SECRET_PREFIXES))  # dbpw, adminpw


# Secret names that only .env keys use: as words of ordinary text, "JWT: HS256" and "PSK: WPA2"
# name an algorithm, so is_secret_name does not know them.
_ENV_KEY_WORDS = ("psk", "jwt")


def _env_key_is_secret(key):
    """True when an .env key marks its value as secret: is_secret_name, or a last part of psk or
    jwt (WIFI_PSK, JWT; not JWT_ALGORITHM)."""
    parts = _name_parts(key)
    return is_secret_name(key) or bool(parts and parts[-1].lower() in _ENV_KEY_WORDS)


def _suffix_only_name(name):
    """True when `name` is secret only through a suffix word (PW, PIN, PAT, SEED...), not through
    a secret word of the main list."""
    parts = _name_parts(name)
    return not any(_secret_part(p) for p in parts)


def _last_word(name):
    parts = _name_parts(name)
    word = parts[-1].lower() if parts else ""
    for w in _WEAK_WORDS:
        if word.rstrip("s") == w or word.endswith(w):
            return w
    return word


def _only_weak_name(name):
    """True when `name` is secret only through a weak word (seed, signature, pin, passcode)."""
    parts = _name_parts(name)
    if any(_secret_part(p) for p in parts):
        return False
    if not parts:
        return False
    last = parts[-1].lower()
    return last.rstrip("s") in _WEAK_WORDS or last.endswith(("signature", "passcode"))


# Under any other .env key, a value is kept only when it is clearly harmless: true or false, a
# number (ports included), or a short word of letters only.
_HARMLESS_VALUE = re.compile(r"^(?:true|false|[+-]?\d+(?:\.\d+)?|[A-Za-z]{1,16})$", re.I)
# Harmless under any key, secret-looking or not (a deliberate choice): flags and 1-3 digit numbers.
_ALWAYS_HARMLESS = re.compile(r"^(?:true|false|\d{1,3})$", re.I)
_URL_WITH_USER = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://[^/\s@]+@")
# Values shorter than this are matched as whole tokens, not inside longer words or numbers.
_SHORT_VALUE = 4

# NAME=value, export NAME=value, NAME = value, NAME: value, "name": "value" (JSON and YAML).
# The name is judged by is_secret_name.
_ASSIGN = re.compile(
    r"(?<![A-Za-z0-9_])((?:export\s+)?([\"']?)([A-Za-z_][A-Za-z0-9_.-]*)\2[ \t]*[:=][ \t]*)"
    r"(\"[^\"\n]*\"|'[^'\n]*'|\$\{[A-Z_][A-Z0-9_]*\}[^\s;&|\"'<>`,\\]*|"
    r"[^\s;&|\"'<>`,}\\]+)")

# The tail of a value that a shell separator cut: one or more of ; & | < > ` , } \\ glued to the
# value with no space, then a letter or digit and the run up to the next space, quote or separator,
# repeated. It is eaten only when the value itself is scrubbed. It stops before a separator that
# opens a new NAME= or NAME: (a second assignment, a URL query), before a JSON escape (\\n, \\t,
# \\r), and when the character after the separators is not a letter or digit.
_SEPS = r";&|<>`,}\\"
_TAIL_UNIT = re.compile(
    r"(?![" + _SEPS + r"]+[A-Za-z_][A-Za-z0-9_.-]*[:=])(?![" + _SEPS + r"]*\\[ntr])"
    r"[" + _SEPS + r"]+[A-Za-z0-9][^\s\"'" + _SEPS + r"]*")


def _tail_end(text, pos):
    """The end of the glued tail that starts at `pos`, or `pos` when there is none."""
    while True:
        m = _TAIL_UNIT.match(text, pos)
        if not m:
            return pos
        pos = m.end()


def _mark_for(text):
    """A private-use character that `text` does not hold: it marks, between passes, a scrubbed
    value whose glued tail is eaten last."""
    code = 0xE000
    while chr(code) in text:
        code += 1
    return chr(code)


def _eat_tails(text, mark):
    """Last step: after every `[secret]` followed by `mark`, eat the glued tail, up to a later
    `[secret]` (a secret the other passes found stays found). Then drop every mark."""
    out, pos = [], 0
    while True:
        i = text.find(mark, pos)
        if i < 0:
            break
        out.append(text[pos:i])
        end = i + 1
        while True:
            m = _TAIL_UNIT.match(text, end)
            if not m:
                break
            hit = text.find(SECRET, m.start(), m.end())
            if hit >= 0:
                end = hit
                break
            end = m.end()
        pos = end
    out.append(text[pos:])
    return "".join(out)


# A reference to an environment variable, not a value: $NAME or ${NAME} (capitals, digits and
# underscore; braces both or neither), with one closing mark of the sentence after it. Anything
# else that starts with "$" is a value: "$Tr0ub4dor", "${X:-default}", "$(cat t)". Known limit: an
# all-capitals value such as $PA55W0RD is kept.
_VAR_REF = re.compile(r"^\$(?:[A-Z_][A-Z0-9_]*|\{[A-Z_][A-Z0-9_]*\})[.,;:)]?$")


# What may follow the word Bearer in a header for the word itself to stay: an already scrubbed
# token or a reference to a variable.
_BEARER_TAIL = re.compile(r"\s+(?:\[secret\]|\$(?:[A-Z_][A-Z0-9_]*|\{[A-Z_][A-Z0-9_]*\}))")


def _is_var_ref(value):
    """True when `value`, quotes aside, is a reference to an environment variable."""
    if value[:1] in "\"'" and len(value) >= 2:
        value = value[1:-1]
    return bool(_VAR_REF.match(value))

# Prose: "password is X", "the password for staging is X", "api key: X", "pw=X",
# "password was X", "the token is now X", "password is set to X", 'password is "X"'.
# Long keywords allow up to 40 characters of the same sentence before the separator;
# the short ones (pass, pw) must be followed by it directly. Connecting words ("set to", "now",
# "stored as") are skipped to reach the value; a quoted value is redacted up to its closing quote.
_PROSE_LONG = r"password|passwd|passphrase|passcode|pwd|secret|token|api[ _-]?key|apikey"
_PROSE_SHORT = r"pass|pw|pin"
_CONNECTORS = (r"(?:(?:set|changed|updated|rotated)\s+to|stored\s+as|kept\s+as|now|still|"
               r"currently|also|just|actually|the|a|an)")
# After "is" or "was" and any connecting words (articles included), these words mean "no value
# here": "the token is required", "the password is not stored anywhere", "the secret is the same
# in staging".
_STATE_WORDS = {
    "not", "never", "required", "needed", "missing", "empty", "same", "optional", "unset",
    "blank", "always", "rotated", "available", "valid", "invalid", "expired",
}
# Groups: `long` or `short` is the keyword; `between` is the words after a long keyword; `sep` is
# ":" or "=" or "is"/"was"; `connect` is the connecting words; `value` is what is redacted.
# Example: in "the password for staging is Xk3", `long` is "password", `between` is " for
# staging", `sep` is " is " and `value` is "Xk3".
_PROSE = re.compile(
    r"(?i)(?<![A-Za-z0-9_\[])(?:(?P<long>" + _PROSE_LONG + r")s?\b(?P<between>[^.!?\n:=\"']{0,40}?)"
    r"|(?P<short>" + _PROSE_SHORT + r")(?P<none>))(?P<sep>\s*[:=]\s*|\s+(?:is|was)\s+)"
    r"(?P<connect>(?:" + _CONNECTORS + r"\s+)*)"
    r"(?P<value>\"[^\"\n]*\"|'[^'\n]*'|[^\s\"'\\]+)")
# A secret given as a command flag: "--password X", "-token X" (a), and mysql's "-pX", the value
# glued to -p (b). The value is taken from the same line only. Run with the prose pass, since a
# rule's own words follow the same shapes: "--token (why: CI injects it)".
_FLAG_VALUE = (r"(?P<value>\"[^\"\n]*\"|'[^'\n]*'|[^\s\"'`;|&]+)")
_FLAG_SECRET = re.compile(
    r"(?<![\w-])-{1,2}(?:password|passwd|pass|pwd|token|secret|api-key|apikey|auth-token|"
    r"access-token)[ \t]+" + _FLAG_VALUE)
_MYSQL_P = re.compile(
    r"(?<![\w/-])(?:mysql|mysqldump|mysqladmin|mariadb|mariadb-dump)(?=\s)[^;|&\n`]*?(?<=\s)-p"
    + _FLAG_VALUE)
# Not a value: a variable, a placeholder, a reference to where the value lives, a path, a plain
# word ("the --password flag"), an all-caps word (--token TOKEN) or a number of 1-3 digits.
_FLAG_NOT_VALUE = re.compile(
    r"^(?:[-$<{%(@/~]|\./|(?:env|file|fd):|stdin$|\[secret\]|[a-z]+$|[A-Z][a-z]+$|[A-Z_]+$|"
    r"\d{1,3}$)")
# A placeholder that stays one with a sentence mark after it: all caps, or 1 to 3 digits. A
# plain word is not here, so "--password sunflower." is still a value.
_FLAG_PLACEHOLDER = re.compile(r"^(?:[A-Z_]+|\d{1,3})$")
# Words that say where a secret lives: "the token is in .env", "the password is stored in ...".
# Only such a location stops the prose rule; any other word after the separator is a value.
_LOCATION = re.compile(
    r"(?i)^(?:(?:stored|kept|held|saved|located|managed|available|loaded|read)\s+)?"
    r"(?:in|at|on|under|inside|from|via|by)\b")

# High entropy. A run holding '/' is judged whole only when it has no path shape (no leading
# '/', './' or '~', and no segment that is a plain word); a path is judged segment by segment.
_ENTROPIC = re.compile(r"[A-Za-z0-9+/_=-]{24,}")
_PLAIN_WORD = re.compile(r"^(?:[a-z]+|[A-Z][a-z]+|[A-Z]+|\d+)$")

# A random password with punctuation: a whitespace-delimited token of 12 or more characters with
# a character outside [A-Za-z0-9_./:-], entropy of 3.3 bits or more, and not a path, a URL
# without credentials, an email address or Markdown punctuation.
_TOKEN = re.compile(r"\S{12,}")
_WRAP_OPEN = "`*\"'([<{"
_WRAP_CLOSE = "`*\"')]>}.,;:!?"
# A password-like token holds one of ! # $ % ^ & * ~ ? and none of / \ ( = " [. The characters
# = @ < > , { and % alone never make a token a password.
_PASSWORD_CHARS = re.compile(r"[!#$%^&*~?]")
_VARIABLE = re.compile(r"\$\{?[A-Za-z_][A-Za-z0-9_]*\}?")
_NOT_PASSWORD_CHARS = re.compile(r"[/\\(=\"\[]")
_FLAG = re.compile(r"^-{1,2}[A-Za-z][A-Za-z0-9_.-]*=(.*)$")
# A version or a version range, never a secret: "1.2.3", "^4.0.1-beta", ">=2,<3", "pkg@1.4.0".
_VERSION = re.compile(
    r"^(?:[A-Za-z0-9_@./-]*@)?[\^~<>=v]*\d+(?:\.[0-9A-Za-z*]+)*(?:[-+][0-9A-Za-z.-]+)?"
    r"(?:,[\^~<>=]*\d[0-9A-Za-z.*-]*)*%?$")
_HASH_ALGO = re.compile(r"^(?:hmac[-_]?)?(?:sha-?\d{1,3}(?:[-_/]\d+)?|md[45]|blake2[bs]?|"
                        r"ripemd\d*|crc32|[HRE]S\d{3})$", re.I)
_PLAIN_URL = re.compile(r"^[a-zA-Z][a-zA-Z0-9+.-]*://[^@]*$")
_EMAIL = re.compile(r"^[^@\s/]+@[^@\s/]+\.[A-Za-z]{2,}$")
_TOKEN_MIN_LEN = 12
_TOKEN_MIN_ENTROPY = 3.3

# The folders both project walks skip (the .env walk here, the instruction-file walk in
# backstop) and the most folders either one enters, so the two see the same tree.
SKIP_DIRS = common.SKIP_DIRS
MAX_FOLDERS = 5000
_ENV_MAX_FILES = 200
_ENV_SKIP_FILES = {".env.example", ".env.sample", ".env.template"}
_ENV_LINE = re.compile(r"^\s*(?:export\s+)?([A-Za-z_][A-Za-z0-9_.-]*)\s*=\s*(.*)$")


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


# ---------------------------------------------------------------- commit hashes
#
# The owner's decision of 2026-12-05: a long hex string is still redacted, except a hash that git
# confirms is a commit of this project's repository. Only the entropy pass asks (see _scrub_once):
# the .env values, token shapes, assignments, prose, flags and the password-token pass run first
# and are not changed, so a hash inside "the token is <hash>" or "--token <hash>" is gone before
# it is ever looked at.

_HEX_RUN = re.compile(r"[0-9a-f]{7,64}\Z")
_HEX_FULL = re.compile(r"[0-9a-f]{40}\Z")
_GIT_CALLS_MAX = 8        # git calls one hook or command may make
_GIT_SECONDS_MAX = 1.5    # and the time all of them together may take
_GIT_TIMEOUT = 1.0        # for one call
_ENV_SUBSTRING_MIN = 7    # a shorter .env value is not matched inside a hash
_PARTIAL_KEYS = r"^(extensions\.partialclone|remote\..*\.promisor)$"
_now = time.monotonic
# lstat calls one hook or command may make for the path exception. A rescan writes its result back
# to the rule file, and the scrubber cannot tell that from display text, so the cap must not be
# reached by honest rules: 1024 misses cost about 1 ms. Past it a segment is redacted (fail closed).
_STAT_MAX = 1024
_GIT = {"root": None, "calls": 0, "spent": 0.0, "stopped": False, "partial": None, "cache": {},
        "stats": 0, "stat_cache": {}}


def set_project_root(root):
    """Set the project folder where a commit hash is checked, and reset the per-hook cache, the
    git call count and the time spent. None means unknown: then every candidate is redacted.

    Where the root comes from: main.dispatch (hooks) and main.run_cli (commands) call this with
    the process's project root, found by main.project_root() (CLAUDE_PROJECT_DIR, else
    SAY_ONCE_PROJECT, else the working folder, walking up to the first folder that holds
    .say-once/ or .git), right after they build their context, and call it with None when the
    work ends. Every secrets.scrub call in a hook or a command runs between the two. Any call
    outside them (a unit test, any other caller of the library) has no root set: every
    candidate is redacted, exactly as before this check existed."""
    _GIT.update(root=root, calls=0, spent=0.0, stopped=False, partial=None, cache={},
                stats=0, stat_cache={})


def _git(args):
    """One confined git call in the project root, counted and timed; None once the cap, the time
    budget or a missing answer (git missing, a timeout) has stopped them."""
    if _GIT["stopped"] or _GIT["calls"] >= _GIT_CALLS_MAX or _GIT["spent"] >= _GIT_SECONDS_MAX:
        return None
    _GIT["calls"] += 1
    started = _now()
    result = gitrun.run(_GIT["root"], args, _GIT_TIMEOUT, confined=True)
    _GIT["spent"] += max(0.0, _now() - started)
    if result is None:
        _GIT["stopped"] = True
    return result


def _env_collides(candidate, root):
    for value in load_env_values(root):
        if candidate == value:
            return True
        if len(value) >= _ENV_SUBSTRING_MIN and (value in candidate or candidate in value):
            return True
    return False


def _commit_check(candidate):
    """Whether `candidate` (pure lowercase hex, checked again here) names a commit of the project.
    Only this string is ever passed to git, and it cannot start with "-". A full 40-hex hash is
    never resolved as a ref name by git, so `cat-file -e <hash>^{commit}` is exact. Any other
    length could be read as a branch or tag name, so it is looked up as an object prefix
    (`rev-parse --disambiguate`) that must list exactly one object, which must be a commit."""
    if not _HEX_RUN.match(candidate):
        return False
    if _GIT["partial"] is None:
        # A partial clone fetches missing objects from its remote (git before 2.45 ignores
        # GIT_NO_LAZY_FETCH): never ask one.
        # Current git marks one with remote.<name>.promisor too. Any answer but "no such key"
        # (exit 1) counts as partial.
        probe = _git(["config", "--get-regexp", _PARTIAL_KEYS])
        _GIT["partial"] = probe is None or probe[0] != 1
        if _GIT["partial"]:
            _GIT["stopped"] = True
    if _GIT["partial"]:
        return False
    if _HEX_FULL.match(candidate):
        result = _git(["cat-file", "-e", candidate + "^{commit}"])
        return result is not None and result[0] == 0
    listed = _git(["rev-parse", "--disambiguate=" + candidate])
    if listed is None or listed[0] != 0:
        return False
    names = listed[1].split()
    if len(names) != 1 or not re.match(r"(?:[0-9a-f]{40}|[0-9a-f]{64})\Z", names[0]):
        return False
    kind = _git(["cat-file", "-t", names[0]])
    return kind is not None and kind[0] == 0 and kind[1].strip() == "commit"


def _is_commit(candidate):
    """True only for a full-match lowercase hex string that git confirms is a commit here."""
    root = _GIT["root"]
    if not root or not _HEX_RUN.match(candidate):
        return False
    cache = _GIT["cache"]
    if candidate not in cache:
        try:
            cache[candidate] = (not _env_collides(candidate, root)) and _commit_check(candidate)
        except Exception:  # never let a check break the scrubber: redact
            cache[candidate] = False
    return cache[candidate]


def _redacted(seg):
    return _looks_entropic(seg) and not _is_commit(seg)


# The owner's decision of 2026-12-06: a path whose random-looking segment exists on disk is not
# redacted for looking random. Only the entropy pass asks; the .env values and the token shapes
# run before it and stay redacted. Only paths inside the project root are looked at (never "~" or
# another absolute path: a stat on a hung mount cannot be timed out), and at most _STAT_MAX lstat
# calls are made per hook; past that, the segment is redacted as before. No root known: redacted.
_PATH_STOP = " \t\r\n\"'`<>()[]{},;|&"


def _inside_root(path):
    """The normalised path when it names something inside the project root, else None."""
    root = _GIT["root"]
    if not root or not path or any(c in path for c in "*?[~\0"):
        return None
    root = os.path.normpath(root)
    full = os.path.normpath(path if os.path.isabs(path) else os.path.join(root, path))
    if full == root or not full.startswith(root.rstrip(os.sep) + os.sep):
        return None
    return full


def _lstat(path):
    os.lstat(path)


def _exists_in_root(path):
    full = _inside_root(path)
    if full is None:
        return False
    cache = _GIT["stat_cache"]
    if full not in cache:
        if _GIT["stats"] >= _STAT_MAX:
            return False
        _GIT["stats"] += 1
        try:
            _lstat(full)
            # lstat follows a link in the middle of the path: keep only what resolves inside.
            real, base = os.path.realpath(full), os.path.realpath(_GIT["root"])
            cache[full] = real.startswith(base.rstrip(os.sep) + os.sep)
        except (OSError, ValueError):
            cache[full] = False
    return cache[full]


_TRUST = {"on": False}


class trusting(object):
    """Inside `with trusting():`, a path whose random-looking segment would be redacted is kept as
    if it existed. The store uses it for one field it knows say-once itself wrote, byte for byte
    (the owner's answer of 2026-12-07). It is only the random-name step: the .env values, the
    token shapes, the password pass and every other pass run as always, and a segment equal to or
    holding a .env value is still redacted (the `_env_collides` check in `_kept_path` runs first).
    No project root known: still redacted."""

    def __enter__(self):
        self._was = _TRUST["on"]
        _TRUST["on"] = True

    def __exit__(self, *exc):
        _TRUST["on"] = self._was


def _kept_path(prefix, segments, i):
    """Whether segment i of a run is the end of a path that exists in the project: the text before
    the run in the same token, then the run's segments up to and including this one."""
    root = _GIT["root"]
    if not root:
        return False
    head = segments[:i + 1]
    if "=" in head[0]:
        head = [head[0].rsplit("=", 1)[1]] + head[1:]
        prefix = ""
        # Only the part after the "=" was asked about: what is joined to it is judged on its own.
        left = [part for part in segments[0].rsplit("=", 1)[0].split("=") if part]
        if any(_redacted(part) for part in left + [segments[0].rsplit("=", 1)[0]]):
            return False
    if _env_collides(head[-1], root):
        return False
    if _TRUST["on"]:
        return True
    return _exists_in_root(prefix + "/".join(head))


def _is_nt():
    return os.name == "nt"


def _entropic_run(run, before, prefix="", after=""):
    """Return the run with high-entropy parts replaced, and whether any were. `prefix` is the text
    before the run in the same token (a path's start), used only to ask whether a path exists.
    `after` is the character after the run.

    A run holds no backslash, so in a Windows path (`C:\\proj\\cache\\k8f3...`) each folder is a
    run of its own, with a backslash before or after it. Only on Windows (os.name "nt") is such a
    run asked about like the last segment of a `/` path: the same existence check, the same root
    containment, the path as written (backslashes kept, no case folding: another drive letter or
    case is redacted). Elsewhere a backslash is a file-name character and nothing here changes."""
    # On Windows a token or run holding both a backslash and "=" is never kept as a path,
    # whatever the order and whatever separators follow: what `/` redacts, `\\` redacts.
    no_keep = _is_nt() and ("\\" in prefix or "\\" in (before, after)) and "=" in prefix + run

    def kept(segments, i):
        return not no_keep and _kept_path(prefix, segments, i)
    if "/" in run:
        segments = run.split("/")
        path_shape = (run.startswith("/") or before in (".", "~")
                      or any(_PLAIN_WORD.match(seg) or _is_wordy(seg) for seg in segments if seg))
        if path_shape:
            out = [SECRET if _redacted(seg) and not kept(segments, i) else seg
                   for i, seg in enumerate(segments)]
            return "/".join(out), out != segments
        if _redacted(run):
            last = max(i for i, seg in enumerate(segments) if seg) if any(segments) else 0
            if kept(segments, last):
                return run, False
            return SECRET, True
        return run, False
    if _redacted(run):
        if _is_nt() and "\\" in (before, after) and kept([run], 0):
            return run, False
        return SECRET, True
    return run, False


def _core_bounds(tok):
    """Start and end of the token without Markdown or prose punctuation around it."""
    a, b = 0, len(tok)
    while a < b and tok[a] in _WRAP_OPEN:
        a += 1
    while b > a and tok[b - 1] in _WRAP_CLOSE:
        b -= 1
    return a, b


def _plain_value(value):
    """A value that is never a secret: digits only, or a version."""
    return bool(re.match(r"^\d+%?$", value) or _VERSION.match(value))


def _name_at_version(core):
    """A package pinned to a version, "pkg@1.4.0", "npm:react@^18.2.0", "${PKG}@^1.2.3". The
    part before the last "@" must hold no password character: "Xk9#mQ2v!Lp7$Rt4@2024" is a
    password that ends in digits."""
    before, at, after = core.rpartition("@")
    return bool(at and _VERSION.match(after)
                and not _PASSWORD_CHARS.search(_VARIABLE.sub("", before)))


def _is_password_token(core):
    # --name=value, -Dname=value and NAME=value: only the value is judged.
    assignment = _FLAG.match(core) or re.match(r"^[A-Za-z_][A-Za-z0-9_.-]*=(.*)$", core)
    if assignment:
        core = assignment.group(1)
    if _plain_value(core) or _name_at_version(core):
        return False
    if len(core) < _TOKEN_MIN_LEN or SECRET in core:
        return False
    if not _PASSWORD_CHARS.search(core) or _NOT_PASSWORD_CHARS.search(core):
        return False
    if _PLAIN_URL.match(core) or _EMAIL.match(core):
        return False
    if re.match(r"^[-|:=#>~_*+.\s]+$", core):
        return False
    # Plain words joined by punctuation (try-plugin's, add|why|strike, ValueError(f): prose or
    # code. A random password has runs that are no plain word.
    runs = [r for r in re.split(r"[^A-Za-z0-9]+", core) if r]
    if all(r.isalpha() for r in runs) and not any(c.isdigit() for c in core):
        return False
    if "/" in core:
        segments = core.split("/")
        if (core.startswith(("/", "~")) or core[:1] == "."
                or any(_PLAIN_WORD.match(seg) or _is_wordy(seg) for seg in segments if seg)):
            return False
    return entropy(core) >= _TOKEN_MIN_ENTROPY


def _scrub_password_tokens(text):
    found = []

    def tok(m):
        a, b = _core_bounds(m.group(0))
        core = m.group(0)[a:b]
        if not _is_password_token(core):
            return m.group(0)
        found.append(core)
        return m.group(0)[:a] + SECRET + m.group(0)[b:]
    return _TOKEN.sub(tok, text), bool(found)


_ENV_NAMED = {".env", ".envrc", ".flaskenv", ".dev.vars"}
_ENV_STAGE = re.compile(r"^env\.(?:local|dev|development|test|testing|stage|staging|prod|production"
                        r"|qa|uat|preview|ci)(?:\.local)?$")
_ENV_CODE_EXT = {"ts", "tsx", "js", "jsx", "mjs", "cjs", "py", "rb", "go", "rs", "java", "kt",
                 "php", "md"}


def is_env_file(name):
    """True for .env, .envrc, .flaskenv and .dev.vars; a name that starts with .env and then
    `.`, `-` or `_`; one that ends in .env; one that holds `.env.` (not when it ends in a code or
    text extension); and env.<stage> or env.<stage>.local. Not the example, sample and template
    files."""
    low = name.lower()
    if name in _ENV_SKIP_FILES or re.split(r"[._-]", low)[-1] in ("example", "sample", "template"):
        return False
    if low in _ENV_NAMED or low.endswith(".env") or _ENV_STAGE.match(low):
        return True
    if low.startswith(".env") and low[4:5] in (".", "-", "_"):
        return True
    return ".env." in low and low.rsplit(".", 1)[-1] not in _ENV_CODE_EXT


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


# Values already read this run, by project root. A hook or a command runs once and exits, so the
# project's .env files are read once, not once per module. main.dispatch and main.run_cli call
# clear_env_cache() first, because a long-lived caller (the tests) edits .env between runs.
_ENV_CACHE = {}


_OWN_TEXT = {"count": -1, "text": ""}
_OWN_WORD_MAX = 24  # a longer .env value is never one of the plugin's words


# A string that reads as a regular expression, not as a sentence: a backslash, "(?", "[^", a
# character range such as "[A-z]", a leading "^" or a trailing "$".
_REGEX_LIKE = re.compile(r"\\|\(\?|\[\^|\[[A-Za-z0-9]-|^\^|\$$")


def _code_strings(code, doc, out, depth=0):
    """Add the string constants of a code object, and of the functions inside it."""
    for const in code.co_consts:
        if isinstance(const, str):
            if const != doc and not _REGEX_LIKE.search(const):
                out.append(const)
        elif hasattr(const, "co_consts") and depth < 4:
            _code_strings(const, None, out, depth + 1)


def _module_strings(mod):
    """What a module can print: its string constants and the templates inside its functions and
    classes. Left out: docstrings, regex sources (a string that a compiled pattern of the module
    holds, or that reads like a regular expression), and the tuples and dicts of words the code
    checks against."""
    values = [v for k, v in list(vars(mod).items()) if k not in ("_ENV_CACHE", "_OWN_TEXT")]
    patterns = [v for v in values if isinstance(v, re.Pattern)]
    sources = [p.pattern for p in patterns if isinstance(p.pattern, str)]
    out, seen = [], set()

    def add_function(fn):
        code = getattr(fn, "__code__", None)
        if code is not None and id(code) not in seen:
            seen.add(id(code))
            _code_strings(code, fn.__doc__, out)

    for value in values:
        if isinstance(value, str):
            if (value != mod.__doc__ and not _REGEX_LIKE.search(value)
                    and not any(value in src for src in sources)):
                out.append(value)
        elif isinstance(value, type) and value.__module__ == mod.__name__:
            for item in vars(value).values():
                add_function(item)
        elif getattr(value, "__module__", None) == mod.__name__:
            add_function(value)
    return out


def own_text():
    """The plugin's own printable words, lower-cased, as one string, from the loaded say_once
    modules. Built once per process (again if more modules were loaded since)."""
    names = sorted(n for n in sys.modules if n.startswith("say_once."))
    if _OWN_TEXT["count"] != len(names):
        out = []
        for name in names:
            out += _module_strings(sys.modules[name])
        _OWN_TEXT["text"] = "\n".join(out).lower()
        _OWN_TEXT["count"] = len(names)
    return _OWN_TEXT["text"]


def output_env_values(root):
    """The .env values for the pass over what the plugin prints. A value that is one of the
    plugin's own printable words ("secret", "once", "rule", "pass") is left out: matching it
    would redact the plugin's fixed sentences and commands. Rule fields are scrubbed with every
    value where they are printed (see remember) and when they are saved."""
    values = load_env_values(root)
    if all(len(v) > _OWN_WORD_MAX for v in values):
        return values  # no value is short enough to be one of the plugin's words: skip the read
    text = own_text()
    return [v for v in values if len(v) > _OWN_WORD_MAX or v.lower() not in text]


def clear_env_cache():
    _ENV_CACHE.clear()


def load_env_values(root):
    """The .env values for `root`, read once per run (see _ENV_CACHE). Returns a fresh list."""
    if root not in _ENV_CACHE:
        _ENV_CACHE[root] = tuple(_read_env_values(root))
    return list(_ENV_CACHE[root])


def _decode_env(data):
    """Text of an env file's bytes, by its byte-order mark: UTF-8 (EF BB BF), UTF-16 LE (FF FE) or
    UTF-16 BE (FE FF), the mark dropped; anything else is read as UTF-8. Never raises."""
    if data[:2] == b"\xff\xfe":
        codec, data = "utf-16-le", data[2:]
    elif data[:2] == b"\xfe\xff":
        codec, data = "utf-16-be", data[2:]
    elif data[:3] == b"\xef\xbb\xbf":
        codec, data = "utf-8", data[3:]
    else:
        codec = "utf-8"
    return data.decode(codec, errors="replace")


def _read_env_values(root):
    """Values from the project's .env files that must never be stored: in memory only.

    Under a secret-looking key (or when the value is a URL with a user in it) every value is
    taken, at any length; under any other key only values that are not clearly harmless.

    Reads the env-file family at any depth (see is_env_file: .env, .env.*, .env-*, .env_*,
    *.env, *.env.*, env.<stage>, .envrc, .flaskenv, .dev.vars), at most 200 files, skipping .git,
    the folders in SKIP_DIRS (at most MAX_FOLDERS folders) and the example/sample/template
    files.
    """
    values = set()
    if not root or not os.path.isdir(root):
        return []
    seen = folders = 0
    for dirpath, dirnames, filenames in os.walk(root):
        folders += 1
        if folders > MAX_FOLDERS:
            break  # a .env past the cap is not read; backstop's walk tells the person (_cap_note)
        dirnames[:] = sorted(d for d in dirnames if d not in SKIP_DIRS)
        for name in sorted(filenames):
            if not is_env_file(name):
                continue
            seen += 1
            if seen > _ENV_MAX_FILES:
                return sorted(values, key=len, reverse=True)
            try:
                with open(os.path.join(dirpath, name), "rb") as f:
                    lines = _decode_env(f.read()).splitlines()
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
                if (len(value) < _MIN_PLAIN_WORD and re.match(r"^[A-Za-z]+$", value)
                        and _suffix_only_name(key)):
                    continue
                if (_env_key_is_secret(key) or _URL_WITH_USER.match(value)
                        or not _HARMLESS_VALUE.match(value)):
                    values.add(value)
    return sorted(values, key=len, reverse=True)


# Zero-width and other format characters (Unicode category Cf). Removed on a copy used for
# matching only, never from the text that is returned.
_FORMAT_CHARS = re.compile("[\u00ad\u0600-\u0605\u061c\u06dd\u070f\u180e\u200b-\u200f"
                           "\u202a-\u202e\u2060-\u2064\u2066-\u206f\ufeff\ufff9-\ufffb]")
_ALL_DIGITS = re.compile(r"^\d+$")
_MIN_ENCODED = 8
_MIN_PLAIN_WORD = 6  # a plain word shorter than this is never matched in text


@functools.lru_cache(maxsize=1024)
def _env_forms(value):
    """The raw and URL-quoted forms of a value, plus its base64 (standard and URL-safe, padded
    and not) and hex forms when it has 8 characters or more."""
    forms = {value, quote(value, safe=""), quote_plus(value, safe="")}
    if len(value) >= _MIN_ENCODED:
        raw = value.encode("utf-8")
        for b64 in (base64.b64encode(raw), base64.urlsafe_b64encode(raw)):
            text = b64.decode("ascii")
            forms.update((text, text.rstrip("=")))
        hexed = binascii.hexlify(raw).decode("ascii")
        forms.update((hexed, hexed.upper()))
    return tuple(sorted(forms, key=len, reverse=True))


def _form_pattern(form):
    """How a form must stand in the text, or None for a plain substring match."""
    if _ALL_DIGITS.match(form):
        # A whole number: not inside a longer number, a date, a version or a decimal.
        return (r"(?<![0-9])(?<![0-9][-./:])" + re.escape(form) + r"(?![0-9])(?![-./:][0-9])")
    if len(form) < _SHORT_VALUE:
        return r"(?<![A-Za-z0-9])" + re.escape(form) + r"(?![A-Za-z0-9])"
    return None


def _scrub_env(text, env_values, hits):
    """Replace every .env value, in each of its forms. Format characters are ignored when
    matching and, inside a match, replaced with it; elsewhere they stay."""
    if not env_values:
        return text
    mapping = None
    clean = text
    if _FORMAT_CHARS.search(text):
        keep = [i for i, ch in enumerate(text) if not _FORMAT_CHARS.match(ch)]
        clean = "".join(text[i] for i in keep)
        mapping = keep
    spans = []
    for value in env_values:
        for form in _env_forms(value):
            if not form or form not in clean:
                continue
            pattern = _form_pattern(form)
            if pattern is None:
                found = [(m.start(), m.end()) for m in re.finditer(re.escape(form), clean)]
            else:
                found = [(m.start(), m.end()) for m in re.finditer(pattern, clean)]
            spans.extend(found)
    if not spans:
        return text
    hits.add(".env value")
    if mapping is not None:
        spans = [(mapping[a], mapping[b - 1] + 1) for a, b in spans]
    spans.sort()
    out, pos = [], 0
    for a, b in spans:
        if a < pos:
            if b > pos:
                pos = b
            continue
        out.append(text[pos:a])
        out.append(SECRET)
        pos = b
    out.append(text[pos:])
    return "".join(out)


def _weak_value_ok(word, value):
    """For seed, signature, pin and passcode: a value that says nothing secret."""
    value = value.strip("\"'").rstrip(".,;:!?")
    if not value:
        return True
    if value.lower() in ("true", "false") or re.match(r"^[a-z]+$", value):
        return True
    if _HASH_ALGO.match(value) or _VERSION.match(value):
        # A PIN is a whole number of 4 to 8 digits; every other number or version is not.
        return not (word in ("pin", "passcode") and re.match(r"^\d{4,8}$", value))
    return False


# A separator, to find an assignment nested in a value that the outer match kept.
_SEP = re.compile(r"[:=]")
_NAME_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_.-")
_WORD_CHARS = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789_")
_NAME_START = frozenset("ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz_")


def _next_name(text, scan, end):
    """The next assignment name in text[scan:end]: (start, name, end of the name part), where the
    name part is _ASSIGN's group 1, or None. It walks back from each `:` or `=`, so a long run of
    name characters is read once (a search with _ASSIGN's own name pattern is quadratic on
    "a.a.a.a. ..." with no separator). The same names are found as by that pattern."""
    pos = scan
    while True:
        m = _SEP.search(text, pos, end)
        if not m:
            return None
        pos = m.end()
        j = m.start()
        while j > scan and text[j - 1] in " \t":
            j -= 1
        quote = ""
        if j > scan and text[j - 1] in "\"'":
            quote = text[j - 1]
            j -= 1
        stop = j
        while j > scan and text[j - 1] in _NAME_CHARS:
            j -= 1
        k = j
        if quote:
            if k - 1 < scan or text[k - 1] != quote:
                continue
            k = j if text[j:j + 1] in _NAME_START else stop
        else:
            while k < stop and not (text[k] in _NAME_START and (k == 0 or text[k - 1] not in _WORD_CHARS)):
                k += 1
        if k >= stop or text[k] not in _NAME_START:
            continue
        start = k - len(quote)
        if start < scan or (start and text[start - 1] in _WORD_CHARS):
            continue
        tail = m.end()
        while tail < end and text[tail] in " \t":
            tail += 1
        return start, text[k:stop], tail


_NESTED_CAP = 256
# Work the nested scan may spend on matches it keeps, per outer value: a constant plus a multiple of
# the value's length. Past it the rest of that value is left to the passes that already ran, as on
# main, so no input makes the scan quadratic.
_NESTED_BASE, _NESTED_PER_CHAR = 2000, 8


def _sub_assign(text, assign, nested=False):
    """Like _ASSIGN.sub, with `assign` returning None to keep a match or the replacement. With
    `nested`, a kept match (its name is not secret) is looked into: its value is scanned once, left
    to right, for an assignment, which is judged on its own name ("config: DB_PASSWORD=x",
    "https://h/p?access_token=x"). It reads the whole text, so a glued tail past the outer value is
    seen. The scan never goes back. A nested name that is not secret costs its own name. A nested
    match is first read through a window of _NESTED_CAP characters; one that scrubs is read whole
    once and the scan continues after it (it makes progress). Reading that does not make progress
    (a kept match, a weak name or a quoted value read whole) is charged to a budget of
    _NESTED_BASE + _NESTED_PER_CHAR per character of the outer value; when it is spent, the scan of
    that value stops."""
    out, cur, pos = [], 0, 0
    while True:
        m = _ASSIGN.search(text, pos)
        if not m:
            break
        r = assign(m)
        if r is not None:
            out.append(text[cur:m.start()])
            out.append(r)
            cur = pos = m.end()
            continue
        span_end, scan = m.end(), m.end(1)
        budget = _NESTED_BASE + _NESTED_PER_CHAR * (span_end - scan)
        while nested and budget > 0:
            nm = _next_name(text, scan, span_end)
            if not nm:
                break
            start, name, scan = nm
            if text.startswith(SECRET, scan) or not is_secret_name(name):
                continue
            cap = scan + _NESTED_CAP
            inner = _ASSIGN.match(text, start, cap)
            r = assign(inner) if inner else None
            long_value = (inner is None or inner.end() >= cap) and cap < len(text)
            if r is None and long_value and (inner is None or _only_weak_name(name)):
                inner = _ASSIGN.match(text, start)  # a value longer than the window
                r = assign(inner) if inner else None
                budget -= max(span_end, inner.end() if inner else 0) - start
            elif r is not None and long_value:
                inner = _ASSIGN.match(text, start)
                r = assign(inner)
            elif r is None:
                budget -= (inner.end() if inner else cap) - start
            if r is None:
                continue
            out.append(text[cur:start])
            out.append(r)
            cur = scan = inner.end()
            span_end = max(span_end, cur)
        pos = span_end
    out.append(text[cur:])
    return "".join(out)


def _scrub_once(text, env_values, use_entropy, hits, use_prose=True):
    mark = _mark_for(text)
    text = _scrub_env(text, env_values, hits)

    for kind, pattern, repl in _TOKENS:
        text, n = pattern.subn(repl, text)
        if n:
            hits.add(kind)

    def assign(m):
        name, value = m.group(3), m.group(4)
        bare = value[1:-1] if value[:1] in "\"'" and len(value) >= 2 else value
        quote = value[0] if value[:1] in "\"'" and len(value) >= 2 else ""
        end = m.end() if quote else _tail_end(m.string, m.end())
        if bare and not bare.strip("$[](){}"):
            end = m.end()  # a head of structural marks only ("[[", "$") takes no tail
        if (not is_secret_name(name) or len(bare) + end - m.end() < 4 or bare.startswith(SECRET)
                or _is_var_ref(value)):
            return None
        if bare.lower() == "bearer" and _BEARER_TAIL.match(m.string, m.end()):
            return None  # "Authorization: Bearer <token>": the word stays, the token is judged
        if _only_weak_name(name) and _weak_value_ok(_last_word(name), bare):
            return None
        if ":" in m.group(1) and _LOCATION.match(m.string[m.end(1):]):
            return None
        hits.add("secret assignment")
        return m.group(1) + quote + SECRET + (mark if end > m.end() else "") + quote
    text = _sub_assign(text, assign)  # nested assignments wait until the passes below have run

    def prose(m):
        value = m.group("value")
        bare = value[1:-1] if value[:1] in "\"'" and len(value) >= 2 else value
        after_separator = m.string[m.end("sep"):]
        if bare.startswith(SECRET) or _LOCATION.match(after_separator) or _is_var_ref(value):
            return m.group(0)
        if m.group("sep").strip().lower() in ("is", "was") and value[:1] not in "\"'" and \
                value.rstrip(".,;:!?").lower() in _STATE_WORDS:
            return m.group(0)
        keyword = (m.group("long") or m.group("short") or "").lower()
        if keyword in ("pin", "passcode") and _weak_value_ok(keyword, bare):
            return m.group(0)
        hits.add("secret in prose")
        quote = value[0] if value[:1] in "\"'" and len(value) >= 2 else ""
        tail = mark if not quote and _tail_end(m.string, m.end()) > m.end() else ""
        return m.group(0)[:m.start("value") - m.start(0)] + quote + SECRET + tail + quote
    if use_prose:
        text = _PROSE.sub(prose, text)

    if use_prose:
        def flag(m):
            value = m.group("value")
            bare = value[1:-1] if value[:1] in "\"'" and len(value) >= 2 else value
            if not bare or _FLAG_NOT_VALUE.match(bare):
                return m.group(0)
            # One closing mark of the sentence around a placeholder: "--token TOKEN." or
            # "(--token TOKEN)". Only an all-caps word or a short number is exempt that way, and
            # never "!" or "?": "--password Sunflower!" and "--pass 123!" are values.
            if bare[-1] in ".,;:)" and _FLAG_PLACEHOLDER.match(bare[:-1]):
                return m.group(0)
            hits.add("secret in a flag")
            quote = value[0] if value[:1] in "\"'" and len(value) >= 2 else ""
            end = m.end() if quote else _tail_end(m.string, m.end())
            tail = mark if end > m.end() else ""
            return m.group(0)[:m.start("value") - m.start(0)] + quote + SECRET + tail + quote
        text = _FLAG_SECRET.sub(flag, text)
        text = _MYSQL_P.sub(flag, text)

    if use_entropy:
        def ent(m):
            before = text[m.start() - 1] if m.start() else ""
            a = m.start()
            while a and text[a - 1] not in _PATH_STOP:
                a -= 1
            after = text[m.end()] if m.end() < len(text) else ""
            out, found = _entropic_run(m.group(0), before, text[a:m.start()], after)
            if found:
                hits.add("high-entropy string")
            return out
        text = _ENTROPIC.sub(ent, text)
        text, found = _scrub_password_tokens(text)
        if found:
            hits.add("password-like string")
    # A value hidden behind another name, after every pass main has: the prose, flag and entropy
    # passes see the text as main gives it them, so a keyword value keeps the extent they gave it
    # and nothing they replaced is split by a nested [secret]. This pass only adds.
    text = _sub_assign(text, assign, nested=True)
    return _eat_tails(text, mark)


def scrub(text, env_values=(), max_len=None, use_entropy=True, use_prose=True):
    """Return (clean_text, hits). Scrub, then truncate, then scrub again."""
    if text is None:
        return text, []
    if not isinstance(text, str):
        text = str(text)
    hits = set()
    text = _scrub_once(text, env_values, use_entropy, hits, use_prose)
    if max_len is not None and len(text) > max_len:
        text = text[:max_len]
        text = _scrub_once(text, env_values, use_entropy, hits, use_prose)
    return text, sorted(hits)
