"""A rule that keeps being broken becomes a block, and only the person lifts it.

CLI (from Claude's Bash): strike, unblock.
Hooks:
- UserPromptSubmit: clears the per-turn keys, records which ids the person named and which ids
  the person asked to lift, and answers a broken-again cue ("you did it again") with a line on
  `say-once strike`.
- PreToolUse: denies a call that breaks a rule in `block` mode, every time, and denies Claude's
  own attempt to lift a block (unblock, forget, supersede, add --supersedes) unless the person's
  prompt this turn asked for it.
- PostToolUse and PostToolUseFailure: a call that ran and broke a rule in `remind` mode, while
  that rule was in Claude's context, is a strike; the second strike turns the rule into a block.

Only rule ids go into the session state. Every outgoing line is scrubbed again, so a rule file
edited by hand is never echoed raw. Without a data dir (no state) this module denies nothing and
counts nothing.
"""

import os
import re
import shlex
import subprocess

from say_once import remember, scope, secrets, state
from say_once import store as store_mod
from say_once.main import Parser

STRUCK = "struck"          # ids struck automatically this turn
ANNOUNCED = "announced"    # ids whose block was announced this session
UNBLOCK_OK = "unblock_ok"  # ids the person asked to lift this turn
NAMED = "named"            # ids the person's prompt named this turn

STRIKES_TO_BLOCK = 2
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
LIFT_VERBS = ("unblock", "forget", "supersede")
_LIFT_WORDS = re.compile(r"\b(?:unblock|lift|forget|retire|supersede|replace)", re.I)
_ID_IN_TEXT = re.compile(r"\br\d{8}-[0-9a-f]{6}\b")
_CLI_NAMES = ("say-once", "say_once_run.py")
_SHELL_TAIL = re.compile(r"[&;<>|)`].*\Z", re.S)

# What a person says when a rule keeps being broken: "you did it again", "I told you",
# "how many times", "every time". A prompt that matches gets a line telling Claude to strike
# the rule it seems to be about.
_CUES = re.compile(
    r"\b(?:did|doing|done) (?:it|that|this) again\b|\byou\b(?:\W+\w+){0,6}?\W+again\b"
    r"|\bi told you\b|\bi already (?:said|told)\b|\bhow many times\b|\bnot again\b"
    r"|\bkeeps? (?:getting|being) (?:broken|ignored|edited|changed)\b"
    r"|\b(?:was|were|got|is|are) (?:broken|ignored|edited|changed) again\b"
    r"|\b(?:has|have|needs?) to stop\b|\bkeeps? happening\b|\bagain and again\b"
    r"|\bevery time\b", re.I)
_STOP = frozenset((
    "the", "and", "for", "are", "but", "not", "you", "your", "with", "this", "that", "these",
    "those", "from", "into", "onto", "was", "were", "has", "have", "had", "its", "it's", "our",
    "out", "all", "any", "can", "did", "does", "doing", "done", "don't", "never", "always",
    "again", "told", "said", "already", "how", "many", "times", "what", "when", "where", "why",
    "who", "will", "would", "should", "could", "must", "use", "using", "only", "then", "than",
    "there", "here", "they", "them", "one", "two", "too", "very", "just", "also", "please",
    "because", "file", "files", "make", "change", "edit",
))

BLOCK_LINE = ("say-once: blocked by rule %s: %s. Only the person can lift this: they type "
              "`/say-once:unblock %s`.")
NO_ID_REFUSAL = ("say-once: only the person can lift a block. This command names no rule id "
                 "say-once can read, so it is refused. The person lifts a block by typing "
                 "`/say-once:unblock <id>`.")
LIFT_REFUSAL = ("say-once: only the person can lift a block. Rule %s is blocked: %s. The "
                "person lifts it by typing `/say-once:unblock %s`.")


# ---------------------------------------------------------------- helpers

def _env(ctx):
    return secrets.load_env_values(ctx.root)


def _scrubbed(ctx, text):
    clean, _ = secrets.scrub(text, _env(ctx))
    return clean


def _answer(ctx, contexts, denies):
    out = {}
    if contexts:
        out["context"] = _scrubbed(ctx, "\n".join(contexts))
    if denies:
        out["deny"] = _scrubbed(ctx, "\n".join(denies))
    return out or None


def _store(ctx):
    return store_mod.Store(ctx.root, now=ctx.now)


