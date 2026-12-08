"""say-once dispatcher: `say-once hook <Event>` for hooks, `say-once <sub> ...` for the CLI.

Hooks fail open: a module that raises, or is missing, is skipped with one stderr line (module
name and exception type only); an error in the dispatcher itself means exit 0 and empty stdout.
Stdout carries only the hook JSON. No stderr line ever holds hook input or a value.
"""

from __future__ import annotations

import datetime
import hashlib
import importlib
import json
import os
import re
import shlex
import stat
import sys

from say_once import cli, paths, secrets, state  # noqa: F401  (cli: its strings stay loaded in every process)

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

MODULES = ("guard", "expire", "remember", "scope", "failures", "enforce", "allow", "tidy", "store", "backstop")
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse",
          "PostToolUseFailure", "Stop")
_ALLOW = ("al", "low")  # a tuple: secrets.own_text reads string constants, not these words
CONTEXT_MAX = 8000
REASON_MAX = 4000
_UUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


class Ctx(object):
    """What every handler and command gets: project root, data dir, session id, now (UTC)."""

    def __init__(self, root, data_dir, session_id, now):
        self.root = root
        self.data_dir = data_dir
        # Where the store keeps the path digests: the data folder in a hook, and in the command
        # only the folder the hook named (SAY_ONCE_DATA) after it was checked; else None.
        self.paths_dir = data_dir
        self.session_id = session_id
        self.now = now


def err(module: str, exc: BaseException) -> None:
    sys.stderr.write("say-once: %s: %s\n" % (module, type(exc).__name__))


def project_root(start: Optional[str] = None) -> str:
    """The one project-root function: walk up to the first folder holding .say-once/ or .git."""
    if start is None:
        start = (os.environ.get("CLAUDE_PROJECT_DIR") or os.environ.get("SAY_ONCE_PROJECT")
                 or os.getcwd())
    start = os.path.abspath(start)
    folder = start
    while True:
        if os.path.isdir(os.path.join(folder, ".say-once")):
            return folder
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return start
        folder = parent


def _cli_data_dir(root, digest):
    """The hook's data folder for this project, as the SessionStart hook left it in SAY_ONCE_DATA
    (through CLAUDE_ENV_FILE), or None. Used only when SAY_ONCE_PROJECT is exactly this project's
    root and the folder's last part is the hook's digest of that root; anything else (a stale file,
    another project, a made-up value) gives no folder, so nothing is recorded. The command only
    ever writes digests of values it was given; reading this variable trusts nothing by itself.
    The folder must already exist, be a real directory (not a link), be owned by the current user
    and have no group or other permission bits; the digest file in it, if any, must be a regular
    file with the same owner and mode rule. The command never creates the folder. Where owner and
    mode cannot be checked (Windows) there is no folder. A process running as the same user can
    still forge a folder that passes; this guards against a lookalike made by anyone else."""
    if os.name == "nt" or not hasattr(os, "getuid"):
        return None
    data = os.environ.get("SAY_ONCE_DATA")
    if not data or not os.path.isabs(data) or os.environ.get("SAY_ONCE_PROJECT") != root:
        return None
    if os.path.basename(os.path.normpath(data)) != digest:
        return None
    data = os.path.normpath(data)
    try:
        st = os.lstat(data)
        if not stat.S_ISDIR(st.st_mode) or st.st_uid != os.getuid() or st.st_mode & 0o077:
            return None
        try:
            fst = os.lstat(os.path.join(data, "rulepaths.json"))
        except FileNotFoundError:
            return data
        if not stat.S_ISREG(fst.st_mode) or fst.st_uid != os.getuid() or fst.st_mode & 0o077:
            return None
    except OSError:
        return None
    return data


def build_ctx(hook: bool, payload: Optional[dict[str, Any]] = None) -> Ctx:
    root = project_root()
    data_dir = None
    digest = hashlib.sha256(paths.data_root(root).encode("utf-8", "surrogateescape")).hexdigest()[:16]
    if hook and os.environ.get("CLAUDE_PLUGIN_DATA"):
        data_dir = os.path.join(os.environ["CLAUDE_PLUGIN_DATA"], digest)
    paths_dir = data_dir if hook else _cli_data_dir(root, digest)
    if hook:
        sid = (payload or {}).get("session_id")
    else:
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not isinstance(sid, str) or not _UUID.match(sid):
        sid = "unknown"
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    ctx = Ctx(root, data_dir, sid, now)
    ctx.paths_dir = paths_dir
    return ctx


def _load(name):
    return importlib.import_module("say_once." + name)


def _modules():
    for name in MODULES:
        try:
            mod = _load(name)
        except Exception as e:  # a module that is missing or fails to import is skipped, loudly
            err(name, e)
            continue
        yield name, mod


def _cap(text, limit):
    if len(text) <= limit:
        return text
    return text[:limit - 20].rstrip() + "\n[say-once: cut]"


