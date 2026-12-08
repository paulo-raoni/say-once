# Permission prompts

Back to the [README](../README.md).

**About permission prompts, before you save the first rule.**
- When Claude saves, lists or checks rules through the skill, Claude Code does not ask. The skill
  pre-approves `say-once add`, `list`, `why`, `strike`, `check`, `tidy` and `block`, and nothing
  else.
- Whatever skill is loaded, say-once's own hook approves one exact `add`, `list`, `why`, `check` or
  `tidy` on every turn, in subagents too, so Claude Code does not ask. It approves only the plugin's
  own entry point by its full path, which the skill and say-once's own hints now tell Claude to use
  (the bare `say-once` is not approved, because PATH could put another program first), with no chaining, redirect, `$` or backtick, no wrapper such as `env` or
  `bash -c`, and no sandbox override. It never approves `unblock`, `forget`, `strike`, `block`,
  `status` or anything that says `supersede`. The skill's own grant covers the same subcommands, now in the full-path form. Any other call
  gets no answer from the hook, so the normal permission handling decides, and a deny or ask rule of
  yours, or a say-once refusal, still wins.
- When Claude itself tries to forget, supersede or unblock a rule, those calls are not
  pre-approved, so Claude Code asks you first in Manual permission mode.
- Typing `/say-once:forget <id>` or `/say-once:unblock <id>` is your own request, so it runs without
  asking. `/say-once:rules` and `/say-once:status` run without asking too (`/say-once:status` was
  seen once in `claude -p` on Sonnet with no permission denial; its permission mode was not recorded).
- The limits are in [Known limits](limits.md#known-limits): the skill's pre-approval lasts one turn,
  Claude can save a rule in your name without asking, `check` and a scoped `add` run `git ls-files`
  (and so a `core.fsmonitor` program) with no prompt, `add --supersedes` retires a rule without
  asking, and auto mode decides for itself.
- This was checked live in `claude -p` in Manual mode on Claude Code 2.1.337, on both models, for
  saving, a chained command, unblock from the skill and the two typed commands
  (`plan/s8/permission-check.md`). An interactive session was not checked, including whether it asks
  before the skill itself loads.
