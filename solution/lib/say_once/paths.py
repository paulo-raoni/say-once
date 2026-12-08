"""Paths from Claude Code, in the one form say-once stores and compares (S8 W4).

A hook payload, `cwd` and `CLAUDE_PROJECT_DIR` come in the host's own form: on Windows a drive
letter and backslashes (`C:\\proj\\src\\a.py`, or `c:/proj/src/a.py`). Rule files keep `/`
separators and paths relative to the project root, so a rule written on one system matches on the
other. This module imports nothing from say-once, so every module can use it. Each function takes
`flavour`, `os.path` unless a test passes `ntpath` or `posixpath`, so the Windows rules are tested
on any system. On macOS and Linux nothing here changes what a caller computed before.

Case: on Windows only, the root and the drive letter are compared through `ntpath.normcase`
(NTFS keeps case but does not tell `C:\\Proj` from `c:\\proj`). The part after the root keeps the
case it came with, glob matching on it stays case-sensitive, and nothing is probed per folder.
"""

import ntpath
import os
import re


def _clean(path):
    path = path.replace("\\", "/")
    while path.startswith("./"):
        path = path[2:]
    return re.sub(r"/{2,}", "/", path)


_DRIVE = re.compile(r"[A-Za-z]:[\\/]")


def to_rule_form(path, flavour=None):
    """A path as say-once stores it in a rule file: `/` separators. Only on Windows is a
    backslash a separator; on macOS and Linux it is a file-name character and the path is
    returned as it came. `flavour` is `os.path` unless a test passes `ntpath` or `posixpath`."""
    flavour = flavour or os.path
    if flavour is ntpath and isinstance(path, str):
        return path.replace("\\", "/")
    return path


def is_absolute(path, flavour=None):
    """Whether Claude Code's `path` names a place by itself. On macOS and Linux: it starts with
    `/`. On Windows: a drive letter and a separator (`C:\\x`, `c:/x`), or any leading separator
    (a UNC path, or a path rooted on the current drive). `/c/x` (Git Bash form) is not turned into
    `C:/x` (W5)."""
    flavour = flavour or os.path
    if not isinstance(path, str):
        return False
    if flavour is ntpath:
        return path[:1] in ("/", "\\") or bool(_DRIVE.match(path))
    return path.startswith("/")


_GIT_BASH_DRIVE = re.compile(r"^/([A-Za-z])(?=/|$)")


def from_bash(word, flavour=None):
    """A path word of a Bash command in the form the rest of say-once reads (W5). Git Bash writes
    drive C as `/c/Users/me`; on Windows that word becomes `C:/Users/me`, the letter upper case.
    Only the ntpath flavour and only a one-letter first folder are mapped: `/cygdrive/c`, `/mnt/c`,
    `//server/share`, `/tmp` and `/usr` come back as they came and stay outside the root, which only
    fails closed (no rule shown). Call it on Bash words only: a `file_path` from Read, Write or Edit
    is already native, and `/c/x` there names `C:\\c\\x`. On macOS and Linux it returns its input."""
    flavour = flavour or os.path
    if flavour is not ntpath or not isinstance(word, str):
        return word
    m = _GIT_BASH_DRIVE.match(word)
    if not m:
        return word
    return m.group(1).upper() + ":" + word[2:] if len(word) > 2 else m.group(1).upper() + ":/"


_DRIVE_LETTER = re.compile(r"^([a-z])(?=:)")


def data_root(root, flavour=None):
    """The root as its data-folder digest is computed (W5): on Windows the drive letter in upper
    case, so `c:\\proj` and `C:\\proj` share one data folder (`os.path.abspath` already turns
    `C:/proj` into `C:\\proj`). Backslashes and the case of every folder stay as they are. On
    macOS and Linux the root comes back as it came."""
    flavour = flavour or os.path
    if flavour is not ntpath or not isinstance(root, str):
        return root
    return _DRIVE_LETTER.sub(lambda m: m.group(1).upper(), root)


def _bases(root, flavour=None):
    flavour = flavour or os.path
    out = []
    for base in (root, flavour.realpath(root)):
        base = _clean(base).rstrip("/") or "/"
        if base not in out:
            out.append(base)
    return out


def _relpath_posix(path, root, cwd):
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


