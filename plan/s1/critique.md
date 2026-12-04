Verdict: accept with changes

Critique of the S1 task file (now plan/s1/TASK.md), by a fresh context that did not write it.
Marks: VERIFIED = I ran it or read it from a probe the earlier critique recorded; READ = docs only
(code.claude.com/docs/en/hooks, /plugins-reference, read 2026-12-04); NOT CHECKED. No claude session
was run. Findings 1 to 6 block a clean run; the rest are changes an executor would otherwise have to
guess.

## Claims checked

| Claim in the task | Mark |
|---|---|
| Events SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure, Stop exist | READ |
| Matcher `"*"` matches every tool | READ ("`*`, `""`, or omitted: match all") |
| Hook commands get `CLAUDE_PROJECT_DIR`, `CLAUDE_PLUGIN_ROOT`, `CLAUDE_PLUGIN_DATA`; Claude's Bash does not | READ (plugins-reference table and "The variables aren't present in the environment of commands Claude runs through the Bash tool"); VERIFIED by the earlier critique's probe |
| `bin/` on the Bash tool's PATH, not on the hooks' PATH | READ; VERIFIED by the earlier probe |
| `CLAUDE_CODE_SESSION_ID` in Claude's Bash, undocumented | VERIFIED by the earlier probe only; not in the hooks doc (READ) |
| `CLAUDE_ENV_FILE` given to SessionStart; `export` lines; every Bash command sources it | READ ("available for SessionStart, Setup, CwdChanged, FileChanged"; "Each Bash command runs the file's contents as shell code before the command itself") |
| additionalContext over 10,000 chars replaced by a file path + 2,000-char preview | READ (cap is per string; no setting raises it) |
| Stop input `stop_hook_active`; top-level `decision: "block"` + `reason` continues the turn | READ |
| SessionStart `source` values incl. `compact` | READ |
| UserPromptSubmit gets `prompt`; common field `prompt_id` ("absent until the first user input") | READ |
| PostToolUse fires on success only; failures go to PostToolUseFailure | READ ("Runs immediately after a tool completes successfully") |
| PreToolUse deny wins over other decisions | READ ("precedence is deny > defer > ask > allow") |
| Stdout must be only the JSON object | READ |
| `commands/` flat .md files, `skills/<name>/SKILL.md` | READ (docs add "Prefer skills/ for new plugins"; commands/ still loads) |
| `license` is a plugin.json field; `claude plugin validate <path>` exists | READ; VERIFIED (`claude plugin validate --help`, v2.1.336) |
| `-p`, `--plugin-dir`, `--setting-sources`, `--allowedTools`, `--model` flags | VERIFIED (`claude --help`) |
| SessionStart/Stop/UserPromptSubmit fire under `claude -p` | SessionStart VERIFIED by the earlier probe; the others NOT CHECKED |
| macOS shim / `xcode-select -p` behaviour | NOT CHECKED (no macOS) |
| python3.9 and shellcheck on this machine | VERIFIED absent (`/usr/bin/python3` is 3.14.4; no `python3.9`, no `shellcheck`) |

All claims I could check are true. The defects are in what the task does not say.

## Findings

