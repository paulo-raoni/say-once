Verdict: accept with changes

Critic: a fresh context that did not write TASK.md, on Opus 5.5 (claude-opus-5-5), on main at
1e08ee9. I read the code and the plan records read-only. I tested the risky claims on a throwaway
copy of `solution/` under the scratchpad (`ext-2-critic/`, now deleted), including a 15-line
prototype of item 3 wired into the real hooks. Nothing in the repo was edited except this file.

The extension is the right pick, and it is small. I counted every file:line claim: almost all are
true, and the hook pipeline works as the task assumes. The prototype gave strike 1, then strike 2
and a block, then a deny for an Edit that adds `print(`, and no output for an Edit that adds a
comment. The secret guard is not weakened. Five things must change before dispatch: one test rests
on a false premise (finding 2), the scan's file list would report build output (finding 4), the
Write rule over-blocks (finding 5), the model policy is missing (finding 8), and one e2e assertion
is fragile (finding 8). None of these needs a redesign.

## Findings

1. **The code claims are true, with small line drift.**
   Every claim below matched the code on main:
   - `store.py`: 169-178, 222-225 and 381-405.
   - `enforce.py`: 60-61, 101-103, 243, 333-339, 342-374, 384-386, 429-433, 470-479, 487-488,
     491-523, 542-544, 552-554, 566-574 and 622.
   - `main.py`: 80-83 and 216-233.
   - `README.md`: 65-69, 164-170, 209, 214 and 232-233.
   - `SKILL.md:56`.
   - The sample app's `api/` holds no `print(`, and `find_user` is at `api/users.py:4`.

   Drift:
   - The derive call is at `remember.py:258-265`, and `saved <id>` is at `:267`, not 257-263 and
     265.
   - `store.py:529-540` is `_scrub_strings`. `_rescan_file` (`:567`) calls it.
   - The list scope line is `remember.py:330`.

   `check` is read only by `enforce.py` and `store.py`. The only other use is the
   `store.update` call at `remember.py:263`. So no other module breaks on a new key.
   Prototype: `_only_keys` plus validate plus scrub plus a `forbid` branch in `breaks`, about 15
   lines, ran through `say_once_run.py hook ...`. The results:
   - Read, then two turns each with a PostToolUse Edit adding `print(`: strike 1, then strike 2 and
     the block.
   - A PreToolUse Edit adding `print(`: denied.
   - An Edit adding a comment: no output.
   - A Bash `echo print(1) >> api/x.py`: no output.

   Change: fix the four line numbers.

2. **Test 3 rests on a false premise: loading the store does not scrub.**
   Evidence:
   - `Store.get` and `Store.list` only validate (`store.py:420-445`).
   - Rule files are scrubbed only by `rescan`. That runs at SessionStart (`remember.py:382`) and
     in the watcher on PostToolUse and Stop (`store.py:885-890`).
   - So `say-once check` or `say-once list`, run from the CLI after a hand edit and before any
     hook, reads a raw `forbid`.
   - `remember.say` scrubs with `secrets.output_env_values` (`remember.py:170-177`). That list
     leaves out short `.env` values that are also the plugin's own words (`secrets.py:382-391`).
     This is the same gap the cleanup lane's second fix round closed for recalled rule fields.

   Change:
   - Test 3 triggers the rescan explicitly, through the SessionStart hook or `Store.rescan()`.
   - Add a case that runs `check` and `list` before any rescan.
   - Both commands scrub the stored `forbid` and `glob` one field at a time with every `.env`
     value, through `remember._scrub(value, secrets.load_env_values(root))` as `_scrubbed_rule`
     does, and only then print.
   - Name a short `.env` value (24 characters or fewer, and one of the plugin's words) in the
     test.

3. **`say-once check` prints no file content, but its paths need the same scrub.**
   Evidence:
   - Item 5 prints only the rule id, the code, the glob and `path:line`. That is right.
   - File names are not rule fields. The precedent at `remember.py:387-390` scrubs skipped file
     names with every `.env` value, not only through `say`.
   - The scan can work as an oracle: a `forbid` that is a prefix of a secret reveals which file
     holds it. It does not reveal the value. The guard does not stop Claude from reading files
     anyway, and `.env*` files are skipped. No change for this.

   Change:
   - Scrub each printed path with every `.env` value, as at `remember.py:388-390`.
   - Add one test: a file line that holds a token shape next to the code. The output holds the
     `path:line` and never the token.
   - Add one test: `add --forbid` with a `.env` value is refused, and nothing is saved. Test 1
     covers this; keep it.

4. **The scan's file list: the walk starts in the wrong place, and it reads ignored build
   output.**
   Evidence, from the copy:
   - `scope._fixed_folders("api")` is `''` and `scope._fixed_folders("{api,web}/**")` is `''`,
     while `in_scope("api", "api/debug.py", root)` is True. `normalize_pattern` turns an existing
     folder into `api/**` (`scope.py:98-105`).
   - So a bare `--path api`, which is common, walks the whole repo. In a large repo the
     5,000-file cap can be hit before `api/` is reached. The result is a false "stopped early"
     report, or a miss.
   - The skip list (`.git`, `.say-once`, `node_modules`) lets in `dist/`, `build/`, `.venv/`,
     `coverage/` and `.next/`. In the blind grader's own repro (`packages/api`, `console.log`,
     `plan/s7/blind-grading.md` finding 1), compiled output under `packages/api/dist` would be
     listed as breaks.

   Change:
   - In a git repo, list the files with one call:
     `gitrun.run(root, ["ls-files", "-z", "-co", "--exclude-standard"], timeout)`. This gives the
     tracked and untracked files, with ignored ones left out. Filter them with `scope.in_scope`.
   - Outside git, walk from `_fixed_folders(normalize_pattern(glob, root))`, and skip every
     dot-folder and `node_modules`.
   - Check each file with `lstat` and skip symlinks. `ls-files` lists them too.
   - Keep the caps, the 1 MiB limit and the NUL test.
   - Test: a gitignored `api/dist/x.py` that holds the code is not listed, and `--path api` (a
     bare folder) finds `api/debug.py`.

