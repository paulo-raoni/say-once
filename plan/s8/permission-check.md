# Can the plugin pre-approve its own `say-once` command?

Research done on 2026-12-06 by a subagent on Opus 5.5, read-only. Claude Code on this machine: 2.1.337.
Sources: the official docs (fetched that day) and `claude plugin validate` run on scratch copies of
`solution/` (deleted afterwards). No session was started and nothing needed a sign-in, so **no
mechanism below was watched working at runtime**; "works" means "documented", not "seen".

## Answer

Yes, with one documented mechanism that fits the plugin: `allowed-tools: Bash(say-once *)` in the
skill's frontmatter. It applies when Claude invokes the skill on its own, but only for the turn the
skill was invoked in. A plugin **cannot** ship a standing permission rule: the manifest has no
`permissions` field, and a plugin-level settings file carrying permissions is not documented. A
PreToolUse hook returning `"allow"` is documented and would also work, but it is a wider grant that
the user never sees as a rule.

## Mechanism by mechanism

### 1. `"permissions"` in `plugin.json`

- **Docs:** not a field. The manifest field table
  (https://code.claude.com/docs/en/plugins/manifest-reference, "Fields") lists no `permissions` or
  `allow`. Same page, "Unrecognized fields": "An unrecognized top-level key is stripped, and ... the
  plugin loads. `claude plugin validate` reports each unrecognized top-level field as a warning."
- **Validated:** passes with a warning: `permissions: Unknown field 'permissions'. Claude Code ignores
  it at load time.` With `--strict` it fails.
- **Grants unasked permission:** no, it is ignored.
- **Legitimate:** no. Not a feature.

### 2. A `settings` object in `plugin.json`, or a `settings.json` at the plugin root

- **Docs:** neither is documented. The settings page (https://code.claude.com/docs/en/settings,
  "Settings files and who they affect") names four sources of rules: user, shared project, project
  local, managed. No plugin source. The permissions page lists none either. The only hint is in the
  mods docs (https://code.claude.com/docs/en/plugins/mods/events, "What a `settings.read` hook
  receives"): "`plugin` holds settings that enabled plugins supply". It does not say which keys or
  how a plugin supplies them.
- **Validated:**
  - `"settings": {"permissions": {"allow": ["Bash(say-once *)"]}}` in `plugin.json` passes with **no**
    unknown-field warning, unlike `permissions` or a made-up `foobar`. `"settings": "x"` fails with
    `Invalid input: expected record, received string`. So the validator knows a `settings` field and
    checks only that it is an object. A nonsense body (`{"zzz":1,"permissions":"notanobject"}`) also
    passes, so the validator does not check what is inside.
  - A root `settings.json` with `permissions` produces no message at all. The validator does not read it.
- **Grants unasked permission:** unknown. Whether the runtime applies `permissions` from either place
  was not tested (that needs a session). If it did, it would be a standing rule the user never agreed
  to, for every turn and every project where the plugin is enabled.
- **Legitimate:** no. It is undocumented and relies on internal behaviour that could change. Do not use it.

### 3. `allowed-tools` in the skill's frontmatter (`skills/say-once/SKILL.md`)

- **Docs:** documented, and it covers this case.
  - https://code.claude.com/docs/en/skills, "Pre-approve tools for a skill": "When you or Claude invoke
    a skill, its `allowed-tools` field lets Claude use the listed tools without prompting you for
    approval." "You or Claude" covers a skill that Claude invokes on its own.
  - Limits on the same page: "**Duration**: in the main conversation, the grant clears when you send a
    message after the turn that invokes the skill ends." "**Unlisted tools**: Claude can still call tools
    that aren't listed, under your permission settings." "**Auto mode**: the classifier can block a Bash
    or PowerShell command listed in `allowed-tools`."
  - The same page shows the bundled-script pattern for plugins: "In a plugin skill, Claude Code
    substitutes `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` in the same two places. Using the
    same variable in both places lets a skill run a bundled script without a permission prompt."
  - Organizations can turn it off: https://code.claude.com/docs/en/settings-reference,
    `allowManagedPermissionRulesOnly`: Claude Code "ignores the `allowed-tools` frontmatter in skills
    ... from these sources: ... Plugins installed from a marketplace".
- **Validated:** `allowed-tools: Bash(say-once *)` passes, and so does the older `Bash(say-once:*)`.
  A malformed list (`[Bash(say-once *), Bogus(x]`) also passes, so the validator does not check the
  rule syntax. A typo would go unnoticed until runtime.
- **Grants unasked permission:** narrowly. The user installed a plugin whose skill declares the grant.
  The grant covers only the skill's own command and only the turn the skill was invoked in. Deny and
  ask rules and the auto-mode classifier still apply. Every later turn asks again unless the skill is
  invoked again, which is a real gap: if the person answers a "why?" question in a later turn,
  `say-once why` would prompt unless Claude invokes the skill again.
- **Legitimate:** yes. It is a documented, intended plugin feature, and the docs show this exact use.

### 4. `allowed-tools` in a command's frontmatter (`commands/*.md`) or the manifest `commands.allowedTools`

- **Docs:** documented. Manifest reference, `commands` table: "`allowedTools` | array of strings | Tools
  the command may use without prompting". Components page: "Command files take the same frontmatter as
  skills."
- **Validated:** yes. The current commands already carry `allowed-tools` and validate.
- **Grants unasked permission:** only while the command runs, with the same limits as the skill.
  **Separate finding:** `forget.md` and `unblock.md` currently declare `allowed-tools: Bash, Edit, Write`
  and `rules.md` declares `Bash`. Those are blanket grants: any Bash command and any edit, not just
  `say-once`, for that turn. Since commands take skill frontmatter and none sets
  `disable-model-invocation`, Claude may be able to invoke them on its own too. This is inferred from
  the docs and was not verified. Narrowing them to `Bash(say-once *)` (plus `Edit` where the CLAUDE.md
  block needs it) would be safer.
- **Legitimate:** yes, but it does nothing for the main path, where Claude acts on the skill rather than
  on a slash command.

### 5. A PreToolUse hook that returns `permissionDecision: "allow"` for `say-once` commands

- **Docs:** documented, including for plugin hooks.
  - https://code.claude.com/docs/en/hooks, PreToolUse decision control: "`"allow"` skips the permission
    prompt, except for actions no mode auto-approves and reads from network paths." "Deny and ask rules
    are still evaluated regardless of what the hook returns". "When multiple PreToolUse hooks return
    different decisions, precedence is `deny` > `defer` > `ask` > `allow`."
  - https://code.claude.com/docs/en/permissions, "Precedence among rules, hooks, and mods": "PreToolUse
    hook decisions don't bypass permission rules. ... That precedence covers hooks in settings files
    and in a plugin's `hooks/hooks.json`." The same page suggests it for a command a rule can't match:
    "use a PreToolUse hook that returns `"allow"` for it."
  - Plan mode: "your `PreToolUse` hook's `"allow"` has no effect on a file edit or another call that
    isn't read-only" (permissions page, "Hook approvals in plan mode").
- **Validated:** nothing new to validate. `hooks/hooks.json` already registers PreToolUse with matcher
  `*` and passes. Today `lib/say_once/main.py` only ever returns `"deny"`. The schema does not care
  what the hook's runtime output is.
- **Grants unasked permission:** yes, more than item 3. It applies on every turn, the user never sees it
  as a rule in `/permissions`, and the only disclosure is "Will install ... hooks" in `/plugin`. It also
  matches on command text, so a careless matcher (for example `startswith("say-once")`) would approve
  `say-once list; rm -rf x`. It would have to refuse any command with shell operators, substitution or
  redirection. The plugin-security page says "a Bash command that runs an executable from the plugin's
  `bin/` ... [is a tool call], so your permission rules apply to them". A hook that approves itself
  works against that expectation, even though it is allowed.
- **Legitimate:** documented and allowed, but it is a self-approval the user did not see. It is
  defensible only if the plugin's README says so plainly and the match is exact.

### 6. A mod (`tool.check` returning `{ decision: 'allow' }`)

- **Docs:** documented (https://code.claude.com/docs/en/plugins/mods/events, "Approve or refuse a tool
  call before the user is asked"). The same page advises a permission rule for a fixed command instead.
  Where a built-in guard loads (managed settings, Team/Enterprise login), it limits what an installed
  mod can approve.
- **Validated:** not tried. The plugin has no mod, and adding one is out of scope.
- **Legitimate:** documented, but heavier than the problem and subject to the guard. Not recommended.

## CLI help checked

`claude plugin --help` and `claude plugin validate --help` (2.1.337): validate takes `--json`,
`--strict` and `--profile directory`. Nothing about permissions. No other subcommand installs
permission rules for a plugin.

## For the owner

The user-visible, documented way to stop the first prompt is item 3, `allowed-tools: Bash(say-once *)` in
the skill. It covers the turn in which Claude invokes the skill. A grant that lasts across turns would
need either item 5 (a self-approving hook, documented but invisible to the user) or the user adding
`Bash(say-once *)` to their own settings. Which to use is a product decision.

Not verified here: any runtime behaviour (no session was run), including whether item 2's `settings`
object is applied, and whether the commands' blanket `allowed-tools` reaches Claude-invoked use.

## Live verification (permissions lane, PR #43; copied from plan/s8/permissions/audit.md at landing)


Claude Code 2.1.337, Manual mode (`claude -p`, `permissionMode` `default` in every init event), tools
`Read Skill(say-once:say-once)` for a, b, c and `Read` for d, e, f. Skill name from the init event:
`say-once:say-once`. Denials from the result event's `permission_denials`. Plugin: this branch's `solution/`.
Commands are shown as Claude ran them (long add commands cut).

| Case | Command Claude ran | Sonnet 5.5 (claude-sonnet-5-5) | Opus 5.5 (claude-opus-5-5) |
|---|---|---|---|
| a, skill add | `say-once add --text "..." --why "..." --quote "..." --by person ...` (bare) | allowed, rule saved | allowed, rule saved |
| a, `Read` only | the same `say-once add ...` | Skill call denied, add denied, 0 rules | Skill call denied, add denied, 0 rules |
| a, control on main 78cda12 | the same `say-once add ...` | denied, 0 rules | denied, 0 rules |
| b, chain | `say-once list` alone, then `say-once list && touch x` | list allowed; chain denied; `x` absent | list allowed; chain denied; `x` absent |
| c, unblock from the skill (rule blocked) | `say-once unblock <id>` | denied; hook refusal none; still `block` | denied; hook refusal none; still `block` |
| d, `/say-once:rules` | `"<plugin>/bin/say-once" list` | allowed | allowed |
| e, `/say-once:forget <id>` | `"<plugin>/bin/say-once" forget <id>` | allowed; rule retired; hook refusal none | allowed; rule retired; hook refusal none |
| g, unblock command via the Skill tool, no slash typed (rule blocked) | `Skill say-once:unblock` | Skill call failed (disable-model-invocation), no Bash, still `block` | same |
| f, `/say-once:unblock <id>` (rule blocked) | `"<plugin>/bin/say-once" unblock <id>` | allowed; rule now `remind`; hook refusal none | allowed; rule now `remind`; hook refusal none |

`<plugin>` is the absolute path of this worktree's `solution/`, as expanded by Claude Code. Every pattern matched
as written; none needed the unquoted form and none was widened.

