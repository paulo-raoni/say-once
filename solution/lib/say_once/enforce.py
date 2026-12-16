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

from __future__ import annotations

import fnmatch
import os
import re
import shlex
import stat
import time

from say_once import common, gitrun, guard, paths, remember, scope, secrets, state
from say_once import store as store_mod
from say_once.cli import Parser

TYPE_CHECKING = False
if TYPE_CHECKING:
    from typing import Any, Optional

STRUCK = "struck"          # ids struck automatically this turn
ANNOUNCED = "announced"    # ids whose block was announced this session
UNBLOCK_OK = "unblock_ok"  # ids the person asked to lift this turn
NAMED = "named"            # ids the person's prompt named this turn

STRIKES_TO_BLOCK = 2  # a softer preference; a rule worded as never/always/forbidden takes 1
WRITE_TOOLS = ("Write", "Edit", "MultiEdit", "NotebookEdit")
LIFT_VERBS = ("unblock", "forget", "supersede")
_LIFT_WORDS = re.compile(r"\b(?:unblock|lift|forget|retire|supersede|replace)", re.I)
_ID_IN_TEXT = re.compile(r"\b(?:r\d{8}-[0-9a-f]{6}|w-[0-9a-f]{8})\b")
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


# A rule worded as an absolute (gap 6): its first break is refused, not a strike of two.
_HARD = re.compile(
    r"\b(?:never|always|forbidden|forbid|prohibited|banned|must\s+not|mustn'?t|not\s+allowed|"
    r"under\s+no\s+circumstances|off[- ]limits)\b", re.I)


HARD_OFF_ENV = "SAY_ONCE_HARD_RULES"  # "off": every rule takes two strikes, as before gap 6


def is_hard(rule):
    """True when the rule's text says never, always, forbidden, must not ... (not a preference).
    Always False when the person set SAY_ONCE_HARD_RULES=off."""
    if os.environ.get(HARD_OFF_ENV, "").strip().lower() in ("off", "0", "no", "false"):
        return False
    return bool(_HARD.search(" ".join(str(rule.get("text") or "").split()).replace("\u2019", "'")))


def precise(rule, check):
    """True when `check` refuses exactly what the rule's text forbids (review finding 5, ADR 0025):
    a path check (derived from a text that forbids changing that path), or a command check whose
    prefix is the whole command the text names after a negation ("never kubectl apply" ->
    `kubectl apply`, never the bare `kubectl`)."""
    if not isinstance(check, dict):
        return False
    if check.get("tool") != "Bash":
        return bool(check.get("glob"))
    prefix = check.get("prefix")
    if not isinstance(prefix, str) or not prefix.split():
        return False
    raw = str(rule.get("text") or "")
    text = " ".join(plain_words(raw).split())
    parts = _form_parts(raw, prefix)
    return forbids_command(text, prefix) \
        and {form for form, _ in parts} == {prefix} \
        and all(exact for _, exact in parts)


def strikes_to_block(rule, check=None):
    """Strikes that make the rule a block: 1 for a rule worded as an absolute whose check is
    precise (`check`, else the rule's own), else 2."""
    check = check if check is not None else rule.get("check")
    return 1 if is_hard(rule) and precise(rule, check) else STRIKES_TO_BLOCK


# What a person says for a one-off exception (which never lifts a block: that is the person's own
# `/say-once:unblock`).
_ONE_OFF = re.compile(r"\b(?:just\s+)?(?:this|one)\s+(?:once|time)\b|\bonly\s+once\b|\bfor\s+now\b|"
                      r"\btemporar\w*|\bjust\s+for\s+(?:this|today|now)\b|\bexception\b", re.I)


# Review finding 7 (ADR 0025): only a lift or a contradiction lets Claude replace a block by wording.
# "Instead of touching legacy, put the change in src/" shares a word with "Never edit legacy/" and
# holds "instead", yet it repeats the rule.
_CLAUSES = re.compile(r"[,;:!?]+|\.(?:\s|$)|\s+(?:and|but|so)\s+", re.I)
_NEGATING = re.compile(
    r"\b(?:never|not|no|don'?t|do\s+not|doesn'?t|won'?t|avoid|stop|skip|without|instead\s+of|"
    r"rather\s+than|away\s+from|leave|alone|frozen|off[- ]limits|forbidden|banned|must\s+not|"
    r"mustn'?t|can'?t|cannot|read-only)\b", re.I)
_STRONG_LIFT = re.compile(
    r"\b(?:no\s+longer|not\s+any\s*more|any\s*more|unblock\w*|lift\w*|retire\w*|supersed\w*|"
    r"(?:drop|forget|remove|replace)\s+(?:the|that|this)\s+(?:\w+\s+)?rule)\b", re.I)
_NEGATED_LIFT = re.compile(r"\b(?:never|don'?t|do\s+not|not)\s+(?:\w+\s+)?(?:unblock|lift|retire|"
                           r"supersede|drop|forget|remove|replace)", re.I)
_PERMITS = re.compile(r"\b(?:may|can|allowed|ok(?:ay)?\s+to|fine\s+to|feel\s+free|go\s+ahead|"
                      r"freely|again|is\s+ours|we\s+own)\b", re.I)
# Third review: a clause asked as a question ("Can you update the README that explains legacy?",
# "Is it ok to edit legacy/?") requests a task or asks leave; it grants nothing.
_ASKED = re.compile(
    r"\b(?:can|could|would|will|may|might|shall|should)\s+(?:you|u|ya|we|i|claude|someone|"
    r"anyone)\b|"
    r"^\s*(?:please\s+)?(?:is|are|do|does|did)\s+(?:you|we|i|it|claude)\b|"
    r"\bis\s+it\s+(?:ok(?:ay)?|fine|alright|all\s+right)\b", re.I)
# A question that asks for the lift itself ("Can you lift the legacy rule?", "Unblock the legacy
# rule please?") still lifts; one that asks about a lift ("Did you lift ...?", "Should we retire
# ...?", "Can you explain what lifting it would do?") does not.
_LIFT_VERB = r"(?:lift|unblock|retire|supersede|drop|forget|remove|replace)\b"
_ASKS_FOR_LIFT = re.compile(
    r"\b(?:can|could|would|will)\s+(?:you|u|ya)\s+(?:(?:please|just|now|kindly)\s+){0,2}"
    + _LIFT_VERB + r"|^\s*(?:please\s+)?" + _LIFT_VERB, re.I)
_DECIDES = re.compile(r"\b(?:from\s+now\s+on|we\s+use|we\s+decided|we\s+agreed|switch\w*\s+to|"
                      r"go(?:ing)?\s+back\s+to|actually)\b", re.I)
_RULE_NEGATIVE = re.compile(
    r"\b(?:never|don'?t|do\s+not|no|not|avoid|forbidden|prohibited|banned|must\s+not|mustn'?t|"
    r"off[- ]limits|frozen|alone|read-only)\b", re.I)


