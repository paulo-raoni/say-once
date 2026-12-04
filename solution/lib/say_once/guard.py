"""Guard (PreToolUse): the store has one writer, and no secret goes into instruction files."""

import os
import re

from say_once import secrets

STORE_DIR = ".say-once"
FILE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
TEXT_TOOLS = ("Write", "Edit", "MultiEdit")
INSTRUCTION_NAMES = ("CLAUDE.md", "CLAUDE.local.md")

STORE_REFUSAL = ("say-once: rules change only through `say-once` (add, forget), never by editing "
                 ".say-once/ directly.")

_NAMES_INSTRUCTIONS = re.compile(r"CLAUDE\.md|CLAUDE\.local\.md|\.claude/rules")
_STORE_REF = r"""['"]?[^\s'"|;&]*\.say-once(?:/|['"\s]|$)"""
_REDIRECT_INTO_STORE = re.compile(r">>?\|?\s*" + _STORE_REF)
_SEGMENT_SPLIT = re.compile(r"&&|\|\||[|;&\n]")
_SED_INPLACE = re.compile(r"(?:^|\s)(?:-[A-Za-z]*i\S*|--in-place\S*)(?=\s|$)")
_STORE_IN_TEXT = re.compile(r"\.say-once(?:/|\s|['\"]|$)")
_STORE_TOOLS = {"cp", "mv", "ln", "rm", "dd", "install", "rsync", "cd", "pushd"}
_SCRIPT_TOOLS = re.compile(r"^(?:python[0-9.]*|node|nodejs|perl|ruby)$")
_SCRIPT_FLAG = re.compile(r"(?:^|\s)-[A-Za-z]*[ce](?=\s|$|['\"])")
_PREFIX_WORDS = {"sudo", "env", "command", "exec", "nohup", "time", "nice"}

# A secret source written into an instruction file: a .env file, or a shell expansion.
_ENV_FILE = re.compile(r"(?:^|[\s/'\"=<])\.env(?:rc|\.[A-Za-z0-9_.-]+)?(?=$|[\s'\";|&)>])")
_ENV_SAMPLE = re.compile(r"\.env\.(?:example|sample|template)\b")
_EXPANSION = re.compile(r"\$(?:\{[A-Za-z_][A-Za-z0-9_]*[^}]*\}|[A-Za-z_][A-Za-z0-9_]*)")
_INSTRUCTION = r"""['"]?[^\s'"|;&<>]*(?:CLAUDE\.md|CLAUDE\.local\.md|\.claude/rules/[^\s'"|;&<>]*)"""
_WRITE_INSTRUCTION = re.compile(
    r">>?\|?\s*" + _INSTRUCTION + r"|\btee\b[^|;&]*" + _INSTRUCTION
    + r"|\b(?:cp|mv|install|rsync|dd|ln)\b[^|;&]*" + _INSTRUCTION
    + r"|\bsed\b[^|;&]*\s-[A-Za-z]*i[^|;&]*" + _INSTRUCTION)
_QUOTED_HEREDOC = re.compile(r"<<-?\s*(['\"])(\w+)\1[^\n]*\n(.*?)(?:\n\2\s*(?:\n|$)|$)", re.S)
_ANY_HEREDOC = re.compile(r"<<-?\s*(['\"]?)(\w+)\1[^\n]*\n(.*?)(?:\n\2\s*(?:\n|$)|$)", re.S)
_QUOTED_PROSE = re.compile(r"\"[^\"]*\s[^\"]*\"|'[^']*\s[^']*'")
# Ids that the entropy step would take for keys: commit hashes and UUIDs.
_IDS = re.compile(r"\b(?:[0-9a-f]{7,40}|[0-9a-fA-F]{8}(?:-[0-9a-fA-F]{4}){3}-[0-9a-fA-F]{12})\b")


def _parts(path):
    return [p for p in re.split(r"[\\/]+", path or "") if p]


def _in_store(path):
    return STORE_DIR in _parts(path)


def _is_instructions(path):
    parts = _parts(path)
    if not parts:
        return False
    if parts[-1] in INSTRUCTION_NAMES:
        return True
    for i in range(len(parts) - 1):
        if parts[i] == ".claude" and parts[i + 1] == "rules":
            return True
    return False


def _new_texts(tool_input):
    texts = [tool_input.get("content"), tool_input.get("new_string")]
    for edit in tool_input.get("edits") or []:
        if isinstance(edit, dict):
            texts.append(edit.get("new_string"))
    return [t for t in texts if isinstance(t, str) and t]


def _secret_kinds(texts, root, use_entropy):
    env_values = secrets.load_env_values(root)
    kinds = set()
    for text in texts:
        _, hits = secrets.scrub(text, env_values, use_entropy=use_entropy)
        kinds.update(hits)
    return sorted(kinds)


def _secret_refusal(kinds, where):
    return ("say-once: this would put a secret (%s) into %s. Leave the value out and write where "
            "it lives instead (for example: \"the token is in .env as API_TOKEN\")."
            % (", ".join(kinds), where))


def _command_words(segment):
    """The words of one command segment, without leading VAR=value and wrappers like sudo."""
    words = segment.split()
    while words and (re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0])
                     or os.path.basename(words[0]) in _PREFIX_WORDS):
        words = words[1:]
    return words


def bash_writes_store(command):
    """True when a Bash command could write, move or delete anything under .say-once/."""
    if _REDIRECT_INTO_STORE.search(command):
        return True
    for segment in _SEGMENT_SPLIT.split(command):
        if not _STORE_IN_TEXT.search(segment):
            continue
        words = _command_words(segment)
        if not words:
            continue
        first = os.path.basename(words[0])
        names = [os.path.basename(w) for w in words]
        if first in _STORE_TOOLS or "tee" in names:
            return True
        if "sed" in names and _SED_INPLACE.search(segment):
            return True
        if _SCRIPT_TOOLS.match(first) and _SCRIPT_FLAG.search(segment):
            return True
    return False


def bash_writes_secret_source(command):
    """True when a command writing an instruction file reads a .env file or expands a variable."""
    if not _WRITE_INSTRUCTION.search(command):
        return False
    # A .env named as a file, not inside heredoc text or a quoted sentence.
    as_file = _QUOTED_PROSE.sub("''", _ANY_HEREDOC.sub("", command))
    if _ENV_FILE.search(_ENV_SAMPLE.sub("", as_file)):
        return True
    # Text in a quoted heredoc or in single quotes is not expanded by the shell.
    unexpanded = _QUOTED_HEREDOC.sub("", command)
    unexpanded = re.sub(r"'[^']*'", "''", unexpanded)
    return bool(_EXPANSION.search(unexpanded))


def on_PreToolUse(payload, ctx):
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    if not isinstance(tool_input, dict):
        return None
    if tool in FILE_TOOLS:
        path = tool_input.get("file_path") or tool_input.get("notebook_path") or ""
        if not isinstance(path, str):
            return None
        if _in_store(path):
            return {"deny": STORE_REFUSAL}
        if tool in TEXT_TOOLS and _is_instructions(path):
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
        if _NAMES_INSTRUCTIONS.search(command):
            if bash_writes_secret_source(command):
                return {"deny": "say-once: this command would copy a .env file or expand a "
                                "variable into an instruction file, which may put a secret "
                                "there. Write the text out instead, and say where a secret "
                                "lives rather than its value."}
            kinds = _secret_kinds([_IDS.sub("ID", command)], ctx.root, use_entropy=True)
            if kinds:
                return {"deny": _secret_refusal(kinds, "an instruction file")}
    return None
