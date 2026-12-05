Verdict: accept with changes

Critic: a fresh context that did not write TASK.md, on Opus 5.5 (claude-opus-5-5), on main at
8d2061b. I read the code and the plan records read-only. I ran every claim on throwaway copies
(`git archive 8d2061b`) under the scratchpad (`hardening-3-critic/`, now deleted): one copy left as
main, and one where I prototyped both items as the task specifies them. On the prototype the whole
suite passed: 628 tests, OK. So no existing test has to change. Nothing in the repo changed except
this file.

Both bugs are real on main, and the pick is right. Item 1's fix is safe, but one of its tests does
not fail before the fix. Item 2 is a real allow-list, but four of its listed programs can write,
and process substitution gets past its rule 1. All the changes are small.

## Findings

1. **Both bugs reproduce on main.**
   - **Item 1.** I added "Never print the API key in logs" (why "CI injects it into every job") and
     "Keep the password out of the repo, use vault" (why "Audit found one last year").
     - Each printed block reads "(why: [secret] ...".
     - The PreToolUse hook allowed a Write of that block to CLAUDE.md, and I wrote it.
     - After that, `block` still said "Replace the say-once block", and SessionStart both
       recalled the rule and said "differs from the store".
   - **Item 2.** Through the real PreToolUse hook on main, `find .say-once -type f | xargs rm` is
     allowed. Through `guard.bash_writes_store`, all eleven of the task's repros are allowed. In
     real bash, `find .say-once -type f | xargs rm` and
     `ls .say-once/rules | xargs -I{} rm .say-once/rules/{}` both emptied the rules folder.

2. **Item 1's fix is safe. It cannot hide a difference that matters, and it keeps the secret out
   of CLAUDE.md.**
   - **Prototype.** `block_matches` accepts `_norm(disk)` equal to the raw render or to its scrub
     (`load_env_values`, then `output_env_values`). `in_block_on_disk` accepts the raw line or the
     line scrubbed alone. About 15 lines in `store.py`.
   - **With the printed block on disk:** `block` says "CLAUDE.md already holds this block; nothing
     to apply.", and SessionStart recalls nothing and does not say "differs". This held for both
     rules.
   - **Hand edits still mismatch.** On the prototype, each of these still got "Replace", and the
     affected rule was still recalled:
     - a block with the password rule's line removed;
     - "in logs" changed by hand to "in [secret]";
     - the reason changed to "[secret] reads".

     The match is equality with a function of the store alone. So a disk block can only match if
     it holds exactly what the plugin printed. A hand edit cannot hide behind `[secret]`, because
     the printed form has `[secret]` only where the scrubber put it.
   - **The secret stays out.** The fix writes nothing. It only changes when an existing block
     counts as current. The raw form is still accepted, as on main. Callers at tidy, expire and
     forget can only print the block report more often, never less.
   - **Scrub-alone equals scrub-in-block for every rule `add` can store.** `_PROSE`'s `between`
     excludes `\n`, and the other passes stop at whitespace. One exception: the private-key token
     (`secrets.py:20-21`, `[\s\S]*?` up to END or `\Z`) spans lines. A hand-edited rule file
     holding "-----BEGIN RSA PRIVATE KEY-----" scrubs, inside a block, to a block missing every
     later line. `add` cannot store that: the field is saved as "Never paste [secret]". And the
     SessionStart rescan cleans hand-edited files. Not blocking. The pin test should use the two
     task rules, not claim the equality in general.
   - **The rest of the suite** passed with only the item 1 prototype too: 628, OK.

3. **Item 1: the `forget` test does not fail before the fix.**
   - `cmd_forget` prints the report when `was_shown or in_block_on_disk` (`remember.py:390`). A
     rule in the newest 25 is always `was_shown`, so on main `forget <id>` already prints the
     report. I checked this on main.
   - Change: make the rule left out of the block. Apply the printed block, then add 25 more rules,
     then `forget` the first. On main that printed no block report. On the prototype it did.
   - **Line drift, so the executor is not misled:**
     - `_block_report` runs to `remember.py:167`, not 166, and the fix must touch 167. Write the
       boundary as 141-167.
     - `test_recall_then_block_on_disk` is at `test_hooks.py:31`.
     - The README guard sentence runs from `README.md:191` to 197.
   - **Say the two non-failing tests are exempt.** The heading says "each failing before the
     fix", but the hand-edit control passes on main by design. The scrub-alone test only fails
     because the function does not exist yet.