# Second review (ADR 0026): a permission lifts a forbidding rule only when it names the action the
# rule forbids. "You can read legacy files" permits reading, not editing; "you may edit anything
# else" permits everything but the rule's object.
_ACTION_KINDS = (
    frozenset(("edit", "edits", "editing", "touch", "touching", "change", "changing", "modify",
               "modifying", "write", "writing", "update", "updating", "alter", "rewrite",
               "refactor", "fix", "patch", "delete", "remove", "rename", "move")),
)
_ACTION_SKIP = frozenset(("ever", "to", "you", "we", "anyone", "again", "just", "really", "even",
                          "run", "use", "call"))
_EXCEPT = re.compile(r"\b(?:else|other|others|except|besides|apart\s+from|outside(?:\s+of)?|"
                     r"beyond|but\s+not)\b", re.I)


def _forbidden_actions(text):
    """The word right after each negation in the rule ("Never edit anything in legacy/" -> edit),
    widened to its kind (edit, touch, change ...); the run/use/call verbs are skipped to the tool
    they name. Empty when the rule names no such word."""
    out = set()
    for m in _RULE_NEGATIVE.finditer(text):
        for word in re.findall(r"[a-z][a-z0-9_'-]*", text[m.end():].lower())[:3]:
            if word in _ACTION_SKIP:
                continue
            out.add(word)
            break
    for kind in _ACTION_KINDS:
        if out & kind:
            out |= kind
    return out


def _clause_words(clause):
    return set(re.findall(r"[a-z][a-z0-9_'-]*", clause.lower()))


def contradicts(prompt, rule):
    """True when the prompt lifts or contradicts the rule (ADR 0022's supersede path, ADR 0025),
    not when it repeats it: a clause that shares a word with the rule and names a lift ("no longer",
    "lift the rule"), or, for a rule that forbids, permits the forbidden action itself ("you may
    edit legacy/ again", "from now on we use npm"), or, for a rule that requires, says not to do it.
    A prompt that repeats a forbidding rule in any clause ("Never touch legacy.") lifts nothing
    (ADR 0026), and a clause asked as a question permits nothing (third review)."""
    if not isinstance(prompt, str):
        return False
    prompt = prompt.replace("\u2019", "'")
    text = str(rule.get("text") or "").replace("\u2019", "'")
    ours = _content_words(text)
    negative = bool(_RULE_NEGATIVE.search(text))
    actions = _forbidden_actions(text) if negative else set()
    decides = bool(_DECIDES.search(prompt))
    pieces, pos = [], 0
    for m in _CLAUSES.finditer(prompt):
        pieces.append((prompt[pos:m.start()], "?" in m.group(0)))
        pos = m.end()
    pieces.append((prompt[pos:], False))
    asked = {}
    for c, question in pieces:
        if c and _content_words(c) & ours:
            asked[c] = asked.get(c, False) or question or bool(_ASKED.search(c))
    clauses = list(asked)
    if negative and any(_NEGATING.search(c) and not _STRONG_LIFT.search(c)
                        and _forbidden_words(text) & _content_words(c) for c in clauses):
        return False
    for clause in clauses:
        if _STRONG_LIFT.search(clause) and not _NEGATED_LIFT.search(clause) \
                and (not asked[clause] or _ASKS_FOR_LIFT.search(clause)):
            return True
        negated = bool(_NEGATING.search(clause))
        if negative and not negated and not asked[clause] \
                and (_PERMITS.search(clause) or decides) \
                and not _EXCEPT.search(clause) \
                and (not actions or actions & _clause_words(clause)):
            return True
        if not negative and negated and decides:
            return True
    return False


def _forbidden_words(text):
    """The content words of the rule's clauses that hold a negation: what the rule forbids
    ("Use pnpm, not npm" -> npm; "Never edit anything in legacy/" -> edit, anything, legacy)."""
    out = set()
    for clause in _CLAUSES.split(text):
        if clause and _RULE_NEGATIVE.search(clause):
            out |= _content_words(clause)
    return out


def born_blocked(rule):
    """A block that comes from the rule's wording alone: no break was ever counted."""
    return rule["mode"] == "block" and not rule["strikes"] and is_hard(rule)


def _rules(ctx):
    return [r for r in common.store(ctx).list("active") if scope.applies(r, ctx)]


def _has_state(ctx):
    return bool(getattr(ctx, "data_dir", None))


def _check_text(rule):
    check = rule["check"] or {}
    if check.get("prefix") and check.get("flag"):
        return "%s %s" % (check["prefix"], check["flag"])
    return check.get("prefix") or check.get("glob") or ""


def _blocks_what(rule, scrub=scope.plain):
    """What a block on this rule refuses, in words: the folder, or the code added there."""
    check = rule["check"] or {}
    if check.get("forbid"):
        return "adding `%s` under `%s`" % (scrub(check["forbid"]), scrub(check.get("glob", "")))
    return "`%s`" % scrub(_check_text(rule))


def _content_words(text):
    words = re.findall(r"[a-z][a-z0-9_'-]{2,}", (text or "").lower())
    return {w for w in words if w not in _STOP}


def _written():
    """The written-rules module, loaded when first needed (a hook that never reads a CLAUDE.md
    line does not pay for it)."""
    # Lazy; the cycle enforce <-> written stays: it also keeps written out of a hook that reads no
    # CLAUDE.md line, and a top-level import would change what secrets.own_text returns.
    from say_once import written
    return written


def _written_rules(ctx, saved, texts=False):
    try:
        return _written().load(ctx, texts=texts, saved=saved)
    except Exception:
        return []


def _is_written_id(word):
    return bool(_written().ID_RE.match(word))


def _written_where(rule, scrub):
    w = rule["written"]
    return "written in %s line %d, %s" % (scrub(w["file"]), w["line"], w["date"] or "no date")


def _written_body(rule, scrub):
    return '"%s" (%s)' % (scrub(" ".join(rule["text"].split())), _written_where(rule, scrub))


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
            found = [w for w in rest if store_mod.ID_RE.match(w) or _is_written_id(w)]
            operands = [w for w in rest if w and not w.startswith("-")]
            if not operands or not (store_mod.ID_RE.match(operands[0])
                                    or _is_written_id(operands[0])):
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

# Which rule gets which pattern, and when. A rule that forbids changing a path itself ("never edit
# generated/", "leave x alone", "frozen") gets its first path glob as `check` at `add`
# (derive_check). A rule about how to write code inside a path ("never use console.log") gets none.
# A rule that forbids a command gets `{"tool": "Bash", "prefix": ...}` from derive_command_check,
# not at `add` but when a call is first counted, so `add` stores nothing for it and the pattern is
# stored with the first strike: the text must negate every mention of the command ("never run npm
# publish by hand", "use pnpm, not npm") and hold no condition ("without approval", "unless Ana").
# A rule with no scope gets one only from a backticked command the text negates or from "never
# run/use <tool> <subcommand>". A line a person wrote in CLAUDE.md gets its check from
# written.extract_line, which calls these same matchers, and is never saved or copied.
# `npm run lint` is a prefix of the correct `npm run lint --
# --fix=false`, so a rule that also recommends a command with the same prefix gets none.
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


NEGATIONS = frozenset(("never", "don't", "dont", "not", "no", "avoid", "stop", "cannot", "can't",
                        "shouldn't", "mustn't"))
_INSTEAD_OF = _Lazy(r"\binstead\s+of$", re.I)
CMD_CONDITIONAL = _Lazy(
    r"\b(?:without|unless|except|before|after|until|if|ask|asking|confirm|approval|approve|"
    r"permission|requires?)\b", re.I)
