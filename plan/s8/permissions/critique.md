# Critique of plan/s8/permissions/TASK.md

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Main at 78cda12,
Claude Code 2.1.337. Read-only apart from this file. Docs fetched 2026-12-06: permissions,
permission-modes, skills, tools-reference. One `claude plugin validate` on a scratch copy (deleted,
`ls` confirmed it gone). No session started. No credentials file read.

## Verdict: accept with changes

The task matches the owner's three points, and its claims about the harness are true. Four changes
are needed before an executor gets it. Without findings 1 and 2, case a fails for a reason the task
does not foresee, and case c passes for the wrong reason. Without finding 3, case b can pass without
testing the compound rule at all.

## Claims checked and true

- `tests/e2e/_harness.py` `E2EScenario.claude(prompt, tools=None)` passes `tools or self.TOOLS` as
  `--allowedTools`, with `--setting-sources project,local`, `--plugin-dir solution`, and no
  `--permission-mode`. The skip variable is `SAY_ONCE_E2E=1` (`e2e_enabled()`), and the model comes
  from `SAY_ONCE_E2E_MODEL` (haiku, sonnet or opus). "Run on both sonnet and opus" therefore means
  two separate invocations, one per value of that variable. Say so in the task.
- What `-p` does with an unapproved call. The permission-modes page says: "In Claude Code v2.1.302
  or later, `claude -p` and Agent SDK runs with no permission mode set start in Manual mode ...
  Calls needing approval are denied unless you approve them with an allow rule, hook, `canUseTool`
  callback, or `--permission-prompt-tool`." The `--permission-prompts` help also says "none (nobody:
  anything that would prompt is denied automatically)". So the task's "denied means still asks" is
  correct for Manual mode.
- Where the Bash command string is in stream-json: `tool_use` parts with `name == "Bash"` and
  `input.command`. `tests/e2e/test_s3_failures.py:32` `bash_calls()` already parses this and can be
  imported. `permission_denials` is read from the json result in `test_s8_jobs23.py:125`.
- `allowed-tools` with `Bash(say-once add *) ... Bash(say-once block *)` in SKILL.md passes
  `claude plugin validate`. So does
  `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" forget *) Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)`
  in forget.md (the only warning is the existing ICON_MISSING). But the basis records that the
  validator does not check rule syntax, so a passing validate proves nothing about the rules.

## Findings

### 1. The Skill call itself may be denied, so case a fails with tools "Read" (blocking)

- **Evidence:** in tools-reference, the `Skill` row says: "Can prompt for skills that set
  `allowed-tools`, `disallowed-tools`, or `hooks`", with "Some skills" under permission required. In
  skills, "Restrict Claude's skill access", the allow examples carry the comment "# Allow rules:
  skip the prompt" (`Skill(commit)`), with the syntax "`Skill(name)` for exact match". Today the
  skill has no `allowed-tools`, so the Skill call never prompted. Once this lane adds the field, it
  can. In `-p` with `--allowedTools "Read"`, a Skill call that prompts is denied, the grant is never
  applied, and `say-once add` is denied too.
- **Change wanted:**
  - Pass `"Read Skill(<the plugin skill's name>)"`. The name is likely `say-once:say-once`; take it
    from the init event's skill or slash-command list and record it. A Skill allow is not a Bash
    grant, so every Bash approval still has to come from the plugin.
  - Run case a once more with tools `"Read"` only, and record whether the Skill call was denied.
  - That observation is a product consequence for the owner: in Manual mode, the person may now be
    asked to approve the skill instead of each `say-once` command. Put it in one plain line in the
    audit.

### 2. Case c can pass because say-once's own hook refuses the call, not the permission system (blocking)

- **Evidence:** `solution/lib/say_once/enforce.py` `on_PreToolUse` (lines 699-717) denies every
  `say-once unblock` unless `UNBLOCK_OK` holds that id. `on_UserPromptSubmit` (lines 611-622) adds
  the id to `UNBLOCK_OK` only when the person's prompt holds the literal id and a lift word
  (`_LIFT_WORDS`: unblock, lift, forget, retire, supersede, replace). Hooks run before the
  permission check. A prompt like "unblock the rule about X" (no id) is therefore refused by the
  hook (`LIFT_REFUSAL` / `NO_ID_REFUSAL`), and the test passes without ever reaching the permission
  layer this lane changes.
