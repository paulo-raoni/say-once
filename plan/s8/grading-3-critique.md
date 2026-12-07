# Critique of the grading-3 task files (learn-compound, save-seen, skill-scope)

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that wrote neither the triage nor the tasks.
2026-12-07, from about 15:10 UTC. Read-only on main at 484691c. Reproduced with
`solution/bin/say-once` (CLI and `hook <Event>` with hand-made payloads) on scratch projects in
`/tmp/claude-1000/s/210135349012/scratchpad/crit-g3/`, removed at the end. No live `claude` run.

## Cross-cutting checks

- **File-disjoint: yes.** A touches `failures.py`; B `remember.py`, `tidy.py`, `expire.py`; C
  `SKILL.md`, `cli.py`; each adds its own new test file and its own `plan/s8/<lane>/audit.md`.
  `fix/s8-wrapper-forms` is not pushed; its worktree diff against origin/main is `enforce.py`,
  `guard.py`, `scope.py` (only a new `split_pipeline`; `GIT_READS` and `SHOWN` unchanged),
  `tests/test_s8_wrapper_forms.py` and its audit. No overlap. Tests are discovered per module by
  `tests/run_parallel.py`, so new test files share no registry. Rule to add to C: its `--by` test
  goes in a new file, not `tests/test_cli.py` (A and B already say "existing tests unchanged").
- **Hours before the freeze (Tue 03:00 UTC; it is Mon about 15:20 UTC):** A about 1.25 h with the
  changes below, B about 1.25 h (the store fallback dropped, the session check added), C 0.5 h.
  All three fit, run at once, with critique-of-the-code and review on top.
- **Secret handling:** nothing in A or B reads or prints new text from the payload; the signature
  still goes through `segment_signature`, every answer still passes `main.build_output`'s scrub.
  One small point in C (finding C4).

## learn-compound: accept with changes

Claims checked: `on_PostToolUseFailure` takes `_first_segment` and returns None when it is
read-only (`failures.py:576-591`, `270-278`): true. `attribute` (460-479) and the two-runner pin
(`test_failures.py:287`): true. PreToolUse refuses `ls app; python3 app/cli.py hello Ana` once a
lesson with `--fails "python3 app/cli.py"` is saved: reproduced (deny). Defect reproduced:
`python3 app/cli.py hello Ana` nudges; `ls app; ...`, `ls app && ...`,
`test -f app/cli.py || ...` and the newline form give nothing.

