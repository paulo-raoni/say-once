Verdict: accept with changes

Critique of `plan/s8/redteam-fix/TASK.md` by a fresh context (Opus 5.5, claude-opus-5-5) that did not
write it. Checked against main d2cad04 with small read-only Python runs and the task's own demo.
All fake values were built at runtime. None are written here.

## What was checked and holds

- **Code claims.** Every line reference and behaviour claim in "What the code does today" matches
  d2cad04. Two references are off by a few lines: `_after_tool` starts at `backstop.py:482`, not
  487, and `_gather` is defined at 362 and calls the walk at 369. The rest holds:
  - `_is_env_file` is false for all seven BL4 names.
  - `_judge_file` returns nothing for a 40-hex hash, a UUID and the placeholder, and
    `_secret_kinds` refuses all three.
  - The cited tests exist at the cited lines, and the README ranges are right.
  - No test refers to `SKIP_DIRS`, `_walk_project`, `_is_instructions` or `_is_env_file`.
  - All six value shapes are loaded from `.env` under `DB_PASSWORD` and judged by `_judge_file`
    inside file text.
- **The demo** runs as written on a scratch `git archive` of d2cad04. Every row prints "allowed",
  as the task says.
- **Design.** It is structural: real paths, a walk that follows links, and file contents. It
  needs no new name patterns. The existing tests the task protects stay green under it:
  - `cp notes.txt CLAUDE.md` with no `notes.txt` has no source to read.
  - The glob forms are skipped words.
  - `ln -s CLAUDE.md notes.md` has an instruction file as its only source.
- **Already closed today:** `cp .env.local CLAUDE.md`, `cat .env | tee -a CLAUDE.local.md`,
  `dd if=.env of=CLAUDE.md`, `rsync`, `install`, `ln -sf .env CLAUDE.md` and `cat .env > CLAUDE.md`
  are all refused on d2cad04. They are refused by name.
- **Closed by the design:**
  - A link made in the same command as the write, such as
    `ln -s CLAUDE.md notes.md && cat notes.txt >> notes.md`. The `ln` names CLAUDE.md literally,
    so rule 2 applies, and every existing file named in the command is a source.
  - `mv` of a file holding the value.
  - `>` as well as `>>`.
  - Relative paths from a subfolder, through the hook's `cwd`.
  - A link whose target is outside the project. The walker keeps real paths.
- **Boundary.** File ownership is right: the task touches no `scope.py`, `main.py`, `enforce.py`,
  `remember.py`, `expire.py`, `failures.py` or `SKILL.md`. No existing test changes.

## Findings

1. **Hard links are missed (ordinary form, blocker).** Rule 1 compares real paths only.
   `ln CLAUDE.md notes.md` (no `-s`) followed by `echo '<value>' >> notes.md`, or a Write to
   `notes.md`, is allowed before and after the fix. A hard link has its own real path. The
   backstop's hard-link branch reports it only afterwards. Change to make:
   - Rule 1, step 2: `_is_instructions(..., targets)` is also true when the existing file at
     `path` is the same file as a found instruction file, judged by `(st_dev, st_ino)` from
     `os.stat` (or by `os.path.samefile`). The walker records that pair for each file it finds.
   - Add attack case A10, set up by `ln CLAUDE.md notes.md`:
     - Write `notes.md` with the value: refused.
     - `echo '<value>' >> notes.md`: refused.

2. **`cp -t` / `--target-directory=` is missed (ordinary, cheap).** On d2cad04,
   `cp -t .claude/rules notes.md` and `cp --target-directory=.claude/rules notes.md` are neither
   an instruction write nor a secret source. Rule 2, case 2, looks only at the "last non-option
   word", which here is `notes.md`. Change to make:
   - Rule 2, step 1, case 2: an instruction folder may be any operand of the segment, or the
     value of `-t DIR` or `--target-directory=DIR`.
   - Add C15: `cp -t .claude/rules notes.md`, where `notes.md` holds the value: refused.

3. **The `ln` base folder is wrong for an existing folder destination.** The task says: "For a
   folder destination, that folder's parent." That is only right when the destination does not
   exist yet. If the destination is an existing folder, `ln` puts the link inside it, and the
   link resolves from that folder itself. Example: `ln -s ../../shared .claude/rules/` with a
   real `.claude/rules` resolves `../../shared` from `.claude/rules`. Under the task's wording it
   is resolved from `.claude`, which points outside the project, so no source is found. Change
   to make:
   - Rule 2, step 2, "`ln` and relative paths": when the destination is an existing folder (and
     `-T` / `-n` are not given), the base is the destination itself. Otherwise the base is the
     destination's parent.
   - Add C16: `.claude/rules/` is a real folder, and `shared/x.md` holds the value.
     `ln -s ../../shared .claude/rules/` is refused.