1. **`./check` will FAIL on the slice's own test files and fixture.** `./check` flags any file named
   `.env` anywhere in the repo (`(^|/)\.env(\..*)?$`), so `tests/fixtures/sample-app/.env` is a FAIL.
   It also greps every file for the token shapes (sk-, ghp_, AKIA, PEM header, URL userinfo, Bearer),
   so attack test 1 written with literal tokens is a FAIL. Gate 6 ("no hit outside test fixtures'
   fake values") contradicts `./check`, which has no such exception. Change: the fixture ships as
   `tests/fixtures/sample-app/env.fixture` (any name the pattern misses) and `scripts/make-sample`
   renames it to `.env` in the copy; tests build every token shape at runtime by concatenation
   (`"gh" + "p_" + "A" * 36`, the PEM header split in two); gate 6 becomes "zero hits, no exceptions".

2. **The fresh worktree lacks files the task points at, and cannot end clean.** `plan/` is
   untracked in main right now (git status; `git log -- plan` is empty), so `plan/plan.md`,
   `plan/critique.md` and the `plan/` folder for the audit will not exist in the worktree. The task
   file is copied to the worktree root as an untracked file, which the executor may neither commit nor
   delete, so "clean working tree" is impossible. Change: the author commits `plan/` to main before
   creating the worktree (the owner decided plan/ is committed), and commits `.gitignore` too: it is
   untracked in main, so `.worktrees/` is ignored only by luck of the working copy; the Finish line says "clean except
   the copied task file at the root", or the author adds `/task-*.md` to `.gitignore` in main first.

3. **Python writes `__pycache__/` into `solution/` and `tests/`.** Running the unit tests, and every
   smoke hook run with `--plugin-dir <worktree>/solution`, creates untracked `__pycache__` folders:
   the tree is dirty, `./check`'s file count includes them, and an installed plugin writes into its
   own cache. `.gitignore` is outside the boundary. Change: the wrapper exports
   `PYTHONDONTWRITEBYTECODE=1` before `exec`; tests run with `-B` (gate 1 becomes
   `python3 -B -m unittest discover -s tests -v`); add `.gitignore` to the boundary for
   `__pycache__/` as a backstop.

4. **The module answer contract is not defined, so S2 to S6 will each guess it.** The task says the
   dispatcher calls `on_<Event>(payload, ctx)` and "merges answers" but never says what a module
   returns. Change: define it in the task, e.g. each handler returns `None` or a dict with any of
   `context: str`, `deny: str` (PreToolUse only), `block: str` (Stop only); the dispatcher alone
   builds the event-specific JSON (`hookSpecificOutput.hookEventName` + `additionalContext` for
   SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, PostToolUseFailure;
   `permissionDecision: "deny"` + `permissionDecisionReason` for PreToolUse; top-level
   `decision: "block"` + `reason` for Stop). Write a test per event that the JSON shape matches the
   docs' examples.

5. **No way for later slices to add CLI subcommands or session state without editing S1 files.**
   S3 needs `say-once learn`, S4 `strike` and `unblock`, S6 `tidy`; the CLI lives in `remember.py`
   and `main.py`. S2 needs the per-session "shown" set that S1's SessionStart must reset on
   `compact`, and S3/S4 need data-dir state too, but the task gives no state API, file name or
   format. Change: (a) `main.py` routes `say-once <sub>` to the first module in the fixed list that
   exposes `COMMANDS = {"<sub>": fn}`; (b) add `solution/lib/say_once/state.py` in S1:
   per-session JSON in the data dir, `get(ctx, key)`, `set(ctx, key, value)`, `reset(ctx, key)`,
   atomic replace, values limited to ids, counters and hashes (refuse strings over ~64 chars); S1's
   compact reset calls `state.reset(ctx, "shown")`. Add both to the shared-files list in slices.md.

6. **The entropy rule and the serialized-record scrub will destroy the store's own fields.** The
   class `[A-Za-z0-9+/_=-]` with "letters and digits, length >= 24, entropy >= 3.5" matches a
   UUID session id (I measured 3.69 to 3.83 bits/char on three uuid4 values) and often a 40-hex git
   SHA (3.43 to 3.61), and with `/` in the class it eats any path that holds a digit. The task scrubs
   the whole serialized record, so `source.session_id` and `until.branch.tip` become `[secret]`; and
   it says "test with real paths and hashes so it does not eat ordinary text", which contradicts
   redacting hashes. Change: drop `/` from the entropy class (scan path segments separately); run the
   entropy step only on free-text fields (text, why, quote, until.text, keywords, commands, anchors,
   paths); validate system fields by format instead (`id` `^r\d{8}-[0-9a-f]{6}$`, session id UUID or
   `unknown`, tip `^[0-9a-f]{40}$`, ISO dates) and exempt exactly those keys in the serialized pass.
   Add tests: a UUID session id and a SHA survive; a 32-char mixed-case key is redacted.

7. **Secrets can still reach `.say-once/` and CLAUDE.md through Bash.** The guard covers Write,
   Edit, MultiEdit and NotebookEdit for `.say-once/`, and Write and Edit only for CLAUDE.md. Claude can
   write either with Bash (`cat >> CLAUDE.md <<EOF`, `sed -i`, `echo > .say-once/rules/x.json`).
   The SessionStart re-scan checks only the `.env` set, so a token shape written by hand survives it.
   Change: (a) the guard also scrubs a Bash command whose text names `CLAUDE.md`, `CLAUDE.local.md`,
   `.claude/rules` or `.say-once` and denies it on a hit; and denies any Bash redirect or `sed -i`
   into `.say-once/`; (b) the CLAUDE.md branch covers MultiEdit too, reads `content`, `new_string`
   and every `edits[].new_string`, and NotebookEdit reads `notebook_path`, not `file_path`;
   (c) the SessionStart re-scan runs the full scrubber, not only the `.env` set, over the raw file
   text (all keys, so an unknown key a person added is covered), rewrites through the store, and skips
   a file that does not parse, naming it, never its content. Extend attack 9 to a token shape and to
   an unknown key; add a Bash-heredoc-into-CLAUDE.md case to attack 10.

8. **argparse echoes rejected values to stderr.** `say-once add --by xyz` or an unknown flag
   carrying a token prints "invalid choice: 'xyz'" or "unrecognized arguments: ..." with the value,
   into the Bash tool result and the transcript. Change: subclass `ArgumentParser.error` to print the
   option name only; add an attack case with a token in an unknown flag and in `--by`. Also add
   `forget --why` and `--supersedes` to attack 2, and validate `--supersedes` and `forget ID` against
   the id format rather than scrub them.

9. **Fail-open is all-or-nothing.** "Any exception means exit 0 with nothing on stdout" lets a bug
   in a later slice's module silently switch off guard's deny as well. Change: catch per module; a
   failing module is skipped with one stderr line (module name and exception type only) and the
   others' answers still merge. Keep the outer catch for the dispatcher itself. Test: a module that
   raises next to guard, guard's deny still printed.

10. **Gate 4's expected result is incomplete.** In the worktree `.worklog/` holds only README.md
    (entries in main are untracked), so `./check` prints WARN ".worklog/ no entries yet" as well as
    the README FAIL. Change: name both as expected.

11. **Gate 1 cannot meet its 3.9 intent on this machine.** No `python3.9`; `python3` is 3.14, which
    accepts syntax 3.9 rejects. Change: add a gate that parses every module with
    `ast.parse(src, feature_version=(3, 9))` and greps for `match `, `X | Y` outside
    `from __future__ import annotations`, `str.removeprefix` is fine (3.9), `zip(strict=` is not.
    `shellcheck` is absent too: the task already says "if installed"; say the executor records it.

12. **Marketplace manifest is not validated.** Gate 2 validates `solution` only, but the slice
    changes `.claude-plugin/marketplace.json`. Change: also run `claude plugin validate .` and
    accept "passed with warnings" only if each warning is named in the audit. Add `author.name`
    `paulo-raoni` to plugin.json, since a missing author is a validator warning (READ).

13. **Smoke-run details the executor would have to guess.** (a) The executor's own Bash has
    `CLAUDECODE=1` and its own `CLAUDE_CODE_SESSION_ID` (VERIFIED `CLAUDECODE=1` here); whether a
    nested `claude -p` runs cleanly with them is NOT CHECKED. Say: run it with
    `env -u CLAUDECODE -u CLAUDE_CODE_SESSION_ID -u CLAUDE_CODE_PLUGIN_DIRS` and record if that was
    needed. (b) `--allowedTools` needs the exact form, e.g. `--allowedTools "Bash Edit Write"`.
    (c) Name the smoke folder pattern (`~/say-once-smoke-<date>`), and the folders to diff for
    cleanup: `~/.claude/projects/` and `~/.claude/plugins/data/`. (d) `make-sample`'s scratchpad
    refusal needs the patterns: paths containing `/scratchpad` under a `claude/` folder, and
    `.artifact-work`.

14. **The slash commands may not find `say-once`.** Whether `!`-inline commands in a command file
    see the plugin's `bin/` on PATH is NOT CHECKED. Change: in `commands/*.md` tell Claude to run
    `"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list` (READ: `${...}` is substituted in command content),
    and say the commands appear as `/say-once:rules` and `/say-once:forget` in the visible result.

15. **Several behaviours are underspecified.** (a) "Rules in the CLAUDE.md block as it is on disk":
    say how to compare: by the rendered line text of each rule. (b) Which CLAUDE.md: `<root>/CLAUDE.md`
    only; if it does not exist, the CLI prints the block for Claude to create it with Write.
    (c) PostToolUse clears `pending` only for a command that "starts with" `say-once add`: Claude
    often writes `cd x && say-once add`. Match `say-once` followed by a subcommand as any
    `&&`/`;`/`|`-separated segment's first word. (d) `SAY_ONCE_PROJECT` line: quote with
    `shlex.quote`, append, never rewrite the file. (e) No `CLAUDE_PLUGIN_DATA` (tests, CLI): state
    calls become no-ops; tests set `HOME` and `CLAUDE_PLUGIN_DATA` to temp folders so a test never
    writes the real data dir. (f) Root mismatch: if Claude starts in a subfolder of a git repo and
    `SAY_ONCE_PROJECT` is not exported, the CLI's walk-up picks the git root while hooks use
    `CLAUDE_PROJECT_DIR`; make hooks walk up from `CLAUDE_PROJECT_DIR` for an existing `.say-once/`
    with the same function. (g) The wrapper's exec bit must be committed (`git ls-files -s` shows
    100755).

