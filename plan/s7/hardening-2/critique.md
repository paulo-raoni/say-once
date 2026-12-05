Verdict: accept with changes

Critic: a fresh context that did not write TASK.md, on Opus 5.5 (claude-opus-5-5), on main at
03b86d6. I read the code and the plan records read-only. I ran every claim on a throwaway copy
(`git archive 03b86d6`) under the scratchpad (`hardening-2-critic/`, now deleted). On that copy I
used the hooks and the CLI for real, with a small git project and a data dir, and built a
prototype of items 1-3. With the test swap from item 1, the prototype passed the whole suite: 615
tests, OK. Nothing in the repo was changed except this file.

All five bugs are real on main. The pick is right. But three items need work before dispatch:
- Item 4 names the wrong places. Two places it leaves out are broken, two it names already work,
  and fixing the CLAUDE.md block naively makes the guard refuse it (findings 5 and 6).
- Item 5, done the way the review suggests, lets real passwords through (finding 7).
- Item 2's "path cannot be known" clause refuses ordinary commands (finding 3).

## Findings

1. **All five bugs reproduce on main through `guard.on_PreToolUse`, the hooks and the CLI.**
   - **Item 1:** `.[ef]nv`, `.[!x]nv`, `.[[:alpha:]]nv` and `.[]e]nv` in
     `cat <form> >> CLAUDE.md` are allowed, while `.env` is denied.
   - **Item 2:** these are allowed:
     - `find .say-once -{delete,true}`;
     - `find .say-once '-exec' rm {} \;` and `find .say-once "-delete"`;
     - ``find `echo .say-once` -exec rm {} \;`` and `find $(echo .say-once) -exec rm {} \;`;
     - backslash-newline forms: `-ex\<NL>ec rm`, `-de\<NL>lete`, and
       `find .say-once \<NL>-exec rm {} \;`.
   - **Item 2, already refused on main:** `-exec \<NL>rm {} \;` and `-exec rm \<NL>{} \;`.
     The executor should not write a "fails before" test with these.
   - **Item 3:** `python3<<EOF`, `python3 -X dev - <<EOF` and `python3 /dev/stdin <<EOF`, each
     writing `.env` into CLAUDE.md, are allowed.
   - **Item 4:** shown at scope, enforce, failures and the CLAUDE.md block. See finding 5.
   - **Item 5:** `--token TOKEN.` becomes `--token [secret]`, `--pass 3,` becomes
     `--pass [secret]`, and `(--token TOKEN)` becomes `(--token [secret]`.

2. **Item 1: the pattern works, and the test rewrite keeps its purpose. But the pattern is not in
   the worktree, and the swap leaves one form unnamed.**
   - **The pattern works.** I put the critique's pattern after the single-character
     substitution in `names_env_file` (`guard.py:384`), replacing each class with `?`:
     `\[[!^]?\]?(?:\[:[a-z]+:\]|[^\]])*\]`. The results:
     - all four forms are denied;
     - `docs/[a-z]*.md`, `.*v` and `.*[v]` stay allowed.
   - **The globs expand as the test needs.** In bash, with `.env` present: `.*v`, `.*[v]`,
     `.[ef]nv`, `.[!x]nv`, `.[[:alpha:]]nv` and `.[]e]nv` all expand to `.env`.
     `docs/[a-z]*.md` expands to `docs/a.md`. With a `.venv` present too, `.*v` expands to
     `.env .venv`.
   - **Few false positives.** The pattern only runs on commands that write an instruction file.
     I tried ten realistic CLAUDE.md appends with brackets (`[[ -n x ]]`, `*.[jt]s`, `- [ ]`,
     `[x]`, Markdown links, `.[a-z]*rc`, `a[i]`, `.[nN]vmrc`). They give the same verdict on main
     and on the prototype.
   - **The test rewrite keeps its purpose.** Three of the four current forms become refused.
     Swapping two of them for `.*v` and `.*[v]` gives `seen_allowed == 2`, so the test passes.
     Every assertion and the `>= 2` threshold stay. The test still bites (C-27): when I made the
     guard refuse `.*v`, it failed with "0 not greater than or equal to 2". I reverted that.
   - **The tuple is not specified.** "Swap the forms an H2 guard refuses" covers three forms, but
     there are only two replacements.
   - **The worktree cannot read the critique.** `plan/s7/hardening-1/critique.md` is untracked on
     main (`git ls-files` lists only `audit.md`), so a worktree made from 03b86d6 does not have
     it (C-48).

   Change:
   - Inline the pattern and where it goes: after `guard.py:384`, `re.sub(<pattern>, "?", ...)`.
   - State the new tuple exactly: `(".e*", ".*v", ".*[v]", ".[[:alpha:]]nv")`.
   - Test `docs/[a-z]*.md` inside a command that writes CLAUDE.md. Elsewhere the env check never
     runs.

