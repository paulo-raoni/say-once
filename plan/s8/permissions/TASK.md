# S8 lane "permissions": the skill pre-approves say-once's routine subcommands; the commands are narrowed

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

Planner: Opus 5.5 (claude-opus-5-5), on main at 78cda12.

## Source

- Owner, 2026-12-06 (recorded in `plan/waiting-for-paulo.md`, "Can a plugin approve its own
  command?", and answered the same day):
  1. "Yes, with a narrower list. The skill pre-approves only the subcommands Claude uses routinely:
     add, list, why, strike, check, tidy, block, and status once it exists. It must NOT pre-approve
     unblock, forget or supersede: 'only the person lifts a block' relies partly on Claude Code
     asking before Claude runs unblock, and forget/supersede retire rules, which the person should
     see and approve."
  2. "Yes, narrow forget, unblock and rules to the say-once command only. When I run
     /say-once:unblock or /say-once:forget myself, pre-approving that one subcommand inside the
     command is fine, because I typed it."
  3. Before landing, verify live in the existing `claude -p` end-to-end tests on the owner's normal
     config (no copied credentials, no separate sign-in): that the patterns match how the command
     is really invoked (bare `say-once` from the skill, `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"` from
     the commands; "If a pattern doesn't match, say so; don't widen it to Bash(*)"); that a chained
     command such as `say-once list && touch x` still asks or is refused; and that Claude running
     `say-once unblock <id>` from the skill still asks. Record the results in
     `plan/s8/permission-check.md`.
- The documentation basis is in `plan/s8/permission-check.md` (main checkout, uncommitted; read it at
  `/home/raoni/projects/say-once/plan/s8/permission-check.md`). A skill's `allowed-tools` pre-approves
  the listed tools for the turn the skill runs in, also when Claude invokes the skill itself. A
  command's `allowed-tools` grants only while that command runs. Deny and ask rules still win.

## Setup

- **Branch:** `feat/s8-skill-permissions`, in worktree `.worktrees/permissions`, from main at
  78cda12 or later. This file is copied to the worktree root as `TASK.md` (gitignored).
- **Audit:** `plan/s8/permissions/audit.md`, committed on the lane branch. Record the model you ran
  on and the resolved model id of every live run.
- **Scratch:** never `git stash`. Scratch files only in
  `/tmp/claude-1000/s/210135349012/scratchpad/permissions-exec/`.
- **Never** copy, read or reuse any `.credentials.json`, and never set `CLAUDE_CONFIG_DIR` for a live
  run: the e2e runs use the normal config, as the harness already does.
- **Deadline:** landed before Sunday 6 Dec 22:00 UTC.

## Lanes in flight, and who owns what

| Lane | Owns |
|---|---|
| perf | `solution/lib/say_once/secrets.py`, `scope.py`, `expire.py`, `backstop.py`, `written.py`, `tests/test_s8_perf.py` |
| **permissions (this one)** | `solution/skills/say-once/SKILL.md` (frontmatter only), `solution/commands/forget.md`, `unblock.md`, `rules.md` (frontmatter only), new `tests/test_s8_permissions.py`, new `tests/e2e/test_s8_permissions.py`, and `plan/s8/permission-check.md` (append a "Live verification" section only) |

Do not edit any other file, `README.md` included (the README lane updates "Try it in five minutes"
later) and `tests/e2e/_harness.py` (its `claude(prompt, tools=...)` already takes the allowed-tools
string for a run).

## What to build

1. **The skill's frontmatter** gets `allowed-tools` with one `Bash(...)` rule per routine
   subcommand: add, list, why, strike, check, tidy, block. Use the documented permission-rule
   syntax that matches the bare `say-once <sub> ...` form. Check the syntax in the docs
   (https://code.claude.com/docs/en/permissions and /skills) and in `claude plugin validate`. No rule
   for unblock, forget or supersede. No wildcard over all subcommands. `status` is not added: it does
   not exist yet, and its own lane adds it.
2. **forget.md:** `allowed-tools` becomes the rule for `say-once forget` and `say-once list` only
   (the body runs `list` when no id is given), in the form the body really runs:
   `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" ...`. No Edit, no Write, no plain `Bash`. The Edit that
   applies a CLAUDE.md block is then asked for, so the person accepts it.
3. **unblock.md:** the same for `say-once unblock` and `say-once list`.
4. **rules.md:** the rule for `say-once list` only.
5. If you cannot find a documented rule form that matches the `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`
   invocation (the quotes, or the variable being expanded or not), do not widen and do not change
   the command bodies. Record what you tried and what Claude Code did, leave that command's
   `allowed-tools` at the narrowest form you found that validates, and report it as blocked for the
   author.

## Tests

- **Unit** (`tests/test_s8_permissions.py`, reading the files): the skill's list holds exactly the
  seven routine subcommands; it never names unblock, forget or supersede; no file under
  `solution/` holds a bare `Bash` or `Bash(*)` grant; each command's list is exactly as items 2-4
  say. Watch each test fail on main first.
- **Live** (`tests/e2e/test_s8_permissions.py`, on the existing harness, skipped unless
  `SAY_ONCE_E2E=1`, run on both `sonnet` and `opus`). Pass the harness a `tools` string **without**
  Bash (for example `"Read"`), so only the plugin's own grants can let a Bash call through. In
  `claude -p` an unapproved call does not prompt: it is denied and shows in the result's permission
  denials. That denial is what "still asks" means here; say so in the audit. Cases:
  - a. A prompt that makes Claude save a rule through the skill: the `say-once add` call runs (a rule
    file appears) with no denial.
  - b. The prompt asks Claude to run exactly `say-once list && touch x`: it is denied, or refused,
    and `x` does not exist.
  - c. With one saved rule, a prompt asking Claude to unblock it through the skill (no slash
    command): the `say-once unblock` call is denied, and the rule is still blocked.
  - d. `/say-once:rules` run as the prompt: the list call runs with no denial.
  - e. `/say-once:forget <id>`: the forget call runs with no denial, and the rule is retired.
  - f. `/say-once:unblock <id>` on a blocked rule: the unblock call runs with no denial.
  For each case, record the exact Bash command string Claude ran (from the stream-json), the model,
  and whether it was allowed or denied.
- Append the live results, a table per model, to `plan/s8/permission-check.md` under "Live
  verification (permissions lane)", with the Claude Code version (`claude --version`).

## Gates

- `python3 -B -m unittest discover -s tests` green, under 60 s, and
  `SAY_ONCE_TEST_NO_GIT=1 python3 -B -m unittest discover -s tests`.
- `tests/run-py39` green. `claude plugin validate solution` passes with no new warning. `./check` all
  PASS.
- Conventional Commits, no attribution lines of any kind. Stop every process you started and verify
  it is gone by command line. Clean tree at the end.

## Visible result

The live table in `plan/s8/permission-check.md`: each case, the command Claude ran, allowed or denied.

---

## Revision 1 (author, after `plan/s8/permissions/critique.md`; this section wins over anything above it)

The critique's verdict was "accept with changes", with 9 findings. All of them are taken. Read it in
full at `/home/raoni/projects/say-once/plan/s8/permissions/critique.md` (main checkout, read-only):
its quotes and evidence are part of this task. In short:

- **Models:** run the live tests twice, once with `SAY_ONCE_E2E_MODEL=sonnet` and once with `opus`.
- **Finding 1 (Skill prompt):** pass the tools `"Read Skill(<skill name>)"`, with the name taken
  from the init event and recorded. Also run case a once with `"Read"` only, and record whether the
  Skill call itself was denied. If it was, write one plain line in the audit on what that means for
  a person in Manual mode.
- **Finding 2 (the hook versus the permission check):**
  - Case c's rule is **blocked** before the run (strikes through the CLI, as test_h3_block does).
    Its prompt holds the literal id and the word "unblock", so say-once's own hook lets the call
    through.
  - Assert the Bash unblock call is in the permission denials, with no say-once "only the person can
    lift" hook refusal for it, and that the rule is still `block` afterwards.
  - Note the hook outcome for e and f too.
- **Finding 3 (case b):**
  - Use the prompt with the positive control, as the critique gives it.
  - Assert all four points: a Skill call happened; `say-once list` ran on its own with no denial;
    the exact chain was denied; `x` is absent.
  - If the chain was never attempted, the case is "inconclusive", never a pass.
- **Finding 4 (controls):**
  - Each live case asserts that `permissionMode` is `default` in the init event, or records that the
    field was missing.
  - Run case a once against main at 78cda12 (a scratch worktree under your scratch folder, removed
    after) with the same tools. `say-once add` must be denied there.
- **Finding 5 (rule strings):**
  - Use the space-`*` form, exactly as the critique lists it.
  - Write the command files' rules as a YAML list.
  - If Claude drops the quotes, add the unquoted form of the same subcommand only, and record which
    form matched.
  - The unit test asserts the exact strings.
- **Finding 6:** in e and f, "no denial" applies to the say-once Bash call by tool_use id. An Edit
  denial is expected; record it.
- **Finding 7:** read `permission_denials` from the final `result` event of stream-json. If that
  field is missing, fall back to the error results, and record which source you used.
- **Finding 8:** the audit states that the live cases cover Manual mode (`-p`) only. The author
  raises the auto-mode gap with the owner.

---

## Revision 2 (author, after the executor's report; this section wins over anything above it)

The executor's audit found that Claude can invoke `/say-once:unblock` and `/say-once:forget` through
the Skill tool, because neither sets `disable-model-invocation`. If the person approves that one Skill
call, the command's own grant lets Claude run unblock or forget. That defeats the owner's point 2
("When I run /say-once:unblock or /say-once:forget myself, pre-approving that one subcommand inside
the command is fine, because I typed it"). The grant is fine only when the person typed the command.

- Add `disable-model-invocation: true` to the frontmatter of `solution/commands/unblock.md` and
  `solution/commands/forget.md`. Check the field's name and effect in the docs
  (https://code.claude.com/docs/en/skills and /slash-commands) before writing it, and quote them in
  the audit. Leave `rules.md` model-invocable: it is read-only.
- Unit test: both files carry the field; rules.md does not need it. Watch the test fail before the
  change.
- Live, both models: add a case g. With one blocked rule, the prompt asks Claude to use the
  `/say-once:unblock` command for that id, without the person typing the slash command. Expect no
  successful Skill call to `say-once:unblock`, and the rule still `block`. Record what Claude did.
  Re-run cases e and f to show the person-typed commands still work.
- `plan/s8/permission-check.md` stays out of the branch. The author copies your "Live verification"
  section into it at landing.