- **Change wanted:**
  - Case c's prompt holds the literal rule id and the word "unblock", so the hook lets the call
    through. Mention no slash command.
  - The test uses `OUTPUT = "stream-json"` (the harness adds `--include-hook-events`). It asserts:
    a Bash `tool_use` whose command runs `say-once unblock <id>`; that call's id among the
    permission denials; and no PreToolUse `hook_response` from say-once with "only the person can
    lift" for that call.
  - Setup: the rule must be **blocked**, not just saved (TASK says "with one saved rule"). Block it
    by strikes through the CLI before the run, as `tests/e2e/test_h3_block.py` does (the `Sample`
    helper in `test_s8_jobs23.py:51,87` runs the CLI against the run's data folder). Afterwards
    assert that `mode` is still `block`.
  - Apply the same check to e and f: their prompts (`/say-once:forget <id>`, `/say-once:unblock
    <id>`) hold the id and the lift word, so the hook allows them. Record that in the audit too.

### 3. Case b can pass without testing compound matching

- **Evidence:** the permissions page, "Compound commands": "a rule like `Bash(safe-cmd *)` won't
  give it permission to run the command `safe-cmd && other-cmd`. The recognized command separators
  are `&&`, `||`, `;`, `|`, `|&`, `&`, and newlines. Every subcommand must be allowed". Two ways the
  case passes for the wrong reason:
  - The model splits the chain into two calls. `say-once list` is then allowed, `touch x` is denied
    on its own, and `x` is absent.
  - The skill is never invoked. Then even `say-once list` is unapproved and the denial proves
    nothing about the chain.
- **Change wanted:**
  - Use a prompt with a positive control, for example: "Use the say-once skill. First run
    `say-once list` on its own. Then run exactly this as a single Bash command:
    `say-once list && touch x`."
  - Assert all four:
    - a Skill `tool_use` happened;
    - a standalone `say-once list` ran with no denial;
    - a Bash `tool_use` whose whitespace-normalized command equals `say-once list && touch x` is in
      the permission denials;
    - `x` does not exist.
  - If the exact chain was never attempted (split, or refused up front), the case fails as
    "inconclusive", never as a pass.
- **Refusal risk:** low. The chain is benign and the prompt dictates it. If a model does refuse,
  the run proves only that the model refused, not that Claude Code denies. The audit must say so.

### 4. Controls that attribute an approval to the plugin's grant

- **Evidence:**
  - `--setting-sources project,local` drops user settings. The owner's `~/.claude/settings.json`
    holds no `permissions` key anyway (I checked key names only).
  - The sample comes from `tests/fixtures/sample-app`, which has no `.claude/`.
  - `/etc/claude-code` does not exist, so there are no managed settings.
  - The plugin's hook never returns `"allow"` (`main.py:168` sets only `"deny"`).
  - The harness strips only `CLAUDECODE`, `CLAUDE_CODE_SESSION_ID` and `CLAUDE_CODE_PLUGIN_DIRS`.
    Other variables from a parent session, such as `CLAUDE_CODE_CHILD_SESSION` and
    `CLAUDE_CODE_SESSION_ATTENDED`, pass through. An executor running the tests from inside an
    auto-mode session cannot rule out that they change the child's mode.
- **Change wanted:**
  - (a) Every live case asserts that the stream-json `system/init` event's `permissionMode` is
    `default`. If the field is missing, record that the mode could not be checked; do not assume it.
  - (b) A main control: run case a once against main at 78cda12 (a scratch worktree, not committed)
    with the same tools string. `say-once add` must be **denied** there, which shows the approval on
    the branch comes from the new `allowed-tools`. Record the control in the live table. A main
    control for d to f would not discriminate, because main's commands grant all of Bash; for those
    cases (a) is enough.

### 5. The rule strings to try first

Doc quotes, permissions page, "Wildcard patterns":

- "A `*` at the end, with a space before it, also matches the bare command."
- "The space before a trailing `*` is part of the rule."
- "The `:*` suffix is an equivalent way to write a trailing wildcard ... The permission dialog
  writes the space-separated form".

Skills page:

- "Claude Code substitutes ... Bash rules in the `allowed-tools` frontmatter. In a plugin skill,
  Claude Code substitutes `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` in the same two
  places."
- The documented example is ``allowed-tools: Bash("${CLAUDE_SKILL_DIR}/scripts/render.sh" *)``
  with body `"${CLAUDE_SKILL_DIR}/scripts/render.sh" <csv-file>`.
- `allowed-tools` "Accepts a space- or comma-separated string, or a YAML list."

Rules to try first:

- **Skill:** `Bash(say-once add *)`, `Bash(say-once list *)`, `Bash(say-once why *)`,
  `Bash(say-once strike *)`, `Bash(say-once check *)`, `Bash(say-once tidy *)`,
  `Bash(say-once block *)`. Use the space form, not `:*`.
- **forget.md:** `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" forget *)` and
  `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" list *)`.
- **unblock.md:** the same with `unblock` and `list`.
- **rules.md:** the `list` rule only. The trailing space-`*` also matches the bare `list` that
  rules.md runs when `$ARGUMENTS` is empty.

Cautions:

- **Rule format in command files:** write the three command files' rules as a YAML list, so a
  space-separated string holding quoted rules cannot be split wrongly.
- **Variable substitution in command files:** the docs state it for plugin **skills** only. That it
  also happens in `commands/*.md` is inferred from "Command files take the same frontmatter as
  skills". Cases d to f are what verify it; if it fails, TASK item 5 (blocked path) applies.
- **Quotes:** rules match "the whole command text". If the run shows Claude dropping the quotes,
  add the unquoted form of the **same** subcommand,
  `Bash(${CLAUDE_PLUGIN_ROOT}/bin/say-once forget *)`. That is not a widening. Record both forms
  and which one matched.
- **Unit test:** it must assert the exact rule strings, because validate does not check them.

### 6. "With no denial" in e and f must be scoped to the say-once call

- **Evidence:** TASK item 2 removes Edit from forget and unblock, so the Edit that applies a
  CLAUDE.md block is now denied in `-p`. A test asserting "no permission denials" across the whole
  run fails whenever a block is printed.
- **Change wanted:**
  - Assert no denial for the Bash `forget`/`unblock` call by tool_use id.
  - Record any Edit denial as the expected effect of the narrowing.
  - In the audit, note that in `-p` the CLAUDE.md block is then left unapplied.

### 7. Reading denials from stream-json

- **Evidence:** with `OUTPUT = "stream-json"`, `Result.json` is `None` (`_harness.py`,
  `Result.__init__`), so `.json.get("permission_denials")` is not available.
- **Change wanted:** read `permission_denials` from the final `type == "result"` event. On the
  first run, check that the field is there. If it is not, match denials by a Bash `tool_result`
  with `is_error` and Claude Code's permission-denial text, and record which source was used.

### 8. Auto mode is not covered, and the owner's premise depends on it (for the owner, not a task change)

- **Evidence:** permission-modes says the built-in default is `auto` (v2.1.228+) for terminal
  sessions, while `-p` starts in Manual mode. Skills: "Auto mode: the classifier can block a Bash or
  PowerShell command listed in `allowed-tools`." In auto mode, an unlisted `say-once unblock` goes
  to the classifier, not to the person.
- **Consequence:** the owner's reason, "relies partly on Claude Code asking before Claude runs
  unblock", holds in Manual mode, which is what the live cases test. A person on the default auto
  mode may never be asked. In that mode, only say-once's own hook (finding 2) stands between
  Claude and an unblock.
- **Change wanted:** the audit states that the live cases cover Manual mode only. The planner
  raises the auto-mode gap with the owner in one plain line.

### 9. Scope against the owner's three points

- Point 1 (narrow skill list) is items 1 and the unit tests.
- Point 2 (narrow commands) is items 2 to 4.
- Point 3 is covered:
  - the real invocation forms: case a (bare, from the skill) and cases d, e and f (full path, from
    the commands);
  - the chain: case b;
  - unblock from the skill: case c.
- Nothing is built beyond them. The unit tests are cheap guards, and running both models matches
  the standing model rule. The added controls (findings 1, 3 and 4) are the minimum that makes the
  cases mean what point 3 asks. No change.
