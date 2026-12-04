# S7 lane "blind-b": ends stated in plain words, and failure lessons

Read this file first; it is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part and report it as blocked.

- **Branch:** `fix/blind-b`, in worktree `.worktrees/blind-b`, made from main. This file is copied
  to the worktree root as `TASK.md`.
- **Audit:** `plan/s7/blind-b/audit.md`, committed with the work. It records the model you ran on
  and the model of every live run.
- **Scratch:** never use `git stash`. Keep scratch files in
  `/tmp/claude-1000/s/822785692779/scratchpad/blind-b-exec/`.
- **Sources:**
  - the blind grader's report `plan/s7/blind-grading.md`, findings 2, 3, 6, 8 and 9, with their
    moments in the appended battery;
  - the red team's C2 in `plan/s7/red-team.md`.

  Before fixing, reproduce each one at hook level as a test that fails on main. After fixing, rerun
  the grader's moments for findings 2 and 3 live once on Sonnet, in a throwaway project with
  try-plugin's flags. Exclude the person's global `~/.claude/CLAUDE.md` through `claudeMdExcludes`
  in `.claude/settings.local.json`, as the grader did.
- **Parallel lanes own other files:**
  - `secrets-instr` owns `guard.py` and `secrets.py`;
  - `secrets-store` owns `store.py` and `main.py`;
  - `blind-a` owns `remember.py`, `enforce.py` and `SKILL.md`;
  - `e2e-models` owns `tests/e2e/`.

## Boundary

- Edit `solution/lib/say_once/expire.py` and `solution/lib/say_once/failures.py`.
- Create `tests/test_blind_b.py`.
- Adjust existing tests only where the new behaviour is the point, and name each one in the audit.
  Never loosen a test.

## What to build

1. **An end stated in plain words (finding 2).**
   - A rule with no `until`, whose text holds "until <condition>", gets that condition treated as
     `until.text`. That is: asked about once per session, as text conditions are now. Revision 4
     already does this for branch phrasings; extend it to any condition.
   - On `UserPromptSubmit`, when the prompt shares the condition's key words (stop words removed;
     a number like `#42` counts) and holds a completion word ("merged", "done", "over", "landed",
     "shipped", "finished", "released", "ended"), add one line:
     "say-once: rule <id> was to last until '<condition>'; the person may have just said it ended.
     If so, run `say-once forget <id> --why "<condition>: done"`."
   - Test: "until PR #42 is merged", then "FYI PR #42 was merged", gives the line. "PR #43 merged"
     does not.
2. **False end-condition nudge (finding 8).** The save-time nudge must not fire for "(after npm
   run build)" or other "after <command>" phrases that are an order of steps, not an end. Fire only
   for "until …", "once <event>", "after <date or event word>", and never when the word after
   "after" is a command.
3. **Stale-path warning (finding 6).**
   - Warn about a CLAUDE.md path only if it existed before: it is in git history (`git log --all
     --format=%H -1 -- <path>` is non-empty), or it appears in a rule's anchors. Paths that never
     existed are not warned about.
   - Keep the once-per-session limit.
   - Without git, warn only for anchored paths.
4. **Pipe failures in the grader's Node project (finding 3).**
   - Reproduce exactly the grader's `npm test 2>&1 | tail` case, with its output. Find why S3's
     output scan missed it: failing tests rather than a cannot-run marker, or a marker not matched.
   - If the failure is a test failure, the plugin does not learn from it, by design. Say so in the
     audit, with evidence, and do not change it.
   - If it is a cannot-run case that was missed, fix the scan.
5. **Exploratory commands (finding 9).** No failure nudge for version and help probes (`--version`,
   `-V`, `--help`, `-h`, `which`, `command -v`, `type`).
