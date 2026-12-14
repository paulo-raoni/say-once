"""Remember what was agreed, and why.

CLI (from Claude's Bash): add, why, list, forget, block, status.
Hooks: SessionStart (re-scan, protocol, recall), UserPromptSubmit (decision cues),
PostToolUse (a save clears the pending cue), Stop (backstop when nothing was saved).
"""

from __future__ import annotations

import contextlib
import datetime
import hashlib
import os
import platform
import re
import shlex
import sys

from say_once import common, expire, gitrun, paths, secrets, state
from say_once import store as store_mod
from say_once.cli import Parser

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

# ---------------------------------------------------------------- auto anchors

# A rule saved without --anchor anchors the project files its text names, at most this many
# (the first distinct ones in text order), so a later rename makes it stale (expire._anchors).
AUTO_ANCHOR_MAX = 3
_TICKS = re.compile(r"`([^`\n]+)`")
_MD_LINK = re.compile(r"\]\(([^)\s]+)\)")


def _anchor_candidates(text):
    """(token, quoted) for each backticked span, link target and bare word holding a "/"."""
    out = [(m.group(1), True) for m in _TICKS.finditer(text)]
    rest = _TICKS.sub(" ", text)
    out += [(m.group(1), True) for m in _MD_LINK.finditer(rest)]
    rest = _MD_LINK.sub(" ", rest)
    out += [(w, False) for w in rest.split() if "/" in w]
    return out


def auto_anchors(ctx, text, env_values=()):
    """Project-relative files that `text` names and that exist now, at most AUTO_ANCHOR_MAX.

    Only regular files inside the project count: never a folder, a dangling symlink, a glob, a
    URL, a missing path, or anything that resolves outside the root (`..`, a symlink out). A
    token that the secret scrubber would change is dropped, not stored as `[secret]`. A bare
    file name is anchored only when it sits at the project root; it is never looked up in the
    index, because one name can match several files."""
    root = os.path.realpath(ctx.root)
    found = []
    for raw, quoted in _anchor_candidates(text):
        tok = expire.path_token(ctx, raw, quoted)
        if not tok:
            continue
        rel = paths.to_rule_form(os.path.normpath(tok))
        real = os.path.realpath(os.path.join(ctx.root, rel))
        if rel in found or not real.startswith(root + os.sep) or not os.path.isfile(real):
            continue
        if secrets.scrub(rel, env_values)[0] != rel:
            continue
        found.append(rel)
        if len(found) == AUTO_ANCHOR_MAX:
            break
    return found


# ---------------------------------------------------------------- cues

# Up to 60 characters of one sentence; a dot inside a word (`Checkout.jsx`) is not its end.
_TO_ALONE = r"(?:[^.!?\n]|\.(?=\S)){0,60}?\balone\b"

_WEAK_CUES = [
    r"\buntil\b", r"\bbecause\b", r"\bdon'?t\b", r"\bdo not\b", r"\bno,", r"\bactually\b",
    r"\bwe use\b", r"\balways\b", r"\bnever\b",
    # Every strong cue counts as weak inside a question, or in a "let's keep going" phrasing.
    r"\bfrom now on\b", r"\bwe decided\b", r"\bwe agreed\b", r"\bremember that\b",
    r"\bin this project\b", r"\blet'?s keep\b", r"\bleave\b" + _TO_ALONE,
]
# Strong only when the sentence holding the cue does not end in "?".
_STRONG_CUES = [cue + r"(?![^.!?\n]*\?)" for cue in (
    r"\bfrom now on\b", r"\bwe decided\b", r"\bwe agreed\b", r"\bremember that\b",
    r"\bin this project\b",
    r"\blet'?s keep\b(?!\s+(?:going|trying|looking|it\s+(?:going|up))\b)",
    r"\bleave\b" + _TO_ALONE,
)]
_ALWAYS_NEVER = re.compile(r"\b(?:always|never)\b", re.I)
_BECAUSE = re.compile(r"\bbecause\b", re.I)
# `always` or `never` used as an order: it opens a clause ("In api only, never use ...", "Also
# remember: always run ..."), the sentence is not a question, and it is not one of the idioms
# that only look like an order.
_ORDER = re.compile(
    r"(?:^|[.!?;:,\n])\s*(?:(?:please|and|but|also|just|so|ok|okay|here|only|then)\s+)*"
    r"(?:always|never)\b"
    r"(?!\s+(?:mind|forget|worry|been|seen|was|were|is|are|am|the\s+same|happens?|happened|"
    r"nice|good|great|fun|easy|hard|thought|knew|wanted|liked|did|does|has|have|had|mean|"
    r"meant|know|noticed|heard|wondered|really|quite|so|too|very|a|an|that|this|it|"
    r"seems?|looks?|felt|feels?|fails|breaks|crashes|errors|hangs|times\s+out|"
    r"returns|shows|works|worked|used|runs|finishes|loads|gives|helpful|"
    r"throws|freezes|stops|compiles|passes)\b)"
    r"(?![^.!?\n]*\?)", re.I)
_WEAK = re.compile("|".join(_WEAK_CUES + _STRONG_CUES), re.I)
_STRONG = re.compile("|".join(_STRONG_CUES), re.I)


def cue_strength(prompt):
    """'strong', 'weak' or None. Normalizes curly apostrophes first."""
    if not isinstance(prompt, str):
        return None
    text = prompt.replace("’", "'")
    if _STRONG.search(text) or _ORDER.search(text) \
            or (_ALWAYS_NEVER.search(text) and _BECAUSE.search(text)):
        return "strong"
    if _WEAK.search(text):
        return "weak"
    return None


# A weak cue only nudges inside a rule-shaped sentence (gap 7): an order, or a statement of how
# the project works. "Why don't the tests pass?" or "It failed because the DB was down" hold a
# cue word and are neither.
_SENTENCE_END = re.compile(r"(?<=[.!?;])\s+|\n+")
_CLAUSE_END = re.compile(r"[,:;]\s*")
_FILLERS = frozenset((
    "please", "and", "but", "also", "just", "so", "ok", "okay", "actually", "no", "then", "now",
    "hey", "well", "oh", "here", "yes", "right", "sorry", "hmm", "instead", "rather",
    "again", "still", "only"))
_QUESTION_WORDS = frozenset((
    "why", "what", "how", "when", "where", "who", "whom", "which", "whose", "can", "could",
    "would", "should", "does", "did", "is", "are", "was", "were", "will", "have", "has", "had",
    "shall", "may", "might", "am", "isn't", "aren't", "doesn't", "didn't", "won't", "wouldn't",
    "couldn't", "shouldn't", "haven't", "hasn't"))
_IMPERATIVES = frozenset((
    "use", "run", "keep", "put", "add", "avoid", "stop", "start", "prefer", "make", "write", "call",
    "name", "leave", "move", "delete", "remove", "edit", "touch", "change", "commit", "push",
    "deploy", "install", "test", "check", "ask", "tell", "set", "follow", "wait", "switch",
    "include", "exclude", "skip", "ignore", "pin", "bump", "lint", "format", "rebase", "merge",
    "squash", "document", "log", "return", "throw", "store", "save", "send", "create", "build",
    "update", "upgrade", "import", "export", "rename", "place", "mark", "treat", "go", "try",
    "let's", "lets", "don't", "dont", "never", "always", "do", "stick", "drop", "pass", "handle",
    "validate", "sort", "split", "wrap", "prefix", "default", "require", "reuse", "target",
    "ship", "release", "tag", "branch", "open", "close", "fix", "patch", "mock", "stub"))