4. **Item 1's e2e: it proves Claude writes the redacted form, but it can be defeated by
   punctuation.**
   - **What `say-once block` prints after the fix:** "CLAUDE.md already holds this block; nothing
     to apply.", then the block with `[secret]`. The e2e proves something the hook tests cannot: a
     real Claude applies the printed block, the guard lets it, and the plugin then calls it
     current.
   - **A trailing period ends the scenario.** `_PROSE`'s gap excludes `.`. On main,
     `--text "Never print the API key in logs."` prints "(why: CI injects ..." with no redaction.
     Claude often ends a rule with a period, so the precondition may fail on a good build.
   - **Change:**
     - Quote the exact rule in the prompt, and keep the precondition.
     - Add a second precondition with its own message: CLAUDE.md holds a say-once block containing
       `[secret]`. Otherwise "Claude did not apply the block" reads like a plugin failure.

5. **Item 2's allow-list holds four programs that write, so as written it is not an allow-list
   of readers.** Each was tested in real bash on a scratch store, and each is allowed by a
   prototype of the rule exactly as the task states it.
   - **`sort -o`:** `ls .say-once/rules | sort -o .say-once/rules/a.json` overwrote a.json.
     `sort` also has `--output`, `-T`/`--temporary-directory` (writes temp files there) and
     `--compress-program=PROG` (runs PROG).
   - **`uniq` with a second operand:** `find .say-once -name '*.json' | sort | xargs -n2 uniq`
     overwrote b.json with a.json. Under `xargs` the operands are added at run time, so no word
     check can see them.
   - **`python3 -m json.tool` under `xargs`:** `... | xargs python3 -m json.tool` ran
     `json.tool a.json b.json`, which overwrote b.json. "With no other word" checks the words
     written, not the ones `xargs` appends.
   - **`less`:** `export LESSOPEN="|rm -f .say-once/rules/a.json; cat %s"; find .say-once -type f
     | xargs less` deleted the file. `export` is not a prefix of the judged command, so rule 3
     does not catch it. Paging has no use in Claude's Bash tool.
   - **Change:**
     - Drop `less`, `more` and `uniq`.
     - Allow `python3 -m json.tool` only as a pipe target, never under `xargs`.
     - Allow `sort` only with options from a short list: `-n -r -u -f -h -V -z -k <x> -t <c>`,
       glued forms included.
     - Add each of these as a refused test.
     - I found no write or exec option in the other programs on the list: `_FIND_READERS`, `cut`,
       `tr`, `nl`, `column`, `basename` and `dirname`.

6. **Process substitution gets past rule 1.** Rule 1 bans `$` and backticks, but `<(` and `>(`
   run a command too.
   - `ls .say-once | grep x <(rm -rf .say-once)` deleted the store in real bash.
   - It is allowed on main, and by the prototype, through the real hook. The same goes for
     `ls .say-once | cat <(rm -rf .say-once)` and `ls .say-once | wc -l >(rm -rf .say-once)`.
   - Change: in rule 1, refuse a judged command that holds `<(` or `>(` outside quotes, and test
     it.

7. **The other bypasses asked about are closed by the rule.** These are refused on the prototype
   and allowed on main:
   - `cat ... | tee .say-once/rules/b.json`;
   - `cat .say-once/rules/a.json | sh`;
   - `xargs -I% sh -c 'rm %'`;
   - `ls .say-once/rules | parallel rm` (not on the list; not installed here);
   - `| while read f; do rm "$f"; done`;
   - `|& xargs rm` and `2>&1 | xargs rm`;
   - `| (xargs rm)` and `| { read f; rm ...; }`;
   - `| cat $(rm -rf .say-once)` and `` | grep `rm -rf .say-once` ``;
   - `xargs rm < <(find .say-once -type f)` and `xargs -a <(find .say-once -type f) rm`;
   - `xargs -i`, `--replace`, `-E`, `-s`, `-x`, `-p`, `-o` and `--`.

   `while read ...; done < <(find .say-once)` stays allowed. The task names it out of scope.

8. **The spec has gaps that an executor will fill differently.**
   - **Glued `xargs` options.** The control `xargs -n1 basename` needs `-n1`, but the spec names
     only `-I<s>` as glued. State the glued forms of `-n`, `-L`, `-P`, `-d` and `-a`. Long forms
     such as `--max-args=1` are then refused: an accepted cost.
   - **`|&` and the splitter.** `_quote_aware_segments` splits on `|` and `&` one character at a
     time. So `|&` gives an empty segment, and the real target follows a `&`. `2>&1 |` also splits
     inside the redirect. Say that `|&` counts as one pipe. Say also that `>|` is a redirect, not a
     pipe: today `ls .say-once >| out` would be refused.
   - **Keep the splitter's callers unchanged.** It has two callers (`guard.py:538` and `550`).
     Ask for a keyword argument, not a new return type.
   - **"`xargs` anywhere"** must mean any word whose basename is `xargs`, including `(xargs`.
     The not-piped `(xargs rm < list)` is otherwise missed.

