"""Keep the instructions clean.

CLI: `say-once tidy` (a read-only report for Claude) and `say-once supersede <old> --by <new>`.
Hooks: PostToolUse after a `say-once add` checks the new rule against the others and against
the hand-written lines of CLAUDE.md; Stop asks once to settle a possible contradiction.

The script never decides that two rules contradict: it points out pairs for Claude to judge.
Every quoted text (rule text, CLAUDE.md line) is scrubbed again before it goes out. Only rule
ids go into the session state. Hooks fail open: any error means no output.
"""

from __future__ import annotations

import os
import re

from say_once import common, paths, remember, secrets, state, usage
from say_once import store as store_mod
from say_once.cli import Parser

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

PENDING = "tidy_pending"
REPORT_MAX = 40
HAND_MAX = 5
NEAR = 0.6
QUOTE_LEN = 100

STOP_WORDS = frozenset((
    "a", "an", "the", "to", "of", "in", "on", "at", "for", "with", "by", "and", "or", "but", "as",
    "is", "are", "be", "been", "was", "were", "it", "its", "this", "that", "these", "those", "we",
    "us", "our", "you", "your", "i", "me", "my", "they", "them", "their", "should", "must",
    "always", "please", "from", "now", "so", "if", "then", "than", "also", "just", "only", "any",
    "all", "each", "every", "there", "into", "do", "does", "did", "will", "can", "let's", "lets",
    "because", "since", "when", "which", "who", "what", "via", "instead",
))
NEGATIONS = frozenset(("not", "never", "no", "dont", "cannot", "nothing", "none"))
ALTERNATIVES = remember.TOOL_GROUPS  # one list: `add` reads it to check a --command scope
_NOT_A_TOOL_AFTER_MAKE = frozenset((
    "sure", "it", "a", "an", "the", "them", "this", "that", "these", "those", "certain", "sense",
    "no", "any", "your", "our", "my", "one", "things", "changes", "use",
))
_TOKEN = re.compile(r"[a-z0-9][a-z0-9_'./+-]*")
_SAVED = re.compile(r"(?m)^saved (r\d{8}-[0-9a-f]{6})\s*$")
_LIST_MARK = re.compile(r"^\s*(?:[-*+]|\d+[.)]|>)\s+")


# ---------------------------------------------------------------- text analysis

def tokens(text):
    """Lowercase word tokens; every negation becomes "not"."""
    out = []
    for tok in _TOKEN.findall((text or "").lower().replace("’", "'")):
        tok = tok.rstrip(".'/-+")
        if not tok:
            continue
        if tok.endswith("n't") or tok in NEGATIONS:
            tok = "not"
        out.append(tok)
    return out


class Text(object):
    """What the checks need from one text: content words, negation, the tools it names."""

    def __init__(self, text, fails=()):
        toks = tokens(text)
        for prefix in fails:  # a command known not to work is a negated mention
            toks += ["not"] + tokens(prefix)
        self.content = [t for t in toks if t not in STOP_WORDS and t != "not"]
        self.words = frozenset(self.content)
        self.negated = "not" in toks
        self.norm = " ".join(self.content)
        self.named = _named(toks)


def _named(toks):
    """For each alternatives group, the one member the text names without negating, or None."""
    found = [set() for _ in ALTERNATIVES]
    i = 0
    while i < len(toks):
        hit, size = None, 1
        for g, group in enumerate(ALTERNATIVES):
            for member in group:
                parts = member.split()
                if toks[i:i + len(parts)] == parts and len(parts) >= size:
                    if member == "make" and toks[i + 1:i + 2] and \
                            toks[i + 1] in _NOT_A_TOOL_AFTER_MAKE:
                        continue
                    if hit is None or len(parts) > size:
                        hit, size = (g, member), len(parts)
        if hit is not None:
            if "not" not in toks[max(0, i - 3):i]:
                found[hit[0]].add(hit[1])
            i += size
        else:
            i += 1
    return tuple(next(iter(s)) if len(s) == 1 else None for s in found)


def _jaccard(a, b):
    if not a or not b:
        return 0.0
    return len(a & b) / float(len(a | b))


def same(a, b):
    """'exact', 'near' or None. Negations must agree for either."""
    if a.negated != b.negated or not a.content or not b.content:
        return None
    if a.norm == b.norm:
        return "exact"
    if _jaccard(a.words, b.words) >= NEAR:
        return "near"
    return None


