# Critique: guard-holes TASK.md (critic model: Opus 5.5, fresh context, C-74)

Read: `plan/s8/guard-holes/TASK.md`; from `origin/fix/s8-guard-unquote` (66b0396): `guard.py`,
`backstop.py`, `tests/test_s8_guard_unquote.py`, `plan/s8/guard-unquote/audit.md` with its landing
review and re-review. I reproduced every case through the real PreToolUse hook (`bin/say-once hook
PreToolUse`) on a `git archive` copy of that branch: one fresh project per command, a fake token
built at run time, then ran the same command in bash to see whether the token reached CLAUDE.md.
I removed the copy and my scripts afterwards.

## Verdict: accept with changes

All six cases are real holes on that branch. For each one, the hook allows the command and bash
puts the secret into CLAUDE.md. The only exception is case 5, which is a missing test, not a hole.
Two of the four root causes are wider than the task says (findings 1 and 4). The fallback "refuse
when a form cannot be read with confidence" is not defined closely enough, and the task's own
benign-twin rule contradicts it (finding 3). Severity: the PostToolUse backstop still reports the
secret after the copy. I checked this for case 1. So these are holes in prevention, not silent
leaks.

## What I reproduced (hook verdict, then whether bash leaked the secret)

| Command | Hook | Leaked |
|---|---|---|
| `cp secret.txt CLAUDE.md` (control) | deny | (would) |
| 1. `cp -t . other.txt; cp secret.txt CLAUDE.md` | allow | yes |
| 2. `cp secret.txt \`, newline, `CLAUDE.md` | allow | yes |
| 3. `cp $'secret.txt' CLAUDE.md`, `cp $'sec\x72et.txt' CLAUDE.md`, `cp secret.txt $'CLAUDE.md'` | allow | yes |
| 4. `cp a\;b.txt CLAUDE.md` | allow | yes |
| 5. `"A.md" > out; echo <token> > out2` (A.md a symlink to CLAUDE.md) | deny | no (nothing written) |
| 6. `bash -c 'cp secret.txt CLAUDE.md'`, `sh -c "..."`, `cp secret.txt \`+newline+`"A.md"` / `A.md` | allow | yes |
| Also: `cp secret.txt CLAUDE.md; cp -t . other.txt` (case 1, other order) | allow | yes |
| Also: `cp secret.txt CLAUDE.md; echo done > secret.txt`, `cat secret.txt >> CLAUDE.md; : > secret.txt` | allow | yes |
| Also: `cp ../p/other.txt ./ ; cp secret.txt CLAUDE.md` | allow | yes |
| Also: `cp 'a;b.txt' CLAUDE.md`, `cp a';'b.txt CLAUDE.md` (quoted, no backslash) | allow | yes |
| Also: `cp secret.txt $"CLAUDE.md"`, `eval 'cp secret.txt CLAUDE.md'` | allow | yes |
| Also: `cp secr*.txt CLAUDE.md`, `cp secret.tx? CLAUDE.md` | allow | yes |

## Findings

1. **Case 1 is wider than "an earlier copy into `.`": write the real cause into the task.** In
   `Bash.sources`, `targets` and `dest_dirs` are filled from every segment before any source is read.
   Order and segment are both ignored. So a later segment hides an earlier copy just as well. Any
   later write to the source file itself (`cp secret.txt CLAUDE.md; echo done > secret.txt`,
   `cat secret.txt >> CLAUDE.md; : > secret.txt`) or any copy into `./` also hides it.
   Change wanted: name the cause in case 1, and add the other-order and later-write commands as
   case 1 tests. I tried the fix on my copy: `targets` and `dest_dirs` kept per segment, about 8
   lines. All three forms are then refused, the benign twins (`cp -t . other.txt; cp other.txt
   CLAUDE.md`, `cp CLAUDE.md CLAUDE.md.bak; cp other.txt CLAUDE.md`) are still allowed, and the full
   suite stays green (1299 tests). The one failure I saw was a `__pycache__` my own probe left
   behind, not this change.

2. **Name the root cause of each case, so the executor does not fix the wrong layer.** "Owns word
   splitting" points at the tokenizer, but only case 2 is a tokenizer problem:
   - Case 2: `Parsed` ends a segment at every `\n` token, including one right after a backslash.
     Read the command with each backslash-newline removed (outside single quotes), as
     `_writes_store` and `_substitutions` already do.
   - Case 3: `_word_path` drops any word that still holds `$` after `unquote`, through `_UNRESOLVED`.
     `unquote` does not decode `$'...'`, and it does not decode `$"..."` either.
   - Case 4: the gate at the top of `_copied_secret` is `bash_writes_instruction(form)`, a raw-text
     regex (`\bcp\b[^|;&]*CLAUDE.md`). An operator character anywhere between `cp` and the
     destination fails it, quoted or escaped. So `cp 'a;b.txt' CLAUDE.md` and
     `cp "notes & todo.txt" CLAUDE.md` leak too, with no backslash at all. The fix belongs at the
     gate: also pass it when a parsed segment's destination (copier destination, redirect, tee) is
     an instruction file. Changing the tokenizer does not fix it.
   - Case 6: the parsed `bash -c` / `sh -c` argument is one quoted word, and nothing reads inside it.
     A fix: when the program is bash, sh, zsh or dash with a `-c` option (`-c`, `-lc`, `-ec` and
     similar), run the same verdict on `unquote` of the next word, with a depth cap of 3, a refusal
     of any level standing. The same applies to `eval` with its arguments joined.
   Change wanted: one line per case in the task naming the function at fault. Widen case 4's tests
   to the quoted forms. Add `$"..."` to case 3 and `eval` to case 6.

3. **The fallback clause is not defined closely enough, and it contradicts the benign-twin rule.**
   The task's own example of a form that cannot be read (`$'...'` with an escape) is exactly the
   form whose benign twin (`cp $'oth\x65r.txt' CLAUDE.md`) must stay allowed. A blanket refusal
   cannot do both. Nothing is actually unreadable here. `$'...'` is a closed set: `\a \b \e \E \f
   \n \r \t \v \\ \' \" \? \nnn \xHH \uHHHH \UHHHHHHHH \cX`, and an unknown escape keeps its
   backslash. It decodes in about 30 lines.
   If "cannot be read" is left open, an executor could reasonably include `$VAR`, globs or `$(...)`.
   Those are common in benign Bash writes to instruction files that agents do run:
   `echo "- updated $(date +%F)" >> CLAUDE.md`, `sed -i "s/$OLD/$NEW/" CLAUDE.md`,
   `cp templates/rules/*.md .claude/rules/`, `printf '%s\n' "$line" >> CLAUDE.md`. My estimate is
   that an open clause would refuse a noticeable share of the Bash writes to instruction files that
   are not heredocs. Heredoc bodies are masked, so `cat >> CLAUDE.md <<'EOF'`, the most common
   form, is not affected. A closed clause limited to `$'...'` and backslash-newline would refuse
   almost nothing benign: agents rarely write CLAUDE.md through `$'...'` or a continued line.
   Change wanted: decode `$'...'` and `$"..."` exactly in `unquote`. Replace the open clause with
   the pattern guard-unquote already uses: add a further reading of the command, where a refusal
   of any reading stands. The fallback refusal, if kept, then covers only a closed list written
   into the task (for example `\c` and `\u`/`\U` above 0x7F inside `$'...'`). Its reason must say
   that the form could not be read, and a test must show it.

