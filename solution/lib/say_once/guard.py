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


def bash_writes_store(command):
    if _REDIRECT_INTO_STORE.search(command):
        return True
    for segment in _SEGMENT_SPLIT.split(command):
        words = segment.split()
        if not words or not _STORE_IN_TEXT.search(segment):
            continue
        names = [os.path.basename(w) for w in words]
        if "tee" in names:
            return True
        if "sed" in names and _SED_INPLACE.search(segment):
            return True
    return False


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
            kinds = _secret_kinds([command], ctx.root, use_entropy=False)
            if kinds:
                return {"deny": _secret_refusal(kinds, "an instruction file")}
    return None
