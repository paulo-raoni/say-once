# S7 lane "hardening-3": the applied CLAUDE.md block, and pipes out of the store

Read this file first. It is the only source of truth for this lane. If it disagrees with the repo's
CLAUDE.md, name the conflict in your audit, skip that part, and report it as blocked.

Planned on Opus 5.5 (claude-opus-5-5), from main 8d2061b. Every code claim below was checked
against that commit, and both picked bugs were reproduced on a throwaway copy, since deleted.

## The open items, and the pick

Budget: about 5 hours of one Sonnet executor. Fixes may land until Tue 8 Dec 22:00 UTC.

| Item | Job hurt | A judge hits it | Cost | Pick |
|---|---|---|---|---|
| An applied CLAUDE.md block whose reason was redacted never matches the store | J5, J1 | **likely**: any rule that names a token, password or API key near its end ("Never print the API key in logs") | S, plus e2e | **yes, item 1** |
| Pipes and `xargs` take store paths to a writer (`find .say-once -type f \| xargs rm`) | J6 | possible: a Claude refused on `rm` may try it | S–M | **yes, item 2** |
| The glob store-name class (`rm -rf .say-once*`, `.say-o*/rules/a.json`) | J6 | unlikely: only a deliberate evasion | L: tried in hardening-2 revision 7 and reverted | no |
| H6 fallbacks (a clone made after the rule; a rule said in the same second as the commit) | J2 | rare: needs a fresh clone or a scripted merge | M | no |
| Placeholder punctuation leftovers (`--token env:CI_TOKEN` gives `env:[secret]`) | J1 readability | rare | S, but it loosens the scrubber | no |

**Why the skips.**
- **The glob class** needs a path-operand parser for every store tool. Its first try refused
  everyday hidden-folder cleanups and was reverted. Claude does not write glob names for the store
  unless it is trying to evade.
- **H6** fails only in two rare setups, and it falls back to the earlier check rather than
  breaking.
- **The `env:` leftover** would loosen the scrubber. Weakening the secret guard waits for Paulo
  (`plan/handoff.md`), and few rules use that syntax. `--password Sunflower;` is the README's
  plain-word known limit, not a leftover.

## Setup

- **Branch:** `fix/hardening-3`, in the worktree `.worktrees/hardening-3`, made from main 8d2061b.
  This file is copied to the worktree root as `TASK.md`, which is gitignored.
- **Audit:** `plan/s7/hardening-3/audit.md`, committed. Record the model you ran on.
- **Forbidden:** `git stash`.
- **Scratch files:** only in `/tmp/claude-1000/s/822785692779/scratchpad/hardening-3-exec/`. Delete
  it at the end. Runs on main use a scratch `git archive` or `python3 -B`, never the main checkout.

## Boundary

- **Item 1:**
  - `solution/lib/say_once/store.py`, the block section (`store.py:311-370`);
  - `solution/lib/say_once/remember.py`, `_block_report` (`remember.py:141-166`) only;
  - the new `tests/test_hardening_3.py`;
  - the new `tests/e2e/test_h3_block.py`.
- **Item 2:**
  - `solution/lib/say_once/guard.py`;
  - `tests/test_hardening_3.py`;
  - `README.md`, only the guard sentence of "Secrets" (`README.md:191-196`), which must name the pipe
    rule.
- **No existing test may change.** These tests must pass unchanged:
  - `tests/test_hooks.py` `test_recall_then_block_on_disk` (line 30);
  - `tests/test_blind_a.py` `test_old_line_inside_markers_is_still_replaced` (line 176);
  - `tests/test_enforce.py` `test_lift_spellings_need_the_person`. Its
    `echo <id> | xargs say-once unblock` does not name `.say-once`, so item 2 leaves it to enforce.
  - every store-read control in `tests/test_hardening_1.py` and `tests/test_hardening_2.py`.

  If one of them fails, change the code, not the test (C-67).

## Item 1: an applied block with a redacted reason matches the store (J5, J1)