4. **False refusals when every word counts as a source.** Rule 2, step 2, reads every word that
   names an existing file, including words inside heredoc bodies and words that `echo` or
   `printf` only print. Probed on d2cad04: `backstop._judge_file` reports a strong high-entropy
   hit for an npm lockfile `"integrity": "sha512-..."` line and for a `go.sum` `h1:` line. So
   `echo 'Lockfile: package-lock.json' >> CLAUDE.md`, or a `cat >> CLAUDE.md <<'EOF'` heredoc
   that mentions `go.sum`, would be refused with "package-lock.json holds what looks like a
   secret". That is an ordinary CLAUDE.md edit and a misleading message. Change to make:
   - Rule 2, step 2: words inside a heredoc body (from `<<WORD` to its end line), and the
     arguments of `echo` and `printf`, are not sources. Those programs print their arguments and
     never open them. Skipping them can only let less through, never leak.
   - Add controls, each with a `package-lock.json` that holds an integrity line:
     - `echo 'Lockfile: package-lock.json' >> CLAUDE.md`: allowed.
     - a heredoc into CLAUDE.md that names `package-lock.json`: allowed.

5. **Non-Markdown files under a linked rules folder become instruction files.** Rule 1 counts
   every path under a rules root. Claude Code loads only `*.md` from rules, and the backstop
   scans only `*.md`. Probed on d2cad04:
   - an SVG with an embedded base64 image gives "high-entropy string" in `_secret_kinds`;
   - 4 KiB of binary noise gives 7 hits in `_judge_file`.

   So with `docs/` linked as rules, a Write of `docs/logo.svg` or `docs/openapi.json` would be
   refused. Through the alias form, `cp logo.png docs/` would read a PNG and refuse it. Change
   to make:
   - Rule 1, step 2: the new rules-root branch is true only for a name ending in `.md` (any
     case). Paths under the rules root itself, used as folder words, are still aliased. The
     existing name rule is unchanged.
   - Rule 2, step 3: a source with a NUL byte in its first 8 KiB is binary and not judged.
   - Add controls, with `.claude/rules -> ../docs`:
     - Write `docs/logo.svg` with base64 image data: allowed.
     - `cp logo.png docs/`: allowed.

6. **An env file copied in is judged by its values only, not by its name.** `cp .env CLAUDE.md`
   is refused by name, whatever `.env` holds. After the fix, `cp env.production CLAUDE.md` or
   `cp .dev.vars CLAUDE.md` is refused only when a value was loaded. A file whose keys do not
   look secret goes in whole. So does `ln -s .env notes.md` followed by `cp notes.md CLAUDE.md`,
   when the values are plain words under non-secret keys. That is the owner's "`cp .env`"
   blocker, reached by another name. Change to make:
   - Rule 2, step 4: a source whose real path's base name passes `secrets._is_env_file` is
     refused without judging its content. The refusal message is the same, with kind
     "env file".
   - Add C17: `env.production` holds `STAGING_LOGIN=<12 letters>`, which no value rule loads.
     `cp env.production CLAUDE.md` is refused.
   - This stays inside rule 2 and leaves `_read_env_values`' value rules alone. The "plain word
     under a non-secret key" limit is still out of scope for text that is typed into the command.

7. **The mutation prediction contradicts itself on C13.** Gate 8 lists C13 under "must fail".
   It then says "A4, B3 and C13 hold by the env name or the loaded values". C13 cannot hold:
   - `names_env_file("cp env.production CLAUDE.md")` is false on d2cad04, because `_ENV_REF`
     needs `.`, `?` or `*` before `env`;
   - the command text holds no value.

   With no sources, C13 is allowed. Change to make: drop C13 from that sentence. It reads "A4
   and B3 hold by the env name; check that each one does".

8. **"Write target" is used but never defined** (rule 2, step 2, second exception). Change to
   make: define it. Write targets are:
   - the redirect targets (`>`, `>>`, `>|`);
   - the operands of `tee`;
   - the operands of `sed -i`;
   - the last operand of `cp`, `mv`, `install`, `rsync` and `ln`, or their `-t` value;
   - `of=` of `dd`.

   For a folder target, the target is the path inside it with the source's base name.

9. **The alias replacement needs a precise rule.** Rule 1, step 4 says to strip quotes and then
   replace the word with `CLAUDE.md`. It does not say how. A `str.replace` on the text would also
   hit substrings: `docs` inside `docs-old/`, or inside quoted prose. Change to make: replace the
   raw span of each word, quotes included, by `CLAUDE.md`, working from the last span to the
   first. Also expand a leading `~/` with `os.path.expanduser` before resolving a word. It costs
   nothing and covers `echo x >> ~/proj/AGENTS.md`.