_RULE_STATEMENT = re.compile(
    r"\bwe\s+(?:always\s+|never\s+|only\s+|now\s+)?(?:use|prefer|run|keep|ship|deploy|don'?t|"
    r"do\s+not|never|always|avoid|stick)\b"
    r"|\b(?:must|mustn'?t|have\s+to|has\s+to|needs?\s+to|is\s+(?:forbidden|banned|not\s+allowed|"
    r"off[- ]limits|read-only)|are\s+(?:forbidden|banned|not\s+allowed|off[- ]limits))\b", re.I)


def _starts_with_order(clause):
    words = [w.strip("\"'`()[]") for w in clause.lower().split()]
    while words and words[0].strip(",.!:") in _FILLERS:
        words = words[1:]
    if not words:
        return False
    first = words[0].strip(",.!:")
    if first == "do":
        return words[1:2] == ["not"]
    if first in ("never", "always"):
        return bool(_ORDER.search(clause))
    return first in _IMPERATIVES


def _is_question(sentence):
    words = sentence.lower().split()
    while words and words[0].strip(",.!:") in _FILLERS:
        words = words[1:]
    return sentence.rstrip().endswith("?") or bool(words) and \
        words[0].strip(",.!:") in _QUESTION_WORDS


def rule_shaped(prompt):
    """True when some sentence of the prompt is an order ("Don't touch legacy/", "Actually, use
    yarn") or states how the project works ("We use pnpm", "main is read-only, it must not ..."),
    and is not a question. A cue word alone is not enough."""
    if not isinstance(prompt, str):
        return False
    text = prompt.replace("’", "'")
    for sentence in _SENTENCE_END.split(text):
        if not sentence.strip() or _is_question(sentence):
            continue
        if _RULE_STATEMENT.search(sentence):
            return True
        if any(_starts_with_order(c) for c in _CLAUSE_END.split(sentence)):
            return True
    return False


NO_REASON = ("If no reason was given, save it now without --why, then ask the person why, once; "
             "when they answer, run `say-once why <id> \"<reason>\"`. Never end a turn asking "
             "why without saving.")

NUDGE = ("say-once: this prompt may state a decision, preference, constraint or correction. "
         "If it does, save it with `say-once add` (who said it, why, and a short quote). "
         + NO_REASON + " Never put a secret value in it.")

PROTOCOL = (
    "say-once keeps this project's agreed rules in .say-once/. When the person states a "
    "decision, preference, constraint or correction, save it with `say-once add --text ... "
    "--why ... --quote ... --by person` (see the say-once skill); if the rule is about specific folders, "
    "commands or words, pass `--path`, `--command` or `--keyword`. " + NO_REASON
    + " Never save a credential; save where it lives instead. Change rules only with say-once.")

# Words of a tuple, joined when printed: secrets.own_text collects string constants, not the
# words of a tuple, so these labels add nothing to what the scrubber treats as the plugin's own text.
_TOPIC_HEAD = ("Rules", "that", "apply", "when", "these", "topics", "come", "up", "(say-once;",
               "not", "in", "CLAUDE.md):")
_TOPIC_MORE = ("and", "%d", "more:", "say-once", "list")
_TOPIC_LABEL = ("keywords:",)
TOPIC_MAX = 10
TOPIC_TEXT_MAX = 80
TOPIC_LINE_MAX = 200

BLOCK_DIFFERS = ("say-once: the agreed-rules block in CLAUDE.md differs from the store; "
                 "`say-once block` prints the current one if the person wants it updated.")

STOP_BLOCK = ("The person stated a decision this turn and nothing was saved: save it now with "
              "`say-once add` (leave --why out if no reason was given), then ask why; or say in "
              "one line why it is not a rule.")
# Said with the nudge when say-once captured the prompt (gap 1): unsaved, it is saved for them.
CAPTURED_NOTE = (" say-once kept the person's words: unless a rule is saved or `say-once dismiss` "
                 "is run this session (when it is not a rule), say-once saves them as a rule at "
                 "the next session start.")

SAVE_WORDS = ("add", "strike", "forget", "why", "dismiss")
# Only these settle the session's captured words: a new rule, or the words dismissed. `why`,
# `forget` or `strike` on another rule says nothing about them (review finding 9).
SETTLE_WORDS = ("add", "dismiss")

# What "already shown or refused this session" means is lost with the context on compaction.
COMPACT_RESETS = ("shown", "refused", "fails_refused")


# ---------------------------------------------------------------- helpers

SAID_BY_MAX = 80  # longest name `add --said-by` accepts; a longer one is refused, never cut

GIT_TIMEOUT = 5  # seconds for one git call here (the branch tip, the person's name)


def _git(root, *args):
    """The stripped output of a git call, or None when it fails."""
    result = gitrun.run(root, args, GIT_TIMEOUT)
    if result is None or result[0] != 0:
        return None
    return result[1].strip()


# Tools that do the same job: a rule naming one of a group picks it over the others. tidy reads
# the same groups to spot "use npm" against "use pnpm" (tidy.ALTERNATIVES).
TOOL_GROUPS = (
    ("npm", "pnpm", "yarn", "bun"),
    ("pip", "uv", "poetry"),
    ("jest", "vitest", "mocha"),
    ("make", "npm run"),
)
_TOOL_TOKEN = re.compile(r"[a-z0-9][a-z0-9_'./+-]*")
_NOT_WORDS = frozenset(("not", "never", "no", "dont", "cannot", "nothing", "none", "avoid",
                        "stop", "banned", "forbidden", "deprecated"))


def _tool_tokens(text):
    out = []
    for tok in _TOOL_TOKEN.findall((text or "").lower().replace("’", "'")):
        tok = tok.rstrip(".'/-+")
        if tok:
            out.append("not" if tok.endswith("n't") or tok in _NOT_WORDS else tok)
    return out


def folder_check(ctx, text):
    """The check of an unscoped rule that forbids changing a project folder its text names
    ("Never touch legacy/"): `{"tool": "Edit", "glob": "legacy/**"}`, or None. Only a folder that
    exists inside the project counts, and only when the text forbids changing it (enforce)."""
    from say_once import enforce  # lazy: enforce imports this module (cycle kept)
    root = os.path.realpath(ctx.root)
    for raw, quoted in _anchor_candidates(text):
        tok = expire.path_token(ctx, raw, quoted)
        if not tok:
            continue
        rel = paths.to_rule_form(os.path.normpath(tok)).rstrip("/")
        real = os.path.realpath(os.path.join(ctx.root, rel))
        if not rel or not real.startswith(root + os.sep) or not os.path.isdir(real):
            continue
        check = enforce.derive_check({"text": text, "scope": {"paths": [rel + "/**"]}})
        if check:
            return check
    return None


def convention_commands(text, commands):
    """The `--command` scopes to drop because the rule is a project-wide tool choice (gap 2).

    Every --command must be a bare tool name of one group (npm, pnpm, yarn, bun; pip, uv,
    poetry; ...). The scope is dropped when the text picks another tool of that group ("use
    pnpm, not npm" with --command npm), or picks the command's own tool with no negation or ban
    word anywhere and no subcommand of it in backticks ("use pnpm for every install" with
    --command pnpm). Scoped to the tool, such a rule would show only once the tool is already
    running. "Never run npm publish by hand" (--command "npm publish"), "Do not use `npm ci`"
    and a tool outside the groups keep their scope. Returns [] when nothing is dropped."""
    if not commands:
        return []
    names = [c.strip().lower() for c in commands]
    if any(len(n.split()) != 1 for n in names):
        return []
    group = next((g for g in TOOL_GROUPS if all(n in g for n in names)), None)
    if group is None:
        return []
    toks = _tool_tokens(text)
    chosen = set()
    for i, tok in enumerate(toks):
        if tok in group and "not" not in toks[max(0, i - 3):i] \
                and toks[max(0, i - 2):i] != ["instead", "of"]:
            chosen.add(tok)
    if chosen - set(names):
        return list(commands)
    subcommand = any(m.group(1).split()[0].lower() in names and len(m.group(1).split()) > 1
                     for m in _TICKS.finditer(text))
    if chosen and "not" not in toks and not subcommand:
        return list(commands)
    return []


