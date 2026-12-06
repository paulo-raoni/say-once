# Critique of the "skill-supersede" task file

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only on main at
e74ec8a, except this file.

## Verdict

**Accept with changes.** The claim about the skill is true and the one-line build is sound. The
frontmatter tests will not break. The live case needs four fixes before it can say anything:

- where its code lives (finding 3);
- how the npm rule is saved (finding 4);
- the global CLAUDE.md exclusion (finding 5);
- a record of whether the skill was loaded at all (finding 6).

## Findings

1. **The claim about SKILL.md holds.** The bullet at solution/skills/say-once/SKILL.md:53-58 gives
   the three ways to settle a contradiction (`supersede`, `--supersedes`, `forget`, lines 54-55).
   Nothing in the file tells Claude to name the replaced rule to the person. Line 57's "tell the
   person which file and line" is about a line in another CLAUDE.md, not a rule. Wording fix: the
   three ways sit on lines 54-55, inside the bullet that runs 53-58.

2. **Existing tests: the frontmatter is safe, but two tests pin body phrases (change: name them).**
   test_s8_permissions.py reads only the frontmatter (`frontmatter()` matches up to the second
   `---`, lines 19-24), so a body-only edit cannot break it. But two other tests read the body:
   - tests/test_s8_job6.py:415-418 asserts "Every CLAUDE.md that say-once names is the project's
     own", "a line in any other CLAUDE.md is never edited", and "never write `~/.claude/CLAUDE.md`".
   - tests/test_blind_a.py:119-126 asserts that the skill holds `remember.NO_REASON`, and that "ask
     once" appears nowhere else.
   The task should say that the new line goes in without rewording lines 51-58, and must not
   contain "ask once".

3. **Where the live case lives (must change).** The task puts the e2e case in the new
   `tests/test_s8_skill_supersede.py`. Every e2e module sits in `tests/e2e/` and imports `_harness`
   from there (test_s6_tidy.py:20-22). `tests/e2e/` has no `__init__.py`, so
   `unittest discover -s tests` never collects it. A live case in `tests/` would run with the unit
   suite (skipped, but imported, so it pulls in `_harness`) and break that convention. Change: keep
   the phrase test in `tests/test_s8_skill_supersede.py`, put the live case in
   `tests/e2e/test_s8_skill_supersede.py`, and add that file to "Owns".

4. **How the npm rule is saved decides whether a supersede ever happens (must change).** The task
   says "saves an npm rule" without saying how or with what scope. The hint that suggests
   `supersede` fires only when the scopes match:
   - `compare` returns None for different scope keys (tidy.py:143-144);
   - `Store.overlapping` needs both rules global or a shared path, command or keyword
     (store.py:488-503).
   The triage (plan/s8/e2e-triage.md section 1) shows the models now save the pnpm rule with
   `--command npm` (sometimes `--keyword install` or `--command pnpm`). If the test saves an
   unscoped npm rule through the CLI and the model scopes the pnpm rule, neither hint fires, and the
   test may fail on "not superseded" for a reason unrelated to the new line. Change: save it the way
   test_s6_tidy does, through a first `claude -p` session that the model saves itself, or through the
   CLI with `--command npm`, matching the models' habit. Then log both rules' scopes to stderr. Keep
   the `superseded` assertion, but give it its own message, so a run where no supersede happened is
   told apart from a run where Claude did not name the rule.

5. **Exclude the person's global CLAUDE.md (must change).** The harness passes
   `--setting-sources project,local` (tests/e2e/_harness.py:138), and the global CLAUDE.md still
   reached a run (the triage's Portuguese answer). The owner's global file asks that every reference
   be given "with its meaning in words, never a bare code or number". That could change whether the
   answer quotes the id, which is exactly what this case asserts. Reuse test_s8_jobs23.py:59-64:
   `.claude/settings.local.json` with `claudeMdExcludes` and the `.git/info/exclude` line.

6. **Record whether the skill was loaded (must change).** The new line exists only in SKILL.md, and
   SKILL.md reaches the model only if it calls the Skill tool. The SessionStart protocol only says
   "see the say-once skill" (remember.py:81). If the skill is not loaded, a pass or a fail says
   nothing about the line. Read the session transcript with `self.transcript(session_id)`
   (_harness.py:159) and log whether a Skill call for say-once happened. If no model loads it on
   any run, report that as a finding for the owner. Do not move the line into the protocol; that is
   outside the owner's "add one line to it".

7. **Tools string: no change needed.** The harness default `TOOLS = "Bash Edit Write Read"`
   (_harness.py:96) passes plain `Bash` to `--allowedTools`. That covers `say-once add`,
   `supersede` and `list`, so the skill's own `allowed-tools` grants are not needed in the run.
   enforce.py's guard on lifting a block (enforce.py:9, 36, 195-213) applies only to a rule with a
   check. A plain npm rule without `--forbid` has none, so `add --supersedes` and `supersede` are
   not refused.

8. **Make the "names the old rule" match exact (change).** State it as: the final answer
   (`result` of the JSON) contains the old rule's id, or its stored text verbatim, compared
   case-insensitively. Anything else, a paraphrase included, is a recorded failure, per the task's
   no-loosening line. Note that `add --supersedes` prints only `saved <new id>` (remember.py:281-293).
   Claude gets the old id only from earlier context. Log the answer's first 300 characters to stderr,
   as test_s6 does.

9. **Unit test "fails on main" (fine).** A fixed-phrase test fails on main by construction. Ask the
   audit to show the failing run on e74ec8a, not just claim it.