def _rules(ctx):
    return [r for r in _store(ctx).list("active") if scope._applies(r, ctx)]


def _has_state(ctx):
    return bool(getattr(ctx, "data_dir", None))


def _check_text(rule):
    check = rule["check"] or {}
    return check.get("prefix") or check.get("glob") or ""


def _content_words(text):
    words = re.findall(r"[a-z][a-z0-9_'-]{2,}", (text or "").lower())
    return {w for w in words if w not in _STOP}


# ---------------------------------------------------------------- the say-once CLI in a command

def _cli_name(word):
    return os.path.basename(word.lstrip("$(`").rstrip(")`;")) in _CLI_NAMES


def cli_calls(command, depth=0):
    """The argument lists of every `say-once` call in a Bash command.

    Segments are split as `remember.is_save_command` splits them. The CLI is matched by
    basename anywhere in a segment (`say-once`, `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`,
    `python3 .../say_once_run.py`), so wrappers such as `env` or `$(...)` do not hide it, and a
    quoted word holding a command (`bash -c "..."`) is searched too.
    """
    out = []
    if not isinstance(command, str) or depth > 3:
        return out
    for segment in remember._split_segments(command):
        try:
            words = shlex.split(segment)
        except ValueError:
            words = segment.split()
        for i, word in enumerate(words):
            if _cli_name(word):
                out.append([w.rstrip(")`") for w in words[i + 1:]])
            elif depth < 3 and re.search(r"\s", word):
                out += cli_calls(word, depth + 1)
    return out


def _shell_word(word):
    """A word without a glued redirect, `&`, `;`, `|` or `)`: `r…-abc123>/dev/null` -> the id."""
    return _SHELL_TAIL.sub("", word)


def lift_targets(command):
    """(verb, id) for each lift a Bash command would run through the CLI: unblock, forget,
    supersede, add --supersedes. The id is None when no literal id can be read (`$I`, xargs)."""
    out = []
    for args in cli_calls(command):
        args = [_shell_word(w) for w in args]
        if not args:
            continue
        verb, rest = args[0], args[1:]
        if verb in LIFT_VERBS:
            found = [w for w in rest if store_mod.ID_RE.match(w)]
            operands = [w for w in rest if w and not w.startswith("-")]
            if not operands or not store_mod.ID_RE.match(operands[0]):
                out.append((verb, None))
        elif verb == "add":
            found = []
            for i, w in enumerate(rest):
                if w == "--supersedes":
                    found.append(rest[i + 1] if i + 1 < len(rest) else "")
                elif w.startswith("--supersedes="):
                    found.append(w.split("=", 1)[1])
            if any(not store_mod.ID_RE.match(w) for w in found):
                out.append((verb, None))
            found = [w for w in found if store_mod.ID_RE.match(w)]
        else:
            continue
        out += [(verb, rid) for rid in found]
    return out


# ---------------------------------------------------------------- an automatic check

# A rule that forbids changing a path itself ("never edit generated/", "leave x alone", "frozen")
# gets its first path glob as `check`, so strikes are counted without Claude choosing to strike.
# A rule about how to write code inside a path ("never use console.log") gets none, and no rule
# gets a command check: `npm run lint` is a prefix of the correct `npm run lint -- --fix=false`.
class _Lazy(object):
    """A regex compiled on first use: most hook processes never derive a check."""

    def __init__(self, pattern, flags=0):
        self._args, self._re = (pattern, flags), None

    def __getattr__(self, name):
        if self._re is None:
            self._re = re.compile(*self._args)
        return getattr(self._re, name)


_CHANGE = (r"(?:hand[- ]?)?(?:edit|edits|editing|touch|modify|modifying|change|changing|write\s+to|"
           r"overwrite|alter)")
_FORBID = _Lazy(
    r"\b(?:never|don'?t|do\s+not|must\s+not|should\s+not|shouldn'?t|can'?t|cannot|no)\s+"
    r"(?:\w+\s+)?" + _CHANGE + r"\b(?P<rest>[^.!?\n]*)", re.I)
