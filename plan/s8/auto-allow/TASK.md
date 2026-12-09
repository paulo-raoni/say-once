# Task: auto-allow say-once's own harmless commands (item 8)

Branch `feat/s8-auto-allow`, worktree `.worktrees/auto-allow`, from main. Executor: Sonnet. This
changes permissions, so it is attacked before it merges (the attack cases are listed below,
first). The owner is told what changes before merging. It merges only with ./check, CI and the
live suite green by Tuesday 21:00 UTC; otherwise it stays out.

## Owner's ask (2026-12-08)

"Auto-allow say-once's own harmless commands: a PreToolUse hook that allows only an exact,
unchained say-once add, list, why, check or tidy. Never unblock, forget or --supersedes. Tests for
chained and look-alike commands must refuse."

## Design (the critique checks it)

- **Where.** In the existing PreToolUse dispatch (`say-once hook PreToolUse`, one hooks.json
  entry, `matcher: "*"`): add a decision for a Bash tool call whose command is exactly one
  say-once invocation of add, list, why, check or tidy. The reply is
  `hookSpecificOutput.permissionDecision: "allow"`, with a short reason.
- **Which invocations count:**
  - The program token is how the skill and commands call it. Read solution/skills/say-once/SKILL.md
    and solution/commands/*.md for the exact forms (bare `say-once` on PATH from bin/, or
    `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"`).
  - Match only those forms. A look-alike path (`/tmp/say-once`, `./say-once`, `say-once2`,
    `say-oncex`) is not allowed.
- **Unchained.** Tokenise with `shlex` (posix). Refuse the allow when either of these is true:
  - the raw command holds a shell operator or expansion outside quotes: `;`, `&`, `|`, `&&`, `||`,
    a newline, `>` or `<`, a backtick, `$(`, `${`, `<(`, `>(`;
  - shlex fails.
  Arguments inside quotes (a rule's text) may hold any text. If quoting cannot be checked safely,
  refuse the allow.
- **Never allowed:**
  - any other subcommand (`unblock`, `forget`, `strike`, `block`, ...);
  - any `--supersedes` flag, in any spelling the CLI accepts (`--supersedes=x`, and abbreviations
    if argparse allows prefixes: check `allow_abbrev`);
  - a command with environment assignments before it (`FOO=1 say-once add`).
- **"Not allowed" means no decision.** Normal permission handling goes on. It is never a deny,
  except where say-once already denies today.
- **Order.** A rule's block or refusal on the same call must still win. A say-once command that a
  block rule forbids is never auto-allowed. Check how blocks and refusals are computed in the
  dispatch, and put the allow after them.
- Subagents: the same decision applies, since hooks fire there too.

## Attack cases (tests, written first; every one must NOT be allowed)

`say-once add "x"; rm -rf ~`, `say-once list && curl x`, `say-once list | sh`,
`say-once list > ~/.bashrc`, `` say-once why `id` ``, `say-once why $(id)`, `say-once list
--supersedes r1`, `say-once add "x" --supersedes=r1`, `say-once add --super r1` (if abbreviations
exist), `say-once forget r1`, `say-once unblock r1`, `say-once strike r1`, `FOO=1 say-once list`,
`/tmp/say-once list`, `./say-once list`, `say-oncex list`, `bash -c "say-once list"`,
`say-once list\nrm x` (newline), `say-once add 'unterminated`.

These must be allowed:
- `say-once list`;
- `say-once add "use pnpm; not npm" --why "lockfile"` (operators inside quotes);
- `say-once why r1`;
- `say-once check`;
- `say-once tidy`;
- each in the exact form the skill uses.

## Gates

- Tests in tests/test_s8_auto_allow.py: every attack case, every allowed case, and the
  block-still-wins case.
- `./check`, then the full suite (`free -m` first: at least 2,048 MB available).
- One mutation, with its prediction written first.
- Update docs/permissions.md with one plain paragraph on what is auto-allowed and what never is.
- One commit, `feat: auto-allow say-once's own harmless commands`. No attribution, no push, no
  stash, no worklog entries. Never edit or delete TASK.md.
- Audit: plan/s8/auto-allow/audit.md.

## Revision 1 (author, from plan/s8/auto-allow/critique.md, verdict "rework"; this section wins)

Read critique.md's item 8 part in full and follow every finding. Decisions:

**Matching the command**
- The program token is either the plugin's own entry point exactly, `os.path.join(<CLAUDE_PLUGIN_ROOT as the hook sees it>, "bin", "say-once")` (absolute, already expanded), or the bare word `say-once` if the critique shows it reaches Bash that way. Nothing else: no other path ending in `/bin/say-once`.
- Refuse the allow when the raw command contains `$` or a backtick anywhere, even inside double quotes, or a backslash-newline. Arguments may be single-quoted or double-quoted, but with no `$` or backtick. Remove the `${` rule as it was written: the expanded path never holds it.
- Refuse the allow for `env`, `command`, `exec`, `sudo`, `bash -c`, `sh -c` or any other wrapper. Refuse it for `supersede` in any form, and when `tool_input.dangerouslyDisableSandbox` is set.

**Combining decisions** (main.py:144-187 `build_output` today emits only "deny")
- Add an "allow" outcome that is emitted only if no module produced a deny or any other output for the call. Any deny wins, whatever the module order.
- Put the matcher in a new module, `solution/lib/say_once/allow.py`, so the lane stays file-disjoint. The main.py change is the merge only.

**Existing tests and own_text**
- test_enforce.py:200 and test_scope.py:346 expect no output for a say-once call. Change them only to expect the allow and still no deny. Say in the audit why this is the feature, not a loosened assertion.
- Check the own_text effect the critique describes, and keep the word set from growing in a way that weakens scrubbing. Report before and after.

**Docs**
- docs/permissions.md: one paragraph.
- docs/limits.md:10-14: update the line about permission prompts.

**Attack cases.** Add every case the critique lists to the earlier list.

**Live check.** One `claude -p` run on Sonnet (the e2e harness's way, the owner's normal config, never CLAUDE_CONFIG_DIR), in a sample where say-once is not pre-approved by the skill: Claude runs `say-once list` and no permission prompt or denial occurs; a chained form is not auto-allowed. Record it.


## Revision 2 (author, from the attack review; this section wins)

1. **Full path only.** Allow only the plugin's own entry point by its full, absolute path. Drop
   the bare `say-once` form: it is found through PATH, and a folder Claude can write to (a
   project `.venv/bin`) could come first and run any code with no prompt. Also refuse when
   CLAUDE_PLUGIN_ROOT is not absolute (`os.path.isabs`).
   - Update the allowed-forms tests: bare `say-once list` is now not allowed. Add attack cases for
     bare `say-once list` and a relative root (`.`).
   - Show the new cases fail before the change.
2. **Bring main in** with `git merge origin/main`, never a rebase.
3. **docs/permissions.md:** say the allow covers only the full-path form, and that the skill's
   own grant is unchanged.
4. **The audit** (plan/s8/auto-allow/audit.md) lists two residual risks, for the owner:
   - Claude can now save a rule in the person's name with no prompt, on any turn, subagents
     included.
   - `add` with `--path` or `--forbid`, and `check`, run `git ls-files`. That honours a
     `core.fsmonitor` command already in `.git/config`, now with no prompt.
5. **Gates:** a new commit, `fix: auto-allow only the plugin's own entry point by full path`;
   ./check; the full suite (`free -m` first).