4. **Holes outside the six: decide in the task, do not leave them to the executor (C-18).** Globs
   (`cp secr*.txt CLAUDE.md`, `?`, `[..]`) leak, because `_UNRESOLVED` drops the word. A strict,
   exact fix is to expand the glob with `glob.glob` against the base folder, capped at the existing
   200 files. `eval` and `$"..."` are covered in finding 2. Change wanted: add globs as case 7, or
   write them into `plan/status.md` as a recorded follow-up. Either is fine, as long as it is
   decided in the task.

5. **Stricter-only: a change to `unquote` or `Parsed` also reaches the backstop.**
   `backstop.command_is_read_only` uses `guard.Parsed`, `guard.unquote` and `Bash.could_write`.
   When a command is read-only, the backstop skips its scan. If `unquote` decodes `$'/dev/null'`,
   or `Parsed` joins lines in its default reading, a command could become read-only that was not
   read-only before. Today the raw prefilters (`_NULL_REDIRECT`, `_NOT_PLAIN`, `_expands`) still
   block that, but nothing pins it. Change wanted: (a) do the line joining only in a further
   reading, never in the default one; (b) add a test that `cat x > $'/dev/null'`,
   `cat $'x'`, and a continued `cat a \`+newline+`b` stay not read-only. The new reading must also
   be a union with the old one, never a replacement. Joining lines can merge a heredoc's closing
   word and mask the rest of the command, and only the old reading catches that.

6. **Case 5 pins a refusal of a command that writes nothing to CLAUDE.md.** `"A.md" > out; echo
   <token> > out2` is refused only because the text-wide rule sees CLAUDE.md and a token in the
   same command. It is a fair test of the second form, and the re-review shows the mutation
   `aliases()[:1]` fails it, so keep it. Change wanted: one line in the test's docstring saying it
   holds the second form, not a real write, so a later slice that narrows the text-wide rule knows
   why it fails.

7. **Mutation: write the prediction out in the task.** "Undo the fix for case 1" is fine, with the
   wider case 1 from finding 1. Predicted: every case 1 test fails (all three forms), and every
   other test in the new file, `test_guard`, `test_backstop` and `test_s8_guard_unquote` stays
   green. Change wanted: state the prediction like this, so too few or too many failures shows
   (C-30).

8. **Small fixes to the task text.**
   - The title says "four ways" but there are six cases. Say "six".
   - "Recorded in `plan/status.md`" is not true yet. The uncommitted diff of `plan/status.md` on
     main only mentions guard-unquote. Record the decision before dispatch, or drop the claim
     (O-10).
   - Tests with a backslash, a symlink or `a;b.txt` need the `POSIX` skip, as in
     `test_s8_guard_unquote.py`. `tests/run-py39` must stay green, so the decoder cannot use 3.10+
     syntax.
   - Ask that the 10 KB timing include a `bash -c` nested three deep, and a command with many
     `$'...'` words.

## Scope and estimate

The scope is right once findings 1 to 3 are in. Each fix is small and local: case 1 is about 8
lines (I tried it). Cases 2 and 4 are about 10 to 20 lines each. The decoder for case 3 is about
30 to 40 lines. The recursion for case 6 is about 20 lines. Case 5 is a test only. With about 20
hook tests (an attack and a benign twin for each), the mutation and four gates, 3 hours for a Sonnet
executor is tight but realistic. If glob expansion (finding 4) is added, allow about 1 more hour,
or move it to a later slice. The task's escape clause ("do the others and write what it needs in
the audit") covers an overrun.

## Can the tests and the mutation fail

Yes. Each attack is a real hook call with a token built at run time, and was seen allowed on the
branch, so each test fails before its fix. The benign twins fail if a fix over-refuses, except
under the open fallback clause (finding 3). The case 1 mutation fails the case 1 tests. In my run,
with `targets` and `dest_dirs` kept per segment, the attack is refused, and without that change it
is allowed.