_LEAVE = _Lazy(r"\bleave\b(?:[^.!?\n]|\.(?=\S)){0,80}?\balone\b", re.I)
_FROZEN = _Lazy(r"\b(?:frozen|read-only|readonly|immutable)\b", re.I)
# "generated" counts only when the path itself is what is generated: "generated/ is generated".
_GENERATED = _Lazy(r"^\W*(?:the\s+)?(?P<who>[\w./-]+?)/?\s+(?:is|are)\s+(?:all\s+)?generated\b",
                        re.I)
# Texts that allow the change in some way ("without a migration"): no automatic check.
_CONDITIONAL = _Lazy(r"\b(?:without|unless|except|before|after|if)\b", re.I)
_FILLER = frozenset((
    "any", "the", "all", "these", "those", "applied", "old", "files", "file",
    "anything", "in", "under", "inside", "of", "to", "at", "hand-written", "any", "every",
    "folder", "directory", "dir"))
_ENDS = frozenset(("by", "directly", "manually", "unless", "until", "because", "since", "as",
                   "it", "them", "here", "there", "and", "or", "but", "while", "when", "if"))


def _static_names(glob):
    """The literal folder and file names of a glob: `web/legacy/**` -> web, legacy."""
    return {w.lower() for w in re.split(r"[/\\]", glob) if w and not re.search(r"[*?\[{]", w)}


def _names_the_path(rest, globs):
    """True when the words after the verb are the path itself (or a bare end of the clause)."""
    names = set()
    for glob in globs:
        names |= _static_names(glob)
    words = rest.replace("`", " ").split()
    for word in words[:6]:
        bare = word.strip(",;:()\"'").lower()
        if not bare:
            continue
        if bare in _FILLER:
            continue
        if bare in _ENDS:
            return True
        if "/" in bare or bare in names or bare.rstrip("/") in names \
                or re.search(r"\.\w{1,5}$", bare):
            return True
        return False
    return True


def derive_check(rule):
    """The `check` a new rule gets without a strike, or None."""
    paths = (rule.get("scope") or {}).get("paths") or []
    if not paths or rule.get("check"):
        return None
    text = " ".join(rule.get("text", "").split())
    forbids = False
    names = set()
    for glob in paths:
        names |= _static_names(glob)
    gen = _GENERATED.search(text)
    generated = bool(gen) and (gen.group("who").lower().strip("/") in names
                               or "/" in gen.group("who"))
    if _CONDITIONAL.search(text) and not _LEAVE.search(text):
        return None
    for m in _FORBID.finditer(text):
        if _names_the_path(m.group("rest"), paths):
            forbids = True
    if not forbids:
        forbids = bool(_LEAVE.search(text) or _FROZEN.search(text) or generated)
    if not forbids:
        return None
    # `tool: "Edit"` marks a derived check; a person's `strike` rewrites it to "Write".
    return {"tool": "Edit", "glob": paths[0]}


# ---------------------------------------------------------------- what breaks a rule

def _segments(command, root, cwd):
    """[(words, redirect targets, cwd)] per Bash segment, following `cd`.

    Segments come from scope.split_segments (splitter 4 of 5), so enforce and scope agree on
    what a command writes. cli_calls below uses remember's splitter (3 of 5) instead, because
    it only looks for the `say-once` word."""
    out = []
    for tokens in scope.split_segments(command):
        words, targets = scope._split_redirects(scope.strip_assignments(tokens))
        if words and words[0] in ("cd", "pushd") and not targets:
            if len(words) > 1 and words[1] != "-":
                cwd = os.path.normpath(os.path.join(cwd, os.path.expanduser(words[1])))
            continue
        if words or targets:
            out.append((words, targets, cwd))
    return out


def _operands(words):
    return [w for w in words[1:] if w and not w.startswith("-")]


def _written_paths(words, targets):
    """Paths one segment surely writes: redirects and the known writers."""
    paths = list(targets)
    if not words:
        return paths
    cmd = os.path.basename(words[0])
    if cmd in ("tee", "rm", "touch", "truncate"):
        paths += _operands(words)
    elif cmd in ("sed", "perl"):
        if any(w.startswith("-i") or w.startswith("--in-place") or
               (w.startswith("-") and not w.startswith("--") and "i" in w[1:])
               for w in words[1:]):
            paths += _operands(words)
    elif cmd in ("cp", "mv"):
        for i, w in enumerate(words):
            if w in ("-t", "--target-directory") and i + 1 < len(words):
                paths.append(words[i + 1])
            elif w.startswith("--target-directory="):
                paths.append(w.split("=", 1)[1])
        ops = _operands(words)
        if len(ops) >= 2:
            paths.append(ops[-1])
    return paths