def contradicts(a, b):
    """True when two texts name different tools of one group, or one negates shared words."""
    for x, y in zip(a.named, b.named):
        if x is not None and y is not None and x != y:
            return True
    return len(a.words & b.words) >= 2 and a.negated != b.negated


def _rule_text(rule):
    return Text(rule["text"], rule.get("fails") or ())


def _scope_key(rule):
    s = rule["scope"]
    return (tuple(sorted({store_mod.scope_path_key(x) for x in s["paths"]})),
            tuple(sorted(s["commands"])),
            tuple(sorted(k.lower() for k in s["keywords"])))


def _order(a, b):
    return (a, b) if (a["said_at"], a["id"]) <= (b["said_at"], b["id"]) else (b, a)


def compare(r1, r2):
    """'exact', 'near', 'contradiction' or None for two active rules of the same scope."""
    if _scope_key(r1) != _scope_key(r2):
        return None
    t1, t2 = _rule_text(r1), _rule_text(r2)
    kind = same(t1, t2)
    if kind == "exact":
        return kind
    if contradicts(t1, t2):
        return "contradiction"
    return kind


def instruction_lines(text):
    """(line number, text) for the lines of a CLAUDE.md-style file a person wrote as instructions:
    not the say-once managed block, not fenced code, not blank, heading or `<!--` lines. The list
    mark is stripped. A byte order mark that opens the text is not part of line 1."""
    if text.startswith("\ufeff"):
        text = text[1:]
    out, fence, block = [], None, False
    for n, line in enumerate(text.splitlines(), 1):
        stripped = line.strip()
        if block:
            if store_mod.BLOCK_END in stripped:
                block = False
            continue
        if fence is not None:
            if stripped.startswith(fence):
                fence = None
            continue
        if stripped.startswith(store_mod.BLOCK_START):
            block = store_mod.BLOCK_END not in stripped
            continue
        if stripped.startswith("```") or stripped.startswith("~~~"):
            fence = stripped[:3]
            continue
        if not stripped or stripped.startswith("#") or stripped.startswith("<!--"):
            continue
        out.append((n, _LIST_MARK.sub("", stripped)))
    return out


def hand_lines(root):
    """(line number, text) for the hand-written lines of CLAUDE.md worth comparing."""
    try:
        with open(os.path.join(root, "CLAUDE.md"), encoding="utf-8", errors="replace") as f:
            text = f.read()
    except OSError:
        return []
    return [(n, line) for n, line in instruction_lines(text) if len(Text(line).content) >= 3]


def compare_line(rule, text):
    """'repeat', 'contradiction' or None for a rule against a hand-written CLAUDE.md line."""
    t_rule, t_line = _rule_text(rule), Text(text)
    if _scoped_by_name(rule) and _shares_command(rule, text):
        return "contradiction"
    if same(t_rule, t_line):
        return "repeat"
    if contradicts(t_rule, t_line) and (store_mod.is_global(rule) or _names_line(rule, text)):
        return "contradiction"
    return None


def _scoped_by_name(rule):
    scope = rule.get("scope") or {}
    return bool(scope.get("commands") or scope.get("keywords"))


def _members(toks):
    """{group index: (members present, members rejected)} for the ALTERNATIVES members present in
    toks as whole words. A member is rejected when "not" or "instead of" comes just before it."""
    found = {}
    for g, group in enumerate(ALTERNATIVES):
        for member in group:
            parts = member.split()
            n = len(parts)
            for i in range(len(toks) - n + 1):
                if toks[i:i + n] != parts:
                    continue
                if member == "make" and toks[i + 1:i + 2] and toks[i + 1] in _NOT_A_TOOL_AFTER_MAKE:
                    continue
                present, rejected = found.setdefault(g, (set(), set()))
                present.add(member)
                if "not" in toks[max(0, i - 3):i] or toks[max(0, i - 2):i] == ["instead", "of"]:
                    rejected.add(member)
    return found


def _shares_command(rule, text):
    """True when the rule's text rejects a tool ("use pnpm, not npm", "pnpm instead of npm") and
    the line names that tool without rejecting it, while the rule's text chooses another tool of
    the group: "Use npm for installs." against either. A line that agrees with the rule, or that
    rejects the same tool, is not flagged."""
    mine, theirs = _members(tokens(rule["text"])), _members(tokens(text))
    for g, (present, rejected) in mine.items():
        line_present, line_rejected = theirs.get(g, (set(), set()))
        if present - rejected and (rejected & line_present) - line_rejected:
            return True
    return False


