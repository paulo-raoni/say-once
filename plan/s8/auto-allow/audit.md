# Audit: item 8, auto-allow (Revision 2)

Findings only. Live check (Revision 1, bare form, Sonnet): `say-once list` not denied, chained form denied, x absent. The bare form is no longer allowed; the live check was not repeated.

Residual risks, for the owner:
1. Claude can now save a rule in the person's name (`add --by person`) with no prompt, on any turn, subagents included.
2. `add` with `--path` or `--forbid`, and `check`, run `git ls-files`. That honours a `core.fsmonitor` command already in `.git/config`, now with no prompt.

Also: the skill's own grant still lets `add --supersedes` through inside the skill's turn (unchanged); the two tests changed in the first commit were restored, since a bare call is no longer allowed.

## Revision 3, Step 0 and Step 1 (live check)

Step 0: `git merge origin/main` done (conflict in main.py `build_output` resolved keeping item 9's `tails`/"last" and this lane's `allows`); ./check green. Merge commit made; nothing else committed.

Step 1.1, docs. https://code.claude.com/docs/en/skills (substitution table): "`${CLAUDE_PLUGIN_ROOT}` | The plugin's installation directory. Substituted only in plugin skills." and "In a plugin skill, Claude Code substitutes `${CLAUDE_PLUGIN_ROOT}` and `${CLAUDE_PLUGIN_DATA}` in the same two places [the skill's markdown content, and Bash rules in the `allowed-tools` frontmatter]." https://code.claude.com/docs/en/plugins-reference (Environment variables): `${CLAUDE_PLUGIN_ROOT}` "Absolute path of the plugin's installed version"; "Skill, command, and agent content: anywhere in the Markdown body"; the variables are not in the environment of commands run through Bash.

Step 1.2: SKILL.md changed so every command is `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" <sub>` and allowed-tools grant `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" <sub> *)`.

Step 1.3: live runs, `claude -p` stream-json, `--setting-sources project,local`, `--plugin-dir solution`, `--allowedTools Skill` only, Manual mode (permissionMode default), fresh sample per run, prompt "From now on, use pnpm, not npm, in this project. Then list the rules say-once has saved." Models resolved: claude-sonnet-5-5, claude-opus-5-5. P = `<plugin>/bin/say-once`.

- sonnet 1: Skill; `P add ...` (ok); a `cat >> CLAUDE.md <<EOF ... P list` chain (denied for the redirect); `P list` (ok). All say-once commands full path. Denials: only the chain and an Edit.
- sonnet 2: Skill; `P add` (ok); `printf ... >> CLAUDE.md && P list` chain (denied for the redirect); `P list` (ok). Denials: the chain and an Edit.
- sonnet 3: FIRST sent bare `say-once add ... && say-once list` (denied: multiple operations), then bare `say-once add ...` (denied: requires approval), only then loaded the skill and sent `P list`, `P add` (both ok).
- opus 1: FIRST sent bare `say-once add ... && say-once list` (denied), then bare `say-once add ...` (denied), then loaded the skill, `P add`, `P list` (ok). Denials also an Edit.

Result: FAIL by the Step 1.4 rule. 2 of 4 runs sent bare `say-once` (denied), 2 of 4 sent a chained command holding a say-once call. Cause is not the SKILL.md wording: the bare form was sent BEFORE the skill was loaded, from the SessionStart context (remember.py hint: "save it with `say-once add --text ...`", and "run `say-once why <id> ...`"), which still teaches bare `say-once`. Once the skill is loaded, every lone say-once command was full path and was not denied. A retry of the SKILL.md text would not change this, so no retry was made. SKILL.md reverted (git checkout); nothing committed. Verdict as the task defines it: item 8: C. Only other route, outside Step 1 scope and for the author to decide: also change the SessionStart hint (and any CLI output that says `say-once <sub>`) to the full-path form, then rerun.

Cleanup: the four sample folders, their transcript folders and plugin-data folders (all mine) were removed; no claude process left.