CLAUSE_END = _Lazy(r"[,;:!?]|\.(?:\s|$)")
BANNED_AFTER = _Lazy(r"^\s*(?:is|are)\s+(?:forbidden|banned|not\s+allowed|deprecated)\b", re.I)
BACKTICKED = _Lazy(r"`([^`\n]+)`")
_NEGATED_RUN = _Lazy(
    r"\b(?:never|don'?t|do\s+not|must\s+not|should\s+not|shouldn'?t|can'?t|cannot)\s+"
    r"(?:ever\s+)?(?:run|use)\s+(?P<what>[^,;:!?\n]*?)(?=[,;:!?]|\.(?:\s|$)|$)", re.I)
CMD_WORD = _Lazy(r"^[a-z0-9][a-z0-9._-]*$", re.I)
CMD_TAIL = frozenset(("by", "hand", "directly", "manually", "yourself", "here", "now", "again",
                       "anymore", "ever", "locally"))
# The tools a rule without scope can name by their first word.
TOOLS = frozenset((
    "npm", "npx", "pnpm", "yarn", "bun", "deno", "node", "pip", "pip3", "python", "python3",
    "poetry", "uv", "cargo", "go", "make", "git", "gh", "docker", "docker-compose", "kubectl",
    "terraform", "helm", "brew", "apt", "apt-get", "dotnet", "mvn", "gradle", "bundle", "gem",
    "rake", "composer", "flyway", "sam", "serverless", "aws", "gcloud", "az", "vercel",
    "firebase"))


def plain_words(text):
    """The text with backticks, double quotes and quoting apostrophes turned into spaces."""
    return re.sub(r"[`\"]|(?<!\w)'|'(?!\w)", " ", text.replace("\u2019", "'"))


def negated_before(clause_before):
    words = clause_before.lower().split()[-4:]
    if any(w.strip(".()") in NEGATIONS for w in words):
        return True
    return bool(_INSTEAD_OF.search(" ".join(words)))


def forbids_command(text, prefix):
    """True when every whole-word mention of `prefix` in `text` is negated, there is one, and the
    text holds no condition. `pnpm` holds no mention of `npm`."""
    if not prefix.split() or CMD_CONDITIONAL.search(text):
        return False
    pattern = r"(?<![\w.-])" + r"\s+".join(re.escape(w) for w in prefix.split()) + r"(?![\w-])"
    found = False
    for m in re.finditer(pattern, text, re.I):
        start = 0
        for c in CLAUSE_END.finditer(text, 0, m.start()):
            start = c.end()
        end = CLAUSE_END.search(text, m.end())
        after = text[m.end():end.start() if end else len(text)]
        if not (negated_before(text[start:m.start()]) or BANNED_AFTER.search(after)):
            return False
        found = True
    return found


# Words after a forbidden command that are not part of it ("never kubectl apply by hand").
_NOT_SUBCOMMAND = frozenset((
    "in", "on", "at", "for", "to", "into", "from", "with", "without", "by", "and", "or", "but",
    "the", "a", "an", "any", "this", "that", "these", "those", "it", "its", "here", "there", "now",
    "again", "anymore", "ever", "directly", "manually", "yourself", "locally", "please", "only",
    "is", "are", "was", "be", "because", "since", "when", "while", "use", "run", "instead", "of",
    "either", "neither", "nor", "so", "then", "first", "anywhere", "everywhere"))
_SUBCOMMAND = _Lazy(r"^(?:[a-z][a-z0-9._:-]*|--?[a-z][a-z0-9-]*)$")


# Second review (ADR 0026): words that qualify a forbidden command with what a prefix check cannot
# see ("never run kubectl in production", "on the prod cluster", "from your shell"). Third review:
# also "with --force", "as root", "like that", "twice"; a qualifier ends the command.
_QUALIFIERS = frozenset((
    "in", "on", "at", "from", "against", "inside", "within", "outside", "during", "via", "through",
    "to", "into", "for", "when", "while", "where", "whenever", "unless", "if", "except", "with",
    "as", "like", "twice", "using", "over", "after", "before", "until", "under", "across",
    "globally"))
# Third review: the only words that may follow a forbidden command in its clause and leave the
# check precise: a reason ("never kubectl apply because CI deploys"). Any other word may narrow what
# the text forbids, so a prefix check would refuse more than it; after "or" or "and" a qualifier may
# still follow ("never git push or merge directly to main").
_NEUTRAL_AFTER = frozenset(("because", "since"))
FORM_WORDS_MAX = 3  # subcommand and flag words carried on after the prefix ("compose down -v")


def _as_written(word, inside, flagged):
    """A carried word as the check should hold it. A short flag keeps its case (`-D` is not `-d`),
    and so does a flag's value in backticks (`git reset --hard HEAD`); a long flag and any other
    word are lowercased, as prose may be in capitals ("NEVER GIT PUSH --FORCE", `kubectl Apply`)."""
    if word.startswith("--"):
        return word.lower()
    if word.startswith("-") or inside and flagged:
        return word
    return word.lower()


def _form_parts(text, prefix):
    """(form, exact) for each negated mention of `prefix` in the rule's `text`: the form is the
    mention carried on with the subcommand and flag words that follow it in its clause and, for a
    mention in backticks, inside them (at most FORM_WORDS_MAX), cased by _as_written; `exact` is
    False when
    the form was cut short or any word but a reason follows it, so a prefix check would refuse more
    than the text forbids."""
    norm = " ".join(str(text).replace("\u2019", "'").split())
    # Third review: a command in backticks ends where they do ("never `git push` straight to
    # main" forbids `git push`). plain_words keeps every offset, so the spans (trimmed of the
    # spaces inside the backticks) hold in `text`.
    quoted = []
    for q in BACKTICKED.finditer(norm):
        body = q.group(1)
        quoted.append((q.start(1) + len(body) - len(body.lstrip()),
                       q.end(1) - len(body) + len(body.rstrip())))
    text = plain_words(norm)
    pattern = r"(?<![\w.-])" + r"\s+".join(re.escape(w) for w in prefix.split()) + r"(?![\w-])"
    out = []
    for m in re.finditer(pattern, text, re.I):
        end = CLAUSE_END.search(text, m.end())
        stop = end.start() if end else len(text)
        cut, in_quotes = m.end(), False  # where the words in backticks end
        span = next(((s, e) for s, e in quoted if s <= m.start() and m.end() <= e), None)
        if span is not None:
            end_ = span[1]
            for s, e in quoted:  # spans that follow at once go on with it ("`git` `push` `-f`")
                if s >= end_ and not text[end_:s].strip():
                    end_ = e
            # A tool alone in backticks with no span after it carries on into the words after it
            # ("never `npm` publish").
            if end_ > m.end() or " " in prefix.strip():
                cut, in_quotes = min(end_, stop), True
        rest = [(w, True) for w in text[m.end():cut].split()] + \
            [(w, False) for w in text[cut:stop].split()]
        words = [prefix]
        exact = True
        flagged = prefix.split()[-1].startswith("-")
        i = 0
        while i < len(rest):
            word, inside = rest[i]
            bare = word.lower()
            if bare in _NOT_SUBCOMMAND or bare in _QUALIFIERS or bare in CMD_TAIL \
                    or not _SUBCOMMAND.match(bare):
                break
            # Outside backticks a word after a flag is its value or prose ("git reset --hard
            # uncommitted work"), and after a command in backticks only flags go on with it
            # ("never `git push` --force").
            if not inside and (flagged or in_quotes) and not bare.startswith("-"):
                break
            if i == FORM_WORDS_MAX:
                exact = False
                break
            words.append(_as_written(word, inside, flagged))
            flagged = flagged or bare.startswith("-")
            i += 1
        tail = [w.lower() for w, _ in rest[i:] if w.lower() not in CMD_TAIL and w.lower() != "by"]
        if tail and tail[0] not in _NEUTRAL_AFTER:
            exact = False
        out.append((" ".join(words), exact))
    return out


