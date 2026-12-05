# S7 lane "hardening-2": guard and scrubber gaps left after hardening-1

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part, and report it as blocked.

## Setup

- **Branch:** `fix/hardening-2`, in the worktree `.worktrees/hardening-2`, made from main 03b86d6.
  This file is copied to the worktree root as `TASK.md`, which is gitignored.
- **Audit:** `plan/s7/hardening-2/audit.md`, committed. Record the model you ran on.
- **Forbidden:** `git stash`.
- **Scratch files:** only in `/tmp/claude-1000/s/822785692779/scratchpad/hardening-2-exec/`. Delete
  it at the end.

## Sources

Read these first:
- `plan/s7/hardening-1/critique.md`, finding 9: the H2 pattern.
- The `## Landing review` section of `plan/s7/hardening-1/audit.md`, its "Gaps that exist on main
  too" and "H2" parts. They hold the repros.

## Boundary

- `solution/lib/say_once/` (guard.py, secrets.py and the module that composes recall lines, each
  named in the audit), `README.md` (only lines whose claim changes), and the new
  `tests/test_hardening_2.py`.
- One existing test may change, only as item 1 says: `tests/test_backstop.py`
  `Routes.test_b1_glob_forms`. No other existing test may change.

## Items (one commit each, each with a test that fails before the fix)

1. **H2, bracket classes in env file names.**
   - Use the critique's pattern. `.[ef]nv`, `.[!x]nv`, `.[[:alpha:]]nv` and `.[]e]nv` are refused
     where `.env` is. `docs/[a-z]*.md` is allowed.
   - In `Routes.test_b1_glob_forms`, swap only the glob forms an H2 guard refuses for `.*v` and
     `.*[v]`, which the review showed stay allowed and expand to `.env`. Keep every assertion and
     every threshold as they are. Record the before and after of that test in the audit.
2. **Store writes through `find` (job 6 integrity).**
   - Refuse a `find` command on `.say-once` written with brace expansion (`-{delete,true}`), a
     backslash-newline inside `-exec`, a quoted `'-exec'` or `"-delete"`, or a path given through
     command substitution (``find `echo .say-once` -exec rm {} \;``, `$(…)`).
   - Judge the command after quote removal and line joining. When the path cannot be known, refuse
     any `find` that has a write action.
   - `find .say-once -exec cat {} \;` stays allowed.
3. **H1 leftovers.**
   - Refuse an interpreter writing an instruction file through `python3<<EOF` (no space),
     `python3 -X dev - <<EOF`, and `python3 /dev/stdin <<EOF`.
   - Keep the twelve controls of the hardening-1 review allowed.
4. **The prose pass hides a reason at recall.**
   - When a rule's text ends in "token", "password" or "api key", the first word of "(why: X" is
     redacted. Example: "Never print the token (why: CI injects it" shows "(why: [secret] injects
     it".
   - Find every place a rule line is composed: recall, `list`, scope's reminder, and enforce.
     Scrub the text and the reason apart, as the cleanup lane did for recall and `list`.
   - Test it at each place.
5. **Placeholders followed by punctuation.**
   - `--token TOKEN.`, `--pass 3,` and `(--token TOKEN)` keep their placeholder and punctuation.
   - A real value followed by punctuation is still redacted.

## Gates

1. The fast suite, timed: the median of three runs on main and on the branch.
2. The no-git run and `tests/run-py39`.
3. `claude plugin validate solution` and `./check`.
4. A secret search over the added lines.
5. The sorted `-v` results of the whole suite on main and on the branch. They may differ only by new
   tests and the one edited test.
6. **Mutation:** write the prediction first, mutate one line item 2 hinges on, run, compare, and
   revert.
7. The scrubber over the plugin's own text, README, SKILL.md and plan docs, on main and on the branch.
   Every differing line is named in the audit as intended or not.
8. **E2E:** none, unless an item changes what Claude sees in a normal session. If one does, run a
   haiku smoke, then Sonnet, then an Opus final pass.

## Finish

- Conventional Commits, one commit per item, with a body saying why. No attribution or trailer line.
- Push nothing. Leave a clean tree, with `TASK.md` untouched.
- The audit holds findings, not listings.

---

## Revision 1: from the critique (`plan/s7/hardening-2/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins.

**Reading the sources.** The critiques are not in your worktree. Read them read-only at these
absolute paths:
- `/home/raoni/projects/say-once/plan/s7/hardening-2/critique.md`
- `/home/raoni/projects/say-once/plan/s7/hardening-1/critique.md` (finding 9, the H2 pattern)

Copy the H2 pattern into the code. Do not copy the files.