def _git_out(root, *args):
    try:
        out = subprocess.run(["git", "-C", root] + list(args), stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=3, check=False)
    except (OSError, subprocess.SubprocessError):
        return None
    return out.stdout.decode("utf-8", "replace") if out.returncode == 0 else None


def _untracked(root, rel):
    """True only when git lists `rel` as untracked and not ignored, in a repository that has a
    commit. No git, no commits, an ignored file or any other trouble: False, so nothing changes."""
    if not rel or _git_out(root, "rev-parse", "--verify", "--quiet", "HEAD") is None:
        return False
    listed = _git_out(root, "ls-files", "--others", "--exclude-standard", "--", rel)
    return bool(listed and listed.strip())


def _in_glob(glob, path, root, cwd, derived=False):
    """A path inside the glob. For a derived check (`tool` "Edit") a file git does not track, such
    as the one `npm run migrate:new` just made, is not a break."""
    rel = scope.relpath_of(path, root, cwd)
    if rel is None or not scope.in_scope(glob, rel, root):
        return False
    return not (derived and _untracked(root, rel))


def breaks(rule, tool, tool_input, root, cwd):
    """"sure" when the call breaks the rule's check, "maybe" when a Bash command only touches its
    glob in some other way, else None. A segment that runs the say-once CLI is never a break."""
    check = rule.get("check")
    if not check or not isinstance(tool_input, dict):
        return None
    glob, prefix = check.get("glob"), check.get("prefix")
    derived = check.get("tool") == "Edit"
    if tool in WRITE_TOOLS:
        if not glob:
            return None
        path = tool_input.get("notebook_path" if tool == "NotebookEdit" else "file_path")
        return "sure" if isinstance(path, str) and _in_glob(glob, path, root, cwd, derived) \
            else None
    if tool != "Bash" or not isinstance(tool_input.get("command"), str):
        return None
    command = tool_input["command"]
    found = None
    for words, targets, seg_cwd in _segments(command, root, cwd):
        if words and _cli_name(words[0]):
            # The CLI's own words are exempt; where it writes its output is not.
            words = []
        if prefix and scope.prefix_matches(prefix, words):
            return "sure"
        if glob and any(_in_glob(glob, p, root, seg_cwd, derived)
                        for p in _written_paths(words, targets)):
            return "sure"
    if glob:
        for kind, rels, words in scope.bash_touches(command, root, cwd):
            if kind == "write" and not (words and _cli_name(words[0])) and \
                    any(scope.in_scope(glob, r, root) for r in rels):
                found = "maybe"
    return found


def _call(payload, ctx):
    tool = payload.get("tool_name")
    tool_input = payload.get("tool_input")
    cwd = payload.get("cwd") if isinstance(payload.get("cwd"), str) else ctx.root
    return tool, tool_input, cwd


def _in_context(ctx, rule):
    return (store_mod.is_global(rule) or scope.was_shown(ctx, rule["id"])
            or state.has_item(ctx, NAMED, rule["id"]))


# ---------------------------------------------------------------- hooks

def on_UserPromptSubmit(payload, ctx):
    try:
        if not _has_state(ctx):
            return None
        for key in (STRUCK, UNBLOCK_OK, NAMED):
            state.reset(ctx, key)
        prompt = payload.get("prompt")
        if not isinstance(prompt, str) or not prompt:
            return None
        rules = _rules(ctx)
        known = {r["id"] for r in _store(ctx).list()}
        ids = [i for i in _ID_IN_TEXT.findall(prompt) if i in known]
        if ids and _LIFT_WORDS.search(prompt):
            for rid in ids:
                state.add_item(ctx, UNBLOCK_OK, rid)
        words = _content_words(prompt)
        for rule in rules:
            if rule["id"] in ids or len(words & _content_words(rule["text"])) >= 2:
                state.add_item(ctx, NAMED, rule["id"])
        if not _CUES.search(prompt.replace("’", "'")):
            return None
        return _answer(ctx, [_cue_line(rules, words, ids)], [])
    except Exception:
        return None