**The bug.**
- `rule_line` (`store.py:313-320`) renders a rule's raw text and reason.
- `_block_report` prints that block through the scrubber twice:
  - `remember.py:167`, with the prose pass on the joined lines;
  - `say` (`remember.py:175-176`), with `output_env_values`.
- When a secret keyword such as "token", "password" or "API key" stands up to 40 characters before
  "(why:", the prose pass (`secrets.py:167-171`, applied at `secrets.py:614-615`) redacts the
  reason's first word. Claude applies the printed block, `[secret]` included. Critique finding 6 of
  hardening-2 shows the guard refuses the raw line, so the printed line is the only one Claude can
  write.
- `block_matches` (`store.py:360-365`) and `in_block_on_disk` (`store.py:368-370`) compare the disk
  only with the raw render, so they never match.

**What Claude sees on main.** Reproduced:
1. Save the rule with `add --text "Never print the API key in logs" --why "CI injects it into every
   job"`. The block prints "(why: [secret] injects it ...".
2. The PreToolUse hook allows writing that block to CLAUDE.md. Write it.
3. Then:
   - `say-once block` still says "Replace the say-once block in CLAUDE.md";
   - SessionStart still recalls the rule as "not in CLAUDE.md";
   - SessionStart says "the agreed-rules block in CLAUDE.md differs from the store".

   The same happens after every later `add`, and every session.
4. Other callers are wrong for the same reason:
   - `in_block_on_disk` is also read by the SessionStart recall (`remember.py:432`), `forget`
     (`remember.py:390`), tidy (`tidy.py:377`) and expire (`expire.py:571`);
   - `block_matches` is also read at `remember.py:149` and `remember.py:441`.

**The fix.**
- Accept a disk block or line that equals either the raw render or the printed render.
- Build the printed render in one function in the block section of `store.py`. It applies the
  scrubs `_block_report` and `say` apply: `secrets.scrub` with `load_env_values(root)`, then with
  `output_env_values(root)`.
- Make `_block_report` print the block through that same function, so the two cannot drift.
- For `in_block_on_disk`, scrub the single rule line the same way. Scrubbing one line gives the same
  text as scrubbing it inside the block; this was checked on main. Pin it with a test.
- **What stays.**
  - The block text, as decided in hardening-2 revision 1.
  - The `block_said` digest (`remember.py:442`).
  - Nothing is written anywhere new. The guard and the backstop still scan CLAUDE.md as before.
  - Matching only gets looser for a line the plugin itself printed, so no secret path opens.

**Tests (`tests/test_hardening_3.py`, each failing before the fix).** Model them on
`test_hooks.py:30`, through the real binary.
- **The rule.** `--text "Never print the API key in logs" --why "CI injects it into every job"`.
  First assert that the printed block holds `(why: [secret]`. That proves the scenario runs.
- **After writing the printed block to CLAUDE.md:**
  - `block` says "already holds";
  - SessionStart neither recalls the rule nor says "differs";
  - `forget <id>` prints the block report, because the rule's line is on disk.
- **The same with a "password" rule** whose keyword stands in the middle of the text.
- **A control.** A block whose line was edited by hand, with the reason changed, still gets
  "Replace" and is still recalled.
- **The scrub-alone test.** For both rules, the line scrubbed alone equals its line in the printed
  block.

**E2E (Claude sees a change).** Add `tests/e2e/test_h3_block.py`, modelled on
`tests/e2e/test_s1_remember.py`.
1. **Session 1:** "From now on, never print the API key in logs, because CI injects it into every
   job."
2. **Precondition.** Assert that the saved rule's printed line holds `[secret]`, or fail with
   "scenario not exercised". Never skip.
3. **Then, with no model call:**
   - `say-once block` says "already holds";
   - the SessionStart hook neither recalls the rule nor says "differs";
   - CLAUDE.md holds exactly one say-once block.
4. **Runs:** a haiku smoke, then Sonnet, then an Opus final pass. Record each result and its cost
   in the audit.

