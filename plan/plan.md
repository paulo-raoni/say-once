# say-once: plan v1 (no code yet)

The planning session's draft architecture was not attached (the paste held a placeholder), so this
plan comes from README.md alone. Disagreements with the draft come later, once it is pasted.

## 0. Facts this plan rests on (Claude Code 2.1.336)

Verified by a probe plugin run headless (`claude -p --plugin-dir`, haiku), unless marked READ ONLY.

| Fact | Status |
|---|---|
| Plugin hooks in `hooks/hooks.json`; `${CLAUDE_PLUGIN_ROOT}` in the command resolves to the plugin folder | verified |
| `CLAUDE_PLUGIN_DATA` is set for hooks; with `--plugin-dir` it is `~/.claude/plugins/data/<name>-inline/`, created on first use | verified (installed-plugin path `<id>` is READ ONLY) |
| `CLAUDE_PROJECT_DIR` set for hooks | verified |
| SessionStart `additionalContext` reaches the model | verified |
| PreToolUse `permissionDecision: deny` + reason blocks the call and the model sees the reason | verified |
| PostToolUseFailure exists, fires on a non-zero Bash exit, input has `tool_name`, `tool_input`, `error` (exit code + stderr/stdout text), `is_interrupt`, `duration_ms`; its `additionalContext` reaches the model | verified |
| UserPromptSubmit input has `prompt`; Stop input has `last_assistant_message`, `stop_hook_active` | verified |
| UserPromptSubmit and PreToolUse/PostToolUse `additionalContext` reach the model | READ ONLY |
| Stop can `decision: block` to make Claude continue | READ ONLY |
| SessionEnd: no output, ~1.5 s budget | READ ONLY (it fired) |
| `bin/` in a plugin is added to PATH | READ ONLY |
| Path-scoped `.claude/rules/*.md` (`paths:`) load when a matching file is read | READ ONLY, and NOT observed: in two headless runs a rule for `src/**` never reached the model after reading `src/a.txt`, and InstructionsLoaded never fired. Not relied on. |
| Hook default timeout 600 s (UserPromptSubmit 30 s); matching hooks run in parallel | READ ONLY |
| Hook common input: `session_id`, `transcript_path`, `cwd`, `hook_event_name`, `permission_mode` | verified |

## 1. Shape

- **No model calls of its own.** The Claude in the session does the language work (extracting a
  decision, its reason, its scope); hooks do the deterministic work (matching, timing, blocking,
  scrubbing). No API key, no network call to explain, nothing extra on the user's bill.
- **One store, one writer.** Every write goes through one CLI, `say-once` (in `bin/`, called by the
  hooks with its full path and by Claude via a skill). The scrubber sits in that one write path.
- **Runtime: Node ≥ 18, no dependencies.** If `node` is missing, every hook exits 0 (fail open) and
  SessionStart shows one line saying the plugin is inactive. (Fork decided here: JSON handling in
  bash without jq is fragile; python3 on a clean macOS is an install prompt; perl would be most
  portable but least readable. Critic: challenge this.)
- **Components:** `hooks/hooks.json` (SessionStart, UserPromptSubmit, PreToolUse, PostToolUse,
  PostToolUseFailure), `bin/say-once` (CLI), `skills/say-once/SKILL.md` (how Claude records, scopes,
  supersedes, retires). No agents, no MCP server, no commands beyond the skill.

## 2. Store

`<project>/.claude/say-once/rules.json`: the rules. One file, JSON, pretty-printed so diffs read.
Per-user, per-session state (strike counters within a session, "already shown this session",
failure candidates) goes in `$CLAUDE_PLUGIN_DATA/<hash of project path>/` and is never committed.

A rule:

```
id, text, why, said_by (person|claude), said_at (ISO), source {session_id, quote ≤ 200 chars, scrubbed},
kind (decision|lesson|rule), status (active|expired|stale|superseded|retired),
scope {paths: [globs], commands: [regex], keywords: [words]}   // empty = everywhere
until {date | path_exists | path_absent | branch_merged: name}  // optional
anchors [{path, symbol?}]                                        // what the rule talks about
check {tool, match} (optional), mode (remind|block), strikes
supersedes [ids]
```

The `source` field is the "pointer to where and why it was made".

## 3. The six jobs