16. **Cue list is broad enough to make the Stop backstop fire on most turns.** "don't", "never",
    "always", "until", "because", "no," occur in ordinary requests ("don't forget the tests"), so
    nearly every turn without a save gets a `decision: block`, and Claude may save junk rules to
    escape it, which costs job 5. This is an execution fork, not a reversal of the owner's backstop
    decision: nudge on every cue, block at Stop only on strong cues ("from now on", "we decided",
    "we agreed", "remember that", "in this project", "let's keep", "leave ... alone", or
    always/never together with "because"). Add a test of three ordinary prompts that must not set
    `pending`.

17. **Overlaps with S6.** slices.md gives S6 "`say-once add` returns the active rules in the same
    scope" and "the block keeps a line budget"; this task builds both. Either is fine, but one owner:
    keep both in S1 (they live in `remember.py`'s `add` and `render_block`) and strike them from S6
    in slices.md, or cut them here. Otherwise S6 edits S1's files.

18. **Schema gap for S3.** The owner decision "a command known to fail is refused once with its
    lesson" has no field that marks a command as known-bad. If S3 uses `scope.commands` plus S2's
    refuse-once, say so in the task under the schema; if not, add the field now (e.g.
    `fails: [literal prefixes]`), since unknown keys are refused and S3 may not edit the store.

19. **Size: more than a day as written.** Wrapper, dispatcher, store with full validation, a
    five-way scrubber, guard, four CLI commands with fourteen flags, block rendering, four hook
    handlers, skill, two commands, fixture, make-sample, eleven attack groups, mutation and two
    smoke sessions. To keep the visible result in a day: keep the order the task already gives
    (rough end-to-end first); then build in this order and stop where the day ends, reporting the
    rest as not built: secrets and guard with attacks 1-4, 7, 10-11 > store + CLI add/list/block >
    SessionStart recall + re-scan > Stop backstop > forget, commands, nested `.env` depth, the
    `--until-*` flags beyond `--until-date` and `--until-text`. The `--until-branch` tip recording
    can move to S5 only if finding 5's command registry lets S5 extend `add` (it does not today).

20. **The task file's own name trips `./check`.** `./check`'s pattern `sk-(ant-)?[A-Za-z0-9_-]{20,}`
    matches inside the S1 task file name, from its "sk-" through "recall" (VERIFIED with grep), so any committed file that
    names the task file fails the secret check: today the worklog entry
    `.worklog/2026-12-04T185305Z-slices-and-s1-task.md` does, and the executor's audit will when it
    cites the task. Change: rename task files so "task-" is not followed by 20+ name characters, e.g.
    `plan/s1-task.md` or a name under 20 characters after "task-", update slices.md's `plan/task-sN-<name>.md` pattern, and
    add "`./check` secret scan stays PASS" to the executor's gates for the audit file. The worklog
    entry is the main session's to handle (it may not edit earlier entries; a later rename of the
    file it names does not change the entry, so `./check` will FAIL on it unless the pattern stops
    matching, which only the owner can decide).
