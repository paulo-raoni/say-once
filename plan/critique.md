Verdict: accept with changes

(Written by the fresh critic context. One edit by the planning session: two example URLs with
inline credentials were reworded so ./check's secret scan passes.)

Critique of plan.md (v1 plus section 7, Python 3 reversal). Status marks: VERIFIED = I ran it or read
it from a probe transcript; READ = docs only; NOT CHECKED. My probe: one headless run of
critic/plugin (renamed `critprobe`, hooks emit additionalContext on SessionStart, UserPromptSubmit,
PreToolUse:Read, PostToolUse:Read; `bin/probebin` prints CLAUDE_* env) on critic/proj1 with
try-plugin's flags (`--setting-sources project,local`, auto memory off), haiku, `--debug-file`.
I also read the three earlier probe transcripts under ~/.claude/projects/...-probe-proj/.

The plan is sound in shape (no model calls, one scrubbed write path, deterministic hooks + Claude
for language). It needs changes because of one timing fact that breaks J3/J4/J6 as written
(PreToolUse context arrives after the tool has run), one false premise (path rules "don't work"),
and several secret paths that bypass the CLI scrubber.

---

## Q1. Claims about Claude Code 2.1.336

1. **UserPromptSubmit, PreToolUse, PostToolUse additionalContext reach the model.** VERIFIED. The
   model reported all four words (SessionStart PELICAN, UserPromptSubmit HERON, PreToolUse:Read
   BADGER, PostToolUse:Read MOOSE) and the transcript holds a `hook_additional_context` attachment
   for each. Upgrade the plan's row from READ ONLY to verified.

2. **PreToolUse additionalContext is seen only AFTER the tool has executed.** VERIFIED (transcript
   order: tool_use Read -> attachment PreToolUse BADGER -> tool_result -> attachment PostToolUse);
   READ: hooks doc, "String added to Claude's context alongside the tool result", and "PreToolUse,
   PostToolUse, PostToolUseFailure: next to the tool result". The model cannot act on a PreToolUse
   reminder before the call it was attached to. The plan assumes the opposite in J3, J4 and J6
   (see Other, findings O1-O3). This is the most important finding.

3. **`bin/` on PATH for Claude's Bash tool.** VERIFIED: Claude ran bare `probebin` and it executed.
   READ: plugins-reference, "Files here are on the Bash tool's PATH while the plugin is enabled".
   **Not on the hooks' PATH**: VERIFIED, the PATH logged by the SessionStart hook had no plugin
   bin entry. The plan already calls the CLI by full path from hooks; keep it that way.
   Caveat READ: "claude.ai and Cowork don't install a plugin that has this directory". Not
   relevant to graders on Claude Code, but say so in the README.

4. **Env of Claude's Bash commands.** VERIFIED: `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_ROOT` and
   `CLAUDE_PLUGIN_DATA` are ABSENT (READ agrees: "The variables aren't present in the environment of
   commands Claude runs through the Bash tool"). `CLAUDE_CODE_SESSION_ID` IS present (VERIFIED;
   not found in the docs I read, so treat it as undocumented). Consequence: when Claude runs
   `say-once add`, the CLI does not know the project root, the data dir, or the prompt. The plan's
   "`said_by`/`said_at`/`source` are filled by the CLI from the hook's session data" is false for
   the Claude-called path. Change: (a) SessionStart writes `export SAY_ONCE_PROJECT=... ` lines to
   `$CLAUDE_ENV_FILE` (READ: "used to persist variables for later Bash commands", available to
   SessionStart), with a fallback of walking up from cwd for `.say-once/` then `.git`; (b) session
   id from `CLAUDE_CODE_SESSION_ID` when present, else "unknown"; (c) the quote is passed by Claude
   as an argument and goes through the scrubber; (d) Claude-called commands write only the project
   store, never the data dir, so the CLI never needs `CLAUDE_PLUGIN_DATA` off-hook.

5. **"Path-scoped .claude/rules do not load (not observed headless)".** The premise is wrong, and
   it is not a headless effect. VERIFIED from my `--debug-file`: `[CLAUDE.md] not loading
   .../scratchpad/critic/proj1/CLAUDE.md: it, or what it links to, is in a session's scratchpad, a
   folder laid out like one (claude/<project>/<session id>/scratchpad or claude/s/<12
   digits>/scratchpad), or a folder named .artifact-work. To load it, move it out of that folder.`
   The same line appears for `.claude/rules`. The earlier probe transcripts confirm it: the
   project's own root CLAUDE.md (`# proj`) never loaded in any of the three runs either, and only
   ~/.claude/CLAUDE.md did. So nothing about path rules was tested. READ: memory doc, "A
   path-scoped rule loads when Claude uses the Read, Write, or Edit tool on a matching file", and a
   Bash `cat`/`head` of a single file counts. NOT CHECKED outside the scratchpad, because my brief
   limits probes to the scratchpad. Changes: re-probe in a folder outside any scratchpad (for
   example `mktemp -d /tmp/so-smoke.XXXXXX`, removed afterwards). **Every smoke test that involves
   CLAUDE.md (J5 block, J2 stale-line check) must also run outside the scratchpad**, or it will
   fail for this reason. Even if path rules work, they share the timing problem (they load with the
   Read result) and need files written into `.claude/rules/`, so custom PreToolUse matching is still
   a defensible choice. Remove "not observed working" as the reason, though.

6. **SessionStart additionalContext; PreToolUse deny + reason seen by the model; PostToolUseFailure
   fields and its additionalContext; Stop input has `stop_hook_active`, `last_assistant_message`.**
   VERIFIED from the earlier transcripts (`PROBE-DENY: never touch blocked` came back as an
   `is_error` tool_result; `PROBE-FAIL-CTX` attached; Stop input logged). READ: "Key your hook on
   `tool_name`, `is_interrupt`, and the `Exit code N` first line; treat the rest of the string as
   display text, not a stable format".

7. **Stop `decision: block` continues the conversation.** READ ("Stop and SubagentStop accept
   top-level `decision`... The conversation continues so Claude can act on the feedback"; exit 2
   "Prevents Claude from stopping"). NOT CHECKED by a run.

8. **Timeouts and parallelism.** READ: 600 s for command hooks, 30 s on UserPromptSubmit;
   "matching hooks run in parallel". SessionEnd: "share a 1.5-second budget", raised by a
   per-hook `timeout` up to 60 s. Correct as stated. **Missing from the plan (READ):**
   additionalContext is "capped at 10,000 characters" per string; over it, the text is replaced by
   a file path plus a 2,000-character preview, and Claude is not told to read the file. The
   SessionStart recall must hard-cap well below 10k.

9. **SessionStart `source`** READ: startup, resume, clear, compact, fork. The plan doesn't use it.
   It must: on `compact`, clear the "already shown this session" set, because injected rules are
   lost from context by compaction.

10. **CLAUDE_PLUGIN_DATA path.** READ: `~/.claude/plugins/data/<id>/`, "created on first
    reference", deleted on uninstall unless `--keep-data`. VERIFIED that it is not created when a
    hook never references it (my `critprobe` run left no data dir).

11. **Python 3 on macOS via Command Line Tools.** NOT CHECKED (no macOS here). It is plausible, and
    better than node: on this machine `claude` is a native ELF binary (VERIFIED,
    `versions/2.1.336: ELF 64-bit`), so Claude Code no longer brings node with it, and node here
    comes from nvm, which a GUI-launched or non-login shell may not see. See Q4.

## Q2. Built beyond the six jobs (cut or defer)

- **Cut: failure fingerprint "seen in two sessions without a lesson, surfaced at SessionStart".**
  This is an extension ("turn a command that keeps failing into an instruction"). It adds
  cross-session failure state in the data dir, which is one more place a secret can land.
- **Cut: PostToolUse success pairing ("same head" success after a failure, offered as a lesson).**
  Heuristic, noisy (a different command head is usually the fix: `npm test` -> `pnpm test`), and the
  failure-time nudge plus a correction cue (O4) covers it. Keep only: on failure, inject one line
  telling Claude to record the working way with `say-once learn` once it finds it.
- **Cut: `kind` (decision|lesson|rule).** Nothing branches on it except display. `check` and
  `scope` already decide behaviour.
- **Cut: token-overlap similarity in `say-once add`.** It misses exactly the case J5 tests ("use
  npm" vs "use pnpm"). Return all active rules in the same scope, which is a small set, and let
  Claude judge whether it supersedes one. Deterministic code should not pretend to do semantics.
- **Cut: the "lines outside the block that contradict" detector,** for the same reason. Let Claude
  read CLAUDE.md, which is already in its context, and the skill tells it to propose the edit.
- **Defer: anchors with `symbol`.** Path anchors catch "the code moved". Symbol search per anchor
  is extra. Keep `symbol` only if slice 5 has time.
- **Keep, despite cost:** the stale-path scan over the project's own CLAUDE.md lines. The job text
  says "notice when an instruction has gone stale because the code moved", and a grader will very
  likely move a file named in CLAUDE.md.
- **Keep:** the `rules`/`forget` commands (cheap, demo value), keywords scope (the job says
  "folder, task or moment").
- **Hold the line on:** one skill, not four.

## Q3. Where a secret can get persisted

S1. **Truncate after scrubbing, never before.** "quote ≤ 200 chars" and "first error line": if
    truncation runs first, a secret cut in half no longer matches a token regex or the exact
    `.env` value, and the half is stored. Change: scrub the full string, truncate, then scrub again.

S2. **CLAUDE.md is written by Claude with Edit, outside the CLI.** The scrubber sits in the CLI, but
    the plan has Claude apply the block with the Edit tool. Claude can paraphrase, add or merge
    text, including a value from the conversation. Change: a PreToolUse hook on Edit/Write/MultiEdit
    whose target is any CLAUDE.md, `.say-once/**` or `.claude/rules/**` runs the scrubber on the new
    content and denies the call if it finds a secret, naming the kind and never the value. This also
    covers Claude hand-editing a rule JSON file.

S3. **Regex fields defeat the scrubber.** `scope.commands`, `check.match` and the draft's command
    signature are regexes. Claude writing one from a real command
    (`curl -H "Authorization: Bearer sk\-live\-abc..."`, `psql` with a postgres URL carrying user and password) produces escaped
    text that neither the token shapes nor the exact `.env` compare will match. Change: scrub the
    raw command before building the regex; then scrub the regex with backslash escapes removed. Or,
    better, store commands as a literal prefix of their first tokens, never full regexes from
    Claude.

S4. **Leading env assignments in commands.** `DATABASE_URL=<postgres URL with user and password> npm test`,
    `API_KEY=... ./deploy.sh`, `export TOKEN=...; ...`. A "command head" normaliser that takes the
    first word stores the assignment. Change: strip every leading `NAME=value` and `export ...;`
    segment before any signature or prefix is computed; test it.

S5. **PostToolUseFailure `error` echoes secrets.** VERIFIED that it holds the stderr text
    (`"Exit code 2\nls: cannot access ..."`). Connection errors and HTTP clients routinely print the
    URL with credentials or the header. Section 7 (store the command signature only, never output)
    fixes this. Make sure v1 section 4 ("first error line") is deleted, not kept alongside it.

S6. **`.env` exact compare has two holes.**
    (a) Short or common values (`true`, `3000`, `postgres`, `admin`) would redact ordinary words all
    over the store. A length cutoff then lets a short real password (`hunter2`) through. Change: for
    keys that look secret (`*KEY*|*TOKEN*|*SECRET*|*PASS*|*PWD*|*CREDENTIAL*|*DSN*|*_URL` with
    userinfo), redact the value at any length ≥ 4. For other keys, redact at length ≥ 8.
    (b) Coverage: also read `.env.*`, `.envrc`, nested `**/.env*` (monorepos: `apps/api/.env`, with
    the walk bounded and `node_modules`/`.git` skipped), and match quoted, URL-encoded and
    `export`-prefixed forms.
    Also: never print the value in any error or log ("secret hit: kind=env key=DB_PASS" only).
    Python tracebacks print source lines, not locals, but a `raise ValueError(f"...{s}")` would leak
    it, so check for that in review.

S7. **The store is re-scanned only after a write.** `.env` gains a value later, a teammate commits
    a rule, or a rule file is hand-edited. Change: re-scan the whole store at SessionStart against
    the current `.env` set and redact in place (Claude is told once). Never inject a rule that fails
    the scan.

S8. **Prose secrets with no known shape:** "the staging password is hunter2", "log in as admin /
    Winter2026!". These are not in `.env`, and the high-entropy check misses them. Change: redact
    the token that follows `password|passwd|pwd|secret|token|api key|key is|pass` (with `:`, `=`,
    `is`). The SKILL.md must say: never record a credential value; record where it lives instead
    ("the staging password is in 1Password, not in the repo").

S9. **Every field, not a list of fields.** Section 4 lists "text, why, quote, error line, command".
    Anchors (`path`, `symbol`), `until` (free text in section 7), `keywords`, `supersedes`,
    `said_by` name, and slash-command arguments to `forget` must all go through the same scrubber.
    Run the scrubber over the serialized JSON of the whole record as the last step, in addition to
    the per-field pass.

S10. **Data dir state from hooks.** "already shown" sets, strike counters and failure candidates
    must hold only ids, hashes and scrubbed prefixes, never `tool_input` or `prompt`. Do not stash
    the last prompt to fill `source.quote` (tempting given Q1-4). Write atomically (temp file plus
    rename), because hooks run in parallel.

S11. **Hook stderr and debug output.** Hooks "fail open with one line on stderr". That line must
    never include hook input. Claude Code keeps hook stderr in its debug log and transcript. That
    is not the plugin's store, but it is output the plugin produced.

S12. **Tests.** "Tests plant each secret shape through each entry point." Name the entry points so
    none is skipped: CLI args (add, learn, strike, forget, edit), Claude-written regex, hook
    PostToolUseFailure, hook PostToolUse command, UserPromptSubmit keyword match, Edit of
    CLAUDE.md/store (S2), and the SessionStart re-scan (S7). Add a planted `.env` value that is
    split by the 200-char cut (S1), and a planted value behind a leading env assignment (S4).

## Q4. Empty folder, clean machine

E1. **Runtime: Python 3 (section 7) is the right call over Node; keep it.** Node is not guaranteed:
    Claude Code 2.1.336 is a native binary here (VERIFIED), and node here comes from nvm. Two
    hazards remain:
    (a) **macOS `/usr/bin/python3` is a shim.** Without the Command Line Tools it opens a GUI install
    dialog on every call. With PreToolUse on every tool call, that is a storm of dialogs. Change: the
    one-line hook wrapper checks first, without invoking the shim, on Darwin with
    `/usr/bin/xcode-select -p >/dev/null 2>&1` or with a prefer-a-real-python order
    (`/opt/homebrew/bin/python3`, `/usr/local/bin/python3`, then `/usr/bin/python3` only if
    xcode-select succeeds). Cache the resolved interpreter path in the data dir at SessionStart.
    (b) **Python 3.9 limits.** No `match`, no `X | Y` annotations evaluated at runtime, no `tomllib`.
    `fnmatch` lets `*` cross `/`, and `PurePath.match` has no recursive `**` before 3.13 (READ from
    memory of the stdlib, NOT CHECKED here). Write and test a small glob-to-regex for `**`, `*`, `?`
    and braces. Run the unit tests under `python3.9` if one can be installed, or at least lint with
    a 3.9 target.
    Fail-open plus one SessionStart line ("say-once inactive: python3 not found") is right. Linux
    without python3 is rare on a dev machine.

E2. **Empty folder, no git.** `git branch --merged` must be guarded (`git rev-parse` first, stderr
    silenced). The store path: with no `.git` and Claude having `cd`'d into a subfolder, the
    Claude-called CLI would create `.say-once/` in the subfolder. Use `SAY_ONCE_PROJECT` from
    `CLAUDE_ENV_FILE` (Q1-4). Creating `.say-once/` and appending to `.gitignore` must not happen
    before the first rule; the plan already says this for CLAUDE.md, so extend it to the store.

E3. **Branch-merged condition (J2) is fragile even with git.** `git branch --merged` lists only
    branches that still exist. Graders who merge and delete the branch, or squash-merge, leave the
    rule active forever. Change: at `add` time, record the branch's tip SHA when the branch exists.
    The condition is met when that SHA is an ancestor of the default branch
    (`git merge-base --is-ancestor`), OR the branch is gone and was present at add time, OR (squash)
    `git log <default> --grep <branch>` finds it. If the branch doesn't exist yet when the rule is
    made, store the name and re-check. Also resolve "until Friday" to an absolute date at add time:
    the skill tells Claude to run `date`.

E4. **Shell portability.** Keep hooks.json commands as one quoted line: `"${CLAUDE_PLUGIN_ROOT}"/bin/say-once hook <event>`,
    with `#!/bin/sh` in the wrapper (not bash), and no `readlink -f`, `sed -i`, `date -d` or
    `grep -P`.

E5. **Concurrency.** Matching hooks and parallel tool calls run PreToolUse/PostToolUse concurrently.
    One-file-per-rule (section 7) helps. Session state needs atomic replace or `fcntl.flock`.

## Other: weaknesses that cost points on the six jobs

O1. **J6 remind/strike logic collapses because of the timing fact (Q1-2).** A PreToolUse reminder
    is read only after the action has run. So "If the action still runs (PostToolUse with a match)"
    is true every time a reminder fires, and every first reminder is also a strike. After two
    matching actions the rule blocks, whether or not Claude ignored anything, and the first
    violation is never prevented. Change: a strike is a matching action that runs when the rule was
    already in Claude's context before the action, meaning shown in an earlier turn or at
    SessionStart. The person's complaint ("again", "I told you") also counts. Mode `block` comes on
    the 2nd strike. For rules with a check, show them up front: at SessionStart (one line each,
    checked rules only) and on a UserPromptSubmit keyword or path match, so the first reminder lands
    before the action.

O2. **J3 scoped rules arrive after the first touch.** An Edit is preceded by a Read (Claude Code
    requires it), so Read-time injection is in time for edits. A Write of a new file, a Bash command
    in that folder, or a Glob/Grep is not. Change: (a) match Read, Glob, Grep, LS-style Bash
    (`cd`, `ls`, `cat`, paths in the command) and NotebookEdit, not only Read/Edit/Write/Bash with
    a direct target; (b) for a Write or Edit to a scoped path whose rule has not been shown this
    session, deny once with the rule as the reason ("Rule for api/: ... Re-run if this complies").
    Claude sees a deny immediately, and the retry goes through. This is the only way to have a rule
    "at the moment it matters" for a first write.

O3. **J4 lessons recalled by PreToolUse come too late.** Next session, `npm test` runs and fails
    again before Claude reads "use pnpm test". That is exactly the scored failure. Change: a lesson
    that names a command that doesn't work gets a deny on that command, with the lesson as the reason
    ("this project runs tests with `pnpm test`: npm test fails with ..."). The command never runs,
    and Claude uses the right one. Lessons that are not about a bad command go into the SessionStart
    recall (short).

O4. **J1/J4 depend on Claude choosing to call the CLI.** Mid-task remarks are often ignored, and
    graders will test "decided in passing". Changes:
    (a) Widen UserPromptSubmit cues to corrections ("no,", "that's wrong", "actually", "doesn't work
        here", "we use", "in this project") so J4 learns from the person, not only from exit codes.
    (b) Make the nudge imperative and specific ("The person just stated a rule or correction. Record
        it now with: say-once add --text ... --why ...; if no reason was given, ask once").
    (c) Add a Stop hook backstop: if the turn's prompt matched a cue and no `say-once add|learn|strike`
        ran in this turn (tracked by PostToolUse on Bash in the data dir, by id only), return
        `decision: block` once with "You did not record the rule the person stated; record it or
        say why not". Guard with `stop_hook_active`. This is the strongest single lever for J1, and
        the plan registers no Stop hook.

O5. **J5 duplication.** Global rules would appear both in the CLAUDE.md managed block and in the
    SessionStart injection, and graders counting duplicates will see both. Change: once the block is
    in CLAUDE.md and matches the store, SessionStart does not inject those rules again. It injects
    only what is not in the block (pending, expired, stale notices). Also, on supersede, the CLI
    prints the full replacement block, so Claude's Edit replaces lines rather than appending.

O6. **J2 mid-session.** Section 7 re-checks `until` before injecting a rule; also re-check at
    UserPromptSubmit when a git HEAD change is cheap to detect (compare `.git/HEAD` + ref mtime), so
    "the redesign is merged" ends the rule in the same session the merge happens in, not only at the
    next start.

O7. **J6 on rules the plugin did not write.** The job says "a written rule". A grader may put "never
    run npm install" in CLAUDE.md, have Claude break it, then complain. Change: on a complaint cue,
    the skill tells Claude to import the broken CLAUDE.md line into the store with a `check`,
    strike = 1, and point the CLAUDE.md line at it (or leave it). The next break is then blocked.
    Otherwise a block needs three breaks, and graders will stop at two.

O8. **The block must be undoable and say so (section 7 already has it).** The deny reason should
    end with how to lift it ("say-once unblock <id>, or tell me the rule no longer holds"). Without
    that, a grader who wants to proceed gets stuck and may score the block as harmful.

O9. **Store location.** `.say-once/` at the root is visible and commit-shareable, which is good for
    "what it writes where". But it means any secret slip is committed. That is one more reason for
    S2 and S7. The README must state whether to commit it.

O10. **Plan text to correct.** Section 0's table should record: UPS/Pre/Post additionalContext
    verified; bin on the Bash PATH verified, not on the hook PATH; Bash env lacks the
    CLAUDE_PROJECT/PLUGIN vars; additionalContext is capped at 10k; path-rule non-observation
    explained by the scratchpad exclusion. Section 3 J3's last sentence ("not observed working")
    should be replaced with the real reason for not using native rules (timing and file clutter).