def _relpath_nt(path, root, cwd):
    # One rule for case: on Windows the root and the drive letter are compared through normcase
    # (NTFS keeps case but does not tell C:\Proj from c:\proj); the part after the root keeps the
    # case it came with, and glob matching on it stays case-sensitive. A compare that cannot be
    # made safely (a name whose lower case has another length) counts as outside.
    path = _clean(ntpath.expanduser(path))
    if not is_absolute(path, ntpath):
        path = _clean(cwd or root).rstrip("/") + "/" + path
    bases = _bases(root, ntpath)
    for form in (ntpath.normpath(path), ntpath.realpath(path)):
        form = form.replace("\\", "/")
        folded = ntpath.normcase(form).replace("\\", "/")
        if len(folded) != len(form):
            continue
        for base in bases:
            fbase = ntpath.normcase(base).replace("\\", "/")
            if len(fbase) != len(base):
                continue
            if folded == fbase:
                return ""
            if folded.startswith(fbase.rstrip("/") + "/"):
                return form[len(base.rstrip("/")) + 1:]
    return None


def relpath_of(path, root, cwd=None, flavour=None):
    """`path` relative to the root, with `/` separators, or None when it lies outside.

    The one place where a path from Claude Code (a hook payload, `cwd`) becomes the form say-once
    compares. On macOS and Linux nothing changes. `flavour` is `os.path` unless a test passes
    `ntpath`, so the Windows rules can be checked on any system."""
    if not isinstance(path, str) or not path:
        return None
    flavour = flavour or os.path
    if flavour is ntpath:
        return _relpath_nt(path, root, cwd)
    return _relpath_posix(path, root, cwd)


# ---------------------------------------------------------------- the command Claude is told to run
# Every word sits in a tuple and is joined where used: secrets.own_text collects string constants,
# and this block adds none, so what the scrubber treats as the plugin's own text does not grow.
_SUBS = ("add", "why", "list", "check", "tidy", "strike", "forget", "block", "supersede", "unblock")
_RUN_PREFIX = (("`",), ("To", "retire:", ""))
_PROGRAM = ("say", "once")
_ROOT_ENV = ("CLAUDE", "PLUGIN", "ROOT")
_BIN = ("b", "in")
_QUOTE = ('"',)
_RE = ("(", "|", ")", "\\b")


def plugin_root(from_file=True):
    """The plugin's folder as an absolute path: CLAUDE_PLUGIN_ROOT, which a hook has; else, for
    the command line (where Bash has no such variable), where this file sits (lib/say_once/ under
    the plugin folder). A hook passes from_file=False: with no variable it gets None."""
    root = os.environ.get(chr(95).join(_ROOT_ENV))
    if root and os.path.isabs(root):
        return root
    if not from_file:
        return None
    return os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def own_commands(text, *args, cli=False):
    """`text`, say-once's own instruction sentence, with each say-once command it tells Claude to
    run (`say-once add`, ...) spelled with the plugin's absolute path, in double quotes, as the
    skill runs it. Call it on the sentence template only, before any rule field is put in: a
    rule's own text, why, quote or by, the CLAUDE.md block and anything the person said are never
    passed through it. With `args`, the sentence is a `%` template and they are put in after the
    path is. A hook knows the plugin folder from CLAUDE_PLUGIN_ROOT and, without it, leaves the
    text as it is; the command line (`cli=True`) has no such variable and uses where this file
    sits. Prose that only names the tool is left as it is."""
    name = chr(45).join(_PROGRAM)
    if not isinstance(text, str):
        return text
    if name in text:
        text = _spell(text, name, bool(args), cli)
    return text % args if args else text


def _spell(text, name, template, cli):
    root = plugin_root(cli)
    quote = _QUOTE[0]
    if root is None or quote in root:
        return text
    where = os.path.join(root, _BIN[0] + _BIN[1], name)
    program = quote + (where.replace("%", "%%") if template else where) + quote
    prefixes = [chr(32).join(p) if len(p) > 1 else p[0] for p in _RUN_PREFIX]
    open_, bar, close, edge = _RE
    pattern = re.compile(open_ + bar.join(re.escape(p) for p in prefixes) + close
                         + re.escape(name) + chr(32) + open_ + bar.join(_SUBS) + close + edge)
    return pattern.sub(lambda m: m.group(1) + program + chr(32) + m.group(2), text)
