# fix1 task: two small fixes on main (a secret leak in `add`, and S2 refusing say-once's own commands)

Read this file first; it is the only source of truth for this slice. If it disagrees with the
repo's CLAUDE.md, name the conflict in your audit, skip that part, and report it as blocked.

- Branch: `fix/add-scrub-scope-exempt`, in worktree `.worktrees/fix1`, made from main. Main holds
  S1, S2, S3, S5 and S6. This file is copied to the worktree root as `TASK.md` (gitignored).
- Audit: `plan/fix1/audit.md`, committed with the work.
- Never use `git stash`. Keep scratch files in `/tmp/claude-1000/s/822785692779/scratchpad/fix1-exec/`
  and delete them at the end.
- Write two commits, one per fix, each with its tests, and each passing on its own.

## Fix 1: `add` prints a hand-edited secret (S6 landing review, reproduced on main)

`say-once add` lists the active rules that overlap the new one. It prints their text exactly as
read from disk. A rule hand-edited after SessionStart to hold a secret therefore prints it.
- In `remember.cmd_add`, and in every other line `cmd_add` prints that holds stored rule content
  (the overlap list, the block report), pass the text through
  `secrets.scrub(..., load_env_values(root))`, the same way `scope._scrubbed` does.
- Check the other CLI commands for the same gap: `say-once list`, `forget`, `block`, and
  `supersede` in `tidy.py`. Scrub any output line that holds stored rule content.
- Test, seen failing first: hand-edit an active rule to hold a token built at runtime and an exact
  `.env` value. Then run `add` with an overlapping rule, and `list`. Neither value may appear in
  stdout or stderr.
- Files you may edit: `remember.py` (only the printing paths), `tidy.py` (only the printing paths),
  and a new `tests/test_cli_scrub.py`.

## Fix 2: S2 refuses say-once's own commands once (found by the S4 executor)

`scope.rules_for_call` treats `say-once strike <id> --path 'web/legacy/**'` as a write into
`web/legacy/`. If that rule has not been shown yet this session, the command is refused once.
- Exempt any Bash segment that runs the say-once CLI from `rules_for_call`'s path and command
  matching. Match by basename, the same way `remember.is_save_command` does, which includes
  `"${CLAUDE_PLUGIN_ROOT}/bin/say-once"` and `say_once_run.py`.
- A command that mixes in other segments (`say-once list; cat web/legacy/x`) is still judged on
  those other segments.
- Test, seen failing first: `say-once strike <id> --path 'web/legacy/**'` is not refused, and
  `say-once list; echo x > web/legacy/y` is still refused once.
- Files you may edit: `scope.py` (only `rules_for_call` or a helper it calls), and add the test to
  `tests/test_scope.py`.

## Gates

- `python3 -B -m unittest discover -s tests`. Report the time; the suite is near its budget.
- The no-git run.
- `tests/run-py39`.
- `claude plugin validate solution`.
- `./check`: only the README FAIL, and "no secrets" PASS.
- A secret search over `git diff main...HEAD`.
- No e2e: neither fix changes the hooks' answers in the e2e scenarios.

## Finish

- Commits follow Conventional Commits, with a body that says why. No attribution or trailer line.
- Push nothing.
- Leave a clean tree, with `TASK.md` untouched.
- The audit holds findings, not listings.

---

## Revision 2: from the critique (`plan/fix1/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

1. **The exemption matcher (findings 1 and 3).** `remember.is_save_command` cannot be reused: it
   judges the whole command and never matches `say_once_run.py`. Write a new private helper in
   `scope.py` that judges one segment by its first word, after stripping assignments.
   - It matches `say-once` by basename, or `python`/`python3` followed by a path whose basename is
     `say_once_run.py`.
   - A name found anywhere else in the segment does not count, so `cp x/say_once_run.py web/legacy/y`
     is still judged.
   - The helper trusts any executable named `say-once`; say so in the audit.
2. **Redirects stay judged (finding 2).** In a say-once segment, only the path arguments are
   exempt. Its redirect targets are still judged, so `say-once list > web/legacy/y` is refused
   once. Add a test.
3. **Boundary (finding 4).** In `scope.py`, change only `rules_for_call` and the new private
   helper. Do not edit `bash_touches`, `split_segments`, `_split_redirects` or any other helper:
   S4 imports them.
4. **Fix 1 coverage (finding 5).**
   - Scrub the `list` scope line (`remember.py` around lines 241–245) too.
   - Scrub inside `remember._block_report`, the one path shared by add, forget, block and S6's
     supersede, so `tidy.py` needs no edit. Drop `tidy.py` from the files you may edit.
   - Load the `.env` values once per command.
   - The test covers add's overlap list, `list`, `block`, `supersede`, and a secret in a keyword.
5. **Known side effect (finding 6):** a scrubbed block does not match the raw-render check until
   the next SessionStart rescan. Accept it and record it in the audit.
6. **Test precision (finding 7).**
   - Put the `.env` value under a secret-looking key.
   - Keep the hand-edited file valid JSON.
   - Assert that the rule's id appears in the overlap output, so the test cannot pass by printing
     nothing.
7. **Open points (finding 8).**
   - The audit is a third commit, `docs(plan): fix1 audit`.
   - The fix 2 test uses `say-once add --path 'web/legacy/**' …` on main; `strike` exists only on
     S4's branch.
   - Report the e2e as not run.

Never use `git stash`.

---

## Revision 3: the fix round after the landing review (`## Landing review` in the audit)

This is the one fix round. Change nothing else, and do not use `git stash`. Keep scratch files in
`scratchpad/fix1-exec/`.

1. **Substitutions are never exempt (finding 1, a regression).**
   - In `_exempt_say_once`, apply no exemption to a say-once segment when any of its words holds a
     backtick, `$(`, `>(` or `<(`.
   - Tests in `SayOnceExempt`, each seen failing on the current code first: ``say-once list `cp a
     web/legacy/y` `` and `say-once list >(tee web/legacy/y)` are refused once on an unshown
     `web/legacy/**` rule, as on main.
2. **Correct the audit's description (finding 6).** The audit says only path arguments and command
   prefixes are dropped. Say exactly what is exempt and what is not.

Gates as before. Add a `## Fixes` section to the audit.

---

## Revision 4: the last open regression (`## Landing review 2`, finding 1)

Do not use `git stash`. Keep scratch files in `scratchpad/fix1-exec/`.

1. In `_exempt_say_once`, run the substitution check on the segment's raw tokens, before redirects
   are split off, so a `>(…)` or `<(…)` right after a redirect operator also makes the segment be
   judged whole.
2. Tests in `SayOnceExempt`, each seen failing on the current code first. On an unshown
   `web/legacy/**` rule, each of these is refused once, as on main:
   - `say-once list > >(tee web/legacy/y)`
   - `say-once list 2> >(tee web/legacy/y)`
   - `say-once list >> >(tee web/legacy/y)`
   - `say-once list < <(cp a web/legacy/y)`
3. Correct the audit sentence about `>(` and `<(`, and add a `## Fixes 2` section.

Gates as before.