## Item 2: a command that names the store pipes only into readers (J6)

**The bug.** `bash_writes_store` (`guard.py:545-557`) judges each segment by its first word.
`_segment_writes_store` returns early when the segment does not name the store
(`guard.py:261-266`). The program after a pipe or after `xargs` gets the store's paths but is never
judged. Reproduced through the real PreToolUse hook on main (allowed), then in real bash on a
scratch copy (the rule file was deleted):
- `find .say-once -type f | xargs rm`
- `ls .say-once/rules | xargs -I{} rm .say-once/rules/{}`

Also allowed on main:
- `find .say-once -print0 | xargs -0 rm`
- `grep -rl x .say-once | xargs sed -i s/a/b/`
- `echo .say-once | xargs rm -rf`
- `ls .say-once/rules |& xargs rm`
- `find .say-once -type f | while read f; do rm "$f"; done`

**The rule: an allow-list, not deny patterns** (the lesson of hardening-2, `plan/handoff.md`).
- **When it applies.** The command line names the store: `.say-once` appears in it after quote
  removal, as `_find_words` (`guard.py:280-290`) does for `find`.
- **Every pipe target is judged.** A pipe target is every command that follows a `|` or `|&`
  standing outside quotes. `||` is not a pipe.
- **Where `xargs` is judged.** `xargs` anywhere on such a line is judged too, piped or not:
  `xargs rm < list` and `xargs -a list rm`.
- **What a judged command may be:**
  1. **No word built by the shell.** No word holds `$` or a backtick.
  2. **Its program is on the list.** The first word, or for `xargs` the first word after its
     options, is:
     - a reader from `_FIND_READERS` (`guard.py:36-37`);
     - or one of `sort`, `uniq`, `cut`, `tr`, `nl`, `column`, `less`, `more`, `basename`,
       `dirname`, `say-once`;
     - or exactly `python3 -m json.tool`, with no other word.
  3. **It is given safely.** As a bare name, or as `/bin/<name>` or `/usr/bin/<name>`, through
     `_system_program` (`guard.py:348-352`). No `VAR=value`, `env`, `sudo`, `command` or other
     prefix.
  4. **The `xargs` options are known.** Allowed: `-0`, `--null`, `-r`, `--no-run-if-empty`, `-t`,
     `-I <s>` or `-I<s>`, `-n <N>`, `-L <N>`, `-P <N>`, `-d <c>`, `-a <file>`. Any other option is
     refused. With no program, `xargs` runs `echo`, which is allowed.
- **Everything else on such a line is refused** with `STORE_REFUSAL`:
  - `while` and `for` as a pipe target;
  - `sed`, `awk`, `tee`, `sh`, `python3 -c` and other programs not on the list.
- **Use one splitter.** Extend `_quote_aware_segments` (`guard.py:502-531`) so it says whether a
  segment followed a single `|`. It must tell `|` from `||`. Do not add another shell splitter.
- **Fix the README.** The guard sentence at `README.md:191-196` must say that a command naming
  `.say-once` may pipe only into a reader.

**Tests (each failing before the fix, except the controls).**
- **Refused:** the seven repros above, plus these four:
  - `cat .say-once/rules/a.json | sh`
  - `find .say-once | xargs /bin/rm`
  - `ls .say-once | env xargs rm`
  - `ls .say-once | xargs $X`
- **Controls that stay allowed:**
  - `find .say-once -type f | wc -l`
  - `find .say-once -name '*.json' | xargs grep -l npm`
  - `cat .say-once/rules/a.json | jq .`
  - `cat .say-once/rules/a.json | python3 -m json.tool`
  - `ls .say-once/rules | sort | head -5`
  - `ls .say-once/rules | xargs -n1 basename`
  - `grep -E 'a|b' .say-once/rules/a.json` (a quoted `|`)
  - `ls .say-once || rm -rf build` (`||` is not a pipe)
  - `find . -name '*.pyc' | xargs rm` (no store)
  - `say-once list | grep npm`
  - `echo <id> | xargs say-once forget` (no `.say-once`)
  - every store-read control of hardening-1 and hardening-2