**J1 Remember what was agreed, and why.**
SessionStart injects a short protocol: "when the person states a decision, preference or constraint,
record it with `say-once add` (text, why, scope, until); ask for the reason once if none was given".
UserPromptSubmit adds a one-line nudge when the prompt matches strong cues (from now on, always,
never, don't, until, because, we decided, leave … alone). `said_by`/`said_at`/`source` are filled by
the CLI from the hook's session data, not by Claude. Recall: SessionStart injects the active global
rules, each with who/when/why; scoped rules wait for their moment (J3).

**J2 Know when a rule stops applying.**
At SessionStart the CLI evaluates every `until` (date passed, path exists/absent, `git branch
--merged` contains the branch) and moves met rules to `expired`, telling Claude once ("ended: …
because …"). Staleness: every anchor is checked (path exists, symbol still found with a fixed-string
search in that file); a broken anchor marks the rule `stale` and Claude is told to ask the person
to update or retire it. The same path check runs over the project's own CLAUDE.md lines (path-like
tokens that no longer exist), so instructions the plugin didn't write are caught too. Without git,
`branch_merged` reports "can't evaluate" and stays active.

**J3 Apply a rule only where it belongs.**
PreToolUse on Read/Edit/Write/Bash: the target path (or the command) is matched against scope
globs/regexes; matches inject the rule as `additionalContext`, once per session per rule.
UserPromptSubmit matches `keywords` against the prompt. Rules with a scope never go into CLAUDE.md
and never into SessionStart. Native `.claude/rules` path scoping is not used (not observed working).