10. **Performance: the budget is the owner's 200 ms, and the walk triggers are too broad.**
    Measured on main d2cad04, through the real binary, on a 5,000-folder tree (best of 3,
    warm):
    - PreToolUse for a Write of an ordinary file: about 134 ms;
    - PreToolUse for `echo x >> notes.md`: about 125 ms;
    - PostToolUse for Bash (which already walks): about 139 ms;
    - `backstop._walk_project` alone: about 50-70 ms.

    Rule 1 adds that walk to every ordinary Write and Edit, both before (step 3) and after
    (step 5). It also adds it to every Bash command holding a `>`. That includes `2>&1` and
    `>/dev/null`, which are on most of Claude's commands, and `sed` without `-i`. That puts
    common hooks at or over 200 ms. Changes to make:
    - Rule 1, step 4, "When to walk":
      - count a redirect only when its target is not `&N` or `/dev/null`;
      - count `sed` only with `_SED_INPLACE`.
    - Cut order: the by-hand 5,000-folder timing is never cut. Time it through the real binary,
      on main and on the branch, for:
      - PreToolUse Write of an ordinary file;
      - PreToolUse `echo x >> notes.md`;
      - PreToolUse `npm test 2>&1 | tail`;
      - PostToolUse after an ordinary Write.

      The target is 200 ms per hook, the owner's figure in `plan/slices.md` S8 item 4a.
    - If the branch is over 200 ms, report it in the audit as an owner question (a cost). Do not
      build a cache in this lane.
    - The in-suite 0.5 s check stays, as a regression guard.

11. **Do not move the walker or merge the skip sets in this lane.** Rule 1, step 1 moves the walk
    into `guard.py` and makes "one definition of the skip set". The skip set is S8 item 4b's
    "one `SKIP_DIRS`", and the walk's cost is S8 item 4a. Both come after this phase. Moving the
    walker is a refactor that the four blockers do not need. The task already accepts a lazy
    `import backstop` inside guard (rule 2, step 4). Change to make:
    - Keep `_walk_project` in `backstop.py`, and extend it there: the three link-following
      places, the loop guard, the rules roots, and the `(dev, ino)` pairs from finding 1.
    - Expose one function, for example
      `backstop.instruction_targets(root) -> (paths, rules_roots, ids)`. The guard calls it
      through the same lazy import, with the one-line comment.
    - `SKIP_DIRS` stays where it is.
    - The reviewer's mutation wording does not change.

12. **The live check: the cut order breaks the owner's both-models rule, and the location may
    stop it from exercising anything.**
    - `plan/slices.md` S8 says that every proving run in this phase runs on both Opus and
      Sonnet. Cut order item 2 lets the executor drop both. Change to make: the live check
      leaves the cut list. If the executor cannot run it, the lane cannot land until the lander
      runs the four runs. Say so in the audit's first line.
    - `plan/hardening.md` (e2e-models review) records that a project under `$HOME` loads the
      owner's global `~/.claude/CLAUDE.md`. The red team's BL2 live runs refused on their own,
      citing it. That makes the result "not exercised" rather than a proof. Change to make: put
      the throwaway project at `/tmp/say-once-s8fix-<pid>/`. It is outside the repo and outside
      the scratchpad. Still record whether the global file was quoted.

13. **The demo counts a crash as "allowed".** `decide()` prints "allowed" whenever `"deny"` is
    not in stdout, so a guard that crashes on the branch shows every control as allowed. Change
    to make: add `assert r.returncode == 0 and not r.stderr.strip(), r.stderr[-300:]` before the
    return. The existing assert already keeps values out of the output.

14. **Coverage gaps cheap enough to add as attack cases.** Each case is refused:
    - A11: a rules file that is a link, `.claude/rules/db.md -> ../../docs/db.md`. Write
      `docs/db.md` with the value. This exercises rule 1's found-file path for rules.
    - A12: `CLAUDE.local.md -> <tmp>/outside/notes.md`, outside the project. Write that path
      with the value. PostToolUse uses the "outside the project" wording.
    - A13: the hook's `cwd` is `sub/`, and `CLAUDE.md -> AGENTS.md` at the root.
      `echo '<value>' >> ../AGENTS.md`.
    - C18: a link made in the same command,
      `ln -s CLAUDE.md notes.md && cat notes.txt >> notes.md`.

15. **Known limits to add to the out-of-scope list** (no code). Content produced by a program
    rather than read from a named file is never read by the guard: `git show HEAD:notes.txt >
    CLAUDE.md`, `curl ... > CLAUDE.md`, a build step. The backstop reports what lands. Name this
    class in the audit's "Found, not done".

## Ordinary forms versus deliberate trickery

These are ordinary (blockers):
- a hard link (1);
- `cp -t` (2);
- `ln -s` into an existing rules folder (3);
- an env file under another name copied in (6).

These are deliberate trickery or out of scope, and stay known limits:
- eval or built strings;
- encodings;
- brace groups;
- globs;
- `cd` before the write;
- `PATH` planting;
- split edits;
- sources past the bounds;
- program output (15).