def _has_words(phrase, line_words):
    """True when every word of the phrase is a line word, or a line word minus a trailing "s"."""
    words = tokens(phrase)
    return bool(words) and all(w in line_words or w + "s" in line_words for w in words)


def _names_line(rule, text):
    """True when a hand line names one of the rule's own scoped commands or keywords. A rule
    scoped only by paths never names a line."""
    scope = rule.get("scope") or {}
    line_words = frozenset(tokens(text))
    return any(_has_words(p, line_words)
               for p in list(scope.get("commands") or ()) + list(scope.get("keywords") or ()))


# ---------------------------------------------------------------- findings

class Quoter(object):
    """Scrubs a text, then shortens it, before it is quoted."""

    def __init__(self, root):
        self.env = secrets.load_env_values(root)

    def __call__(self, text):
        text = " ".join(text.split())
        # Scrub the whole line first: a cut taken first could leave the start of a token.
        clean, _ = secrets.scrub(text, self.env)
        if len(clean) > QUOTE_LEN:
            clean = clean[:QUOTE_LEN - 3].rstrip() + "..."
        return '"%s"' % clean


def rule_pairs(rules):
    """[(kind, older, newer)] over every pair of active rules."""
    active = [r for r in rules if r["status"] == "active"]
    out = []
    for i, a in enumerate(active):
        for b in active[i + 1:]:
            kind = compare(a, b)
            if kind:
                older, newer = _order(a, b)
                out.append((kind, older, newer))
    return out


def line_hits(rules, lines):
    """[(kind, line number, line text, rule)]: at most one hit per line."""
    active = [r for r in rules if r["status"] == "active"]
    out = []
    for n, text in lines:
        found = None
        for rule in reversed(active):  # newest rule first
            kind = compare_line(rule, text)
            if kind == "repeat" or (kind and found is None):
                found = (kind, n, text, rule)
            if kind == "repeat":
                break
        if found:
            out.append(found)
    return out


def _line_advice(rule, n):
    """What to do with hand-written line `n` that a rule may contradict. Removing the line is
    advised only when the rule is visible everywhere the line was: an unscoped rule, which goes
    into the CLAUDE.md block. A scoped rule shows only in its scope and is not written into
    CLAUDE.md, so removing the line would leave nothing in its place (gap 3)."""
    if store_mod.is_global(rule):
        return ("propose removing line %d of CLAUDE.md; rule %s replaces it (the project's own "
                "CLAUDE.md)." % (n, rule["id"]))
    return ("rule %s is scoped, so it is not in CLAUDE.md and shows only in its scope: do not "
            "remove line %d. Propose changing line %d to agree with the rule, or, if the rule "
            "holds for the whole project, saving it again without a scope with `--supersedes %s` "
            "(the project's own CLAUDE.md)." % (rule["id"], n, n, rule["id"]))


def _supersede_cmd(older, newer, cli=False):
    return paths.own_commands("`say-once supersede %s --by %s`", older, newer, cli=cli)


def _merge_cmd(a, b, cli=False):
    return paths.own_commands("`say-once add` with the merged text and `--supersedes %s --supersedes %s`", a, b,
                             cli=cli)


