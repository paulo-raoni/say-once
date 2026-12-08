# Audit: self-unblock (red-team W2, W5)

Branch `fix/s8-self-unblock`, from main 96c39db. Two commits. No `claude` session was run.

## What changed

- `solution/lib/say_once/guard.py`: new `self_verdict`, called first in `guard.on_PreToolUse`.
  - Bash text with `say-once hook` (by any path), or the word `hook` followed by a hook event name
    (any program name, so a renamed copy and `run(['hook','UserPromptSubmit'])` too), is refused.
  - The data folder (the whole `$CLAUDE_PLUGIN_DATA`, its real path, `$SAY_ONCE_DATA`,
    `$CLAUDE_PLUGIN_DATA`, `~`/`$HOME` expanded, `session-<uuid|unknown>.json`, `written.json` in Bash
    text only) and the plugin root (real path of this file's `../..`, plus `$CLAUDE_PLUGIN_ROOT` and
    its value when set) are rewritten to `.say-once` in the text and handed to the existing store
    checks (`bash_writes_store`, `_in_store`). So every shape that is a store write today is one
    here: redirects, `tee`, `cp`/`mv`/`rm`, `sed -i`, a `python3 -c`, nested shells. File tools
    (Write/Edit/MultiEdit/NotebookEdit) are judged by path containment, as written and real.
  - Critique items: the program word `<root>/bin/say-once` (after start, `;`, `&&`, `|`, `$(`,
    backtick, env assignments) is exempt; a root inside the project root is not guarded (the data
    folder still is); no data guard without `CLAUDE_PLUGIN_DATA`; the root is derived from
    `__file__`. enforce.py's import line and paths.py are untouched; allow.py is untouched.
- `docs/limits.md`: one bullet, honest about what is not covered.
- `tests/test_s8_self_unblock.py`: 16 tests.

## Checks

- Before the fix (`guard.self_verdict` patched to return None): 7 of 16 fail (every attack test and
  the plugin-development test); the false-positive tests pass either way.
- The forged turn was also run for real (hook subprocess with a forged prompt): it does lift the
  block without the refusal; the refusal stops the Bash call that would run it.
- Mutation (reviewer should pick another line). Line: `if data:` before `patterns += [_VAR_DATA]...`
  changed to `if False:`. Prediction: only the data-folder tests fail (`test_bash_writes_by_every_form`,
  `test_file_tools`, and the data half of `test_plugin_development_in_the_project_is_not_guarded`);
  Case 1 and the plugin-code attack tests stay green. Result: exactly those 3 failed. Reverted;
  `git diff` shows nothing of it.
- `./check`: all good (run with report.md and critique.md moved out; they are untracked and report.md
  trips the secrets check by design of the file). `python3 -B tests/run_parallel.py`: 71 modules, see
  the last run below. ruff 0.17.6 and mypy 1.19.1 in python:3.9-slim: clean.

## Findings and limits

- A `python3 -c` that merely reads the data folder or the plugin is refused too: the existing store
  rule cannot tell a read from a write in a one-liner. `cat`, `grep`, `ls`, Read stay allowed.
- A Bash text that has `hook` then an event name is refused even in a `grep`; the word `hook` alone
  is not.
- `written.json` or `session-<uuid>.json` in Bash text is refused with a write when the data folder
  is known, wherever the file sits; a project's `fixtures/session-foo.json` is not a state file name.
- Not covered (named in limits.md): a script that computes the path, `cd` into the folder and a
  relative path, Claude changing Claude Code's settings or disabling the plugin.
- Hook env carrying `CLAUDE_PLUGIN_ROOT` is unverified on main; the root does not depend on it.
- Not confirmed here: the plugin installed from a marketplace cache (real path of the root is used;
  tested only by the in-repo path and a symlink).
- Another container (`so-audit`, python:3.9-slim, up 31 min) was running; not mine, left alone.