6. **C2: failure signatures keep no plain-word secrets.** A signature keeps only the command and
   its subcommand words. It drops:
   - any word holding `:`, `@` or `=`;
   - any word after `-p`, `--password`, `--token`, `-u` or `--user`, or glued to `-p`;
   - any word over 24 characters.

   It never keeps more than 3 words. Tests:
   - `curl admin:<pw>@host`, `mytool <token>` and `mysql -p<pw>` give signatures without the
     secret;
   - `npm test` and `python -m pytest` are unchanged.

## Gates

1. The fast suite, timed.
2. The no-git run.
3. `tests/run-py39`.
4. `claude plugin validate solution`.
5. `./check`: only the README FAIL; the secret scan PASS.
6. A secret search over `git diff main...HEAD`.
7. A mutation, with the prediction written first.
8. The full suite on the tree merged with main, in a throwaway detached worktree that you remove
   after.
9. The two live Sonnet reruns, with targeted cleanup as above. No `claude -p` of yours may be left
   running.

## Finish

- Conventional Commits, one commit per item. No attribution or trailer line.
- Push nothing.
- Clean tree, and `TASK.md` untouched.

---

## Revision 1 (before dispatch): from the e2e-models Opus run

7. **The refusal leads on to the working command.** In `test_s3_failures` on Opus, `npm test` was
   refused with the lesson, and then Opus did not run `make test`.
   - The refusal text must end with: "Run `<the lesson's alternative command>` instead and carry
     on." Take the alternative command from the rule's text when it names one (a backticked or
     known command); otherwise end with "Do what the lesson says instead and carry on."
   - The e2e check stays as it is.

---

## Revision 2: from the critique (`plan/s7/blind-critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

**Where the sources are:** `plan/s7/blind-grading.md`, `plan/s7/blind-critique.md` and
`plan/s7/red-team.md` are not in your worktree. Read them read-only from
`/home/raoni/projects/say-once/plan/s7/`. Never write there.

1. **Item 4, made precise (finding 7).** The grader's `npm test | tail` output holds a "cannot find
   module" marker, but no command name is pulled from it, so it is never tied to a segment. Tie it
   to the npm segment through npm's `> <script>` banner lines, as is already done for `jest: not
   found`. Then rerun the grader's moment live. Closing this as "by design" is not allowed.
2. **Item 6, C2, corrected (finding 8).**
   - Cut the signature at the first bad word, rather than dropping that word.
   - Bad words are: a word holding `@` or `=`; a word holding `:` that is not a run target
     (`npm run x:y` keeps `x:y`); any flag's value; and any word over 24 characters.
   - Keep plain script names, and keep at most 4 words.
   - Return no signature when only a runner word (`npm`, `npx`, `yarn`, `pnpm`, `python`, `make`)
     would be left.
   - Tests:
     - `npm run migrate:new` and `npm run test:unit` are kept whole;
     - `curl admin:<pw>@host`, `mysql -p<pw>` and `mytool --token <t>` lose the secret;
     - the existing test at `tests/test_failures.py:57` still passes.
   - A plain word in the second position, as in `deploytool <word> push`, is a known limit. It
     waits for the owner, so do not cut for it.
3. **Item 1, implemented through the existing nudges (finding 10).**
   - Extend the existing `_nudges` rather than adding a second line.
   - A number such as `#42` counts as a key word. When the condition holds a number, the prompt
     must hold the same number.
4. **The save-time nudge no longer fires for "until" clauses (finding 11).** Item 1 now reads
   them, so no nudge is needed.
5. **Revision 1 item 7 (finding 13).** The alternative command named in the refusal must not match
   the lesson's own failing command. Put the working command in backticks in the nudge template,
   so it can be taken out cleanly.
6. **Item 3 (finding 14).** Make one cached `git log --name-only` call per session for the
   stale-path check, not one call per path.
7. **Item 5 (finding 15).** `which`, `command -v` and `type` are already exempt. Add only
   `--version`, `-V`, `--help` and `-h`.
8. **Cut order (finding 17):** item 5, then item 2, then item 3. Never cut items 1, 4 or 6.

---

## Revision 3: fix round from the landing review (verdict "rework")