def report(root, rules):
    """The tidy report, as lines."""
    q = Quoter(root)
    pairs = rule_pairs(rules)
    hits = line_hits(rules, hand_lines(root))
    sections = []
    exact = [(o, n) for k, o, n in pairs if k == "exact"]
    if exact:
        lines = ["Duplicate rules (same scope, same words):"]
        for o, n in exact:
            lines.append("- %s %s = %s %s" % (o["id"], q(o["text"]), n["id"], q(n["text"])))
            lines.append("  run %s, then apply the block it prints." % _supersede_cmd(
                o["id"], n["id"], cli=True))
        sections.append(lines)
    contra = [(o, n) for k, o, n in pairs if k == "contradiction"]
    if contra:
        lines = ["Possible contradictions (same scope; judge each, the script does not decide):"]
        for o, n in contra:
            lines.append("- %s %s vs %s %s" % (o["id"], q(o["text"]), n["id"], q(n["text"])))
            lines.append("  if the newer one replaces the older, run %s." % _supersede_cmd(
                o["id"], n["id"], cli=True))
        sections.append(lines)
    near = [(o, n) for k, o, n in pairs if k == "near"]
    if near:
        lines = ["Near-duplicate rules (same scope, mostly the same words):"]
        for o, n in near:
            lines.append("- %s %s ~ %s %s" % (o["id"], q(o["text"]), n["id"], q(n["text"])))
            lines.append("  if they say the same thing, merge them into one rule: %s."
                         % _merge_cmd(o["id"], n["id"], cli=True))
        sections.append(lines)
    if hits:
        lines = ["The project's own CLAUDE.md, lines outside the say-once block:"]
        for kind, n, text, rule in hits[:HAND_MAX]:
            if kind == "repeat":
                lines.append("- line %d %s repeats rule %s: propose removing this line or "
                             "merging it into the rule." % (n, q(text), rule["id"]))
            else:
                lines.append("- line %d %s may contradict rule %s %s: %s"
                             % (n, q(text), rule["id"], q(rule["text"]), _line_advice(rule, n)))
        if len(hits) > HAND_MAX:
            lines.append(paths.own_commands("- and %d more line(s); run `say-once tidy` again after these.",
                         len(hits) - HAND_MAX, cli=True))
        sections.append(lines)
    if not sections:
        return ["nothing to tidy"]
    out = []
    for lines in sections:
        out += lines
    if len(out) > REPORT_MAX:
        cut = len(out) - (REPORT_MAX - 1)
        out = out[:REPORT_MAX - 1] + [paths.own_commands("... %d more line(s); run `say-once tidy` again after "
                                      "these.", cut, cli=True)]
    return out


_OTHER_SCOPE = ("saved", "with", "another", "scope:")


def new_rule_hits(root, store, rule_id):
    """Lines for Claude about one new rule, and whether any is a contradiction."""
    rule = store.get(rule_id)
    if rule is None or rule["status"] != "active":
        return [], False
    q = Quoter(root)
    lines, contra = [], False
    for other in store.list("active"):
        if other["id"] == rule_id:
            continue
        kind = compare(rule, other)
        if kind is None and _scope_key(rule) != _scope_key(other):
            t1, t2 = _rule_text(rule), _rule_text(other)
            if same(t1, t2) and (same(t1, t2) == "exact" or not contradicts(t1, t2)):
                # A tuple of words, joined here: secrets.own_text collects string constants, and
                # this sentence must add nothing to what the scrubber treats as the plugin's own.
                tail = " ".join(_OTHER_SCOPE)
                lines.append("say-once: rule %s may say the same as %s %s, %s if so, merge them "
                             "into one rule: %s." % (rule_id, other["id"], q(other["text"]), tail,
                                                     _merge_cmd(other["id"], rule_id)))
            continue
        if kind == "exact":
            lines.append("say-once: rule %s repeats %s %s: run %s, then apply the block it "
                         "prints." % (rule_id, other["id"], q(other["text"]),
                                      _supersede_cmd(other["id"], rule_id)))
        elif kind == "contradiction":
            contra = True
            lines.append("say-once: rule %s may replace %s %s: if it does, run %s, then apply "
                         "the block it prints." % (rule_id, other["id"], q(other["text"]),
                                                   _supersede_cmd(other["id"], rule_id)))
        elif kind == "near":
            lines.append("say-once: rule %s may say the same as %s %s: if so, merge them into "
                         "one rule: %s." % (rule_id, other["id"], q(other["text"]),
                                            _merge_cmd(other["id"], rule_id)))
    for n, text in hand_lines(root):
        if compare_line(rule, text) == "contradiction":
            contra = True
            lines.append("say-once: rule %s may contradict line %d of CLAUDE.md %s: if it does, "
                         "%s" % (rule_id, n, q(text), _line_advice(rule, n)))
    return lines[:3], contra


# ---------------------------------------------------------------- CLI

def cmd_tidy(argv, ctx):
    p = Parser(prog="say-once tidy", allow_abbrev=False,
               description="Duplicates, contradictions and repeated CLAUDE.md lines to merge.")
    p.parse_args(argv)
    store = common.store(ctx)
    for line in report(ctx.root, store.list()):
        remember.say(ctx, line)
    return 0