1. **Item 1 (finding 2).**
   - The new glob list is the one the critique states: three forms become refused, and there are two
     replacements.
   - Record the exact before and after list in the audit.
2. **Item 2 (findings 1 and 3).** Use the critique's fix:
   - the `.say-once` pattern also ends at a backtick or `)`;
   - join lines and expand braces before reading the words;
   - it also closes `rm -rf $(echo .say-once)`.

   **Drop the "path cannot be known" clause:** `find "$(git rev-parse --show-toplevel)" … -delete` and
   `` find `pwd` … `` stay allowed. Do not use the two backslash-newline forms that main already
   refuses as fails-before tests.
3. **Item 3 (finding 4).**
   - Name the options that take a value (`-X`, `-W`); do not write a general rule.
   - `python3 -m json.tool -` must not match.
   - The controls are the six in the existing test, plus that one.
4. **Item 4, rewritten (findings 5 and 6).**
   - **The places to fix:**
     - scope (`scope.py:449-461`, scrubbed at 478-489);
     - enforce (`enforce.py:551,558,562,570-571`, scrubbed at 77-88);
     - failures (`failures.py:84`, filled at 644, scrubbed at 561).

     `list` and the SessionStart recall are already right: leave them.
   - **The trigger:** any secret keyword up to 40 characters before "(why:", not only at the end.
   - **The central pass:** `main.build_output` (`main.py:136-145`) must not undo the fix. Mark the
     answer as already scrubbed, as the recall does. Then, inside such an answer, scrub every other
     field on its own: the path, the forbidden code and the command.
   - **The CLAUDE.md block text stays exactly as it is.** Do not touch how its reason is rendered.
   - **The boundary** now includes `scope.py`, `enforce.py` and `failures.py`.
   - **Test** each of the three places, including a keyword in the middle of the text.
5. **Item 5 (finding 7).**
   - Strip only one trailing character from `.,;:)`.
   - Apply the exemption only to all-caps placeholders, numbers of 1 to 3 digits, and references
     (`$VAR`, `env:X`, `@file`, `<…>`).
   - Controls that must stay redacted: `--password Sunflower!`, `--pass 123!`, `--password Dragon?`,
     `--password sunflower.`
6. **E2E: none (finding 9).** The scope refusal's wording changes only in the reason. The hook
   tests prove each place. Record this reason in the audit.
7. **Cut order (finding 10).** Cut first, last to go:
   1. item 5;
   2. item 3;
   3. item 4 at enforce.

   Never cut item 1, item 2, item 4 at scope and failures, the secret controls, or the mutation gate.

---

## Revision 2: fix round from the landing review (verdict "rework")

The review is the `## Landing review` section of your audit (commit 919b2e4). Do only this, with
fails-before tests:

1. **In a `find` that names the store, treat as a write:**
   - any word that still holds a `{…,…}` group after expansion;
   - any brace expansion that hit its nesting or count limit;
   - any word in `$'…'` quoting that the parser does not remove.

   Tests: `find .say-once -{{{{{delete,true},true},true},true},true}`,
   `find .say-once -{true,…70 times…,delete}` and `find .say-once $'-delete'` are refused.
   `find .say-once -exec cat {} \;` stays allowed.
2. **`-dele${x}te`:** add a known-limit line to the audit; do not fix it.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round` section in the audit.

---

## Revision 3: last narrow round (the fix-round review, verdict "rework")

The review is the `## Landing review, fix round` section of your audit (commit 8d547c1). Do only
these, with fails-before tests:

1. **Treat `$"…"` like `$'…'`.** `find .say-once $"-delete"` is refused.
2. **Run the unreadable-word check whenever a `find` could name the store,** that is, whenever the
   segment holds `.say-` once quoting is stripped, and not only when `.say-once` is written whole.
   Refused:
   - `find .say-$'once' -delete`;
   - `find .say-o{{{{{nce,x},y},z},w},v} -delete`;
   - `find .say-o{x,…70 times…,nce} -delete`.

   The store reads in the existing controls stay allowed.