def _cue_line(rules, words, ids):
    scored = []
    for rule in rules:
        overlap = len(words & _content_words(rule["text"])) + (10 if rule["id"] in ids else 0)
        if overlap:
            scored.append((overlap, rule["said_at"], rule))
    if scored:
        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
        picks = [t[2] for t in scored[:3]]
    else:
        picks = sorted([r for r in rules if store_mod.is_global(r)],
                       key=lambda r: r["said_at"], reverse=True)[:3]
    line = ("say-once: if this is about a saved rule being broken, strike the existing rule with "
            "`say-once strike <id> --command \"<command prefix>\"` or `--path \"<glob>\"` (what "
            "broke it) and `--why \"<what happened>\"`. If the person reports it broken more "
            "than once, strike once per reported break, up to two. Never supersede it with a new "
            "rule, never write a CLAUDE.md line for it, and do not add a second copy.")
    if picks:
        line += " Candidates: " + "; ".join(
            "%s (%s)" % (r["id"], " ".join(r["text"].split())) for r in picks) + "."
    line += (" If the rule exists only as a line written by hand in CLAUDE.md, outside the "
             "say-once block: save it first with `say-once add … --by person`, then strike it.")
    return line


def on_PreToolUse(payload, ctx):
    try:
        if not _has_state(ctx):
            return None
        tool, tool_input, cwd = _call(payload, ctx)
        if not isinstance(tool_input, dict):
            return None
        rules = _rules(ctx)
        by_id = {r["id"]: r for r in rules}
        contexts, denies = [], []
        if tool == "Bash" and isinstance(tool_input.get("command"), str):
            seen = set()
            any_blocked = any(r["mode"] == "block" for r in rules)
            person_asked = bool(state.get(ctx, UNBLOCK_OK))
            for verb, rid in lift_targets(tool_input["command"]):
                if rid is None:
                    if (verb == "unblock" or any_blocked) and not person_asked \
                            and None not in seen:
                        seen.add(None)
                        denies.append(NO_ID_REFUSAL)
                    continue
                rule = by_id.get(rid)
                needs_person = verb == "unblock" or (rule is not None and rule["mode"] == "block")
                if rid in seen or not needs_person or state.has_item(ctx, UNBLOCK_OK, rid):
                    continue
                seen.add(rid)
                what = scope._body(rule) if rule else "no active rule with that id"
                denies.append(LIFT_REFUSAL % (rid, what, rid))
        for rule in rules:
            if rule["mode"] != "block":
                continue
            hit = breaks(rule, tool, tool_input, ctx.root, cwd)
            if hit == "sure":
                denies.append(BLOCK_LINE % (rule["id"], _block_body(rule), rule["id"]))
            elif hit == "maybe":
                contexts.append("say-once: this command touches `%s`, which rule %s blocks: %s. "
                                "A write there will be refused."
                                % (_check_text(rule), rule["id"], scope._body(rule)))
        if denies and contexts:
            denies, contexts = denies + contexts, []
        return _answer(ctx, contexts, denies)
    except Exception:
        return None


def _block_body(rule):
    return "%s; it blocks `%s`" % (scope._body(rule), _check_text(rule))


def _count(payload, ctx):
    if not _has_state(ctx):
        return None
    tool, tool_input, cwd = _call(payload, ctx)
    if not isinstance(tool_input, dict):
        return None
    store = _store(ctx)
    lines = []
    for rule in _rules(ctx):
        if rule["mode"] != "remind" or not rule["check"]:
            continue
        if breaks(rule, tool, tool_input, ctx.root, cwd) != "sure":
            continue
        rid = rule["id"]
        if not _in_context(ctx, rule) or state.has_item(ctx, STRUCK, rid):
            continue
        state.add_item(ctx, STRUCK, rid)
        if not state.has_item(ctx, STRUCK, rid):
            continue  # the once-per-turn cap cannot hold: count nothing
        strikes = rule["strikes"] + 1
        changes = {"strikes": strikes}
        if strikes >= STRIKES_TO_BLOCK:
            changes["mode"] = "block"
        store.update(rid, changes)
        line = ("say-once: this breaks rule %s (%s), strike %d of %d."
                % (rid, " ".join(rule["text"].split()), min(strikes, STRIKES_TO_BLOCK),
                   STRIKES_TO_BLOCK))
        if strikes >= STRIKES_TO_BLOCK and not state.has_item(ctx, ANNOUNCED, rid):
            state.add_item(ctx, ANNOUNCED, rid)
            line += (" The rule is now a block: the next call that breaks it is refused, and "
                     "only the person can lift it with `/say-once:unblock %s`." % rid)
        lines.append(line)
    return _answer(ctx, lines, [])