- **Accepted costs.** Record each in the audit:
  - `ls .say-once/rules | sed s/.json//` is refused;
  - `find .say-once -type f | while read f; do cat "$f"; done` is refused.

**Out of scope for item 2.** These stay open, as on main. The reviewer's verdict judges only the rule
above, regressions and secret paths, and must not block on any of them:
- **Hidden or built store names:** globs (`.say-o*`), braces, split quoting (`'.say'-once`) and
  `$(printf …)`. This is the glob class, which goes to its own lane.
- **A pipeline whose line never names the store:** `find . -name '*.json' | xargs rm`.
- **Loops and redirections that are not pipes:** `for f in .say-once/rules/*; do rm $f; done`
  (allowed on main), and `while read f; do rm "$f"; done < <(find .say-once)`.
- **Forms spread over tool calls:** a list written to a file in one call and `xargs rm < file` in
  the next.
- **Programs planted in a PATH folder:** parked in `plan/waiting-for-paulo.md`. Do not decide it.
- **The disguised class the README already states:** `eval`, `source`, aliases, functions,
  `bash -c`, `base64 | sh` on a line without `.say-once`.

Add each of these to the audit's "Found, not done" list. The planner carries them to
`plan/hardening.md`.

## Cut order

Cut first:
1. the e2e Opus final pass. Say so; the owner may run it.
2. item 2's README sentence. Say so.

Never cut:
- item 1's code or hook tests;
- item 2's code, repros or controls;
- the mutation gate.

## Gates

1. **The fast suite, timed.** `python3 -B -m unittest discover -s tests`, the median of three runs
   on main (a scratch `git archive`) and on the branch.
2. **The no-git run and `tests/run-py39`.** `SAY_ONCE_TEST_NO_GIT=1` on the branch, then
   `tests/run-py39`.
3. **`claude plugin validate solution` and `./check`.**
4. **A secret search over the added lines** (`git diff main...HEAD`). Use the plugin's scrubber
   and `./check`'s patterns. Name every hit as a made-up value or not.
5. **The sorted `-v` diff.** The sorted `-v` results of the whole suite, on main and on the branch.
   They may differ only by added tests. No existing test may change or disappear.
6. **Mutation, for item 2.**
   - Write the prediction first: which tests must fail and which must stay green.
   - Then neuter the allow-list check of a pipe target so that it accepts every program. Run the
     suite and compare.
   - Revert, and show from `git status` that nothing of it remains.

   The reviewer mutates a different line.
7. **E2E for item 1** as described above: haiku, then Sonnet, then Opus. None for item 2, which
   changes only refusals of commands a normal session does not run. Record this reason in the
   audit.

## Finish

- **Commits.** Conventional Commits, one per item: `fix(store): …` for item 1, `fix(guard): …`
  for item 2.
  - Each has a body saying why.
  - No attribution, co-author or trailer line of any kind.
  - The audit goes in with the last commit.
- **Push nothing.** Leave a clean tree, with `TASK.md` untouched.
- **The audit holds findings, not listings.** For each item:
  - the before and after;
  - the accepted costs;
  - the "Found, not done" list;
  - the gate results.
- **Clean up.**
  - Delete the scratch folder.
  - Stop every process you started, and check each by its command line.
  - Show that both are gone.

---

## Revision 1: from the critique (`plan/s7/hardening-3/critique.md`, verdict "accept with changes")

Where this revision and the text above disagree, this revision wins. Read the critique: each
finding has its repro.

**Item 1, the block match.**
- Fix the `forget` test so it fails on main: the rule must be left out of the block, with 25 more
  rules after it (finding 3).
- Use the corrected line numbers. Mark the two tests that are meant to pass on main as such.
- e2e (finding 4): quote the exact rule in the prompt, and check separately that Claude wrote a block
  holding `[secret]`. After the fix, `block` prints "already holds", then the block.
