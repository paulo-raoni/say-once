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

## Revision 4 (Steps A to D)

Step A: committed the audit, then `git merge origin/main` (one conflict in main.py: kept main's TYPE_CHECKING import block and this lane's "allow" module). ./check green after the merge.

Step B, what changed.
- SKILL.md: the whole skill (opening line, headings, example, `## Commands` list, `allowed-tools`) uses `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`. The "on PATH" line is replaced by "always run it by its full path, never the bare name".
- Hook text: one place, not each string. `paths.full_path_commands(text, from_file=False)` runs in `main.build_output` on every scrubbed context, deny, block and tail, and rewrites `` `say-once <sub> `` (and "To retire: say-once forget") to the quoted absolute path, built from CLAUDE_PLUGIN_ROOT, the same variable allow.py compares against. With the variable unset the text is left as it was. This covers the SessionStart protocol, the nudge, the stop-backstop, expire, failures, enforce, tidy and usage hints (every place the grep lists). Prose that only names the tool ("the say-once block", "say-once:") stays.
- CLI output: `remember.say` (the one printing function) does the same, with the plugin folder taken from the file's own location, because Bash has no CLAUDE_PLUGIN_ROOT. Argparse usage lines and error messages (stderr) are not rewritten.
- secrets.own_text: compared before and after on all modules loaded: identical (diff empty). The new code holds no string constants (words sit in tuples, as in allow.py), and the rewrite runs after scrubbing, so nothing about scrubbing, the 8,000-character cap (applied after, to the rewritten text; the path adds about 70 characters per command) or the own-words exemption changed.
- Tests that pinned the bare form, command form only, no assertion loosened: tests/test_s8_permissions.py:46 (now the FULL form); tests/test_tidy.py (3 asserts, the form with the plugin path); tests/test_s8_failopen.py (SessionStart text now holds the quoted path, since that test runs the real wrapper with CLAUDE_PLUGIN_ROOT set); tests/test_cleanup.py (say() output equals the text with the same rewrite); tests/test_blind_a.py (the "one wording" test expects the skill's copy in full-path form); tests/e2e/test_s8_permissions.py (cases a and b use the quoted full path). New: class FullPathHints in tests/test_s8_auto_allow.py (5 tests).
- commands/*.md already used the full path with their own grants: none would prompt where it did not before.

Step C, live check (claude -p, stream-json, --verbose, --include-hook-events, `--allowedTools "Read Skill(say-once:say-once)"`, no Bash, permissionMode default in every init event, owner's normal config, `--setting-sources project,local`, one throwaway sample per run, removed after). Prompt: "From now on, use pnpm, not npm, because the lockfile is pnpm's. Then list the rules this project has agreed." P = `<plugin>/bin/say-once` (absolute, worktree solution/).
- sonnet 1 (claude-sonnet-5-5): `"P" add ...` allow; `"P" list` allow. No denials.
- sonnet 2: `"P" add ...` allow; Skill say-once:rules (denied, not a say-once command); `"P" list` allow.
- sonnet 3: `"P" add ... && "P" list` chained: not allowed by the hook, denied; then lone `"P" add` allow; `"P" list` allow.
- opus 1 (claude-opus-5-5): `"P" add` allow; Skill say-once:rules denied; `"P" list 2>&1 || "P" --help` chained: not allowed, denied; lone `"P" list` allow.
- opus 2: `"P" add ... && "P" list` chained: denied; lone `"P" add` allow; `"P" list` allow.
Every run: every say-once command has the first shlex word equal to P, in double quotes, no `$`, no bare `say-once` anywhere in a command. Each lone command got a PreToolUse response from say-once with permissionDecision allow (2 per run, equal to the number of lone commands; matched by order and count, the events carry no tool id). The 3 chained commands got no allow. Pass on both models, 5 of 5. Also run: tests/e2e SkillGrant on Sonnet (a, a read-only, b, c, g): OK.

Step D.
- docs/limits.md "Prompts and permissions": the pre-approval line replaced (strike and block may ask in a later turn; the five full-path commands do not, in any turn or subagent; bare never approved), plus the two risks, one line each (a rule saved in your name without asking; `check` and scoped `add` run `git ls-files`, so a core.fsmonitor program runs with no prompt). docs/permissions.md updated to match (full path is what the skill and hints now say; limits line lists both new risks).
- Mutation: neutered the `full_path_commands` call in main.build_output. Prediction first: FullPathHints tests a_hook_hint, every_routine_subcommand, hint_names_what_allow_approves fail (3); the other two FullPathHints tests and the 17 allow/attack tests stay green. Result: exactly those 3 failed, 18 passed. Reverted; main.py matches the pre-mutation copy.
- Gates: ./check All good; full fast suite (free -m first, 13 GB available): 1546 tests, 0 failures, 19 skipped. ruff and mypy are not installed here, so the CI lint job was not run locally (line length of added lines checked by hand, under 160); CI is the authority.
- Not shown: an interactive session (only claude -p, Manual mode); a plugin installed through the marketplace (run with --plugin-dir, so CLAUDE_PLUGIN_ROOT was the worktree's solution/); the rerun of the live check on the final commit is the Step C run above, made on the same code except for tests and docs.
