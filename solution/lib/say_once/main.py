"""say-once dispatcher: `say-once hook <Event>` for hooks, `say-once <sub> ...` for the CLI.

Hooks fail open: a module that raises is skipped with one stderr line (module name and
exception type only); an error in the dispatcher itself means exit 0 and empty stdout.
Stdout carries only the hook JSON. No stderr line ever holds hook input or a value.
"""

import argparse
import datetime
import hashlib
import importlib
import json
import os
import re
import shlex
import sys

from say_once import secrets, state

MODULES = ("guard", "expire", "remember", "scope", "failures", "enforce", "tidy", "store", "backstop")
EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse",
          "PostToolUseFailure", "Stop")
CONTEXT_MAX = 8000
REASON_MAX = 4000
_UUID = re.compile(
    r"^[0-9a-fA-F]{8}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{4}-[0-9a-fA-F]{12}$")


class Ctx(object):
    """What every handler and command gets: project root, data dir, session id, now (UTC)."""

    def __init__(self, root, data_dir, session_id, now):
        self.root = root
        self.data_dir = data_dir
        self.session_id = session_id
        self.now = now


class Parser(argparse.ArgumentParser):
    """An ArgumentParser that never echoes a rejected value: it names the option only."""

    def error(self, message):
        m = re.match(r"argument ([^:]+):", message)
        if m:
            what = "a bad value for %s" % m.group(1).split("/")[0]
        elif message.startswith("unrecognized arguments"):
            what = "an unknown option or extra argument"
        elif message.startswith("the following arguments are required"):
            # Only option names follow; argparse never puts a value here.
            names = [w.strip(",") for w in message.split(":", 1)[1].split()]
            what = "missing " + ", ".join(n for n in names if re.match(r"^-{0,2}[A-Za-z_-]+$", n))
        else:
            what = "invalid arguments"
        sys.stderr.write("%s: %s (see %s --help)\n" % (self.prog, what, self.prog))
        raise SystemExit(2)


def err(module, exc):
    sys.stderr.write("say-once: %s: %s\n" % (module, type(exc).__name__))


def project_root(start=None):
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


def build_ctx(hook, payload=None):
    root = project_root()
    data_dir = None
    if hook and os.environ.get("CLAUDE_PLUGIN_DATA"):
        digest = hashlib.sha256(root.encode("utf-8", "surrogateescape")).hexdigest()[:16]
        data_dir = os.path.join(os.environ["CLAUDE_PLUGIN_DATA"], digest)
    if hook:
        sid = (payload or {}).get("session_id")
    else:
        sid = os.environ.get("CLAUDE_CODE_SESSION_ID")
    if not isinstance(sid, str) or not _UUID.match(sid):
        sid = "unknown"
    now = datetime.datetime.now(datetime.timezone.utc).replace(microsecond=0)
    return Ctx(root, data_dir, sid, now)


def _load(name):
    try:
        return importlib.import_module("say_once." + name)
    except ModuleNotFoundError as e:
        if e.name == "say_once." + name:
            return None
        raise


def _modules():
    for name in MODULES:
        try:
            mod = _load(name)
        except Exception as e:  # a module that fails to import is skipped, not fatal
            err(name, e)
            continue
        if mod is not None:
            yield name, mod


def _cap(text, limit):
    if len(text) <= limit:
        return text
    return text[:limit - 20].rstrip() + "\n[say-once: cut]"


def build_output(event, answers, root=None):
    """Merge module answers into the event's hook JSON, or return None for no output.

    Every answer string is scrubbed here, with the .env values of `root` (when given), before
    the strings are joined and cut. So every line a hook outputs passes the scrubber, whatever
    module wrote it.
    """
    env_values = []
    if root:
        has_text = any(isinstance(a, dict) and any(isinstance(a.get(k), str) and a[k].strip()
                                                   for k in ("context", "deny", "block"))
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
        return secrets.scrub(value.strip(), env_values, use_prose=prose)[0]

    contexts, denies, blocks = [], [], []
    for ans in answers:
        if not isinstance(ans, dict):
            continue
        context = text_of(ans, "context")
        if context:
            contexts.append(context)
        deny = text_of(ans, "deny") if event == "PreToolUse" else None
        if deny:
            denies.append(deny)
        block = text_of(ans, "block") if event == "Stop" else None
        if block:
            blocks.append(block)
    if event == "Stop":
        if not blocks:
            return None
        return {"decision": "block", "reason": _cap("\n".join(blocks), REASON_MAX)}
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


def dispatch(event, raw):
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


def run_hook(event, stdin=None):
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


def run_cli(argv):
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


def run(argv):
    _utf8()
    if argv[:1] == ["hook"]:
        return run_hook(argv[1] if len(argv) > 1 else "")
    return run_cli(argv)
