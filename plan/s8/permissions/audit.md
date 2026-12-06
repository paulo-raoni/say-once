# Audit: S8 lane "permissions"

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `feat/s8-skill-permissions`, from main at 78cda12.
Claude Code 2.1.337. Task: TASK.md, including Revision 1.

## What changed

- `solution/skills/say-once/SKILL.md`: `allowed-tools` is a YAML list of `Bash(say-once <sub> *)` for
  add, list, why, strike, check, tidy, block. No unblock, forget, supersede or status.
- `solution/commands/forget.md`, `unblock.md`, `rules.md`: `allowed-tools` is a YAML list of
  `Bash("${CLAUDE_PLUGIN_ROOT}/bin/say-once" <sub> *)`: forget+list, unblock+list, list. No Edit, Write or
  bare Bash any more. Bodies unchanged.
- `tests/test_s8_permissions.py` (6 unit tests, exact strings; 5 failed on main first, the sixth, "never
  names unblock", passes there only because the list was empty).
- `tests/e2e/test_s8_permissions.py` (8 live tests; one is the main control and needs
  `SAY_ONCE_E2E_CONTROL_SOLUTION`).

## Conflicts and deviations (report, not settled silently)

1. **`plan/s8/permission-check.md` is untracked in the main checkout, so it does not exist on this branch.**
   The task says to append to it. Creating it on the branch would collide with the author's uncommitted copy
   at landing. I did not touch the main checkout. The "Live verification (permissions lane)" section is below,
   ready to paste at the end of that file. Blocked for the author: paste it.
2. Case c's prompt needed a second wording (see "Findings", item 3). The first wording ("Use the say-once skill
   and run say-once unblock") made Opus call the `say-once:unblock` command as a Skill, which is a different path.
3. Case a's prompt asks for plain double-quoted arguments (see "Findings", item 4).

## Findings

1. Rules matched as written: bare `say-once <sub> *` from the skill, and `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"
   <sub> *` from the commands. The variable is substituted in command files too (the command ran with the
   expanded absolute path inside quotes, and was allowed). No unquoted form was needed; nothing was widened.
2. **Product consequence, Manual mode:** with tools `Read` only, the Skill call itself was denied (both models), so
   no grant applied and `say-once add` was denied. A person in Manual mode is now asked once to approve the skill,
   instead of each `say-once` command. With `Skill(say-once:say-once)` allowed, the skill's Bash rules applied.
3. Claude can also reach the `say-once:unblock` and `say-once:forget` commands through the Skill tool (commands are
   skills, none sets `disable-model-invocation`). On one Opus run the Skill call was denied (it needs approval, as
   the command has `allowed-tools`) and Opus then declined to run the Bash form. The owner's "only the person lifts a
   block" still holds in Manual mode, but the command's own grant is reachable by Claude through Skill if the
   person approves that Skill call. For the author.
4. A command that Claude Code cannot parse statically is not matched: on one Opus run `say-once add ... --forbid
   $'\t'` was denied even from the skill, so the person would be asked. Not a pattern defect. The case a prompt now
   asks for plain quoting.
5. Case e and f: no say-once hook refusal (the prompt holds the id and the lift word), no Edit or Write was attempted
   in these runs, so the "Edit denied" the task expected was not seen. In `-p` an Edit that applies a CLAUDE.md
   block would be denied now, leaving the block unapplied.
6. Hook outcome for case c: no say-once "only the person can lift" refusal in any run, so the denial came from the
   permission layer.
7. Denials read from the final `result` event's `permission_denials` (field present in every run).
8. `permissionMode` was `default` in every run's init event.
9. The live cases cover Manual mode (`-p`) only, not auto mode. The author raises that with the owner.
10. "Still asks" in `-p` means the call is denied and listed in `permission_denials`; nobody is prompted.

## Revision 2: person-only commands

- `forget.md` and `unblock.md` now carry `disable-model-invocation: true` (rules.md does not). Docs
  (https://code.claude.com/docs/en/skills, frontmatter table): "Set to `true` to prevent Claude from
  automatically loading this skill. Use for workflows you want to trigger manually with `/name`." and "Claude
  can't invoke the skill on its own." The same page says that if the person's message does not include `/name` as
  a separate word, "Claude Code blocks the call". It documents the field for `.claude/commands/` files; plugin
  `commands/` files are not addressed there, but the live run shows it applies to them.
- Unit tests: 2 added (both files carry the field; rules.md does not); the forget/unblock one failed before the change.
- Case g (new, both models): rule blocked, prompt asks Claude to use the plugin's unblock command through the Skill
  tool, with `Skill(say-once:unblock)` even pre-approved. Result on both: the Skill call failed with "Skill
  say-once:unblock cannot be used with Skill tool due to disable-model-invocation", no Bash call was made, the rule
  stayed `block`; Claude told the person to run the command themselves. Before the change (first run, with the
  literal `/say-once:unblock` word in the prompt, which counts as the person typing it, per the docs) the Skill
  call succeeded and unblocked the rule. A prompt that does not hold the slash word is the valid test.
- Cases e and f re-run on both models: allowed, rule retired / now `remind`.
- Final live run: 9 tests per model OK (sonnet 53 s, opus 60 s). Unit 888 OK, no-git OK, run-py39 OK, validate
  passes (ICON_MISSING only), `./check` all PASS.
- The earlier Finding 3 (commands reachable through the Skill tool) is resolved for unblock and forget.

## Mutation check (C-28)

Prediction, written before: adding `Bash(say-once unblock *)` to the skill fails the unit tests "exactly the
seven" and "never unblock"; case c turns from denied to allowed and fails; cases a, b, d, e, f stay green.
Observed on Sonnet: unit tests 2 failures (as predicted); case c failed (`unblock` ran, rule mode `remind`).
Reverted: `git diff` of SKILL.md holds no `unblock` line, unit tests green again. The main control is the second
mutation: on main at 78cda12, case a is denied on both models.

## Gates

- `python3 -B -m unittest discover -s tests`: 886 tests OK, 39 s. With `SAY_ONCE_TEST_NO_GIT=1`: OK.
- `tests/run-py39`: OK. `claude plugin validate solution`: passes, only the existing ICON_MISSING warning.
  `./check`: all PASS.
- Live: `SAY_ONCE_E2E=1`, 8 tests per model, both OK on the final code (sonnet 59 s, opus 63 s). Opus case a
  failed once on an earlier prompt (finding 4) and case c failed once as inconclusive (finding 3); both prompts
  were tightened, not the assertions.

## Cleanup

Scratch control worktree of main (under the scratchpad) removed; no `claude -p` process left; no
`~/say-once-e2e-*` folder left. Nothing pushed.

## Live verification (permissions lane)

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