3. **Item 2: a small fix closes every repro. The "path cannot be known" clause refuses ordinary
   commands and should go.**
   - **The substitution forms are a boundary bug, and not only in `find`.**
     `_STORE_IN_TEXT = \.say-once(?:/|\s|['\"]|$)` (`guard.py:26`) does not accept `` ` `` or `)`
     after the name. So ``rm -rf `echo .say-once` `` and `rm -rf $(echo .say-once)` are also
     allowed on main.
   - **The prototype** (about 25 lines in `guard.py`):
     1. Add `` ` `` and `)` to that boundary.
     2. In `_find_only_reads`, remove `\<NL>` before `shlex.split`, and brace-expand each word
        with the existing `_brace_forms`.
     3. Add a `_find_writes(segment)` check in `bash_writes_store`. For a find that names the
        store, it shlex-splits the segment with the lines joined and the braces expanded. It
        refuses when any word is an action and the segment is not read-only.
   - **What the prototype refuses:** every repro in finding 1, plus both `rm` substitution
     forms.
   - **What it allows:**
     - `find .say-once -exec cat {} \;`, `-exec cat {} +`, `-exec jq . {} \;` and
       `-exec grep -l foo {} +`;
     - `find .say-once -exec grep -e '-delete' {} +`, because a word inside an `-exec` is not
       read as an action.
   - **Ordinary commands keep the same verdict as main (allowed):**
     - `find . -name '*.py' -delete` and `find . -name '*.pyc' -exec rm {} +`;
     - `find src -type f -exec sed -i 's/a/b/' {} +` and
       `find . -name '*.json' -exec jq . {} \;`;
     - `find "$(git rev-parse --show-toplevel)" -name '*.orig' -delete` and
       `find $(pwd)/build -type f -delete`;
     - ``find `pwd` -name '*.log' -exec rm {} \;`` and `find "$TMPDIR" -name 'x*' -delete`.
   - **The whole suite passes** with this prototype and item 1: 615 tests, OK.
   - **The clause has false positives.** "When the path cannot be known, refuse any find that has
     a write action" would refuse the `$(git rev-parse ...)`, `$(pwd)` and `` `pwd` `` commands
     above. Claude really runs these. Each would get `STORE_REFUSAL` ("rules change only through
     say-once"), which makes no sense for a `.orig` cleanup.
   - **The clause is not even clear.** Read to cover `$VAR` too, it would also refuse
     `find "$TMPDIR" ... -delete`.
   - **It only catches deliberate obfuscation.** The one case it adds is
     `find $(printf '.say-%s' once) -delete`. The same trick through `rm`
     (`D=$(printf ...); rm -rf $D`) stays open anyway.

   Change:
   - Drop the clause, or limit it to a find whose substitution text contains `say-once`. That is
     already covered by the boundary fix.
   - Fix the boundary in `_STORE_IN_TEXT`, and test the two `rm` substitution forms in the same
     class.
   - Add the four ordinary `find` commands above as allowed controls.
   - Keep the obfuscated `printf` form as a known limit in `plan/hardening.md`.

   Not in scope, and the same on main:
   - `find . -name '*.json' -delete` can delete the store;
   - `find .say-once -type f | xargs rm` is allowed.

   Log both; don't widen item 2.

4. **Item 3: the fix is small, but "the twelve controls" are not written down anywhere.**
   - **The prototype.** I changed the stdin branch of `_ONE_LINER` (`guard.py:74`) to
     `(?:\s+(?:-[XW]\s+\S+|-\S+))*(?:\s+(?:-(?=$|\s)|/dev/stdin\b|/dev/fd/0\b|/proc/self/fd/0\b)|\s*<<)`.
   - **What it matches:** all three repros, and `node /dev/stdin` and
     `python3 -W error::DeprecationWarning - <<EOF`.
   - **What it does not match:**
     - `python3 -X dev x.py <<EOF` and `python3 -X utf8 manage.py <<EOF`;
     - `python3 -m json.tool -` and `python3 -W ignore x.py -`;
     - `python3 x.py <<EOF` and `python3 -m pytest /dev/stdin`.

     The six controls in `H1InterpreterWrites.test_controls_allowed` stay allowed.
   - **Name the value-taking options.** "An option that takes a separate value" must not become a
     general `-\S+ \S+`. That would match `python3 -m json.tool -` and make every `-m` a stdin
     script.
   - **The twelve controls are not written down.** The landing review only says "Twelve controls
     stay allowed". It lists none, and the test has six.

   Change:
   - Name `-X` and `-W` (python), and `-r`/`--require` (node) if wanted.
   - List the twelve controls, or say "the six in `test_controls_allowed` plus the four
     `-X`/`-W`/`-m` controls above".

5. **Item 4 names the wrong places. Two of them already work; three it leaves out are broken.**
   I checked each place on main with the rule "Never print the token", why "CI injects it at
   deploy", and two other rules.

   | Place | Composer | Scrub that redacts | On main |
   |---|---|---|---|
   | `list`, `why`, the overlap list at `add` | `remember.py:121-123` `_describe`, printed with `fields_scrubbed=True` (`remember.py:296,355,365`) | none | already correct: "(why: CI injects it" |
   | Recall at SessionStart | `remember.py:436-446`, answer marked `fields_scrubbed` | none | already correct |
   | Scope's reminder and refusal | `scope.py:449-452` `_body`, then `refusal_line` 455 and `context_line` 460 | `scope._answer` 483-489, through `_scrubbed` 478 | broken: "(why: [secret] rotates it" |
   | Enforce | `enforce.py:551` (`LIFT_REFUSAL`, 67), `558` and `570-571` (`BLOCK_LINE`, 62, via `_block_body`), `562` (the "maybe" context); all use `scope._body` | `enforce._answer` 82-88, through `_scrubbed` 77 | broken: `LIFT_REFUSAL` shows "(why: [secret] injects it" |
   | **Failures, not named** | `failures.py:84` `DENY`, filled at `failures.py:644-648` | `failures._scrubbed` 561-564 | broken: "(why: [secret] provides it" for the password rule |
   | **CLAUDE.md block, not named** | `store.py:313-320` `rule_line`, then `render_block` 330-335 and `remember._block_report` 141-162 (prose on), printed by `add` (`remember.py:299`), `why` (340), `forget` (391), `block` (400) and `tidy.py:378` | `remember._scrub` | broken: "- Never print the token (why: [secret] injects it at deploy; ...)" |
   | **Hook output, not named** | `main.py:136-145` `build_output` | re-scrubs every answer not marked `fields_scrubbed`, with prose on | it would undo any fix made only inside a module |

   - **The trigger is wider than "ends in token, password or api key".** `_PROSE`
     (`secrets.py:167-171`) allows up to 40 characters between the keyword and `(why:`. The
     long keywords are password, passwd, passphrase, passcode, pwd, secret, token and api key.
     These are redacted on main:
     - "Never log the token in CI output (why: CI ...";
     - "Rotate the secret monthly (why: Audit ...";
     - "Use the secret store, never a file (why: Security ...".
   - **Each fix must mark its answer.** It has to scrub each field apart (text, why, name) and
     mark its answer `"fields_scrubbed": True`, or `build_output` scrubs the joined line again.
   - **Marking the answer turns off the prose pass for the whole answer.** So every other value
     in those lines must then be scrubbed on its own, with prose on:
     - the scope (a path, a command prefix or a keyword);
     - `_check_text(rule)`, the forbid code;
     - failures' `hit` and its `way_on` text.

     If these are left out, a secret in a forbid or a scope prints. Today the prose pass on the
     joined line catches it.
   - **This connects to a recorded decision.** `plan/slices.md:14-15` says "Every refusal gives the
     rule and its why". At scope, enforce and failures, the why is broken today.

   Change:
   - Rewrite the item's list as scope, enforce and failures. Keep the recall and `list` tests as
     regression controls.
   - Name `main.build_output` and the per-field scrub of the scope, forbid and hit.
   - Add a mid-text keyword case to the tests.
   - Put `scope.py`, `enforce.py`, `failures.py` (and `remember.py` for helpers) in the
     Boundary, which today says only "the module that composes recall lines".

6. **The CLAUDE.md block cannot simply be fixed: the guard refuses the clean line. And it shows a
   second bug.**
   - **The guard refuses the clean line.** I put the block with an unredacted reason into a
     CLAUDE.md Edit through the PreToolUse hook. It was denied: "this would put a secret (secret
     in prose) into CLAUDE.md".
   - **The redaction is what lets the block in.** It is what lets Claude apply the block today.
     Un-redacting `rule_line` would make every such block impossible to write. Letting the guard
     accept it would weaken the secret guard.
   - **The second bug, on main.** I applied the printed block (with `[secret]`) to CLAUDE.md.
     After that:
     - `say-once block` still says "Replace the say-once block";
     - SessionStart still says "the agreed-rules block in CLAUDE.md differs from the store";
     - SessionStart recalls both rules as "not in CLAUDE.md".

     The cause: `block_matches` and `in_block_on_disk` (`store.py:360-370`) compare the disk with
     the unscrubbed `render_block` and `rule_line`, so they never match.

   Change:
   - Item 4 leaves `rule_line` and the block as they are, and says why.
   - The block that never matches is either a sixth item, or a line in `plan/hardening.md`. As
     an item it would compare against the scrubbed rendering, which is safe because the store
     only gains redaction. Cut it first if time runs short.

