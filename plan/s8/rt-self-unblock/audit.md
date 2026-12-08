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

## Revision 2 (attack review of 3083bc3)

Commit `fix: refuse writes that name the plugin's session state`. Code only in guard.py; enforce.py,
paths.py, allow.py untouched. No `claude` session run.

- Names of the state: a Bash command naming `unblock_ok`, `SAY_ONCE_DATA`, `CLAUDE_PLUGIN_DATA` or
  `CLAUDE_CODE_SESSION_ID` (raw, case-insensitive) together with a write or script (python, node,
  perl, ruby, php, sh -c, here-doc, redirect, tee, cp, mv, install, ln, dd, truncate, sed -i, eval) is
  refused, when CLAUDE_PLUGIN_DATA is set. `2>&1` and `>/dev/null` do not count as a redirect. File
  tools whose content (content, new_string, edits, new_source) holds `unblock_ok` are refused. The
  review's python-reading-the-variable forms, `printenv` in `$(...)`, `D=...; echo > "$D/..."` and
  `f=...; echo > "$f"` are tests; `echo $SAY_ONCE_DATA` and `ls "$SAY_ONCE_DATA"` are tests of the
  allowed side. Say-once's own calls carry none of the names, so they pass untouched.
- Home folder: the root is exempt only when the project has `.git`, is not the home folder, and
  contains the root. Test with project = home.
- `hook <Event>` is now matched on shell words (also inside `sh -c` and here-docs, via
  `wrapped_texts`), against an explicit event list, case-insensitive; `<any>/say-once hook <x>`,
  `say_once_run.py hook` refused whatever follows. `grep 'hook PreToolUse'` and a commit message with
  the phrase pass. The Python call form `run(['hook', ...])` is still read on raw text.
- docs/limits.md rewritten to say what is and is not refused (cd then relative write is now named).
- Before the fix (Revision 1's guard.py): the 5 new tests fail (hook words, content key, state names,
  home folder, work-tree check); after: 24 of 24 pass.
- Mutation (new line): `and _names_state_with_write(flat)` in `self_verdict` made `and False and ...`.
  Prediction: only test_names_with_a_write_or_script fails, all else green. Result: exactly that one.
  Reverted; file identical to the pre-mutation copy.
- Gates: `./check` all good (report.md and critique.md moved aside, restored); full suite 71 modules,
  1549 tests, 0 failures; ruff 0.17.6 and mypy 1.19.1 clean in python:3.9-slim (container removed).

## Findings (Revision 2)

- Any Write/Edit whose content holds `unblock_ok` is refused, so editing say-once's own tests or
  docs (they hold that word) through Claude is refused when the plugin is running, also in plugin
  development. Followed as written; the author may want a dev-mode exemption for the content rule.
- The write/script word list is broad: `python3 -c` that only reads `os.environ['SAY_ONCE_DATA']`,
  or `echo $SAY_ONCE_DATA > file`, is refused (named in limits.md).
- The raw-text `run(['hook'...` form can still refuse a grep for that exact code text.
- Container `so-audit` was present and left alone.