def cmd_supersede(argv, ctx):
    p = Parser(prog="say-once supersede", allow_abbrev=False,
               description="Mark a rule as replaced by a newer one, and print the block.")
    p.add_argument("old", help="id of the rule that no longer holds")
    p.add_argument("--by", required=True, help="id of the rule that replaces it")
    a = p.parse_args(argv)
    if not store_mod.ID_RE.match(a.old) or not store_mod.ID_RE.match(a.by):
        return remember.fail("supersede takes rule ids, r<YYYYMMDD>-<6 hex>")
    if a.old == a.by:
        return remember.fail("a rule cannot supersede itself")
    store = common.store(ctx)
    old, new = store.get(a.old), store.get(a.by)
    if old is None or new is None:
        return remember.fail("no rule with that id in this project")
    if old["status"] != "active" or new["status"] != "active":
        return remember.fail("both rules must be active (see `say-once list --all`)")
    try:
        store.update(a.old, {"status": "superseded", "superseded_by": a.by,
                             "status_reason": "superseded by " + a.by})
        if a.old not in new["supersedes"]:
            store.update(a.by, {"supersedes": new["supersedes"] + [a.old]})
    except store_mod.RuleError as e:
        return remember.fail(str(e))
    remember.say(ctx, "superseded %s by %s" % (a.old, a.by))
    on_disk = store_mod.in_block_on_disk(ctx.root, old)
    synced = remember.sync(store, ctx.root)
    if store_mod.is_global(old) or store_mod.is_global(new) or on_disk:
        remember.say(ctx, remember.block_report(store, ctx.root, synced=synced))
    else:
        remember.say(ctx, "Both rules are scoped; CLAUDE.md does not change.")
    return 0


COMMANDS = {"tidy": cmd_tidy, "supersede": cmd_supersede}


# ---------------------------------------------------------------- hooks

def _saved_id(response):
    if isinstance(response, dict):
        response = response.get("stdout")
    if not isinstance(response, str):
        return None
    m = _SAVED.search(response)
    return m.group(1) if m else None


def on_PostToolUseFailure(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    """The same note for a save inside a failing call: the id comes from the `error` text and
    must be a rule in the store."""
    return on_PostToolUse(payload, ctx, failed=True)


def on_PostToolUse(payload: dict[str, Any], ctx, failed: bool = False) -> Optional[dict[str, Any]]:
    try:
        if payload.get("tool_name") != "Bash":
            return None
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict) or not remember.is_save_command(
                tool_input.get("command")):
            return None
        rule_id = _saved_id(payload.get("error") if failed else payload.get("tool_response"))
        if rule_id is None:
            return None
        if failed and common.store(ctx).get(rule_id) is None:
            return None
        lines, contra = new_rule_hits(ctx.root, common.store(ctx), rule_id)
        if contra:
            state.set(ctx, PENDING, rule_id)
        if not lines:
            return None
        return {"context": "\n".join(lines)}
    except Exception:
        return None


def on_SessionStart(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    """Count the session and, now and then, name the scoped rules that never come up."""
    try:
        if not getattr(ctx, "data_dir", None):
            return None
        usage.record_session(ctx)
        store = common.store(ctx)
        items = usage.due_nudge(ctx, lambda: store.list("active"))
        if not items:
            return None
        env_values = secrets.load_env_values(ctx.root)
        return {"context": usage.nudge_text(items, lambda t: secrets.scrub(t, env_values)[0])}
    except Exception:
        return None


def on_UserPromptSubmit(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    # A new turn. The hint was already given after the save; a leftover would make tidy block a
    # Stop in a turn where remember may block too (one Stop block per turn).
    try:
        state.reset(ctx, PENDING)
    except Exception:
        pass
    return None


def on_Stop(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        rule_id = state.get(ctx, PENDING)
        if not rule_id:
            return None
        state.reset(ctx, PENDING)
        if payload.get("stop_hook_active") or not store_mod.ID_RE.match(str(rule_id)):
            return None
        lines, contra = new_rule_hits(ctx.root, common.store(ctx), rule_id)
        if not contra:
            return None
        return {"block": "The rule just saved may replace an older one, so the instructions "
                         "would hold both:\n" + "\n".join(lines)
                         + "\nDo that now, or say in one line why both hold."}
    except Exception:
        return None