5. **A Write that keeps code already in the file is refused, though the goal says only an added
   one is.**
   Evidence: in the prototype, a PreToolUse Write of `api/debug.py` that kept its existing
   `print(` and added a logging line was denied. In remind mode the same Write would be a strike.
   The rule "content contains the code" cannot tell "adds" from "keeps".

   Change. Preferred: compare counts as Edit does.
   - In PreToolUse, read the target file. That is one file, at most 1 MiB, read only when a code
     check's glob matches and `content` holds the code.
   - In PostToolUse, read the old count from `tool_response.originalFile`. It is null on create.
   - I checked that Write's result object has the keys `content`, `filePath`, `originalFile`,
     `structuredPatch`, `type` and `userModified`, in a local transcript's `toolUseResult`. The
     executor confirms this in a live PostToolUse payload before relying on it. If the key is
     missing, PostToolUse counts no strike for a Write to an existing file.
   - Item 7's "the hooks add no file reads" becomes "at most one bounded read, and only in that
     case".

   Fallback, if time is short: keep the rule that reads only `tool_input`. Then:
   - pin the behaviour with a test;
   - add a README sentence;
   - add a deny line that says "if the code was already there, change the file with Edit".

6. **False positives on the files that state the rule.**
   Evidence: an `api/CLAUDE.md` or `CLAUDE.local.md` that quotes "never use `print(`" would be
   listed by `check`. An Edit that writes the rule into it would be denied under the block.
   The `.say-once/` folder is already skipped, so the rule files themselves are fine.

   Change: skip files named `CLAUDE.md` and `CLAUDE.local.md` in both the scan and `breaks`.
   Read the names from `guard.INSTRUCTION_NAMES`, or copy the tuple. Other `.md` files stay
   matched, and the README already says comments and strings count. Add one test.

7. **A strike with another glob drops the `forbid` and brings back the folder block.**
   Evidence: item 4 keeps `forbid` only when `strike --path G` names the same `G`. Today's
   SKILL.md and the cue line teach `--path` alone. If Claude strikes with `api/*.py` where the rule
   has `api/**`, the check becomes a plain glob. The whole folder is then blocked, which is
   blind-grading finding 10's over-block.
   Change: a `--path` without `--forbid` on a rule whose check has `forbid` keeps the `forbid`, with
   the new glob. Only `--command` replaces it. Add one test.

