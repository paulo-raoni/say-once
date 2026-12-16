"""Auto-allow: a Bash call that is exactly one say-once add, list, why, check or tidy.

Answers {"allow": reason} and nothing else; the dispatcher turns it into an allow only when no
module denied and nothing else was said about the call. Anything this module does not recognise
gets no answer at all: normal permission handling goes on. It never denies.
Stdlib only. The names are tuples of words, so the scrubber's own-text set does not grow.
"""

import os
import shlex

_SUBS = (("a", "dd"), ("l", "ist"), ("w", "hy"), ("c", "heck"), ("t", "idy"), ("d", "ismiss"))
_PROGRAM = ("say", "once")
_KEY = ("al", "low")
_REASON = ("say-once", "own", "command", "that", "only", "reads", "or", "saves", "a", "rule")
# Unquoted, a word holds only these characters: no operator, expansion, glob, brace or tilde.
_PLAIN = frozenset("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789_./:=,@%+-")
_GAPS = (" ", "\t")
_NO_CHARS = ("\x00", "\r", "$", "`")
_ROOT_VAR = ("CLAUDE", "PLUGIN", "ROOT")
_BIN = ("b", "in")
_SANDBOX_KEY = ("dangerously", "DisableSandbox")
_STEM = ("su", "per")


def _name(parts):
    return "".join(parts)


def _quoting_is_inert(command):
    """True when every character outside quotes is plain or a blank, and no quoted part holds a
    `$`, a backtick or (in double quotes) a backslash. A quote left open is False."""
    quote = None
    for ch in command:
        if ch in _NO_CHARS:
            return False
        if quote is None:
            if ch in "'\"":
                quote = ch
            elif ch not in _PLAIN and ch not in _GAPS:
                return False
        elif ch == quote:
            quote = None
        elif ch == "\\" and quote == '"':
            return False
    return quote is None


def _program():
    """The plugin's own entry point by its full path, or None. The bare name is not accepted:
    it is found through PATH, where a folder Claude can write to could come first."""
    root = os.environ.get(chr(95).join(_ROOT_VAR))
    if not root or not os.path.isabs(root):
        return None
    return os.path.join(root, "".join(_BIN), "-".join(_PROGRAM))


def is_own_harmless_call(payload):
    if not isinstance(payload, dict) or payload.get("tool_name") != "Bash":
        return False
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict) or tool_input.get("".join(_SANDBOX_KEY)):
        return False
    command = tool_input.get("command")
    if not isinstance(command, str) or "".join(_STEM) in command.lower():
        return False
    if not _quoting_is_inert(command):
        return False
    try:
        words = shlex.split(command, posix=True)
    except ValueError:
        return False
    if len(words) < 2 or _program() is None or words[0] != _program():
        return False
    # The shell takes quotes out, so `--s"upersedes"` is the word `--supersedes` to the program
    # while the raw text above never holds it: the same test again on the words it will see.
    if any("".join(_STEM) in word.lower() for word in words):
        return False
    return words[1] in tuple(_name(s) for s in _SUBS)


def on_PreToolUse(payload, ctx):
    if is_own_harmless_call(payload):
        return {"".join(_KEY): " ".join(_REASON)}
    return None