7. **Item 5, done the obvious way, lets real passwords through.**
   - **The review's suggestion loosens the guard.** It suggests stripping `_WRAP_CLOSE`
     (`` `*"')]>}.,;:!? ``, `secrets.py:203`) before the exemption test. I prototyped exactly
     that. It keeps the placeholders, but it also prints:
     - `--password Sunflower!`;
     - `--pass 123!`;
     - `--password Dragon?`;
     - `--password sunflower.`.

     Main redacts all four. The plain-word classes `[a-z]+` and `[A-Z][a-z]+` and the 1-3 digit
     class are what let them pass once the punctuation is gone.
   - **What still works.** `--password hunter2!` and a random value followed by `.` stay
     redacted.
   - **The recorded rule.** `plan/slices.md:22` says "Losing a secret scores 0; over-redacting
     only uglifies a rule". This item trades a redaction for readability, so it must not open a
     shape that main closes.

   Change:
   - Strip only one trailing `.`, `,`, `;`, `:` or `)`, and never `!`, `?` or `*`.
   - Apply the stripped exemption only to these classes: all-caps `[A-Z_]+`, a 1-3 digit
     number, and a reference (`$`, `<`, `{`, `%`, `@`, `env:`, `file:`, `fd:`).
   - Do not apply it to the plain-word classes. A plain word followed by punctuation stays
     redacted as on main.
   - Add `--password Sunflower!`, `--pass 123!` and `--password Sunflower.` as controls that
     stay redacted.
   - Say that a redacted value still takes its punctuation with it, as on main. Keeping a
     password's last `.` or `!` would print part of it.

8. **The secret guard, the decisions and the waiting list.**
   - **Strengthen the guard:** items 1 and 3 and the item 2 prototype.
   - **Keep it whole only with the changes above:**
     - item 4, with the per-field scrub of the scope, forbid and hit;
     - item 5, with the narrowed strip.
   - **Reversed if left as written:**
     - item 5, through the review's version (finding 7);
     - item 4, if the block is un-redacted (finding 6).
   - **The H2 test edit.** It is recorded in `plan/slices.md` (uncommitted) as a planner decision.
     The landing review called it "the owner's call", and that is the reviewer's wording, not a
     ruling (O-10). It does not break C-67: no assertion, skip or threshold changes, and the test
     still fails when the guard refuses the new forms (finding 2).
   - **Nothing on `plan/waiting-for-paulo.md` is decided:**
     - hashes are not touched;
     - the Stop-once question is not touched;
     - the CLAUDE.md copy question is not touched;
     - the hint line is not touched;
     - the refuse-the-named-command question is not touched;
     - the suite budget is not touched.

     The plain-word known limit (P3) stays as it is only with the item 5 change above. The
     review's version would extend it to `Word!` and `Word?`.

9. **The gates.**
   - **The e2e gate is undecided.** Gate 8 says "none unless an item changes what Claude sees in
     a normal session". Item 4 does change what Claude sees: the reason in a scope refusal, when
     a rule mentions a token or secret. The task should decide now: a hook-level test at each
     place is enough because only one word of a reason changes, or it budgets the three-model
     run. My recommendation is no e2e, and a recorded reason.
   - **The scratch-folder rule.** Gate 7 and gate 1 run on main. The executor should not write a
     `__pycache__` into the main checkout, as the hardening-1 reviewer's probe did. Use
     `python3 -B` or a scratch `git archive`.

10. **Time: about 5 hours as written, about 4.5 with the changes.**
    - **Estimate:**
      - item 1: 30 min;
      - item 2: 60 min, about 45 without the clause;
      - item 3: 30 min;
      - item 4: about 90 min (three composers, the build_output mark, per-field scrubs, tests at
        five places);
      - item 5: 30 min;
      - gates: about 60 min (six timed runs, py39, scrubber diff, sorted `-v`, mutation).
    - **Cut order, first to last:**
      1. the block-mismatch fix (finding 6), if added;
      2. item 5;
      3. item 3, which the backstop already covers;
      4. item 4's enforce path, keeping scope and failures, which are what a normal session
         shows.
    - **Never cut:**
      - item 1, recorded in `plan/slices.md`;
      - item 2 (job 6);
      - item 4 at scope;
      - the secret controls of items 4 and 5;
      - the mutation gate.

Model: Opus 5.5 (claude-opus-5-5).