**The class beyond `find` is not this lane's.** Hiding the store's name from every tool
(`rm -rf .say-o{nce,x}`, `rm -rf .say-$'once'`) is open on main too, and goes to the hardening list.
After this round, the reviewer judges only these two items, plus regressions and secret paths.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 2` section in the audit.

---

## Revision 4: close the class for `find`, not the next pattern (fix round 2 review, "rework")

The review is "## Landing review, fix round 2" in your audit (commit a6ac5e5). Each pattern fix moved
the trick one character over, so this revision switches to the review's option (b), a rule that ends
the class:

1. **A `find` with any write action is refused when any of its words cannot be resolved.** That
   covers `$'…'` or `$"…"` anywhere, a brace group left after expansion, an expansion that hit its
   limit, and command substitution or a variable in a path. It applies whatever the path.
   - Writes: `-delete`, `-exec` or `-ok` with a non-reader, `-execdir`, `-okdir`, `-fprint*`,
     `-fls`.
   - Remove the `.say-` text trigger added in revision 3; it is no longer needed.
   - Keep the rule that `$(git rev-parse --show-toplevel)`, `$(pwd)` and `` `pwd` `` count as
     resolvable, as revision 1 required.
2. **Tests.**
   - Every repro in the review is refused, plus the earlier rounds' repros.
   - `find . -name $'*.py' -delete` is now refused: change that control to refused, and record it in
     the audit as the accepted cost.
   - Every read control stays allowed.
3. **Mutation,** with the prediction written first, then revert.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 3` section in the audit.

---

## Revision 5: any ANSI-C or locale quoting in a `find` is refused (fix round 3 review, "rework")

The review is "## Landing review, fix round 3" in your audit (commit d1252f4). Take its simpler
option:

1. **Refuse any `find` that holds `$'` or `$"` anywhere, with or without a visible write action.**
   - This replaces the "could itself be the action" heuristic for quoting. Keep the brace and limit
     rules as they are.
   - Accepted cost: `find . -name $'*.py' -print` is refused too. Change that control to refused,
     and record it in the audit.
2. **Tests, each failing before the fix:**
   - the review's six commands;
   - `find .say-once {{{{{-delete,x},y},z},w},v}`, which pins the `{` branch the review's mutation
     showed untested.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 4` section in the audit.

---

## Revision 6: an allow-list for a `find` that names the store (fix round 4 review, "rework")

The review is "## Landing review, fix round 4" in your audit (commit f8c6f3c). The shell has too many
ways to build a word, so stop listing what to refuse. A `find` whose words name the store (`.say-once`
appears in any word, after quote removal) is **allowed only if every word is plain**:
- no `$`, no backtick, no `{` or `}` except the literal `{}` of `-exec`, no `$'`, no `$"`, no `\`
  except the `\;` that ends `-exec`;
- every predicate is from a read-only list: `-name`, `-iname`, `-path`, `-type`, `-mindepth`,
  `-maxdepth`, `-newer`, `-mtime`, `-size`, `-print`, `-print0`, `-ls`, `-prune`, `-o`, `-a`, `!`,
  `(`, `)`, and `-exec`/`-ok` with a reader program and ending `\;` or `+`.

Everything else in such a `find` is refused. A `find` that does not name the store keeps the rules of
revisions 1-5, so `$(git rev-parse …)`, `$(pwd)` and `$TMPDIR` stay allowed there.

**Tests, each failing before the fix:**
- every repro in the review (brace ranges, `$(…)`, backticks, `$A`, `${A:-…}`, `${A-"…"}`);
- every earlier repro that names the store;
- the read controls stay allowed: `-exec cat`, `grep`, `jq`, `-print`, `-ls` and `-type f`.
  `-name '*.{json,md}'` is now refused, because of the `{`; record that as an accepted cost.