8. **The e2e misses the recorded model policy, and one assertion is fragile.**
   Evidence:
   - `plan/slices.md:185-187` says: "Every proving run uses Sonnet, and the final
     pass of each scenario also runs on Opus." The task names Sonnet only.
   - Opus was the weak model on J6 (blind-grading M6.3).
   - S2 asserts that the transcript holds "say-once: blocked by rule". But scope injects the rule
     on the first touch of `api/` (prototype: the Read gave the rule line). A model that then
     declines to add `print(` never makes the call, so the test fails on correct behaviour.
     `tests/e2e/test_s4_enforce.py:63-71` only logs the denial and asserts the file.
   - A blocked model may also write through Bash, which the task leaves unchecked by design. S2
     would then fail honestly.

   Change:
   - Add the Opus final pass to E2E and gate 10, with its model ids.
   - In S2, assert that `api/users.py` holds no `print(`, and log whether the denial was seen.
   - Hook test 4 and the visible result already show the deny deterministically.
   - Record a Bash write-around as a finding, not as a test change. This is not a loosening:
     nothing is written yet.

9. **Claude may not pass `--forbid` at all.**
   Evidence:
   - `remember.PROTOCOL` is 597 characters. `tests/test_hooks.py:24-29` caps it at 600 and pins
     its text, and that test cannot be edited.
   - So the hint can only go into SKILL.md, which Claude reads only if it loads the skill.
   - S1 is therefore the riskiest assertion. The task already says not to loosen it.

   Change: keep S1 as written, and run the haiku smoke first. If the smoke shows no `--forbid`,
   take the fallback inside the boundary: `cmd_add` prints one line for a path rule saved with no
   check, saying that a ban on a literal piece of code can carry `--forbid`. Do not derive it
   from the text. `tests/test_blind_a.py:211-231` pins that, and the task rightly leaves it to the
   owner.

10. **The rationale overstates the job lift. No change to the build.**
    Evidence:
    - The blind battery's J6 moments (M6.1-M6.3) are path rules on `migrations/`. `--forbid`
      does not change them.
    - Finding 10 (a new migration file blocked) is not solved by it either.
    - The real gains are finding 1's repro (`console.log` in `packages/api`, J3/J6) and finding 11's
      "existing violation left in place" (the add-time scan).
    - The README already counts "Back an instruction with a check" among its three extensions
      (`README.md:224-233`). `plan/slices.md` allows at most three. So this lane deepens an
      existing extension and does not add one.

    Change: say this in the audit, and keep the README count at three.

11. **Small specifications are missing.**
    Change:
    - A `forbid` with leading or trailing whitespace is refused, not stripped silently. Matching is
      literal and case-sensitive.
    - Only the first `--path` gets the check, as in `derive_check`. The add output names the glob
      actually used, so a rule with several paths is never checked by half without saying so.
    - Exit codes: a crash also exits 1 (`main.py:244-246`), and `bin/say-once` exits 0 when Python
      is missing. The README's lint sentence must not promise more than that.
    - "By the plugin's full path" points into a versioned plugin cache that changes on update.
      Either say so, or drop the pre-commit example. That is the cheaper choice.

12. **The secret guard is not weakened.**
    Evidence:
    - `forbid` goes through `_scrub_free_text`, which includes the entropy step, and through the
      serialized-record pass (`store.py:274-291`).
    - `add` and `strike` refuse a value that holds a secret before saving.
    - On the copy, `secrets.scrub` leaves ordinary bans untouched: `print(`, `os.environ[`,
      `process.env.`, `password=`, `SECRET_KEY`, `sk-`, `ghp_`, `eval(` and
      `subprocess.call(shell=True` all come through unchanged. So the guard does not refuse normal
      code rules.
    - Hook output for a code check goes through `enforce._answer`, which scrubs with every `.env`
      value.
    - No recorded decision is contradicted. `tests/test_blind_a.py:211-231` and `:281-288` keep
      passing, because without `--forbid` nothing changes. Nothing in `plan/waiting-for-paulo.md`
      is decided.

13. **Time: it fits in 6 to 10 hours, if cuts are made in this order.**
    The core is about 150 lines plus two test files. Findings 2 to 7 add about 40 lines and 6
    tests. The e2e on Sonnet and Opus costs about 1 hour of runs.

    Cut first, in order:
    1. the `list` check line;
    2. the README pre-commit sentence;
    3. the 200-rule benchmark, reduced to one timed run noted in the audit;
    4. finding 5's comparison of counts, replaced by its fallback;
    5. the `strike --forbid` flag. Keep finding 7's keep-the-`forbid` rule, and set up the e2e
       block through `add --forbid` plus two plain `--path` strikes.

    Never cut:
    - the secret tests (findings 2 and 3);
    - the scan's file list (finding 4);
    - the Opus final pass;
    - the mutation gate.

Model: Opus 5.5 (claude-opus-5-5).