def _describe(rule):
    return "%s [%s] %s (why: %s; %s, %s)" % (
        rule["id"], rule["status"], rule["text"], rule["why"], common.who(rule), rule["said_at"][:10])


def _scrubbed_rule(rule, env):
    """A copy of `rule` whose printed fields (text, why, who said it) are scrubbed one by one with
    every .env value. A line made of them is then composed without scrubbing it as prose."""
    clean = dict(rule)
    for key in ("text", "why", "said_by_name"):
        clean[key] = scrub(rule[key], env)
    return clean


def scrub(text, env):
    """Stored rule content on its way out: a rule file edited by hand may hold a secret."""
    clean, _ = secrets.scrub(text, env)
    return clean


def _topic_lines(rules, env):
    """The keyword-only active rules as short lines, newest first, at most TOPIC_MAX of them."""
    kw = [r for r in rules if r["status"] == "active" and r["scope"]["keywords"]
          and not r["scope"]["paths"] and not r["scope"]["commands"]]
    kw.sort(key=lambda r: (r["said_at"], r["id"]), reverse=True)
    lines = []
    for r in kw[:TOPIC_MAX]:
        text = " ".join(scrub(r["text"], env).split()).rstrip(".")
        if len(text) > TOPIC_TEXT_MAX:
            text = text[:TOPIC_TEXT_MAX - 3].rstrip() + "..."
        words = ", ".join(" ".join(scrub(k, env).split()) for k in r["scope"]["keywords"])
        lines.append(("- " + " ".join((text + ";",) + _TOPIC_LABEL + (words,)))[:TOPIC_LINE_MAX])
    if lines:
        lines.insert(0, " ".join(_TOPIC_HEAD))
        if len(kw) > TOPIC_MAX:
            lines.append(paths.own_commands(" ".join(_TOPIC_MORE), len(kw) - TOPIC_MAX))
    return lines


_REPLACING_HEAD = ("Scoped", "rules", "that", "replace", "earlier", "ones", "(say-once;", "not",
                   "in", "CLAUDE.md;", "each", "applies", "only", "in", "its", "scope):")


def replacing_lines(rules, env):
    """SessionStart lines for the active scoped rules that replace another rule (gap 2): the
    rule they replace may have been the visible one, so the replacement is shown up front, even
    though a scoped rule otherwise comes up only in its scope. Keyword-only rules are left out:
    the topic lines show them already."""
    picked = [r for r in rules if r["status"] == "active" and r["supersedes"]
              and not store_mod.is_global(r)
              and (r["scope"]["paths"] or r["scope"]["commands"])]
    if not picked:
        return []
    lines = [" ".join(_REPLACING_HEAD)]
    for r in sorted(picked, key=lambda r: (r["said_at"], r["id"])):
        r = _scrubbed_rule(r, env)
        where = "; ".join("%s: %s" % (k, ", ".join(scrub(v, env) for v in r["scope"][k]))
                          for k in ("paths", "commands") if r["scope"][k])
        lines.append("- %s [%s] (why: %s; said by %s, %s; id %s, replaces %s)"
                     % (r["text"], where, r["why"], common.who(r), r["said_at"][:10], r["id"],
                        ", ".join(r["supersedes"])))
    return lines


def malformed_line(problem):
    """What to tell the person when the block markers in CLAUDE.md are malformed (ADR 0024)."""
    return ("say-once did not write CLAUDE.md: its say-once markers are malformed (%s), so "
            "say-once cannot tell where its block ends and the person's own text begins. Each "
            "marker must stand on a line of its own, once: %s before the block and %s after it. "
            "Tell the person, and do not edit the file for them: they repair it by putting the "
            "missing marker back on a line of its own, or by deleting the stray marker (with the "
            "old rule lines under it). The next say-once command or session start then writes "
            "the block. The block as it should be:"
            % (problem, store_mod.BLOCK_START, store_mod.BLOCK_END))


WROTE_BLOCK = ("say-once wrote this block into the project's own CLAUDE.md, at the project root, "
               "between its markers: nothing to apply. Do not edit the block by hand; say-once "
               "rewrites it whenever the rules change.")


def sync(store, root, env=None):
    """Bring the managed block in CLAUDE.md in step with the store (ADR 0020); never raises.
    Returns what store.sync_block returned, or "skipped" on an error."""
    try:
        return store_mod.sync_block(root, store.list(), env)
    except Exception:
        return "skipped"


def block_report(store, root, rules=None, env=None, synced=None):
    """The lines that tell Claude about the managed block, scrubbed. `env` is the project's .env
    values when the caller already loaded them. `synced` is what `sync` just did: after a write
    the block is shown as written; otherwise (turned off, a link) Claude is told how to apply it."""
    rules = store.list() if rules is None else rules
    if env is None:
        env = secrets.load_env_values(root)
    block = store_mod.printed_block(root, rules, env)
    _, left_out = store_mod.block_rules(rules)
    lines = []
    claude_md = os.path.join(root, "CLAUDE.md")
    problem = store_mod.block_problem(root) if synced not in store_mod.WROTE else None
    if synced in store_mod.WROTE:
        lines.append(WROTE_BLOCK)
    elif problem:
        lines.append(malformed_line(problem))
    elif store_mod.block_matches(root, rules):
        if store_mod.block_on_disk(root) is None:
            lines.append("No rule belongs in the CLAUDE.md block; nothing to apply.")
        else:
            lines.append("CLAUDE.md already holds this block; nothing to apply.")
    elif not os.path.exists(claude_md):
        lines.append("CLAUDE.md does not exist: create it with Write at the project root (the "
                     "project's own CLAUDE.md, next to .say-once/), holding this block:")
    elif store_mod.block_on_disk(root) is None:
        lines.append("Append this block to the project's own CLAUDE.md, at the project root, "
                     "with Edit:")
    else:
        lines.append("Replace the say-once block in the project's own CLAUDE.md, at the project "
                     "root (start to end marker), with this, using Edit:")
    if secrets.SECRET in block and synced not in store_mod.WROTE:
        lines.append("The %s marks in this block are deliberate: copy the block exactly as "
                     "printed, marks included." % secrets.SECRET)
    lines.append(block)
    if left_out:
        lines.append("Not in CLAUDE.md, injected at start: "
                     + ", ".join(r["id"] for r in left_out))
    return scrub("\n".join(lines), env)


def say(ctx, text, fields_scrubbed=False):
    """Print one command-line answer, scrubbed with the project's .env values. Every command
    that prints goes through here, so no printed line can carry a secret. `fields_scrubbed` says
    the rule fields in `text` were scrubbed one by one (see _scrubbed_rule): the line is then not
    read as prose, or "(why: ..." would be taken for part of a secret phrase in the text."""
    clean, _ = secrets.scrub(text, secrets.output_env_values(ctx.root),
                             use_prose=not fields_scrubbed)
    sys.stdout.write(clean.rstrip("\n") + "\n")


def fail(message):
    sys.stderr.write("say-once: %s\n" % message)
    return 1


# ---------------------------------------------------------------- CLI

