"""The helpers several hook modules used to copy, in one place (S8 4b).

This module imports nothing from say-once at the top, so `secrets` can take SKIP_DIRS from it
without a cycle. The helpers import `secrets` and `store` when they run, and look the Store class
up on the store module at that time, so a test that patches `store.Store` still reaches them.
"""

import copy

# The folders the project walks skip: the .env walk (secrets) and the instruction-file walk
# (backstop) both bind this one set. expire.SKIP_DIRS and enforce._SCAN_SKIP stay their own, see
# the comments there.
SKIP_DIRS = {".git", "node_modules", ".say-once", ".venv", "venv", ".tox", "dist", "build",
             "target", "vendor", "__pycache__", ".worktrees"}


# ---------------------------------------------------------------- who said it

def who(rule):
    """The short form of who said a rule: the person's name, else "the person", else "Claude".
    A Claude rule is "Claude" whatever name it carries. (remember, failures)"""
    if rule["said_by"] == "person":
        return rule["said_by_name"] or "the person"
    return "Claude"


def who_labeled(rule):
    """The long form: "the person (Ana)", "the person", "Claude (X)" or "Claude". (scope, and
    enforce through scope.body)"""
    name = " (%s)" % rule["said_by_name"] if rule["said_by_name"] else ""
    return ("the person" if rule["said_by"] == "person" else "Claude") + name


# ---------------------------------------------------------------- scrubbing and answers

def scrubbed(ctx, text):
    """`text` with the project's .env values and every secret shape taken out, prose pass on.
    (enforce, failures)"""
    from say_once import secrets
    clean, _ = secrets.scrub(text, secrets.load_env_values(ctx.root))
    return clean


def scrubbed_fields(ctx, text):
    """The same without the prose pass, for a line whose fields were scrubbed one by one: the
    scrubber would read "(why: ..." as part of the rule's text. (scope, and enforce's answers
    that say fields_scrubbed)"""
    from say_once import secrets
    clean, _ = secrets.scrub(text, secrets.load_env_values(ctx.root), use_prose=False)
    return clean


def answer(ctx, contexts, denies, fields_scrubbed=False):
    """The hook answer for scope and enforce. With `fields_scrubbed`, every rule field in the
    lines was scrubbed one by one already, so the joined lines are scrubbed without the prose
    pass, and the answer says so."""
    clean = scrubbed_fields if fields_scrubbed else scrubbed
    out = {}
    if contexts:
        out["context"] = clean(ctx, "\n".join(contexts))
    if denies:
        out["deny"] = clean(ctx, "\n".join(denies))
    if out and fields_scrubbed:
        out["fields_scrubbed"] = True
    return out or None


def answer_lines(lines):
    """expire's answer: the lines it already scrubbed, empty ones dropped, as one context."""
    lines = [ln for ln in lines if ln]
    return {"context": "\n".join(lines)} if lines else None


# ---------------------------------------------------------------- the store, and its rule list

def store(ctx):
    """A Store for the project whose `list` reads the rule list through the per-dispatch cache."""
    from say_once import store as store_mod
    st = store_mod.Store(ctx.root, now=ctx.now)
    st.list = lambda status=None: rules(ctx, status, st.root)
    return st


def rules(ctx, status=None, root=None):
    """The rules, as `Store.list(status)` gives them, read from disk once per dispatch.

    The whole list is read once and kept on `ctx`, so it goes when the dispatch's ctx does; any
    write through any Store (store.writes() moves) drops it. Every call returns a fresh deep copy,
    so a caller that changes a rule cannot change what the next caller reads.
    """
    from say_once import store as store_mod
    root = ctx.root if root is None else root
    held = getattr(ctx, "_say_once_rules", None)
    if not isinstance(held, dict):
        held = {}
        ctx._say_once_rules = held
    gen = store_mod.writes()
    entry = held.get(root)
    if entry is None or entry[0] != gen:
        # a plain Store: its `list` is the one that reads the files
        entry = (gen, store_mod.Store(root, now=ctx.now).list(None))
        held[root] = entry
    return [copy.deepcopy(r) for r in entry[1] if status is None or r["status"] == status]