def build_output(event: str, answers: list[Any], root: Optional[str] = None) -> Optional[dict[str, Any]]:
    """Merge module answers into the event's hook JSON, or return None for no output.

    Every answer string is scrubbed here, with the .env values of `root` (when given), before
    the strings are joined and cut. So every line a hook outputs passes the scrubber, whatever
    module wrote it.
    """
    env_values = []
    if root:
        has_text = any(isinstance(a, dict) and any(isinstance(a.get(k), str) and a[k].strip()
                                                   for k in ("context", "deny", "block", "last"))
                       for a in answers)
        if has_text:
            env_values = secrets.output_env_values(root)

    def text_of(ans, key):
        value = ans.get(key)
        if not isinstance(value, str) or not value.strip():
            return None
        # An answer with "fields_scrubbed" holds rule fields the module already scrubbed one by
        # one. Reading the composed line as prose would take "(why: ..." as part of a secret
        # phrase in the rule's text, so only that rule is skipped; every other check applies.
        prose = not ans.get("fields_scrubbed")
        return paths.full_path_commands(secrets.scrub(value.strip(), env_values, use_prose=prose)[0], from_file=False)

    contexts, denies, blocks, tails, allows = [], [], [], [], []
    for ans in answers:
        if not isinstance(ans, dict):
            continue
        tail = text_of(ans, "last") if event == "SessionStart" else None
        if tail:
            tails.append(tail)
        context = text_of(ans, "context")
        if context:
            contexts.append(context)
        deny = text_of(ans, "deny") if event == "PreToolUse" else None
        if deny:
            denies.append(deny)
        allow = ans.get("".join(_ALLOW)) if event == "PreToolUse" else None
        if isinstance(allow, str) and allow.strip():
            allows.append(allow.strip())
        block = text_of(ans, "block") if event == "Stop" else None
        if block:
            blocks.append(block)
    if event == "Stop":
        if not blocks:
            return None
        return {"decision": "block", "reason": _cap("\n".join(blocks), REASON_MAX)}
    if tails:
        # A tail goes after every other context and keeps only the lines that fit in what is left
        # under the cap, so it can never push out another module's output.
        room = CONTEXT_MAX - len("\n\n".join(contexts)) - 2
        kept = []
        for line in "\n".join(tails).split("\n"):
            room -= len(line) + 1
            if room < 0:
                break
            kept.append(line)
        if len(kept) > 1:
            contexts.append("\n".join(kept))
    # An allow stands only when nothing else was said about the call: any deny, or any context,
    # drops it, so the call goes through normal permission handling.
    if allows and not denies and not contexts:
        return {"hookSpecificOutput": {"hookEventName": event, "permissionDecision": "".join(_ALLOW),
                                       "permissionDecisionReason": _cap(allows[0], REASON_MAX)}}
    if not contexts and not denies:
        return None
    out = {"hookEventName": event}
    if denies:
        out["permissionDecision"] = "deny"
        out["permissionDecisionReason"] = _cap("\n".join(denies), REASON_MAX)
    if contexts:
        out["additionalContext"] = _cap("\n\n".join(contexts), CONTEXT_MAX)
    return {"hookSpecificOutput": out}


def _append_env_file(ctx):
    path = os.environ.get("CLAUDE_ENV_FILE")
    if not path:
        return
    with open(path, "a", encoding="utf-8") as f:
        f.write("export SAY_ONCE_PROJECT=%s\n" % shlex.quote(ctx.root))
        if ctx.data_dir:
            f.write("export SAY_ONCE_DATA=%s\n" % shlex.quote(ctx.data_dir))


def dispatch(event: str, raw: str) -> str:
    """Run every module's on_<event>; return the hook JSON text, or '' for none."""
    if event not in EVENTS:
        return ""
    payload = json.loads(raw) if raw.strip() else {}
    if not isinstance(payload, dict):
        return ""
    secrets.clear_env_cache()
    ctx = build_ctx(True, payload)
    secrets.set_project_root(ctx.root)
    try:
        return _dispatch(event, payload, ctx)
    finally:
        secrets.set_project_root(None)


def _dispatch(event, payload, ctx):
    if event == "SessionStart":
        try:
            _append_env_file(ctx)
        except Exception as e:
            err("env-file", e)
        try:
            state.prune(ctx)
        except Exception as e:
            err("state", e)
    answers = []
    for name, mod in _modules():
        handler = getattr(mod, "on_" + event, None)
        if handler is None:
            continue
        try:
            answers.append(handler(payload, ctx))
        except Exception as e:
            err(name, e)
    out = build_output(event, answers, ctx.root)
    return json.dumps(out, ensure_ascii=True) if out else ""


def run_hook(event: str, stdin: Any = None) -> int:
    try:
        raw = (stdin or sys.stdin).read()
        out = dispatch(event, raw)
    except BaseException as e:  # fail open: never block the session on our own bug
        err("dispatcher", e)
        return 0
    if out:
        sys.stdout.write(out + "\n")
        sys.stdout.flush()
    return 0


def _usage():
    names = []
    for _, mod in _modules():
        names += sorted(getattr(mod, "COMMANDS", {}) or {})
    return "usage: say-once <command> [options]\ncommands: %s\n" % ", ".join(names)


def run_cli(argv: list[str]) -> int:
    if not argv or argv[0] in ("-h", "--help", "help"):
        sys.stdout.write(_usage())
        return 0
    sub = argv[0]
    for name, mod in _modules():
        commands = getattr(mod, "COMMANDS", None) or {}
        if sub in commands:
            secrets.clear_env_cache()
            ctx = build_ctx(False)
            secrets.set_project_root(ctx.root)
            try:
                return commands[sub](argv[1:], ctx) or 0
            except SystemExit:
                raise
            except Exception as e:
                err(name, e)
                return 1
            finally:
                secrets.set_project_root(None)
    sys.stderr.write("say-once: unknown command (see say-once --help)\n")
    return 2


def _utf8():
    for stream in (sys.stdout, sys.stderr):
        try:
            stream.reconfigure(encoding="utf-8", errors="replace")
        except (AttributeError, ValueError):
            pass


def run(argv: list[str]) -> int:
    _utf8()
    if argv[:1] == ["hook"]:
        return run_hook(argv[1] if len(argv) > 1 else "")
    return run_cli(argv)