def cmd_add(argv, ctx):
    p = Parser(prog="say-once add", allow_abbrev=False,
               description="Save a rule the person (or Claude) stated, with why and a quote.")
    p.add_argument("--text", required=True, help="the rule, one sentence (max 300 chars)")
    p.add_argument("--why", default=store_mod.NOT_GIVEN, help="the reason given")
    p.add_argument("--quote", required=True, help="the person's words, short (cut at 200)")
    p.add_argument("--by", required=True, choices=("person", "claude"), help="who said it")
    p.add_argument("--said-by", default=None, dest="said_by_name",
                   help="the name of who decided it, when that is not the person typing "
                        "(only with --by person; max %d chars)" % SAID_BY_MAX)
    p.add_argument("--path", action="append", default=[], help="glob the rule applies to")
    p.add_argument("--command", action="append", default=[], help="command prefix it applies to")
    p.add_argument("--forbid", help="code the rule bans inside the first --path: a write that "
                                    "adds it is what the rule's check refuses")
    p.add_argument("--keyword", action="append", default=[], help="keyword it applies to")
    p.add_argument("--fails", action="append", default=[],
                   help="command prefix known not to work")
    until = p.add_mutually_exclusive_group()
    until.add_argument("--until-date", help="absolute date, YYYY-MM-DD")
    until.add_argument("--until-path-exists", help="holds until this path exists")
    until.add_argument("--until-path-absent", help="holds until this path is gone")
    until.add_argument("--until-branch", help="holds until this branch is merged or gone")
    until.add_argument("--until-text", help="a condition Claude checks by asking")
    p.add_argument("--anchor", action="append", default=[], help="path the rule talks about")
    p.add_argument("--supersedes", action="append", default=[], help="id of a rule this replaces")
    a = p.parse_args(argv)

    said_by_name = None
    if a.said_by_name is not None:
        if a.by != "person":
            return fail("--said-by names a person, so it goes only with --by person")
        said_by_name = a.said_by_name.strip()
        if not said_by_name:
            return fail("--said-by needs a name")
        if not said_by_name.isprintable():
            return fail("--said-by is a name on one line, with no control characters; "
                        "nothing saved")
        if len(said_by_name) > SAID_BY_MAX:
            return fail("--said-by is a name, at most %d characters; nothing saved" % SAID_BY_MAX)

    for rid in a.supersedes:
        if not store_mod.ID_RE.match(rid):
            return fail("--supersedes takes a rule id, r<YYYYMMDD>-<6 hex>")

    check = None
    if a.forbid is not None:
        if not a.path:
            return fail("--forbid needs --path: the folder where this code is not allowed")
        from say_once import enforce  # lazy: enforce imports this module (cycle kept: it fixes the load set)
        if enforce.holds_secret(a.forbid, secrets.load_env_values(ctx.root)):
            return fail("a check cannot hold a secret")
        check = {"tool": "Write", "glob": a.path[0].strip(), "forbid": a.forbid}

    until_value = None
    if a.until_date is not None:
        try:
            if not store_mod.DATE_RE.match(a.until_date):
                raise ValueError
            datetime.date.fromisoformat(a.until_date)
        except ValueError:
            return fail("--until-date takes an absolute date, YYYY-MM-DD: run `date` and pass "
                         "a date")
        until_value = {"date": a.until_date}
    elif a.until_path_exists is not None:
        until_value = {"path_exists": a.until_path_exists}
    elif a.until_path_absent is not None:
        until_value = {"path_absent": a.until_path_absent}
    elif a.until_branch is not None:
        tip = None
        if re.match(r"^[A-Za-z0-9._/-]+$", a.until_branch):
            tip = _git(ctx.root, "rev-parse", "--verify", "--quiet",
                       "refs/heads/" + a.until_branch + "^{commit}")
        until_value = {"branch": {"name": a.until_branch,
                                  "tip": tip if tip and store_mod.SHA_RE.match(tip) else None}}
    elif a.until_text is not None:
        until_value = {"text": a.until_text}

    store = common.store(ctx)
    for rid in a.supersedes:
        if store.get(rid) is None:
            return fail("--supersedes names no rule in this project")

    from say_once import enforce, written  # lazy: enforce imports this module (cycle kept)
    dropped = convention_commands(a.text, a.command)
    if dropped:
        # A project-wide tool choice saved as a command scope would show only once the wrong
        # tool is already running, and never at SessionStart (gap 2). Keep the command as the
        # rule's check, so a call to it still counts as breaking the rule.
        if check is None:
            check = enforce.derive_command_check(
                {"text": a.text, "scope": {"paths": [], "commands": dropped, "keywords": []},
                 "check": None})
        a.command = [c for c in a.command if c not in dropped]
    if check is None and not (a.path or a.command or a.keyword) and enforce.is_hard({"text": a.text}):
        check = folder_check(ctx, a.text)  # "never touch legacy/" saved with no --path (gap 6)
    probe = {"text": a.text, "scope": {"paths": a.path, "commands": a.command,
                                       "keywords": a.keyword}, "check": check}
    derived = check or enforce.derive_command_check(probe) or enforce.derive_check(probe)
    copy = written.find(ctx.root, a.text, derived)
    if copy:
        return fail("not saved: %s line %d already says this, and say-once enforces it as rule "
                    "%s" % (copy["file"], copy["line"], copy["id"]))

    anchors, auto = list(a.anchor), []
    if not anchors and not derived:  # a rule with a check is not anchored: stale would switch it off
        auto = anchors = auto_anchors(ctx, a.text, secrets.load_env_values(ctx.root))
    fields = {
        "text": a.text, "why": a.why, "said_by": a.by,
        "said_by_name": said_by_name if said_by_name is not None
        else (_git(ctx.root, "config", "user.name") or "") if a.by == "person" else "",
        "source": {"session_id": ctx.session_id, "quote": a.quote},
        "scope": {"paths": a.path, "commands": a.command, "keywords": a.keyword},
        "fails": a.fails, "until": until_value, "anchors": anchors,
        "supersedes": a.supersedes,
    }
    if check:
        fields["check"] = check
    try:
        rule = store.add(fields)
    except store_mod.RuleError as e:
        return fail(str(e))
    for rid in a.supersedes:
        store.update(rid, {"status": "superseded", "superseded_by": rule["id"],
                           "status_reason": "superseded by " + rule["id"]})
    if rule["scope"]["paths"]:  # only a path rule can get a check; skip the import otherwise
        from say_once import enforce  # lazy: enforce imports this module (cycle kept: it fixes the load set)
        check = enforce.derive_check(rule)
    if check:
        try:
            rule = store.update(rule["id"], {"check": check})
        except store_mod.RuleError:
            pass
    born_block = False
    hard_check = rule.get("check")
    if enforce.is_hard(rule) and hard_check and hard_check.get("tool") != "Bash" \
            and enforce.precise(rule, hard_check):
        # Worded as never, always or forbidden (gap 6): with a path check, the rule is a block
        # now, so the first call that breaks it is refused, "just this once" included. A command
        # rule gets no check here (main's guidance rule, review finding 5, ADR 0025): it blocks on
        # its first counted break when the check derived then is precise.
        try:
            rule = store.update(rule["id"], {"mode": "block"})
            born_block = True
        except store_mod.RuleError:
            pass

    say(ctx, "saved %s" % rule["id"])
    if born_block:
        say(ctx, "This rule is worded as never, always or forbidden, so it is a block: a call "
            "that breaks it is refused from the first time, and only the person can lift that, "
            "by typing `/say-once:unblock %s`." % rule["id"])
    if dropped:
        say(ctx, "saved without --command %s: the rule picks a tool for the whole project, so it "
            "applies everywhere and shows at every session start%s."
            % (", ".join(dropped), "; a call to `%s` still counts as breaking it"
               % rule["check"]["prefix"] if (rule.get("check") or {}).get("prefix") else ""))
    if auto:
        say(ctx, "anchored to %s: if a file is renamed or removed, the rule is flagged stale."
            % ", ".join("`%s`" % p for p in auto))
    if store.last_hits:
        say(ctx, "secrets removed before saving (%s): stored as [secret]."
             % ", ".join(store.last_hits))
    if (rule.get("check") or {}).get("forbid"):
        _report_code_check(ctx, rule)
    elif rule["scope"]["paths"] and not rule.get("check"):
        say(ctx, paths.own_commands("If this rule bans a literal piece of code inside that folder, save it again "
                 "with `--forbid \"<the code>\"` and `--supersedes %s`: a check then refuses "
                 "only that code, and `say-once check` lists where it is already.", rule["id"], cli=True))
    overlaps = store.overlapping(rule)
    env = secrets.load_env_values(ctx.root)
    if overlaps:
        say(ctx, paths.own_commands("Active rules with an overlapping scope. If the new rule replaces one, run "
             "`say-once supersede <old id> --by <new id>`; if one is simply wrong, "
             "`say-once forget <id>`:", cli=True))
        for other in overlaps:
            say(ctx, "  " + _describe(_scrubbed_rule(other, env)), fields_scrubbed=True)
    synced = sync(store, ctx.root, env)
    if store_mod.is_global(rule):
        say(ctx, "This rule applies across this project, so it belongs in the project's own "
             "CLAUDE.md at the project root (next to .say-once/), never in ~/.claude/CLAUDE.md "
             "or a CLAUDE.md above the project.")
        say(ctx, block_report(store, ctx.root, env=env, synced=synced))
    else:
        say(ctx, "This rule is scoped; it is not written into CLAUDE.md.")
        if synced in store_mod.WROTE:  # a replaced unscoped rule left the block
            say(ctx, block_report(store, ctx.root, env=env, synced=synced))
    return 0