1. **The triage's fallback invents nudges for commands that never ran.** "Else the one segment that
   is neither a skip word nor read-only" picks the runner even when the read-only segment is the
   one that failed and stopped an `&&` chain. Simulated on main's helpers: `ls nope && npm run
   build` with "ls: cannot access 'nope': No such file or directory" picks `npm run build`;
   `cat missing.txt && make build` picks `make build`; `grep -q foo x.txt && ./deploy.sh` picks
   `./deploy.sh`; `rg foo src && npm test` with "rg: command not found" (attribute names `rg`,
   read-only, returns None) picks `npm test`. Main says nothing for all four. A false "`npm run
   build` failed here ... save a lesson" can end in a lesson that refuses a working command.
   **Change wanted:** the fallback runs only when the error names no segment (`_names(text)` empty)
   and no line of the error starts with the first word of a read-only or skip segment followed by
   `:` (`ls:`, `cat:`, `grep:`, and the `bash: line 1: cd:` form). Add those four shapes as tests
   that must give nothing. Same check also fixes a false nudge already on main:
   `cd nope && npm test` with "bash: line 1: cd: nope: No such file or directory" nudges
   "`npm test` failed here" today (reproduced).
2. **`cd x && cmd` cannot be "watched failing on main":** main already nudges it (reproduced,
   `cd app && python3 cli.py hello Ana` gives "`python3 cli.py hello` failed here"). **Change:**
   keep it as a regression test, and name the three shapes that must fail on main:
   `ls app; python3 app/cli.py hello Ana`, `ls app && python3 app/cli.py hello Ana`,
   `test -f app/cli.py || python3 app/cli.py hello Ana` (an `a || b` with a read-only `a`; with a
   runner `a` the two-runner rule says nothing, so the task must not leave `a` open).
3. **`pwd` is not in `_READ_ONLY`.** Main answers `pwd && python3 app/cli.py hello Ana` with
   "`pwd` failed here" (reproduced), a wrong nudge; with the new rule it becomes two candidates and
   says nothing. The triage itself names `pwd` as a probe models prefix. **Change:** add `pwd` to
   `_READ_ONLY` (used only in `failures.py`; the backstop has its own list) and test that shape.
4. **A `say-once` segment counts as a candidate.** `say-once add ...; npm test` with "npm: not
   found" is named by `attribute`, fine; but a marker that names nothing gives two candidates
   (`say-once`, `npm test`) and silence. **Change:** skip `say-once` segments when counting, as
   `segment_signature` already refuses them. One condition.
5. Exit and gates are right. The nudge text names the signature (`python3 app/cli.py hello`), not
   the whole command; the exit should quote that line.

## save-seen: rework (the signal paragraph and the exit)

Claims checked: the three watchers have only `on_PostToolUse` (`remember.py:613-619`,
`tidy.py:458-476`, `expire.py:1174-1198`): true. `tidy._saved_id` and `expire._response_stdout`
take a plain string: true. Each `_SAVED` regex is anchored to a line start with `re.M`, so
"Exit code 1\nsaved r..." matches. Defect reproduced, all three halves: after a decision cue, a
PostToolUseFailure carrying `say-once add ...; ls test tests` and the add's real output gives no
answer and Stop blocks "nothing was saved"; the same payload as PostToolUse gives the "may
contradict line 1 of CLAUDE.md" note; an add whose text says "once the redesign branch is merged"
gets the expire note on PostToolUse and nothing on PostToolUseFailure.

1. **The task leaves the signal to the executor and points it the wrong way.** "If detection
   depends on a field whose content only a live run shows ... read the save from the store
   instead (what was written this session)". The executor cannot run Claude Code, so the
   condition is always met and the store path gets built. That path invents saves: any rule with
   this session's id, saved before the current cue, clears the cue, so a second decision in the
   same session ends with no backstop; and tidy/expire cannot tell which rule this call saved, so
   they would repeat the contradiction note for an old rule on every failing call unless a
   "seen" set is added to both paths. **Change wanted, decided in the task:** the signal is the
   same as on success, read from `error`: `is_save_command(command)` (for expire its
   `_SAY_ONCE_ADD`) AND a `^saved r<id>$` line in `error` AND that id is a rule in the store.
   For `remember` (the one that decides "a save happened"), also require the rule's
   `source.session_id` to equal `ctx.session_id`; the store already keeps it (seen in the saved
   JSON), so the triage's "+0.5 h session mark" is not needed. A failed `add` prints no `saved`
   line, so the backstop stays armed. Drop the store fallback from this slice.
2. **Spoofing.** With finding 1, command text alone never clears the cue: `echo "saved r..."; false`
   is not a save command; `say-once add <bad args>; echo "saved r<id>"` needs an id saved in this
   very session. Tests wanted: a failed `add` inside a failing call (no `saved` line) leaves Stop
   blocking; a `saved` line naming an unknown id, or a rule from another session, leaves it
   blocking; `cat notes.txt` whose output holds a `saved` line does nothing.
3. **The exit is wrong as written.** "print the 'may contradict line N' note, and Stop stays
   silent" cannot both hold for one call: after a contradicting save, `tidy.on_Stop` blocks with
   "The rule just saved may replace an older one ..." on the success path too (reproduced). The
   fix must keep that. **Change:** exit = for `say-once add ...; ls tests` (exit 2): the hook prints
   the "may contradict line 1" note; Stop after it gives tidy's "may replace" block, not
   remember's "nothing was saved"; and for a non-contradicting save in a failing call, Stop is
   silent. Plus the expire note for the "once ... is merged" text. Outputs in the audit.
4. **Only an e2e run confirms that `error` holds the command's stdout.** State it in the audit as
   not verified. Stderr is there (the A12 ImportError nudge works live); stdout is consistent with
   the grader's run but unproven. If it is not there, the slice is inert, not harmful; the store
   path is then an owner decision with its own design, not a fallback built blind.
5. **Known gap, not to build:** on success, `why`, `forget` and `strike` also clear the cue
   (`SAVE_WORDS`); with finding 1 a failing `say-once why ...; false` does not. Say it in the
   audit. Never echo `error` content in any answer; only rule fields from the store are printed.

## skill-scope: accept with changes

Claims checked: SKILL.md lines 32-35 hold the unscoped list ("the package manager ..., the
language, formatting, how tests run"), with no data conventions: true. `say-once add --by Marta`
prints "say-once add: a bad value for --by (see say-once add --help)", exit 2: reproduced.
`Parser.error` in `cli.py` is shared by every command. SKILL.md is pinned by
`test_s8_skill_quote.py`, `test_blind_a.py` (Wording), `test_s8_job6.py`, `test_s8_permissions.py`,
`test_s8_skill_supersede.py`; none pins lines 32-35, and no e2e test does.

1. **Put the sentence in the existing line,** extending the unscoped list with data conventions
   (time zones such as UTC, units, money in cents, naming), rather than a new paragraph.
2. **Keep the triage's keyword clause.** The B1 miss came from `--keyword timestamp`/`created_at`
   scopes; `keyword_in` is matched against the person's prompt only (`scope.py:636`). One clause:
   "a `--keyword` brings the rule back only when that word is in the person's message". It is the
   reason the miss happened; without it the model has no cue to avoid keyword scopes.
3. **Scope the `--by` hint to `say-once add`.** `say-once supersede` also has `--by` (a rule id);
   a "goes in --said-by" hint there would be wrong. Special-case `prog == "say-once add"` and the
   `--by` argument; never echo the rejected value (`test_cli.py:100` pins that). Test in a new
   file: `--by Marta` names `--said-by`; `supersede x --by` does not.
4. **Minor, secret path:** `secrets.output_env_values` skips any short `.env` value that is a
   substring of the plugin's own strings (`own_text`, which reads `cli.py`). Use words already in
   the plugin; e.g. "--by is person or claude; the name of who decided it goes in --said-by"
   (checked: every word is in `own_text`; "third" and "someone" are not).