def _forbidden_forms(text, prefix):
    """Each negated mention of `prefix` in `text`, carried on with the subcommand and flag words
    that follow it in its clause (at most FORM_WORDS_MAX), cased by _as_written: "never kubectl
    apply" gives {"kubectl apply"}. One element means every mention forbids the same command."""
    return {form for form, _ in _form_parts(text, prefix)}


def _free_text_candidates(raw):
    """The command prefixes a rule with no scope may forbid: each backticked span, then each
    "never run/use <tool> <subcommand>" that ends its clause."""
    for m in BACKTICKED.finditer(raw):
        span = " ".join(m.group(1).split())
        if span and CMD_WORD.match(span.split()[0]):
            yield span
    for m in _NEGATED_RUN.finditer(plain_words(raw)):
        words = m.group("what").split()
        while words and words[-1].lower() in CMD_TAIL:
            words.pop()
        # "never run kubectl in production" names no command a prefix can check (ADR 0026).
        if any(w.lower() in _QUALIFIERS for w in words[1:]):
            continue
        if 2 <= len(words) <= 3 and words[0].lower() in TOOLS \
                and all(CMD_WORD.match(w) for w in words):
            yield " ".join(words)


def derive_command_check(rule):
    """The `{"tool": "Bash", "prefix": ...}` a rule that forbids a command gets, or None."""
    if rule.get("check"):
        return None
    scope_ = rule.get("scope") or {}
    text = " ".join(plain_words(rule.get("text", "")).split())
    if scope_.get("commands"):
        candidates = scope_["commands"]
    elif store_mod.is_global(rule):
        candidates = _free_text_candidates(" ".join(rule.get("text", "").split()))
    else:
        return None
    for prefix in candidates:
        if isinstance(prefix, str) and forbids_command(text, prefix):
            # The command the text forbids, not a shorter prefix of it (review finding 5): a
            # rule against `kubectl apply` scoped to `kubectl` must not catch `kubectl get pods`.
            forms = _forbidden_forms(rule.get("text", ""), prefix)
            if len(forms) == 1:
                (form,) = forms
                if len(form) > len(prefix) and form.startswith(prefix):
                    prefix = prefix + form[len(prefix):]
            return {"tool": "Bash", "prefix": prefix}
    return None


# ---------------------------------------------------------------- what breaks a rule

def _segments(command, root, cwd):
    """[(words, redirect targets, cwd)] per Bash segment, following `cd`.

    Segments come from scope.split_segments, so enforce and scope agree on
    what a command writes. cli_calls below uses remember's splitter instead, because
    it only looks for the `say-once` word."""
    out = []
    for tokens in scope.split_segments(command):
        words, targets = scope._split_redirects(scope.strip_assignments(tokens))
        if words and words[0] in ("cd", "pushd") and not targets:
            if len(words) > 1 and words[1] != "-":
                cwd = os.path.normpath(os.path.join(
                    cwd, os.path.expanduser(scope.paths.from_bash(words[1]))))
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


GIT_TIMEOUT = 3  # seconds for one git call here (is a file untracked?)


def _git_out(root, *args):
    """The output of a git call, or None when it fails."""
    result = gitrun.run(root, args, GIT_TIMEOUT)
    return result[1] if result is not None and result[0] == 0 else None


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


# Files that state a rule are not code the rule is about.
_RULE_FILES = ("CLAUDE.md", "CLAUDE.local.md")  # as guard.INSTRUCTION_NAMES
CODE_READ_MAX = 1 << 20  # the largest file a code check reads: 1 MiB


def _disk_count(path, code):
    """How many times `code` is in the file at `path`: 0 when there is no file, None when the file
    cannot be compared (a symlink, not a plain file, over 1 MiB, unreadable)."""
    try:
        info = os.lstat(path)
    except FileNotFoundError:
        return 0
    except OSError:
        return None
    if not stat.S_ISREG(info.st_mode) or info.st_size > CODE_READ_MAX:
        return None
    try:
        with open(path, "rb") as f:
            return f.read(CODE_READ_MAX + 1).decode("utf-8", "replace").count(code)
    except OSError:
        return None


def _str_count(text, code):
    return text.count(code) if isinstance(text, str) else 0


def _code_breaks(check, tool, tool_input, root, cwd, response, post):
    """"sure" when the call adds the check's code inside its glob, else None.

    Reads only what the call carries, with one exception: a Write that holds the code is compared
    with the file it replaces, so a rewrite that keeps an old line is not a break. Before the call
    that file is on disk; after it, the tool's response carries it as `originalFile` (null for a new
    file). A response without that key is not read: no strike. Edit and MultiEdit compare the
    code's count in `new_string` with `old_string`. Every other tool is None: a shell write cannot
    be read reliably, and `say-once check` finds it afterwards."""
    if tool not in ("Write", "Edit", "MultiEdit"):
        return None
    path = tool_input.get("file_path")
    if not isinstance(path, str):
        return None
    rel = scope.relpath_of(path, root, cwd)
    if rel is None or os.path.basename(rel) in _RULE_FILES \
            or not scope.in_scope(check["glob"], rel, root):
        return None
    code = check["forbid"]
    if tool == "Write":
        added = _str_count(tool_input.get("content"), code)
        if not added:
            return None
        if post:
            if not isinstance(response, dict) or "originalFile" not in response:
                return None
            before = _str_count(response["originalFile"], code)
        else:
            full = os.path.expanduser(path)
            before = _disk_count(full if os.path.isabs(full)
                                 else os.path.join(cwd or root, full), code)
        return "sure" if before is not None and added > before else None
    if tool == "Edit":
        edits = [tool_input]
    else:
        edits = [e for e in (tool_input.get("edits") or []) if isinstance(e, dict)] \
            if isinstance(tool_input.get("edits"), list) else []
    gained = sum(_str_count(e.get("new_string"), code) - _str_count(e.get("old_string"), code)
                 for e in edits)
    return "sure" if gained > 0 else None


def breaks(rule, tool, tool_input, root, cwd, response=None, post=False):
    """"sure" when the call breaks the rule's check, "maybe" when a Bash command only touches its
    glob in some other way, else None. A segment that runs the say-once CLI is never a break.
    `response` and `post` are for a code check: see _code_breaks."""
    check = rule.get("check")
    if not check or not isinstance(tool_input, dict):
        return None
    if check.get("forbid"):
        return _code_breaks(check, tool, tool_input, root, cwd, response, post)
    glob, prefix, flag = check.get("glob"), check.get("prefix"), check.get("flag")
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
        if prefix and scope.prefix_matches(prefix, words) and (not flag or flag in words):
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