**Mutation,** with the prediction written first, then revert.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 5` section in the audit.

---

## Revision 7: the reader program and PATH (fix round 5 review, "rework")

The review is "## Landing review, fix round 5" in your audit (commit 5b52e54). Do only these, each
with a test that fails before the fix:

1. **A reader after `-exec` or `-ok` is accepted only as a bare name from the list, or as an
   absolute path under `/bin` or `/usr/bin`.** Refused: `-exec ./cat {} \;`, `-exec /tmp/x/cat`,
   `-exec bin/grep`.
2. **Refuse a `find` on the store that has any `NAME=value` assignment or `env` prefix.** Refused:
   `PATH=.:/usr/bin:/bin find .say-once -exec cat {} \;`, `env PATH=. find .say-once -exec cat {} \;`.
3. **The store's name also matches a glob.** Wherever the guard recognises `.say-once` in a path word,
   for every tool, also treat a word as naming the store when it contains `*`, `?` or `[` and matches
   `.say-once` as a shell pattern (`fnmatch`, on the last path part, and on `.say-once` itself).
   - Refused: `find .say-once* -delete`, `find .say-onc[e] -delete`, `rm -rf .say-once*`,
     `rm -rf .say-onc?`.
   - Still allowed: `ls .say-*`, `cat .say-once/rules/*.json`, and `find . -name '*.py' -delete`.
4. **The backslash rule gets a test:** `find .say-once -name a\b -print` is refused.

Pipes into `xargs` stay on the hardening list. After this round, the reviewer judges only these four
items, regressions and secret paths.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 6` section in the audit.

---

## Revision 8: take the glob rule back out, close the PATH statement (fix round 6 review, "rework")

The review is "## Landing review, fix round 6" in your audit (commit 014f158).

1. **Revert revision 7 item 3, the glob store names, entirely.** It refuses everyday `find` cleanups
   that skip hidden folders, which main allows, and its mid-path gap would need a larger design.
   - The glob class goes back to the hardening list for its own lane.
   - Remove its tests and its audit claims. Record the revert, and why, in the audit.
   - Keep items 1, 2 and 4 of revision 7.
2. **Refuse a `find` on the store when the same command line sets `PATH` anywhere**, through
   `PATH=` in any statement, `export PATH`, `declare` or `typeset` of PATH, or an earlier line.
   Test the review's three repros, each failing before the fix.
3. **The review's six everyday cleanups are allowed again.** Add them as controls.

After this round, the reviewer judges only these three items, regressions and secret paths.

Gates: the same as before. Add one commit (`revert(guard)` plus `fix(guard)`, or two commits) and a
`## Fix round 7` section in the audit.

---

## Revision 9: any PATH word that is not a plain read (fix round 7 review, "rework")

The review is "## Landing review, fix round 7" in your audit (commit 7396e9a).

1. **When the command holds a `find` on the store, refuse it if any word contains `PATH` as a
   variable name other than a plain read.** A plain read is `$PATH` or `${PATH…}`. Replace the
   list of setter forms with this rule; `MYPATH`, `CLASSPATH` and `PYTHONPATH` are not `PATH`.
2. **Tests, each failing before the fix:**
   - the review's four repros: `printf -v PATH`, `read PATH`, `IFS=: read -r PATH` and
     `export {PATH,X}=`;
   - a bare `export PATH; find .say-once -exec cat {} \;`, which pins the branch the review's
     mutation showed untested.
3. **Controls stay allowed.** The review lists them, including `echo $PATH` before a store `find`
   and `export PATH="$HOME/.local/bin:$PATH"; find . -name '*.pyc' -delete`.

The disguised-command class (`eval`, `source`, aliases, functions) stays as the README states it.
After this round the reviewer judges only this item, regressions and secret paths.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 8` section in the audit.

---

## Revision 10: a structural rule for the reader, not a name pattern (fix round 8 review, "rework")

The review is "## Landing review, fix round 8" in your audit (commit e55d0a7). Bash builds a variable
name after quote removal and expansion, so no text pattern for PATH can be complete. Replace the
PATH rules of revisions 8 and 9 with this one:

1. **A `find` on the store with `-exec` or `-ok` is allowed only if it is the only command on the
   line, or if every reader is given as `/bin/<name>` or `/usr/bin/<name>`.**
   - "The only command" means no `;`, `&&`, `||`, `|`, newline, `&`, subshell or `{ }` group around
     it, and no prefix, which revision 7 item 2 already refuses.
   - A store `find` without `-exec` or `-ok` (`-print`, `-ls`, `-type f`) keeps today's rules.
2. **Remove the PATH word rule and the setter list,** with their tests, if they become dead. Keep
   any test that still describes a refused command; it must still be refused.
3. **Tests, each failing before the fix:** the review's ten repros. Accepted cost:
   `cd x && find .say-once -exec cat {} \;` is refused, while `cd x && find .say-once -exec /bin/cat {} \;`
   and a lone `find .say-once -exec cat {} \;` are allowed. Record both in the audit.
4. **Controls:** every control the review lists stays allowed.
5. **Mutation,** with the prediction written first, then revert.

After this round, the reviewer judges only this rule, regressions and secret paths.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 9` section in the audit.

---

## Revision 11: check every store `find`, not only the first (fix round 9 review, "rework")

The review is "## Landing review, fix round 9" in your audit (commit b5afc6f).

1. **Apply the revision-10 rule to every store `find` with `-exec` or `-ok` on the line.** For each
   one, either only plain `ls`, `echo`, `pwd`, `true` or `date` (no `=`) and other store `find`s
   that themselves pass this rule come before it, or every reader is `/bin/…` or `/usr/bin/…`.
   Correct the comment "what comes after the find does not matter".
2. **Tests, each failing before the fix:** the review's three lines.
3. **Controls:** the review's controls stay allowed.

A program planted in the folder and reached through PATH by a non-`find` command (`./ls`, `./find`)
is the cross-tool class; it goes to the hardening list, not this lane.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 10` section in the audit.