def _report_code_check(ctx, rule):
    """After `add --forbid`: say what the check does, and show where the code is already."""
    from say_once import enforce  # lazy: enforce imports this module (cycle kept: it fixes the load set)
    env = secrets.load_env_values(ctx.root)
    code, glob = (scrub(rule["check"][k], env) for k in ("forbid", "glob"))
    say(ctx, paths.own_commands("backed by a check: a write that adds `%s` under `%s` counts as breaking it; "
             "`say-once check` lists where it is broken now. Only the first --path gets the "
             "check.", code, glob, cli=True), fields_scrubbed=True)
    if enforce.report_places(ctx, rule, env, limit=5):
        say(ctx, "Show the person these places. Fix them only if the person asks.")


def cmd_why(argv, ctx):
    p = Parser(prog="say-once why", allow_abbrev=False,
               description="Set the reason of a saved rule; its scope and everything else stay.")
    p.add_argument("id", help="the rule id")
    p.add_argument("reason", help="the reason the person gave")
    a = p.parse_args(argv)
    if not store_mod.ID_RE.match(a.id):
        return fail("why takes a rule id, r<YYYYMMDD>-<6 hex>")
    if not a.reason.strip():
        return fail("why takes the reason as its second word")
    store = common.store(ctx)
    rule = store.get(a.id)
    if rule is None or rule["status"] != "active":
        return fail("no active rule with that id in this project")
    try:
        rule = store.update(a.id, {"why": a.reason})
    except store_mod.RuleError as e:
        return fail(str(e))
    say(ctx, "updated %s: the reason is saved" % a.id)
    if store.last_hits:
        say(ctx, "secrets removed before saving (%s): stored as [secret]."
             % ", ".join(store.last_hits))
    synced = sync(store, ctx.root)
    if store_mod.is_global(rule):
        say(ctx, block_report(store, ctx.root, synced=synced))
    return 0


def cmd_list(argv, ctx):
    p = Parser(prog="say-once list", allow_abbrev=False, description="List the rules.")
    p.add_argument("--all", action="store_true", help="include retired, expired, superseded")
    a = p.parse_args(argv)
    store = common.store(ctx)
    rules = store.list(None if a.all else "active")
    if not rules:
        say(ctx, "No rules yet." if a.all else "No active rules.")
        return 0
    env = secrets.load_env_values(ctx.root)
    for rule in rules:
        say(ctx, _describe(_scrubbed_rule(rule, env)), fields_scrubbed=True)
        scope = rule["scope"]
        bits = ["%s: %s" % (k, ", ".join(scope[k])) for k in ("paths", "commands", "keywords")
                if scope[k]]
        if bits:
            say(ctx, scrub("    scope " + "; ".join(bits), env))
        check = rule.get("check") or {}
        if check.get("forbid"):
            say(ctx, "    check: forbids %s in %s" % (scrub(check["forbid"], env),
                                                     scrub(check.get("glob", ""), env)),
                fields_scrubbed=True)
    _, left_out = store_mod.block_rules(rules)
    if left_out:
        say(ctx, "Not in CLAUDE.md, injected at start: " + ", ".join(r["id"] for r in left_out))
    return 0


def cmd_forget(argv, ctx):
    p = Parser(prog="say-once forget", allow_abbrev=False, description="Retire a rule.")
    p.add_argument("id", help="the rule id")
    p.add_argument("--why", default="", help="why it no longer holds")
    a = p.parse_args(argv)
    if not store_mod.ID_RE.match(a.id):
        return fail("forget takes a rule id, r<YYYYMMDD>-<6 hex>")
    store = common.store(ctx)
    rule = store.get(a.id)
    if rule is None:
        return fail("no rule with that id in this project")
    ended = tuple(s for s in ("expired", "retired", "superseded") if s in store_mod.STATUSES)
    if rule["status"] in ended:
        reason = rule.get("status_reason") or "no reason recorded"
        say(ctx, "rule %s already ended (%s: %s); nothing changed"
            % (a.id, rule["status"], scrub(reason, store.env_values)))
        if store_mod.in_block_on_disk(ctx.root, rule):
            say(ctx, block_report(store, ctx.root, synced=sync(store, ctx.root)))
        return 0
    was_shown = rule in store_mod.block_rules(store.list())[0]
    try:
        store.update(a.id, {"status": "retired",
                            "status_reason": a.why or "retired by the person"})
    except store_mod.RuleError as e:
        return fail(str(e))
    say(ctx, "retired %s" % a.id)
    on_disk = store_mod.in_block_on_disk(ctx.root, rule)
    synced = sync(store, ctx.root)
    if was_shown or on_disk:
        say(ctx, block_report(store, ctx.root, synced=synced))
    return 0


def cmd_block(argv, ctx):
    p = Parser(prog="say-once block", allow_abbrev=False,
               description="Print the managed CLAUDE.md block as it should be now.")
    p.parse_args(argv)
    store = common.store(ctx)
    say(ctx, block_report(store, ctx.root, synced=sync(store, ctx.root)))
    return 0


def status_counts(rules):
    """The counts `status` shows, from every rule the store holds. `list` shows `active`;
    `list --all` shows `active` plus `ended`. `scoped` and `blocked` are parts of `active`."""
    active = [r for r in rules if r["status"] == "active"]
    ended = {}
    for r in rules:
        if r["status"] != "active":
            ended[r["status"]] = ended.get(r["status"], 0) + 1
    return {"active": len(active),
            "scoped": sum(1 for r in active if not store_mod.is_global(r)),
            "blocked": sum(1 for r in active if r["mode"] == "block"),
            "ended": ended}