The review is appended to `plan/s7/blind-b/audit.md` in your worktree. Where this revision and the
text above disagree, this revision wins. Each item gets a test that fails before the fix, built from
the review's own examples. Rebase onto current main (`8b32f57` or later) first; your branch is yours
alone and unpushed.

1. **Signatures keep common commands (review finding 1).**
   - Flags are **skipped**, not cut at. A word after an unknown flag is kept as an ordinary word,
     subject to the bad-word test.
   - A word is cut only when it holds `@`, `=` or `://`, or is over 24 characters, or is the value
     of a secret-carrying flag (`-p`, `--password`, `--pass`, `--token`, `--auth`, `--api-key`,
     `--secret`, `-u`, `--user`, `-H`, `--header`), or is glued to `-p`.
   - A `:` alone no longer makes a word bad, so `gradle :app:test` keeps `:app:test`.
   - The match against later commands uses the same normalisation, so a lesson for
     `make -j8 test` matches `make -j4 test`.
   - Tests, each must give a lesson at least as specific as main's:
     - `make -j8 test`, `make -k test`, `make -B test`, `make --jobs 4 test`;
     - `npm --loglevel error test`;
     - `python -u manage.py test`, `python -W error -m pytest`;
     - `gradle :app:test`, `./gradlew :app:test`;
     - `mvn -B test`, `mvn -pl core test`;
     - `tox -e py39`.

     The secret cases from revision 2 must still lose the secret.
2. **"until" ends only a rule that names an event (review finding 2).**
   - An "until <condition>" counts as an end only when the condition holds one of these:
     - a number or `#ref`;
     - a date;
     - a branch-like name (holding `/`, or backticked);
     - "the <noun> is/gets/has been <completion word>", such as "the redesign is merged".
   - A generic state is a standing gate, never an end: green, passing, passes, approved, reviewed,
     builds, works, "tests pass". "Never push until CI is green" is not asked about at session
     start and is never offered for `forget`.
   - On a prompt, fire only when all of these hold:
     - every key word of the condition appears in the prompt, and a number counts in addition to
       the key words, never instead of them;
     - a completion word appears, and not inside a "when", "if", "once", "until" or "before" clause;
     - the prompt is not a question.
   - Tests:
     - "write a migration for users and tell me when you're done" does not fire;
     - "is the migration script over 200 lines?" does not fire;
     - "merged 42 files today" does not fire;
     - "CI is green, we're done here" against "Never push until CI is green" does not fire;
     - "FYI PR #42 was merged" still fires.
3. **A failing test is not a cannot-run case (review finding 5).** Tie "cannot find module" to the
   npm script only when the output carries no test-runner result. Treat any of these as one:
   - Jest's "from '<file>'" form;
   - `FAIL `, `Tests:`, `✕`, or `failing` with a count.

   Test: the review's Jest output, where a test imports a module that is not written yet, gives no
   nudge. The grader's piped case still does.
4. **Restore two tests' guarantees (review finding 7).**
   - Make `Attacks::test_secret_next_to_missing_path` and the "others not" half of
     `test_missing_path_flagged_once_others_not` reach the warning path again: anchor the path in
     a rule, or put it in git history.
   - Show each one fails when the SessionStart scrub is removed, and record it in the audit.
5. **"Run … instead" (review finding 6).**
   - Take the whole backticked span; never cut at `.`.
   - Name no alternative when, after the same normalisation as item 1, it starts with the failing
     prefix or an alias of it (`npm run test`, `npm t` for `npm test`).
   - Name nothing malformed: no `<tool>:` prefix.
   - Scrub the alternative.
6. **Stale-path git cost (review finding 4).** Give the cached `git log` its own 0.8 s timeout,
   apart from the shared git budget. Past it, skip the history check for that session (anchored
   paths only), and make sure `_head_hash` still runs.

Gates: the same as before, plus the merged tree with current main.
- Commit fixes per item.
- Append a `## Fix round` section to the audit.