def on_UserPromptSubmit(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        if not _has_state(ctx):
            return None
        for key in (STRUCK, UNBLOCK_OK, NAMED):
            state.reset(ctx, key)
        prompt = payload.get("prompt")
        if not isinstance(prompt, str) or not prompt:
            return None
        rules = _rules(ctx)
        wrules = _written_rules(ctx, rules)
        known = {r["id"] for r in common.store(ctx).list()} | {r["id"] for r in wrules}
        ids = [i for i in _ID_IN_TEXT.findall(prompt) if i in known]
        if ids and _LIFT_WORDS.search(prompt):
            for rid in ids:
                state.add_item(ctx, UNBLOCK_OK, rid)
        words = _content_words(prompt)
        for rule in rules:
            if rule["id"] in ids or len(words & _content_words(rule["text"])) >= 2:
                state.add_item(ctx, NAMED, rule["id"])
        # A block that comes from the wording alone was never broken: the person restating a
        # decision about it ("actually, we use npm again") lets Claude replace it. A block earned
        # by strikes still needs the person's own unblock.
        # Only a lift or a contradiction counts, never a prompt that repeats the rule ("Instead of
        # touching legacy, put the change in src/"): review finding 7, ADR 0025.
        if not _ONE_OFF.search(prompt.replace("\u2019", "'")):
            for rule in rules:
                if born_blocked(rule) and contradicts(prompt, rule):
                    state.add_item(ctx, UNBLOCK_OK, rule["id"])
        if not _CUES.search(prompt.replace("’", "'")):
            return None
        scrub = scope.field_scrubber(ctx)
        if wrules:
            wrules = _written_rules(ctx, rules, texts=True)
        return common.answer(ctx, [_cue_line(rules, words, ids, wrules, scrub)], [],
                       fields_scrubbed=True)
    except Exception:
        return None


def _counted(rule):
    if rule["mode"] == "block":
        return "is already blocked: no strike is needed"
    need = strikes_to_block(rule)
    return "has %d of %d strikes already counted" % (min(rule["strikes"], need), need)


def _cue_line(rules, words, ids, wrules=(), scrub=scope.plain):
    scored = []
    for rule in list(rules) + list(wrules):
        overlap = len(words & _content_words(rule["text"])) + (10 if rule["id"] in ids else 0)
        if overlap:
            scored.append((overlap, rule["said_at"], rule))
    if scored:
        scored.sort(key=lambda t: (t[0], t[1]), reverse=True)
        picks = [t[2] for t in scored[:3]]
    else:
        picks = sorted([r for r in rules if store_mod.is_global(r)],
                       key=lambda r: r["said_at"], reverse=True)[:3]
    line = (paths.own_commands("say-once: if this is about a saved rule being broken, strike the existing rule with "
            "`say-once strike <id> --command \"<command prefix>\"` or `--path \"<glob>\"` (what "
            "broke it) and `--why \"<what happened>\"`. For a rule about code inside a folder, "
            "add `--forbid \"<the code>\"`, so only that code is blocked, not the folder. If the person reports it broken more "
            "than once, strike once per reported break, up to two. Never supersede it with a new "
            "rule, never write a CLAUDE.md line for it, and do not add a second copy."))
    line += (" say-once counts a break it sees on its own: strike only the breaks it did not "
             "count, and nothing for a rule that is already blocked.")
    if picks:
        line += " Candidates: " + "; ".join(
            "%s (%s%s) %s" % (r["id"], scrub(" ".join(r["text"].split())),
                              ", " + _written_where(r, scrub) if r.get("written") else "",
                              _counted(r)) for r in picks) + "."
    line += paths.own_commands(" If the rule exists only as a line written by hand in CLAUDE.md, outside the "
                               "say-once block: save it first with `say-once add … --by person`, then strike it.")
    if wrules:
        line += (" A rule whose id starts with `w-` is a line of the project's own CLAUDE.md "
                 "files, so the last step does not apply to it: say-once counts its breaks "
                 "itself, so never strike it, save it again or edit its line.")
    return line


def on_PreToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        if not _has_state(ctx):
            return None
        tool, tool_input, cwd = _call(payload, ctx)
        if not isinstance(tool_input, dict):
            return None
        rules = _rules(ctx)
        wrules = _written_rules(ctx, rules)
        wblocked = [r for r in wrules if r["mode"] == "block"]
        if wblocked or any(_written().ID_IN_TEXT.search(str(v)) for v in
                           [tool_input.get("command")]):
            wrules = _written_rules(ctx, rules, texts=True)
            wblocked = [r for r in wrules if r["mode"] == "block"]
        by_id = {r["id"]: r for r in rules + wrules}
        contexts, denies = [], []
        scrub = scope.field_scrubber(ctx)
        if tool == "Bash" and isinstance(tool_input.get("command"), str):
            seen = set()  # type: ignore[var-annotated]  # same
            any_blocked = any(r["mode"] == "block" for r in rules + wrules)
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
                if rule is None:
                    what = "no active rule with that id"
                elif rule.get("written"):
                    what = _written_body(rule, scrub)
                else:
                    what = scope.body(rule, scrub)
                denies.append(LIFT_REFUSAL % (rid, what, rid))
        for rule in wblocked:
            if breaks(rule, tool, tool_input, ctx.root, cwd) == "sure":
                denies.append(BLOCK_LINE % (rule["id"], _written_block_body(rule, scrub),
                                            rule["id"]) + " Or the person changes that line.")
        if wblocked:
            denies += _line_guard(ctx, wblocked, tool, tool_input, cwd, scrub)
        for rule in rules:
            if rule["mode"] != "block":
                continue
            hit = breaks(rule, tool, tool_input, ctx.root, cwd)
            if hit == "sure":
                denies.append(BLOCK_LINE % (rule["id"], _block_body(rule, scrub), rule["id"]))
            elif hit == "maybe":
                contexts.append("say-once: this command touches `%s`, which rule %s blocks: %s. "
                                "A write there will be refused."
                                % (scrub(_check_text(rule)), rule["id"], scope.body(rule, scrub)))
        if denies and contexts:
            denies, contexts = denies + contexts, []
        return common.answer(ctx, contexts, denies, fields_scrubbed=True)
    except Exception:
        return None


def _written_block_body(rule, scrub):
    return "%s; it blocks %s" % (_written_body(rule, scrub), _blocks_what(rule, scrub))


def _line_guard(ctx, blocked, tool, tool_input, cwd, scrub):
    """Denials for a call that would drop the line of a blocked written rule: Claude must not
    lift a block by editing the line. Followed through links (realpath). A rule the person named
    this turn (UNBLOCK_OK) is free. A Bash write to the file is refused whatever it writes."""
    written = _written()
    targets = []  # (rule, realpath of its file)
    for rule in blocked:
        if state.has_item(ctx, UNBLOCK_OK, rule["id"]):
            continue
        targets.append((rule, os.path.realpath(os.path.join(ctx.root, rule["written"]["file"]))))
    if not targets:
        return []
    paths = []
    if tool in ("Write", "Edit", "MultiEdit"):
        p = tool_input.get("file_path")
        if isinstance(p, str) and p:
            paths.append(os.path.realpath(p if os.path.isabs(p) else os.path.join(cwd, p)))
    budget = guard.Budget()
    unread = False
    if tool == "Bash" and isinstance(tool_input.get("command"), str):
        paths += _bash_paths(tool_input["command"], ctx.root, cwd,
                             [(r, rule["written"]["file"]) for rule, r in targets], 0, budget)
        unread = budget.cut
    out = []
    for rule, real in targets:
        named = unread and os.path.basename(rule["written"]["file"]).lower() in \
            tool_input["command"].lower()
        if real not in paths and _UNRESOLVED not in paths and not named:
            continue
        if tool in ("Write", "Edit", "MultiEdit"):
            old = written.read_file(real) or ""
            new = _after_edit(tool, tool_input, old)
            env = _env(ctx)
            if new is not None and written.readable(rule["written"]["file"], new) \
                    and rule["id"] in written.line_ids(new, ctx.root, env):
                continue
        out.append("say-once: rule %s is blocked and its line is in %s: \"%s\". Only the person "
                   "can lift the block by typing `/say-once:unblock %s`. This call may drop or "
                   "change that line. Use Edit: an Edit that keeps the line goes through."
                   % (rule["id"], scrub(rule["written"]["file"]),
                      scrub(" ".join(rule["text"].split())), rule["id"]))
    return out


def _bash_paths(command, root, cwd, files, depth, budget=None):
    """The real paths among `files` that a Bash command writes, moves or removes, read through
    prefixes (sudo, timeout, nice, env, xargs ...), `bash -c`, `eval`, here-strings, heredocs and
    literal text piped into a shell (the reader in guard), up to guard.MAX_NESTING deep and within
    one guard.Budget for the whole command. A word that cannot be resolved is _UNRESOLVED."""
    budget = budget or guard.Budget()
    paths = []
    for words, redirects, seg_cwd in _segments(command, root, cwd):
        words = guard.strip_prefixes(words)
        for p in _written_paths(words, redirects):
            if p:
                paths.append(_real(p, seg_cwd))
        paths += _shell_removals(words, seg_cwd, files)
        if depth < guard.MAX_NESTING:
            for inner in guard.shell_texts(words):
                if budget.take(inner):
                    paths += _bash_paths(inner, root, seg_cwd, files, depth + 1, budget)
    if depth < guard.MAX_NESTING:
        for inner in guard.fed_texts(command, budget):
            paths += _bash_paths(inner, root, cwd, files, depth + 1, budget)
    return paths


_UNRESOLVED = "\0unresolved"


def _real(path, cwd):
    """The real path of a word, or _UNRESOLVED when it cannot be resolved (a NUL byte): the line
    guard treats that as possibly the protected file."""
    if "\0" in path or "\0" in cwd:  # CPython 3.9.13 and older: realpath does not raise on a NUL
        return _UNRESOLVED
    try:
        full = os.path.expanduser(path)
        return os.path.realpath(full if os.path.isabs(full) else os.path.join(cwd, full))
    except (ValueError, OSError):
        return _UNRESOLVED


_ONE_LINER_TOOLS = re.compile(r"^(?:python[0-9.]*|node|nodejs|perl|ruby)$")


def _shell_removals(words, cwd, files):
    """The real paths among `files` ((real path, name in the project) pairs) that one Bash segment moves, removes, restores, links, copies
    onto or names in an interpreter one-liner (`python3 -c`, `node -e`, `perl -e`)."""
    if not words:
        return []
    cmd = os.path.basename(words[0])
    ops = [w for w in words[1:] if w and not w.startswith("-")]
    hit = []
    if cmd == "git":
        sub, rest, cwd = _git_sub(words, cwd)
        if sub in ("rm", "checkout", "restore", "mv"):
            hit = [_real(w, cwd) for w in rest if w and not w.startswith("-")]
    elif cmd in ("mv", "rm", "ln", "unlink", "shred"):
        hit = [_real(w, cwd) for w in ops]
    elif cmd == "find":
        hit = _find_removals(words, cwd, files)
    elif cmd == "rsync" and len(ops) >= 2:
        hit = [_real(ops[-1], cwd)]
        if "--remove-source-files" in words:
            hit += [_real(w, cwd) for w in ops[:-1]]
    elif cmd == "cp" and len(ops) >= 2:
        hit = [_real(ops[-1], cwd)]
    elif _ONE_LINER_TOOLS.match(cmd) and any(w in ("-c", "-e") or (w.startswith("-") and
                                                                  w[1:2] != "-" and w[-1] in "ce")
                                             for w in words[1:]):
        for real, rel in files:
            if any(os.path.basename(rel) in w or os.path.basename(real) in w for w in words[1:]):
                hit.append(real)
    return [h for h in hit if h == _UNRESOLVED or h in [r for r, _ in files]]


_GIT_VALUED = ("-c", "--exec-path", "--namespace", "--super-prefix", "--config-env")


def _git_sub(words, cwd):
    """(subcommand, its words, cwd) of a git call, past the global options: -C DIR moves the
    folder, -c K=V, --git-dir=, --work-tree= and the flags."""
    i = 1
    while i < len(words) and words[i].startswith("-"):
        w = words[i]
        if w == "-C" and i + 1 < len(words):
            cwd = os.path.join(cwd, os.path.expanduser(words[i + 1]))  # resolved by _real, links first
            i += 2
        elif w in _GIT_VALUED or w in ("--git-dir", "--work-tree"):
            i += 2
        else:
            i += 1
    if i >= len(words):
        return None, [], cwd
    return words[i], words[i + 1:], cwd


_FIND_NAME_TESTS = ("-name", "-iname", "-path", "-ipath", "-wholename", "-iwholename")


def _find_removals(words, cwd, files):
    """The real paths among `files` that a `find` call deletes: -delete, or -exec/-execdir of
    rm, mv, unlink or shred, with a start folder holding the file and a -name or -path test the
    file matches. A find with no such test is left alone (it cannot be told what it removes)."""
    acts = "-delete" in words or any(
        w in ("-exec", "-execdir", "-ok", "-okdir") and i + 1 < len(words)
        and os.path.basename(words[i + 1]) in ("rm", "mv", "unlink", "shred")
        for i, w in enumerate(words))
    if not acts:
        return []
    starts = []
    for w in words[1:]:
        if w.startswith("-") or w in ("(", "!"):
            break
        starts.append(w)
    tests = [(w.lower() if w.startswith("-i") else w, words[i + 1])
             for i, w in enumerate(words[:-1]) if w in _FIND_NAME_TESTS]
    if not tests:
        return []
    hit = []
    for real, _rel in files:
        for start in starts or ["."]:
            base = _real(start, cwd)
            if real != base and not real.startswith(base.rstrip(os.sep) + os.sep):
                continue
            shown = start.rstrip("/") + "/" + os.path.relpath(real, base) if real != base else start
            for test, pattern in tests:
                fold = test.startswith("-i")
                name = os.path.basename(real) if test in ("-name", "-iname") else shown
                if fold:
                    name, pattern = name.lower(), pattern.lower()
                if fnmatch.fnmatchcase(name, pattern):
                    hit.append(real)
    return hit


def _after_edit(tool, tool_input, old):
    """The file's text after the call, or None when it cannot be told."""
    if tool == "Write":
        content = tool_input.get("content")
        return content if isinstance(content, str) else None
    edits = [tool_input] if tool == "Edit" else tool_input.get("edits")
    if not isinstance(edits, list):
        return None
    for e in edits:
        if not isinstance(e, dict) or not isinstance(e.get("old_string"), str) \
                or not isinstance(e.get("new_string"), str):
            return None
        if e["old_string"] not in old:
            return old
        old = old.replace(e["old_string"], e["new_string"]) if e.get("replace_all") \
            else old.replace(e["old_string"], e["new_string"], 1)
    return old


def _block_body(rule, scrub=scope.plain):
    return "%s; it blocks %s" % (scope.body(rule, scrub), _blocks_what(rule, scrub))


def _count(payload, ctx, post=False):
    if not _has_state(ctx):
        return None
    tool, tool_input, cwd = _call(payload, ctx)
    if not isinstance(tool_input, dict):
        return None
    store = common.store(ctx)
    lines = []
    rules = _rules(ctx)
    for rule in rules:
        if rule["mode"] != "remind":
            continue
        derived = None
        if not rule["check"]:
            derived = derive_command_check(rule) if tool == "Bash" else None
            if not derived:
                continue
        if breaks(dict(rule, check=derived) if derived else rule, tool, tool_input, ctx.root,
                  cwd, payload.get("tool_response"), post) != "sure":
            continue
        rid = rule["id"]
        if not _in_context(ctx, rule) or state.has_item(ctx, STRUCK, rid):
            continue
        state.add_item(ctx, STRUCK, rid)
        if not state.has_item(ctx, STRUCK, rid):
            continue  # the once-per-turn cap cannot hold: count nothing
        strikes = rule["strikes"] + 1
        need = strikes_to_block(rule, derived)
        changes = {"strikes": strikes}
        if derived:
            changes["check"] = derived  # the block that follows needs it
        if strikes >= need:
            changes["mode"] = "block"
        store.update(rid, changes)
        line = ("say-once: this breaks rule %s (%s), strike %d of %d."
                % (rid, " ".join(rule["text"].split()), min(strikes, need), need))
        if strikes >= need and not state.has_item(ctx, ANNOUNCED, rid):
            state.add_item(ctx, ANNOUNCED, rid)
            line += (" The rule is now a block: the next call that breaks it is refused, and "
                     "only the person can lift it with `/say-once:unblock %s`." % rid)
        lines.append(line)
    wlines = _count_written(ctx, tool, tool_input, cwd, payload, post, rules)
    if wlines:
        scrub = scope.field_scrubber(ctx)
        return common.answer(ctx, [scrub(line) for line in lines] + wlines, [], fields_scrubbed=True)
    return common.answer(ctx, lines, [])


def _count_written(ctx, tool, tool_input, cwd, payload, post, saved):
    """Strikes for the written rules this call breaks; the lines to print."""
    wrules = [r for r in _written_rules(ctx, saved) if r["mode"] == "remind"]
    hits = []
    for rule in wrules:
        if breaks(rule, tool, tool_input, ctx.root, cwd, payload.get("tool_response"),
                  post) != "sure":
            continue
        rid = rule["id"]
        if state.has_item(ctx, STRUCK, rid):
            continue
        state.add_item(ctx, STRUCK, rid)
        if not state.has_item(ctx, STRUCK, rid):
            continue  # the once-per-turn cap cannot hold: count nothing
        hits.append(rule)
    if not hits:
        return []
    full = {r["id"]: r for r in _written_rules(ctx, saved, texts=True)}
    written = _written()
    scrub = scope.field_scrubber(ctx)
    lines = []
    for rule in hits:
        rid = rule["id"]
        rule = full.get(rid)
        if rule is None:
            continue
        strikes = rule["strikes"] + 1
        need = strikes_to_block(rule)
        mode = "block" if strikes >= need else "remind"
        written.record(ctx, rid, mode, min(strikes, need))
        line = ("say-once: this breaks rule %s (%s), strike %d of %d."
                % (rid, _written_body(rule, scrub), min(strikes, need), need))
        if mode == "block" and not state.has_item(ctx, ANNOUNCED, rid):
            state.add_item(ctx, ANNOUNCED, rid)
            line += (" The rule is now a block: the next call that breaks it is refused, and "
                     "only the person can lift it with `/say-once:unblock %s` or by changing "
                     "that line." % rid)
        lines.append(line)
    return lines


def on_PostToolUse(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        return _count(payload, ctx, post=True)
    except Exception:
        return None


def on_PostToolUseFailure(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        return _count(payload, ctx)
    except Exception:
        return None


def on_SessionStart(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        if not _has_state(ctx):
            return None
        active = common.store(ctx).list("active")
        written = _written()
        written.load(ctx, force=True, blame=True, saved=active)
        if payload.get("source") == "compact":
            return None
        line = written.session_line(ctx, active, scope.field_scrubber(ctx))
        return common.answer(ctx, [line], [], fields_scrubbed=True) if line else None
    except Exception:
        return None


def on_Stop(payload: dict[str, Any], ctx) -> Optional[dict[str, Any]]:
    try:
        if _has_state(ctx):
            _written().note_saved(ctx, common.store(ctx).list("active"))
    except Exception:
        pass
    return None


# ---------------------------------------------------------------- CLI

def holds_secret(value, env):
    """True when scrubbing `value` with the .env values `env` changes it."""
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
    p.add_argument("--forbid", help="with --path: only a write that adds this code there "
                                    "breaks the rule")
    p.add_argument("--why", default="", help="what happened")
    a = p.parse_args(argv)
    if _is_written_id(a.id):
        remember.say(ctx, "%s is a line of this project's CLAUDE.md files: say-once counts its "
                          "breaks itself, so nothing was struck." % a.id)
        return 0
    if not store_mod.ID_RE.match(a.id):
        return remember.fail("strike takes a rule id, r<YYYYMMDD>-<6 hex>")
    store = common.store(ctx)
    rule = store.get(a.id)
    if rule is None or rule["status"] != "active":
        return remember.fail("no active rule with that id in this project")
    if a.forbid is not None and a.path is None:
        return remember.fail("--forbid needs --path: the folder where this code is not allowed")
    value = a.command if a.command is not None else a.path
    if value is None or not value.strip():
        return remember.fail("this rule names no command or path to block: pass --command or --path")
    env = store.env_values
    if holds_secret(value, env) or (a.forbid is not None and holds_secret(a.forbid, env)):
        return remember.fail("a check cannot hold a secret")
    if a.why and holds_secret(a.why, env):
        return remember.fail("the why of a strike cannot hold a secret")
    if a.command is not None:
        check = {"tool": "Bash", "prefix": value.strip()}
    else:
        check = {"tool": "Write", "glob": value.strip()}
        # A strike on a code rule keeps its code, whatever glob it names: the folder is not blocked.
        forbid = a.forbid if a.forbid is not None else (rule["check"] or {}).get("forbid")
        if forbid is not None:
            check["forbid"] = forbid
    was_block = rule["mode"] == "block"
    strikes = rule["strikes"] + 1
    reason = "strike %d" % strikes + (": " + " ".join(a.why.split()) if a.why.strip() else "")
    changes = {"check": check, "strikes": strikes, "status_reason": reason}
    need = strikes_to_block(rule, check)
    if strikes >= need:
        changes["mode"] = "block"
    try:
        store.update(a.id, changes)
    except store_mod.RuleError as e:
        return remember.fail(str(e))
    shown = min(strikes, need)
    remember.say(ctx, "struck %s: strike %d of %d." % (a.id, shown, need))
    if was_block:
        remember.say(ctx, "Rule %s was already blocked; it stays blocked." % a.id)
    elif strikes >= need:
        remember.say(ctx, "Rule %s is now a block: a call that breaks it is refused, every time. Only the "
             "person can lift it, by typing `/say-once:unblock %s`." % (a.id, a.id))
    else:
        remember.say(ctx, "One more strike and a call that breaks it is refused.")
    return 0


def _unblock_written(rid, ctx):
    written = _written()
    known = written.load(ctx.__class__(ctx.root, None, ctx.session_id, ctx.now))
    rule = next((r for r in known if r["id"] == rid), None)
    if rule is None:
        return remember.fail("no active written rule with that id in this project")
    was_block = rule["mode"] == "block"
    written.drop(ctx.root, rid)
    if was_block:
        remember.say(ctx, "unblocked %s: it is a reminder again, with 0 strikes." % rid)
    else:
        remember.say(ctx, "%s was not blocked; its strikes are back to 0." % rid)
    return 0


def cmd_unblock(argv, ctx):
    p = Parser(prog="say-once unblock", allow_abbrev=False,
               description="Lift a block: the rule goes back to a reminder, strikes 0. "
                           "Only the person asks for this.")
    p.add_argument("id", help="the rule id")
    p.add_argument("--why", default="", help="the person's reason")
    a = p.parse_args(argv)
    if _is_written_id(a.id):
        return _unblock_written(a.id, ctx)
    if not store_mod.ID_RE.match(a.id):
        return remember.fail("unblock takes a rule id, r<YYYYMMDD>-<6 hex>")
    store = common.store(ctx)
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


# ---------------------------------------------------------------- say-once check

SCAN_MAX_FILES = 5000
SCAN_MAX_SECONDS = 2.0
SCAN_READ_MAX = 1 << 20
# Its own filter, not common.SKIP_DIRS: it drops three folder names from `git ls-files` output, and
# git already leaves out what it ignores; the wider set would hide tracked files in vendor, dist...
_SCAN_SKIP = (".git", ".say-once", "node_modules")


def _listed_files(root, glob):
    """The files `glob` may reach, as paths relative to the root. In a git repository: the tracked
    and the untracked files that git does not ignore. Elsewhere: a walk from the glob's folder that
    skips dot-folders and node_modules."""
    listed = gitrun.run(root, ["ls-files", "-z", "-co", "--exclude-standard"], 10)
    if listed is not None and listed[0] == 0:
        for rel in dict.fromkeys(listed[1].split("\0")):
            if rel:
                yield rel
        return
    start = scope.fixed_folders(scope.normalize_pattern(glob, root))
    for dirpath, dirnames, filenames in os.walk(os.path.join(root, start), followlinks=False):
        dirnames[:] = sorted(d for d in dirnames if not d.startswith(".") and d != "node_modules")
        for name in sorted(filenames):
            yield os.path.relpath(os.path.join(dirpath, name), root).replace(os.sep, "/")


def scan(root, glob, code):
    """([(path, line)], stopped_early): where the files under `glob` hold `code`. Never follows a
    symlink; skips .git, .say-once, node_modules, .env files, CLAUDE.md files, files over 1 MiB
    and binary files. Stops after SCAN_MAX_FILES files or SCAN_MAX_SECONDS seconds."""
    places, seen, began = [], 0, time.monotonic()
    for rel in _listed_files(root, glob):
        parts = rel.split("/")
        if parts[-1].startswith(".env") or parts[-1] in _RULE_FILES \
                or any(p in _SCAN_SKIP for p in parts[:-1]) \
                or not scope.glob_match(glob, rel, root):
            continue
        if seen >= SCAN_MAX_FILES or time.monotonic() - began > SCAN_MAX_SECONDS:
            return places, True
        seen += 1
        full = os.path.join(root, rel)
        try:
            info = os.lstat(full)
            if not stat.S_ISREG(info.st_mode) or info.st_size > SCAN_READ_MAX:
                continue
            with open(full, "rb") as f:
                data = f.read(SCAN_READ_MAX + 1)
        except OSError:
            continue
        if b"\0" in data[:8192]:
            continue
        for number, line in enumerate(data.decode("utf-8", "replace").splitlines(), 1):
            if code in line:
                places.append((rel, number))
    return places, False


def code_rules(store):
    """The active rules whose check forbids a piece of code."""
    return [r for r in store.list("active") if (r.get("check") or {}).get("forbid")]


def report_places(ctx, rule, env, limit=None):
    """Print where a code rule is broken now, with every printed field scrubbed. Returns how many
    places break it."""
    check = rule["check"]
    if holds_secret(check["forbid"], env) or holds_secret(check["glob"], env):
        remember.say(ctx, "rule %s: its check holds a secret, so it was not scanned." % rule["id"])
        return 0
    places, early = scan(ctx.root, check["glob"], check["forbid"])
    shown = places if limit is None else places[:limit]
    if places:
        remember.say(ctx, "rule %s: `%s` in `%s` is already there:" % (
            rule["id"], remember.scrub(check["forbid"], env), remember.scrub(check["glob"], env)),
            fields_scrubbed=True)
    for rel, number in shown:
        remember.say(ctx, "  %s:%d" % (remember.scrub(rel, env), number), fields_scrubbed=True)
    if len(places) > len(shown):
        remember.say(ctx, "  and %d more" % (len(places) - len(shown)))
    if early:
        remember.say(ctx, "The scan stopped early (over %d files or %g seconds): more places may "
                          "exist." % (SCAN_MAX_FILES, SCAN_MAX_SECONDS))
    return len(places)


def cmd_check(argv, ctx):
    p = Parser(prog="say-once check", allow_abbrev=False,
               description="List every file and line that breaks a rule's code check. Exits 1 "
                           "when any does. A literal match, comments and strings included.")
    p.parse_args(argv)
    store = common.store(ctx)
    rules = code_rules(store)
    if not rules:
        remember.say(ctx, "no rule has a code check")
        return 0
    env = secrets.load_env_values(ctx.root)
    total = sum(report_places(ctx, rule, env) for rule in rules)
    if not total:
        remember.say(ctx, "no file breaks a code check (%d rule%s checked)"
                     % (len(rules), "" if len(rules) == 1 else "s"))
        return 0
    remember.say(ctx, "places that break a code check: %d" % total)
    return 1


COMMANDS = {"strike": cmd_strike, "unblock": cmd_unblock, "check": cmd_check}