def cmd_status(argv, ctx):
    p = Parser(prog="say-once status", allow_abbrev=False,
               description="Show whether say-once works here: read-only, writes nothing.")
    p.parse_args(argv)
    store = common.store(ctx)
    counts = status_counts(store.list(None))
    folder = os.path.join(ctx.root, ".say-once")
    hooked = bool(os.environ.get("SAY_ONCE_PROJECT"))
    say(ctx, "say-once status")
    say(ctx, "Hooks ran this session: " + (
        "yes (SAY_ONCE_PROJECT is set; a person can also set it by hand)" if hooked
        else "not seen (SAY_ONCE_PROJECT is not set)"))
    say(ctx, "Python: %s %s" % (sys.executable, platform.python_version()))
    say(ctx, "Project root: " + ctx.root)
    say(ctx, "Rules folder: " + folder + ("" if os.path.isdir(folder) else " (not created yet)"))
    say(ctx, "Per-person data folder: known only to the hooks, not shown here")
    ended = counts["ended"]
    names = ("retired", "expired", "stale", "superseded")
    say(ctx, "Active rules: %d (what `list` shows)" % counts["active"])
    say(ctx, "  scoped: %d (active, limited to paths, commands or keywords)" % counts["scoped"])
    say(ctx, "  blocked: %d (active, mode block; written rules are not counted)"
        % counts["blocked"])
    say(ctx, "Ended rules: %d (`list --all` adds them): %s" % (
        sum(ended.values()), ", ".join("%s %d" % (n, ended.get(n, 0)) for n in names)))
    return 0


COMMANDS = {"add": cmd_add, "why": cmd_why, "list": cmd_list, "forget": cmd_forget,
            "block": cmd_block, "status": cmd_status}


# ---------------------------------------------------------------- hooks

def on_SessionStart(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    if payload.get("source") == "compact":
        for key in COMPACT_RESETS:
            state.reset(ctx, key)
    store = common.store(ctx)
    parts = []
    if os.path.isdir(store.dir):
        kinds, skipped, unknown = store.rescan()
        if kinds:
            parts.append("say-once removed secrets from its rule files (%s); they now read "
                         "[secret]." % ", ".join(kinds))
        if unknown:
            parts.append("say-once removed %d unknown field(s) from its rule files." % unknown)
        if skipped:
            # File names are not rule fields: scrub them here with every .env value and the
            # prose rule, because the answer is marked as "fields scrubbed" below.
            names = scrub(", ".join(skipped), secrets.load_env_values(ctx.root))
            parts.append("say-once skipped rule files it could not read: %s." % names)
    parts.append(paths.own_commands(PROTOCOL))
    promoted = []
    try:
        promoted = promote_captured(ctx, store)
    except Exception:
        pass
    if promoted:
        parts.append("\n".join(promoted_lines(promoted, secrets.load_env_values(ctx.root))))
    told = {r["id"] for r in promoted}

    rules = store.list()
    shown, left_out = store_mod.block_rules(rules)
    recall = [r for r in shown + left_out if not store_mod.in_block_on_disk(ctx.root, r)
              and r["id"] not in told]
    if recall:
        lines = ["Agreed rules for this project (say-once; not in CLAUDE.md):"]
        env = secrets.load_env_values(ctx.root)
        for r in sorted(recall, key=lambda r: (r["said_at"], r["id"])):
            r = _scrubbed_rule(r, env)
            lines.append("- %s (why: %s; said by %s, %s; id %s)"
                         % (r["text"], r["why"], common.who(r), r["said_at"][:10], r["id"]))
        parts.append("\n".join(lines))
    replacing = replacing_lines(rules, secrets.load_env_values(ctx.root))
    if replacing:
        parts.append("\n".join(replacing))
    # Written after the recall above: the session may have read CLAUDE.md before this hook, so a
    # rule the write adds is still told once, here.
    if sync(store, ctx.root) == store_mod.MALFORMED:
        parts.append(malformed_line(store_mod.block_problem(ctx.root) or "unmatched markers")
                     .split(" The block as it should be:")[0])
    if not store_mod.block_matches(ctx.root, rules):
        digest = hashlib.sha256(store_mod.render_block(rules).encode("utf-8")).hexdigest()[:16]
        if state.get(ctx, "block_said") != digest:
            state.set(ctx, "block_said", digest)
            parts.append(paths.own_commands(BLOCK_DIFFERS))
    topics = _topic_lines(rules, secrets.load_env_values(ctx.root))
    return {"context": "\n\n".join(parts), "last": "\n".join(topics), "fields_scrubbed": True}


def own_commands():
    """The names of say-once's own slash commands: the file names in `commands/`."""
    folder = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "commands")
    try:
        return {n[:-3] for n in os.listdir(folder) if n.endswith(".md")}
    except OSError:
        return set()


def is_own_command(prompt):
    """True when the first line is `/say-once:<command>`, with or without arguments."""
    if not isinstance(prompt, str):
        return False
    m = re.match(r"\s*/say-once:([A-Za-z0-9_-]+)(?=\s|$)", prompt)
    return bool(m) and m.group(1) in own_commands()


# ---------------------------------------------------------------- capture (gap 1)

CAPTURE_FILE = "captured.json"  # in the per-person data folder, never in the project
CAPTURE_LOCK = "captured.lock"  # held around every change to it (review finding 9)
CAPTURE_MAX = 20


# A word that makes a sentence a rule, not a task (review finding 3): a plain order ("Also delete
# the dist folder") is work for this turn and is never captured.
_RULE_CUE = re.compile(
    r"\b(?:don'?t|do\s+not|never|always|must|mustn'?t|no\s+longer|any\s*more|only\s+ever|"
    r"forbidden|banned|not\s+allowed|off[- ]limits|read-only|prefer)\b", re.I)

# Review finding 3, found live: "do not save anything yet" or "don't commit for now" holds a rule
# cue but binds only this turn. Such a sentence is a task, unless a strong cue ("from now on", "we
# decided") makes it a standing rule anyway.
_THIS_TURN = re.compile(
    r"\byet\b|\bfor\s+now\b|\b(?:this|one)\s+(?:once|time)\b|\bonly\s+once\b|\bright\s+now\b|"
    r"\bin\s+(?:this|your|the\s+next)\s+(?:reply|answer|response|turn|message)\b|"
    r"\b(?:today|tonight)\b|\btemporar\w*", re.I)


def rule_sentences(prompt):
    """The sentences of a prompt that carry a rule cue (a strong cue, always/never as an order,
    "we use", "must", "don't" ...), joined, in the person's own words; "" when none does. A
    neighbouring task sentence is left out (review finding 3)."""
    if not isinstance(prompt, str):
        return ""
    text = prompt.replace("’", "'")
    keep = []
    for sentence in _SENTENCE_END.split(text):
        sentence = " ".join(sentence.split())
        if not sentence or _is_question(sentence):
            continue
        if _STRONG.search(sentence):
            keep.append(sentence)
        elif _THIS_TURN.search(sentence):
            continue
        elif _ORDER.search(sentence) or _RULE_STATEMENT.search(sentence) \
                or _RULE_CUE.search(sentence):
            keep.append(sentence)
    out = " ".join(keep)
    if len(out) > store_mod.TEXT_MAX:
        out = out[:store_mod.TEXT_MAX].rsplit(" ", 1)[0]
    return out


def _capture_path(ctx):
    data = getattr(ctx, "data_dir", None)
    return os.path.join(data, CAPTURE_FILE) if data else None


ENDED_MAX = 50  # sessions remembered as ended, newest last
# A capture whose session never said it ended (a crash, a killed terminal) is settled once it is
# as old as a session file the prune deletes: that session's marks are gone by then anyway.
CAPTURE_STALE = state.SESSION_MAX_AGE


def _capture_data(ctx):
    path = _capture_path(ctx)
    data = state.load(path) if path else {}
    items = data.get("items")
    items = [i for i in items if isinstance(i, dict) and isinstance(i.get("text"), str)
             and isinstance(i.get("at"), str) and store_mod.STAMP_RE.match(i["at"])] \
        if isinstance(items, list) else []
    ended = data.get("ended")
    ended = [e for e in ended if isinstance(e, str) and store_mod.SESSION_RE.match(e)] \
        if isinstance(ended, list) else []
    return items, ended