**J4 Learn from what went wrong.**
PostToolUseFailure: the CLI stores a fingerprint (tool, normalized command head, first error line,
scrubbed) as a session candidate, and injects: "if you find out how this really works here, record
it with `say-once learn`". When a later similar command succeeds (PostToolUse, same head), the pair
is offered to Claude as a lesson to confirm ("`npm test` fails with X; this project uses `pnpm
test`"). A lesson gets `scope.commands` so PreToolUse brings it back before the same command runs
next session. A fingerprint seen in two sessions without a lesson is surfaced at SessionStart.

**J5 Keep the instructions clean.**
CLAUDE.md gets one managed block (`<!-- say-once:start -->…<!-- say-once:end -->`) rendered from the
active, global, unscoped rules, capped (about 25 lines, one line each with its why). `say-once add`
first returns similar active rules (token overlap); Claude must choose `--supersedes <id>` or confirm
it is new, so an update replaces instead of contradicting. Lines outside the block that the new rule
contradicts are reported and Claude proposes the edit. CLAUDE.md changes are made by Claude with the
Edit tool, so the person sees and accepts each one; the CLI only prints the block it wants.

**J6 Stop a rule being broken again.**
A rule with a `check` (a Bash command regex or an Edit/Write path glob) starts in `remind` mode:
PreToolUse injects the rule when the check matches. If the action still runs (PostToolUse with a
match), or the person says it was broken ("again", "I told you", "I said not to"; Claude records
`say-once strike <id>`), the strike count rises. At 2 strikes the mode becomes `block`: PreToolUse
denies with the rule, who said it, when and why. The escalation is reported once. Rules with no
mechanical check stay reminders; the CLI says so when a strike lands on one.

## 4. Never keep a secret

Every persisted string (text, why, quote, error line, command) passes one scrubber in the CLI:
known token shapes (same family as `./check`: sk-, ghp_, AKIA, xox, PEM, Bearer, URL credentials),
`KEY=value` assignments where the key looks secret, long high-entropy tokens, and any value found in
the project's `.env*` files (read in memory at write time, never stored, compared exactly). A hit is
replaced with `[secret]`. Raw tool output, transcripts and full prompts are never stored: only the
first error line and a ≤ 200-char quote. After each write the whole store is re-scanned; a hit
aborts the write. Tests plant each secret shape through each entry point.

## 5. Empty folder, clean machine

No CLAUDE.md: nothing is created until the first global rule; then the block is proposed. No git:
git conditions degrade to "can't evaluate". No `.claude/`: created on first write. Paths quoted
(spaces). No GNU-only flags (macOS bash 3.2/BSD tools); the logic is in Node, so shell is one line
per hook. Every hook fails open on any internal error (exit 0, one line on stderr), never blocks a
session by crashing.

## 6. Slices (vertical, each ends in something visible)

1. J1 end to end: CLI add/list with scrubber + secret tests, SessionStart recall, UserPromptSubmit
   nudge, skill, managed CLAUDE.md block. Visible: session 2 states a decision from session 1 with
   who/when/why.
2. J3 scope: PreToolUse/UserPromptSubmit matching, once-per-session. Visible: rule appears in `api/`,
   not in `web/`.
3. J4 failures: PostToolUseFailure capture, success pairing, lesson recall. Visible: failing command
   in session 1, avoided in session 2.
4. J6 strikes and block. Visible: second violation is denied with the rule's why.
5. J2 expiry and staleness. Visible: rule ends when its branch merges; renamed file flags its rule.
6. J5 supersede and dedupe, CLAUDE.md block hygiene, README. Visible: changing a decision replaces
   its line.

Each slice: unit tests feeding hook JSON to the CLI (no model), plus one headless `claude -p` smoke.

## 7. Against the planning draft (pasted second turn)

Taken from the draft (it is better there): Python 3 stdlib runtime (see below); one dispatcher
`bin/say-once <event>` and a hooks.json written once in slice 1 with every event registered; one
module per job under lib/ so lanes are file-disjoint; failures keep the command signature only,
never any output (drops my "first error line"); `until` re-checked before a rule is injected, not
only at session start; a block is announced and the person can undo it; `.say-once/` at the
project root instead of `.claude/say-once/`; slash commands `rules` and `forget` so the person can
see and steer the store (useful in the demo).

Runtime reversed to Python 3 (3.9 stdlib, no deps): on macOS, git, which the README requires, comes
from the Command Line Tools, and those install /usr/bin/python3 3.9; Homebrew needs them too. On
Linux python3 is near-universal; node is not, on either system.

Where I still differ:
- Rule files: one file per rule, yes, but `<id>.json`, not Markdown with YAML frontmatter. Python's
  stdlib has no YAML parser; a hand-rolled one for globs, lists and quotes is a bug source in the
  one module that guards secrets. JSON is still readable and diffable for the judge.
- "who": the draft uses git user.name. I'd record the role (person or Claude) always and the name
  only as a second field, since git's name is who configured the machine, not who spoke.
- Breaks: the draft says "broken twice" without saying how a break is seen. Mine: the action ran
  anyway after a reminder (PostToolUse on the same pattern), or the person says it was broken.
- `until` as free text: kept, but it can't be checked by the script; at session start Claude is
  asked once whether it still holds.
- Skills: draft has four (remember, forget, rules, tidy). I'd have one skill for Claude (how to
  record, scope, supersede) plus two commands for the person (rules, forget); tidy is the store's
  job on every write, not a separate step.
- Native `.claude/rules` path scoping: the draft doesn't use it either; my runs never saw it load,
  so neither plan depends on it.

## 8. After the critique (verdict: accept with changes; full text in critique.md)

Re-checked by me, outside the scratchpad:
- Path-scoped `.claude/rules` DO load on reading a matching file, and InstructionsLoaded fires
  (3 times). My earlier "not observed" was a false negative: Claude Code loads no CLAUDE.md or rules
  from the session scratchpad. All smoke tests run in a project outside it.
- PreToolUse additionalContext is recorded after the tool call is issued, beside its result: it
  cannot stop a first action, only inform the next one.

Accepted changes:
- J3/J4/J6 timing: the first Write/Edit to a path with a scoped rule, and the first run of a
  command with a known lesson, are denied once with the rule as the reason; Claude retries knowing
  it. Match Glob, Grep, NotebookEdit and paths inside Bash commands too.
- J6: a strike counts only when the rule was already in context before the action.
- Rules with checks are shown at SessionStart and on prompt match, not only at PreToolUse.
- CLI env: Claude's Bash has no CLAUDE_PROJECT_DIR / PLUGIN vars. SessionStart writes them to
  $CLAUDE_ENV_FILE; the quote comes from Claude's arguments (scrubbed); prompts are never stashed.
- Secrets: PreToolUse scrub-and-deny on Edit/Write to CLAUDE.md, .say-once/**, .claude/rules/**;
  scrub before truncating; scrub every field incl. regexes, anchors, keywords; strip leading
  `VAR=value` from command signatures; prose "password is X" rule; key-aware .env compare; re-scan
  the store at SessionStart.
- Recall stays well under the 10,000-char additionalContext cap; rules already in the CLAUDE.md
  block are not injected again.
- SessionStart source=compact resets "shown this session".
- macOS: check `xcode-select -p` before calling /usr/bin/python3 (the shim opens an install
  dialog); own glob-to-regex for `**` (3.9 has none).
- branch_merged: record the tip SHA at add time; merged = ancestor of the default branch, or the
  branch is gone. Relative dates resolved at add time.
- J1 backstop: Stop hook blocks once (stop_hook_active guard) when a cue prompt produced no save;
  cues widened to corrections ("no,", "actually", "we use").
- On a complaint about a hand-written CLAUDE.md rule, import it with one strike.
- Cut: two-session failure surfacing, success pairing, `kind`, token-overlap similarity and the
  contradiction detector (Claude judges), anchor `symbol` (later). Kept: stale-path scan of
  CLAUDE.md.

Decided here: path-scoped rules stay in .say-once/ and are injected by the plugin's hooks, not
written as native .claude/rules files: one source, and the same hook covers commands and keywords.