def on_PostToolUse(payload, ctx):
    try:
        return _count(payload, ctx)
    except Exception:
        return None


def on_PostToolUseFailure(payload, ctx):
    try:
        return _count(payload, ctx)
    except Exception:
        return None


# ---------------------------------------------------------------- CLI

def _holds_secret(value, env):
    clean, _ = secrets.scrub(value, env)
    return clean != value


def cmd_strike(argv, ctx):
    p = Parser(prog="say-once strike", allow_abbrev=False,
               description="Record that a saved rule was broken, and what breaks it. "
                           "The second strike turns the rule into a block.")
    p.add_argument("id", help="the rule id")
    what = p.add_mutually_exclusive_group()
    what.add_argument("--command", help="literal command prefix that breaks the rule")
    what.add_argument("--path", help="glob of the files a write to breaks the rule")
    p.add_argument("--why", default="", help="what happened")
    a = p.parse_args(argv)
    if not store_mod.ID_RE.match(a.id):
        return remember.fail("strike takes a rule id, r<YYYYMMDD>-<6 hex>")
    store = _store(ctx)
    rule = store.get(a.id)
    if rule is None or rule["status"] != "active":
        return remember.fail("no active rule with that id in this project")
    value = a.command if a.command is not None else a.path
    if value is None or not value.strip():
        return remember.fail("this rule names no command or path to block: pass --command or --path")
    env = store.env_values
    if _holds_secret(value, env):
        return remember.fail("a check cannot hold a secret")
    if a.why and _holds_secret(a.why, env):
        return remember.fail("the why of a strike cannot hold a secret")
    if a.command is not None:
        check = {"tool": "Bash", "prefix": value.strip()}
    else:
        check = {"tool": "Write", "glob": value.strip()}
    was_block = rule["mode"] == "block"
    strikes = rule["strikes"] + 1
    reason = "strike %d" % strikes + (": " + " ".join(a.why.split()) if a.why.strip() else "")
    changes = {"check": check, "strikes": strikes, "status_reason": reason}
    if strikes >= STRIKES_TO_BLOCK:
        changes["mode"] = "block"
    try:
        store.update(a.id, changes)
    except store_mod.RuleError as e:
        return remember.fail(str(e))
    shown = min(strikes, STRIKES_TO_BLOCK)
    remember.say(ctx, "struck %s: strike %d of %d." % (a.id, shown, STRIKES_TO_BLOCK))
    if was_block:
        remember.say(ctx, "Rule %s was already blocked; it stays blocked." % a.id)
    elif strikes >= STRIKES_TO_BLOCK:
        remember.say(ctx, "Rule %s is now a block: a call that breaks it is refused, every time. Only the "
             "person can lift it, by typing `/say-once:unblock %s`." % (a.id, a.id))
    else:
        remember.say(ctx, "One more strike and a call that breaks it is refused.")
    return 0


def cmd_unblock(argv, ctx):
    p = Parser(prog="say-once unblock", allow_abbrev=False,
               description="Lift a block: the rule goes back to a reminder, strikes 0. "
                           "Only the person asks for this.")
    p.add_argument("id", help="the rule id")
    p.add_argument("--why", default="", help="the person's reason")
    a = p.parse_args(argv)
    if not store_mod.ID_RE.match(a.id):
        return remember.fail("unblock takes a rule id, r<YYYYMMDD>-<6 hex>")
    store = _store(ctx)
    rule = store.get(a.id)
    if rule is None or rule["status"] != "active":
        return remember.fail("no active rule with that id in this project")
    reason = "unblocked by the person" + (": " + " ".join(a.why.split()) if a.why.strip() else "")
    try:
        store.update(a.id, {"mode": "remind", "strikes": 0, "status_reason": reason})
    except store_mod.RuleError as e:
        return remember.fail(str(e))
    if rule["mode"] == "block":
        remember.say(ctx, "unblocked %s: it is a reminder again, with 0 strikes." % a.id)
    else:
        remember.say(ctx, "%s was not blocked; its strikes are back to 0." % a.id)
    return 0


COMMANDS = {"strike": cmd_strike, "unblock": cmd_unblock}