def _captured(ctx):
    return _capture_data(ctx)[0]


@contextlib.contextmanager
def _capture_lock(ctx):
    """The lock on captured.json, for a read-modify-write of it; nothing without a data folder."""
    path = _capture_path(ctx)
    if not path:
        yield
        return
    with state.lock_file(os.path.join(os.path.dirname(path), CAPTURE_LOCK)):
        yield


def _save_captured(ctx, items, ended=None):
    path = _capture_path(ctx)
    if path:
        if ended is None:
            ended = _capture_data(ctx)[1]
        state.save(path, {"items": items[-CAPTURE_MAX:], "ended": ended[-ENDED_MAX:]})


# The capture screen (review finding 1, ADR 0023). The scrubber knows secret shapes; a password
# such as "hunter2-Pa55word" has none, so a capture is also doubted on a credential word or on a
# token that looks like a value: letters mixed with digits, symbols inside a word, or a long
# random-looking word. A doubt costs only the automatic save (Claude is still asked to save the
# rule); a miss would put a credential in the project's versioned files, so the screen leans hard
# towards doubt.
_CREDENTIAL_WORD = re.compile(
    r"\b(?:pass(?:word|wd|phrase|code)s?|\w+pass(?:word|wd)?|pwd|pw|pins?|passcodes?|"
    r"secrets?|\w*tokens?|(?:api[-_ ]?)?keys?|\w+key|credentials?|creds|bearer|"
    r"auth(?:entication|orization|orize)?|log\s*ins?|logins?|sign\s*ins?|signin|usernames?|"
    r"user\s+names?|otp|2fa|mfa|ssh|private|cookies?|sessions?\s+ids?)\b"
    r"|\bpass\s*[:=]|\bpass\s+(?:is|was|for)\b|\bwith\s+pass\b", re.I)
_VALUE_EDGE = "\"'`()[]{}<>,.;:!?"
_SYMBOL_INSIDE = re.compile(r"\w[@#$%^&*!~+=|\\][\w@#$%^&*!~+=|\\]")


def _value_like(token):
    tok = token.strip(_VALUE_EDGE)
    if len(tok) < 4:
        return False
    if re.search(r"[A-Za-z]", tok) and re.search(r"\d", tok):
        return True
    if _SYMBOL_INSIDE.search(tok):
        return True
    letters = re.sub(r"[^A-Za-z]", "", tok)
    if len(letters) >= 12 and any(c.isupper() for c in letters[1:]) \
            and any(c.islower() for c in letters):
        return True
    return False


def may_hold_credential(text):
    """True when the words may hold a credential: a credential word (password, token, key, secret,
    log in ...) or a word that looks like a value. Conservative on purpose (ADR 0023)."""
    if not isinstance(text, str):
        return False
    text = text.replace("\u2019", "'")
    if _CREDENTIAL_WORD.search(text):
        return True
    return any(_value_like(t) for t in text.split())


DOUBT_NOTE = (" say-once did not keep these words: they may hold a credential (a password, token, "
              "key or login). It will not save them on its own. If this is a rule, ask the person "
              "and save it with `say-once add` without the credential; never put the value in it.")


def capture(ctx, prompt):
    """Keep the rule a prompt states, with who and when, until the turn saves one (gap 1).
    Returns "kept", "doubt" (nothing written: the words may hold a credential) or None.
    Nothing is kept when the scrubber finds anything in it, or when the screen doubts it: a
    credential is never written (review finding 1)."""
    path = _capture_path(ctx)
    text = rule_sentences(prompt)
    if not path or not text:
        return None
    if may_hold_credential(prompt):
        return "doubt"
    env = secrets.load_env_values(ctx.root)
    clean, hits = secrets.scrub(prompt, env)
    if hits or clean != prompt:
        return "doubt"
    name = _git(ctx.root, "config", "user.name") or ""
    if name and (secrets.scrub(name, env)[1] or len(name) > SAID_BY_MAX or not name.isprintable()):
        name = ""
    with _capture_lock(ctx):
        items = [i for i in _captured(ctx) if i.get("text") != text]
        items.append({"session_id": ctx.session_id, "at": store_mod.stamp(ctx.now), "by": name,
                      "text": text})
        _save_captured(ctx, items)
    return "kept"


def drop_captured(ctx):
    """This session saved or dismissed a rule: its captures are settled."""
    with _capture_lock(ctx):
        items = _captured(ctx)
        keep = [i for i in items if i.get("session_id") != ctx.session_id]
        if len(keep) != len(items):
            _save_captured(ctx, keep)


def _plain_words(text):
    return " ".join(re.findall(r"[a-z0-9]+", (text or "").lower()))


def _same_words(a, b):
    """True when one plain-word string holds the other whole (word boundaries kept): a rule saved
    as "use pnpm not npm" settles the capture "from now on use pnpm not npm", and the reverse."""
    if not a or not b:
        return False
    a, b = " %s " % a, " %s " % b
    return a in b or b in a