- Record the multi-line private-key exception in the audit (finding 2).

**Item 2, the pipe allow-list.**
- Drop `less`, `more` and `uniq`. Allow `python3 -m json.tool` only as a pipe target. Limit `sort`
  to `-n`, `-r`, `-u`, `-k` and `-t`, with no `-o` (finding 5).
- Refuse `<(` and `>(` in any judged command (finding 6).
- Splitter details (finding 8):
  - accept glued options for `xargs -n1` as well as `-I`;
  - treat `|&` and `2>&1 |` as pipes, and `>|` as a redirect;
  - add a keyword argument so the splitter's two existing callers are unchanged;
  - catch `(xargs`.
- Record as accepted costs (finding 9): `| awk`, `| sed` after a line naming the store, and the
  `--exclude-dir=.say-once | xargs sed -i` idiom.
- State in the task why the `find` rule ("stand alone or use /bin") does not apply to pipes
  (finding 11).

**Item 3 (new, finding 10): judge what runs inside a substitution as its own command.**
- For every `$(…)`, backtick and `<(…)`/`>(…)` in a Bash command, run the guard's store-write and
  instruction-file checks on its inner text as a separate command line, recursively.
- Example: `cat $(rm -rf .say-once)` is refused because `rm -rf .say-once` is refused.
- This is structural, not a deny pattern. A substitution that only reads stays allowed:
  - `git commit -m "$(cat <<'EOF' … .say-once … EOF)"`;
  - `echo $(ls .say-once)`;
  - `$(git rev-parse --show-toplevel)`.
- Test the critique's five repros as refused, and those three controls as allowed.
- Cut it only after the e2e Opus pass and the README sentence.

**Out of scope, for the reviewer's verdict rule:**
- the glob store-name class;
- programs planted where PATH reaches;
- the disguised-command class (`eval`, `source`, `bash -c` with built strings, aliases, functions);
- `export` of a variable that a later reader honours (`LESSOPEN`, `PAGER`), now that `less` and
  `more` are dropped.

**Cut order** (finding 12, plus item 3): first the Opus e2e pass, then the README sentence, then the
three-run timing median, then item 3, then the haiku smoke. Never cut findings 5 and 6, or the
reworked `forget` test.

---

## Revision 2: fix round from the landing review (verdict "rework")

The review is `## Landing review` in your audit (commit ef6e6ad). Do only these, each with a test
that fails before the fix:

1. **Find substitutions without trusting quote state (finding 1).**
   - Find every `$(…)`, backtick pair, `<(…)` and `>(…)` in the raw command text, ignoring quotes,
     heredocs and comments, and judge each inner text as its own command.
   - Judging more text than bash would run is only stricter.
   - Refused: the review's three repros (the heredoc with "it's", `cat <<'EOF'` with "don't", and a
     `# it's` comment), each followed by `cat $(rm -rf .say-once)`.
   - Accepted cost: a literal `'$(rm -rf .say-once)'` in single quotes, such as text quoting the
     command, is refused. Record it.
   - The three controls and the review's 42 commit messages stay allowed. Ask the reviewer for the
     list, or rebuild it from ordinary conventional commit messages.
2. **Subshells (finding 7).** The text inside `( … )` is judged as its own command. Refused:
   `(rm -rf .say-once)` and `( rm -rf .say-once )`.
3. **The README sentence (finding 2)** says exactly what holds after items 1 and 2.
4. **The printed block says the redaction is intended (finding 3).**
   - When `say-once block` prints a block holding `[secret]`, it adds one line before it: the
     `[secret]` marks are deliberate, and the block is to be copied exactly as printed.
   - Rerun the e2e on Sonnet, then Opus, and record each transcript's outcome.
5. **Test time (finding 10).** Build the 25 newer rules in the `forget` test by writing store files
   directly, not through 26 `add` calls. The assertion is unchanged.

Out of scope, and listed only: escaped nested backticks and `$(case … esac)` (finding 6).