9. **False positives: the ordinary reads asked about all stay allowed, but two everyday idioms
   are refused and should be named as costs.**
   - **Allowed on the prototype:**
     - `ls .say-once | wc -l`, `cat .say-once/rules/*.json | jq .`, `git log -- .say-once | head`,
       `grep -r x .say-once | sort`;
     - every control the task lists;
     - `git diff -- .say-once | cat`, `du -sh .say-once | cut -f1`,
       `grep -rn npm .say-once/rules | cut -d: -f1 | sort -u`,
       `find .say-once -type f | xargs -r cat | jq -s length`.
   - **Refused, besides the task's two costs:**
     - `git status --short .say-once | awk '{print $2}'`;
     - a line that names the store only in passing:
       `git commit -m 'track .say-once' && git log --oneline | sed -n 1p`;
     - the exclusion idiom: `grep -rl foo . --exclude-dir=.say-once | xargs sed -i s/foo/bar/` and
       `git status --porcelain | grep -v .say-once | cut -c4- | xargs git add`.
   - **The exclusion idiom has a bad side effect.** Told "rules change only through say-once",
     Claude may drop the exclusion. `grep -rl foo . | xargs sed -i s/foo/bar/` is allowed (the
     line no longer names the store), and it rewrites rule files that match.
   - Change: record all of these as accepted costs in the audit, with that side effect, so the
     reviewer can judge them.

10. **The out-of-scope list is mostly fair, but it leaves out the substitution class, and mislabels
    one form.**
    - **Missing.** A command substitution anywhere outside a judged command, on a line that names
      the store, runs a writer. Allowed on main:
      - `cat $(rm -rf .say-once)`;
      - ``echo `rm -rf .say-once` ``;
      - `ls .say-once $(rm -rf .say-once) | wc -l` (the producer is never judged);
      - `cat .say-once/rules/a.json > >(sh)`.

      These are not pipes and not the glob class. Name them, or a reviewer will raise them as
      item 2 defects.
    - **Also missing:** an environment change made earlier on the same line, such as `export`
      of PATH or LESSOPEN. Name it with the PATH entry.
    - **Mislabelled.** Split quoting is caught when it appears on a pipe line. The trigger looks
      after quote removal, so `ls '.say'-once | xargs rm` is refused on the prototype and allowed
      on main. Say that it is open only outside pipes.

11. **Nothing weakens the secret guard. No recorded decision is reversed, and nothing waiting for
    Paulo is decided.**
    - Item 2 only adds refusals. Item 1 changes no scrub and no guard check.
    - The decision "the block text stays as it is" (hardening-2 revision 1) and the `block_said`
      digest are kept.
    - **The PATH question** (`plan/waiting-for-paulo.md`, "Readers of the rule store found through
      PATH") is not decided. Allowing bare names keeps today's default, option (b).
    - **The `find` decision** in `plan/slices.md` ("A store `find` that runs a program must stand
      alone, or name the program by `/bin` or `/usr/bin` path") is not applied to pipes, and a
      pipe never stands alone. That is not a reversal: the decision covers `find`, and a plain
      `cat .say-once/x` after a PATH change is just as open on main. Say this in the task, so the
      reviewer does not read it as an inconsistency.

12. **Time: about 5 hours as written; the changes add about 20 minutes.**
    - **The estimate.** The prototypes took about 15 lines for item 1 and about 70 for item 2.
      - item 1 with its hook tests: about 1.25 h;
      - the e2e, three runs: about 0.75 h;
      - item 2 with its tests: about 2 h;
      - the gates, with the timed medians, the py39 run, the sorted `-v` diff and the mutation:
        about 1 h.
    - **Cut order:**
      1. the Opus e2e pass;
      2. the README sentence;
      3. the three-run timing median: one run on each side, said in the audit;
      4. the e2e haiku smoke, keeping Sonnet.
    - **Never cut:**
      - the changes of findings 5 and 6, which close live store writes;
      - the `forget` test rework.

Model: Opus 5.5 (claude-opus-5-5).