def on_SessionEnd(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    """The session ended: its captures may now be promoted by the next session (ADR 0023)."""
    if ctx.session_id == "unknown" or not _capture_path(ctx):
        return None
    with _capture_lock(ctx):
        items, ended = _capture_data(ctx)
        if ctx.session_id not in ended:
            _save_captured(ctx, items, ended + [ctx.session_id])
    return None


def _ended(item, ended, ctx):
    sid = item.get("session_id")
    if sid == ctx.session_id:
        return False  # never this session's own captures: a compact, a resume or a clear
    if isinstance(sid, str) and sid != "unknown" and sid in ended:
        return True
    try:
        when = datetime.datetime.strptime(item["at"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
    except ValueError:
        return False
    return (ctx.now - when).total_seconds() > CAPTURE_STALE


def promote_captured(ctx, store):
    """`_promote_captured` under the capture lock (review finding 9)."""
    with _capture_lock(ctx):
        return _promote_captured(ctx, store)


def _promote_captured(ctx, store):
    """SessionStart: save every capture that an ended session left unsaved, as the person's rule
    with their words, name and time (ADR 0021, 0023). Returns the new rules. A capture of a session
    that has not ended (another live session, or this one after a compact or resume) waits. A
    capture already settled is dropped, not saved twice: its words are inside a rule's text or
    quote, or its session saved a rule after it."""
    items, ended = _capture_data(ctx)
    if ctx.session_id in ended:  # this session is live again (a resume)
        ended = [e for e in ended if e != ctx.session_id]
        _save_captured(ctx, items, ended)
    if not items:
        return []
    rules = store.list(None)
    known = []
    for r in rules:
        known.append(_plain_words(r["text"]))
        known.append(_plain_words(r["source"].get("quote")))
    saved, waiting = [], []
    for item in items:
        if not _ended(item, ended, ctx):
            waiting.append(item)
            continue
        words = _plain_words(item["text"])
        if not words or any(_same_words(words, k) for k in known):
            continue
        sid = item.get("session_id")
        if isinstance(sid, str) and sid != "unknown" and any(
                r["source"].get("session_id") == sid and r["said_at"] >= item["at"] for r in rules):
            continue
        sid = item.get("session_id")
        when = datetime.datetime.strptime(item["at"], "%Y-%m-%dT%H:%M:%SZ").replace(
            tzinfo=datetime.timezone.utc)
        by = item.get("by") if isinstance(item.get("by"), str) else ""
        try:
            rule = store_mod.Store(ctx.root, now=when, data_dir=getattr(ctx, "paths_dir", None)).add({
                "text": item["text"], "said_by": "person", "said_by_name": by,
                "source": {"session_id": sid if isinstance(sid, str)
                           and store_mod.SESSION_RE.match(sid) else "unknown",
                           "quote": item["text"]}})
        except store_mod.RuleError:
            continue
        known.append(words)
        saved.append(rule)
    _save_captured(ctx, waiting, ended)
    return saved


_PROMOTED_HEAD = ("say-once", "saved", "these", "rules", "the", "person", "stated", "in", "an",
                  "earlier", "session,", "where", "they", "were", "not", "saved", "(their",
                  "words,", "name", "and", "time", "are", "kept):")


def promoted_lines(rules, env):
    if not rules:
        return []
    lines = [" ".join(_PROMOTED_HEAD)]
    for r in rules:
        r = _scrubbed_rule(r, env)
        lines.append("- %s (said by %s, %s; id %s)" % (r["text"], common.who(r), r["said_at"][:10],
                                                        r["id"]))
    lines.append(paths.own_commands(
        "If one is not a rule, run `say-once forget <id>`; when its reason is known, "
        "`say-once why <id> \"<reason>\"`; if it should apply only to some folders or commands, "
        "save it again with a scope and `--supersedes <id>`."))
    return lines


def cmd_dismiss(argv, ctx):
    """Settle this session's captures without a rule (the hook drops them after this command) and
    say which words that silences, so Claude can tell the person (review finding 9). The command
    reads the hook's data folder only when SAY_ONCE_DATA names it (main._cli_data_dir); it never
    writes there."""
    p = Parser(prog="say-once dismiss", allow_abbrev=False,
               description="The person's words this turn are not a rule: do not save them.")
    p.parse_args(argv)
    words = []
    folder = getattr(ctx, "paths_dir", None)
    if folder and ctx.session_id != "unknown":
        data = state.load(os.path.join(folder, CAPTURE_FILE))
        items = data.get("items") if isinstance(data.get("items"), list) else []
        words = [i["text"] for i in items if isinstance(i, dict)
                 and i.get("session_id") == ctx.session_id and isinstance(i.get("text"), str)]
    if words:
        say(ctx, "dismissed: say-once will not save these words of the person as a rule:")
        for text in words:
            say(ctx, '  "%s"' % " ".join(text.split()))
        say(ctx, "Tell the person, in one line, that these words were not saved as a rule.")
    else:
        say(ctx, "dismissed: what the person said this session is not saved as a rule. Tell the "
            "person, in one line, which of their words this was about.")
    return 0


COMMANDS["dismiss"] = cmd_dismiss


def on_UserPromptSubmit(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    if is_own_command(payload.get("prompt")):
        # Running a command is no decision, and a strong prompt whose turn never reached Stop
        # must not make this turn's Stop block.
        state.reset(ctx, "pending")
        state.reset(ctx, "pending_count")
        return None
    strength = cue_strength(payload.get("prompt"))
    if strength is None:
        return None
    if strength == "weak" and not rule_shaped(payload.get("prompt")):
        return None  # a cue word in a question or a plain statement: no nudge (gap 7)
    if strength == "strong":
        count = state.get(ctx, "pending_count", 0)
        count = count + 1 if isinstance(count, int) else 1
        state.set(ctx, "pending_count", count)
        state.set(ctx, "pending", count)
        try:
            kept = capture(ctx, payload.get("prompt"))
        except Exception:
            kept = None  # capture fails open: the nudge and the Stop backstop still stand
        if kept == "kept":
            return {"context": paths.own_commands(NUDGE + CAPTURED_NOTE)}
        if kept == "doubt":
            return {"context": paths.own_commands(NUDGE + DOUBT_NOTE)}
    return {"context": paths.own_commands(NUDGE)}


_SEPARATOR = re.compile(r"&&|\|\||[;|\n]")


def _split_segments(command):
    """Shell splitter: cut on `&&`, `||`, `;`, `|` and newlines outside quotes.

    A separator inside single or double quotes (`--text "use pnpm; not npm"`) does not cut, and
    a backslash outside single quotes escapes the next character. A lone `&` does not cut. When a
    quote is left open, the command is cut at every separator, quoted or not, as before: a
    `say-once` call hidden after an open quote is still found. That is enough for finding a
    `say-once` call (here and in enforce.cli_calls), where the words are read afterwards with
    shlex; it must not be used to decide what a command writes."""
    out, start, i, quote, n = [], 0, 0, None, len(command)
    while i < n:
        c = command[i]
        if quote == "'":
            if c == "'":
                quote = None
        elif c == "\\":
            i += 1
        elif quote == '"':
            if c == '"':
                quote = None
        elif c in "'\"":
            quote = c
        else:
            m = _SEPARATOR.match(command, i)
            if m:
                out.append(command[start:i])
                start = i = m.end()
                continue
        i += 1
    if quote is not None:
        return [s for s in _SEPARATOR.split(command) if s.strip()]
    out.append(command[start:])
    return [s for s in out if s.strip()]


def is_save_command(command, words_allowed=None):
    """True when any segment of a Bash command runs `say-once <add|why|strike|forget|dismiss>`
    (or one of `words_allowed`)."""
    allowed = SAVE_WORDS if words_allowed is None else words_allowed
    if not isinstance(command, str):
        return False
    for segment in _split_segments(command):
        try:
            words = shlex.split(segment)
        except ValueError:
            words = segment.split()
        while words and re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", words[0]):
            words = words[1:]
        if len(words) >= 2 and os.path.basename(words[0]) == "say-once" \
                and words[1] in allowed:
            return True
    return False


def on_PostToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    if payload.get("tool_name") != "Bash":
        return None
    tool_input = payload.get("tool_input") or {}
    if isinstance(tool_input, dict) and is_save_command(tool_input.get("command")):
        state.reset(ctx, "pending")
        if is_save_command(tool_input.get("command"), SETTLE_WORDS):
            try:
                drop_captured(ctx)
            except Exception:
                pass
        _mark_shown(ctx, _response_text(payload.get("tool_response")))
    return None


_FAILED_SAVED = re.compile(r"(?m)^saved (r\d{8}-[0-9a-f]{6})\s*$")


def _response_text(response):
    if isinstance(response, dict):
        response = response.get("stdout")
    return response if isinstance(response, str) else ""


def _mark_shown(ctx, text):
    """The session that saved a rule was just told it: mark each `saved r<id>` line whose rule
    this session stored as shown, so its first in-scope write is not refused. The key is the one
    compaction clears. Proof is the line plus the rule in the store; a failure changes nothing."""
    try:
        if ctx.session_id == "unknown":
            return
        store = common.store(ctx)
        for rule_id in _FAILED_SAVED.findall(text):
            rule = store.get(rule_id)
            if rule is not None and rule["status"] == "active" \
                    and rule["source"].get("session_id") == ctx.session_id:
                state.add_item(ctx, "shown", rule_id)
    except Exception:
        pass


def on_PostToolUseFailure(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    """A save inside a Bash call that failed overall still counts, but only on proof: a save
    command, a `saved r<id>` line in the error text, and that rule stored by this session."""
    try:
        if payload.get("tool_name") != "Bash":
            return None
        tool_input = payload.get("tool_input")
        if not isinstance(tool_input, dict) or not is_save_command(tool_input.get("command")):
            return None
        error = payload.get("error")
        m = _FAILED_SAVED.search(error) if isinstance(error, str) else None
        if not m:
            return None
        rule = common.store(ctx).get(m.group(1))
        if rule is None or ctx.session_id == "unknown" \
                or rule["source"].get("session_id") != ctx.session_id:
            return None
        state.reset(ctx, "pending")
        drop_captured(ctx)
        _mark_shown(ctx, error)
    except Exception:
        pass
    return None


def on_Stop(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    if not state.get(ctx, "pending"):
        return None
    state.reset(ctx, "pending")
    if payload.get("stop_hook_active"):
        return None
    return {"block": paths.own_commands(STOP_BLOCK)}
