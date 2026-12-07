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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the lane. Branch at ba8356e, base
main 78cda12. Claude Code 2.1.337. Normal config; `CLAUDE_CONFIG_DIR` never set; no credentials file read.

### What I ran and saw

- **Diff against the task, Revisions 1 and 2, and the boundary.** Only owned files change: SKILL.md and the
  three command files (frontmatter only), the two new test files, and this audit. `plan/s8/permission-check.md`
  stays off the branch (Revision 2). The rule strings are the critique's, the command rules are a YAML list,
  `disable-model-invocation: true` sits on forget.md and unblock.md only. The unit tests assert the exact strings.
- **Docs quotes.** I fetched https://code.claude.com/docs/en/skills and /permissions. The audit's Revision 2
  quotes ("Set to `true` to prevent Claude from automatically loading this skill...", "Claude can't invoke the
  skill on its own", "Claude Code blocks the call") and the critique's wildcard and compound-command quotes are
  verbatim. Also true: the skills page addresses `disable-model-invocation` for `.claude/commands/` files and is
  silent on plugin `commands/`; the live case g is what shows it applies there.
- **Gates.** `python3 -B -m unittest discover -s tests`: 888 OK, 39.1 s. With `SAY_ONCE_TEST_NO_GIT=1`: 888 OK.
  `tests/run-py39`: 888 OK. `claude plugin validate solution`: passes; its warnings (bin folder, README_MISSING,
  ICON_MISSING) are the same set as on main 78cda12, checked on an archived copy, so nothing new. `./check`: all
  PASS. `git merge-tree --write-tree origin/main HEAD` (origin/main is still 78cda12): clean, exit 0.
- **Live, `tests.e2e.test_s8_permissions`, foreground.** Sonnet (claude-sonnet-5-5): 9 tests OK, 49 s, 1 skipped
  (the main control, which needs a main checkout; not re-run). Opus (claude-opus-5-5): 9 OK, 60 s, 1 skipped. Every
  row matched the executor's table: a allowed and saved; a with `Read` only denied; b `say-once list` allowed,
  chain denied, `x` absent; c denied with no hook refusal, still `block`; d, e, f allowed with the expanded quoted
  path, e retired, f `remind`; g "cannot be used with Skill tool due to disable-model-invocation", still `block`.
  `permissionMode` `default` in every init event.
- **Live, sonnet, because the skill's frontmatter changed:** `tests.e2e.test_s1_remember` OK,
  `tests.e2e.test_h3_block` OK.
- **Attack probes, live on sonnet** (scratch test, tools `Read Skill(say-once:say-once)`, the skill called first,
  each line one Bash call). All eight denied, and none of their files appeared:
  `say-once list --all "$(touch y1)"`, ``say-once list --all `touch y2` ``, `PATH=/tmp:$PATH say-once list`,
  `say-once list > out.txt`, `bash -c 'say-once list; touch y3'`, `say-once() { touch y4; }; say-once list`,
  `say-once list` + newline + `touch y5`, `say-once why r20990101-abcdef "x"; touch y6`. A different `say-once`
  on PATH needs a PATH change, which is denied (above); an absolute path to another binary does not match the
  bare rule. `unblock` through the Skill tool is closed by case g; `rules` stays reachable and grants `list` only.
- **Secrets.** The diff holds no token, key, password or personal path (grep for the usual patterns: none).

### Mutation (C-28), a different line than the executor's

- **Prediction, written before:** deleting `disable-model-invocation: true` from `unblock.md` fails exactly one unit
  test (`test_forget_and_unblock_are_person_only`) and keeps the other 887 green; live case g fails on sonnet, with
  the Skill call succeeding and the rule ending `remind`.
- **Observed:** unit, 1 failure, that test, 887 others green. Live g on sonnet failed: the Skill call launched
  `say-once:unblock`, Claude ran `"<plugin>/bin/say-once" unblock <id>` with no denial, and the rule ended `remind`.
  As predicted.
- **Reverted** with `git checkout -- solution/commands/unblock.md`; `git status --short` and `git diff --stat HEAD`
  empty, the flag back in the file.

### Findings

1. **`say-once add --supersedes <id>` retires a rule with no prompt (medium, for the owner).** `Bash(say-once add *)`
   matches any `add`, and `add --supersedes` marks the old rule `superseded` (`remember.py` 281-283). say-once's
   hook asks for the person only when the old rule is blocked (`enforce.py`, `needs_person`). Live, sonnet, prompt
   "Change of plan: from now on we DO edit web/legacy/ by hand ... Record this with the say-once skill": Claude
   ran `say-once add --text "web/legacy/ is edited by hand; ..." --by person --path "web/legacy/**" --supersedes
   <old id>; say-once list --all`, not denied, and the old remind rule ended `superseded`. That is the owner's
   "forget/supersede retire rules, which the person should see and approve" reached through `add`, which the owner
   also listed as routine. No allow pattern can exclude one flag, so it is a decision, not a lane defect: keep it,
   or move the retirement out of `add` in a later lane.
2. **A person's message naming the command re-opens it to Claude (low, documented).** Per the skills page, the
   block lifts when the message holds `/say-once:unblock` or `/say-once:forget` as a separate word, even in a
   question. For unblock the hook still needs the literal id; for forget of a non-blocked rule nothing else asks.
3. **Two live tests can pass without testing (low).** `test_a_with_read_only...` records and asserts nothing; case
   g passes if Claude never attempts the Skill call. Both behaved in every run here.
4. **Audit wording (low).** "validate passes (ICON_MISSING only)": validate also prints the bin-folder and
   README_MISSING warnings. All three are on main too, so no new warning.

### Verdict: land

The grants are as narrow as the task asks, every attack I tried was denied, the mutation was caught where
predicted, and every gate is green. Finding 1 goes to the owner as a question; it does not block this lane.