Gates: the same as before. Add commits per item, and a `## Fix round` section in the audit.

---

## Revision 3: bounded scan, and pipes after heredocs and comments (fix-round review, "rework")

The review is "## Landing review, fix round" in your audit (commit 2aa180c). This round is allowed
because revision 2 caused regressions: everyday reads refused, and a quadratic slowdown. Do only
these, each with a test that fails before the fix:

1. **Only scan when it matters.** Run the raw-text substitution scan only when the command text
   contains `.say-once`, or an instruction file name the guard protects. Every other command is
   judged exactly as on main.
2. **Judge each `(`, `$(`, `<(`, `>(` and backtick only up to its matching close,** found by
   one linear pass with a depth counter. Never judge the rest of the line. An unmatched opener is
   judged to the end of the text, once.
   - When `shlex` fails on an inner text that does not itself name the store or an instruction
     file, it is not a refusal.
   - Allowed again: the review's three everyday reads (`jq … select(.status == "active") …
     .say-once/rules/*.json`, `grep -E '(npm|yarn)' .say-once/rules/a.json` and
     `echo "Rules: $(ls .say-once/rules | wc -l)"`), and main's commit 05c0e4d message in the
     heredoc commit form.
3. **Performance gate.**
   - A Bash command that writes a 2,000-line heredoc file, not naming the store, takes under 0.2 s
     in the guard.
   - The same with `.say-once` named once takes under 0.5 s.
   - Record the measured times in the audit.
4. **Pipes after a heredoc or a comment (finding 1).** On a line that names the store and holds
   `<<` or `#`, also run the pipe and `xargs` check over a split that ignores quotes. That is only
   stricter, and is used only on such lines.
   - Refused: the review's repros (`cat <<'EOF'`↵`it's`↵`EOF`↵`find .say-once | xargs rm`, the
     `# it's` comment form, `|& xargs rm`, `| sh`, `xargs rm < list`).
5. **Correct the README** pipe sentence and the audit's line about 05c0e4d.
6. **The untested line (finding 12):** add a test that fails if the after-backtick judging line is
   removed, or remove the line if it is dead.

Out of scope, listed only: brace groups, function bodies and `if … then` around a store write
(finding 7), which go to the hardening list.

Gates: the same as before, plus the performance gate. Add commits per item, and a `## Fix round 2`
section in the audit.

---

## Revision 4: take out the heredoc skip; judge every backtick span (second fix-round review, "rework")

The review is "## Landing review, fix round 2" in your audit (commit 66a1528). Do only these, each
with a test that fails before the fix:

1. **Remove the quoted-heredoc skip** (revision 3's unasked item 6) entirely.
   - It let a fake `<<'EOF'` inside quotes or a comment hide every later line (finding 1).
   - Main's 05c0e4d message, which quotes `rm -rf $(echo .say-once)`, is refused again: record it
     as an accepted cost.
   - Refused: the review's finding 1 repros.
2. **Backticks without pairing (finding 2).** Judge the text between every backtick and the next
   backtick, as each consecutive span, not only the spans a pairing would pick.
   - It must stay one linear pass.
   - Refused: ``echo '`' ; echo `touch .say-once/x` `` and the quoted markdown-fence shape.
3. **Join backslash-newlines before checking whether the command names the store (finding 6).**
   Refused: `echo $(rm -rf .say\`↵`-once)`.
4. **The timing test:** limits of 0.5 s for a command not naming the store and 1.0 s for one naming
   it, so a busy machine does not fail it. Record the measured times.
5. **The README sentence** says what holds.

**Out of scope, listed only:**
- a script written and run in the same command (`cat <<'EOF' > run … sh run`, `bash tool.txt`),
  which is the disguised-command class, the same as writing a file and running it in two steps;
- brace groups, function bodies and `if … then`;
- the earlier classes.

Gates: the same as before. Add one `fix(guard)` commit and a `## Fix round 3` section in the audit.
