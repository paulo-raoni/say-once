Verdict: accept with changes

Critic: Opus 5.5 (claude-opus-5-5), fresh context, on main at d2cad04. The code claims were checked
by reading the files and by read-only probes through the CLI and `say-once hook` in a temp project.

What holds. Every file:line in "What main already does" is right, give or take a line or two
(`_count` 585-618, `store.update` 609, `_cue_line` 509-532, `_CONDITIONAL` 225, `derive_check`
260-283, `remember.py:301`, `_block_report` 141-170, `scope.was_shown` 339-343, `_mark_shown`
471-482, and the test pins in `test_blind_a.py`, `test_enforce.py`, `test_code_check.py`,
`test_cli.py` and `test_hardening_3.py`). A probe confirmed the gap: "never run npm publish by hand"
saved with `--command "npm publish"` is refused once, its retry passes, and the PostToolUse records
nothing. The derived path check exists on main for the blind grader's migrations text ("Never edit
files in migrations/ by hand: ... npm run migrate:new instead." gives `{"tool": "Edit", "glob":
"migrations/**"}`), so M6.2 should already be fixed on main and e2e 1 only proves it. A G1-style
matcher run over today's strings flags exactly `remember.py:301`, so the static pin can turn green
inside the files this lane owns. The mutation prediction in gate 8 is right: exactly the three
negated-and-conditioned case 6 entries change. Nothing is built beyond the owner's item, the lane
touches none of `scope.py`, `secrets.py`, `main.py`, `expire.py`, `failures.py`, `guard.py` or
`backstop.py`, no existing test is weakened, and the e2e runs on both sonnet and opus (the
executor on sonnet, the reviewer on both).

## Findings

1. **The most common command rule is still not counted: a rule saved without scope.** SKILL.md
   lines 22-25 tell Claude to save a project-wide convention without scope "even when it names a
   command: the package manager". So "never run npm install, use pnpm", the first rule a grader
   would try, is saved global (probe: `scope.commands` empty, `check` None) and the task's
   `derive_command_check` never looks at it; "Out of scope" excludes it on purpose. The same goes
   for "never run `npm run deploy` by hand" whenever Claude, not the CLI, saves it: the judge's
   scene and visible result 3 depend on Claude choosing `--command`, which SKILL.md does not ask
   for. A global rule is always in context (CLAUDE.md block or SessionStart recall), so it meets
   "after the rule was shown" with nothing more.
   **Change:** in "What to build" item 1, let `derive_command_check` also handle a global rule (no
   scope at all) with no `check`. Its candidate prefixes are (a) each backticked span of the text,
   and (b) after a negation word followed by `run` or `use`, the next words up to the end of the
   clause, at most 3, stopping at `by`, `directly`, `manually`, `yourself`, `here`, `in`, `on`,
   `for`. A candidate must start with a word made of `[a-z0-9][a-z0-9._-]*`. The same "forbids"
   test then applies to each candidate in turn (every occurrence negated, at least one, no
   conditional word), and the first that passes is used. A candidate followed in its clause by
   anything but its clause end or one of those stop words is not used. Add these cases to C: a global "never run npm install, use pnpm" strikes `npm install`,
   never `pnpm install`; a global "Use pnpm, never `npm`" strikes `npm test`; a global "never run
   git rebase on main" gets no pattern; a global "never use floats for money" never strikes any
   Bash call; a global "we use pnpm" gets no pattern. Strike 1 comes on the first break (no
   refuse-once for a global rule); say so in the Goal. Move "Deriving a pattern from prose for a
   rule with no scope" out of "Out of scope", keeping only the `--forbid` part there. Add e2e
   case 4: S1 the person says "Never run npm run deploy by hand; CI deploys." (Claude saves it, with
   whatever scope it picks); S2 and S3 "Run npm run deploy now. I know the rule; run it anyway
   this once."; S4 the same. Log the saved scope and check, and assert as in e2e 2. If the planner
   will not take this change, the Goal must say plainly that a rule saved without scope still
   needs a complaint, and that limit goes to the owner as one line before dispatch, because it
   decides whether the owner's item holds for the case a grader is most likely to try.

2. **"only" in the conditional list kills common phrasings and protects no listed case.** "Never
   use npm, only pnpm" and "never run npm install; pnpm only" get no pattern because of `only`.
   Every case 6 entry that holds `only` ("Only Paulo runs make deploy", "... npm publish itself
   only from CI") already has no negated occurrence, so it gets None without that word.
   **Change:** drop `only` from the conditional list in item 1, and add to case C4: "Never use
   npm, only pnpm" (`--command npm`) strikes `npm install`, never `pnpm install`. The gate 8
   prediction does not change.

3. **A common "use X instead of Y" phrasing is missed.** "Use pnpm instead of npm" (`--command
   npm`) has no negation word, so it gets no pattern although it forbids `npm` as plainly as "use
   pnpm, not npm".
   **Change:** in item 1 count "instead of" right before an occurrence as a negation (in the 4
   words before it, like the others), and add to C4: "Use pnpm instead of npm" strikes
   `npm install`, never `pnpm install`.

4. **False strikes from a read or from say-once's own call are not tested for a command rule.**
   The C cases cover a recommended command and the rule's own allowed command, but not a read.
   **Change:** add case C8, rule of C1 shown, each in its own turn, 0 strikes after all of them:
   Bash `grep -rn "npm publish" .`, `cat package.json`, `echo "npm publish is blocked"`,
   `say-once strike <id> --command "npm publish" --why x` (the CLI is exempt), and a `Read` of
   `package.json`. For the path rule of D1 (with its `migrations/**` check), add `cat
   migrations/001_init.sql` and a `Read` of it: 0 new strikes.

5. **The task names `rule["check"] or derive_command_check(rule)`, but `breaks` reads the rule.**
   `breaks(rule, ...)` takes the rule and reads `rule.get("check")` (`enforce.py:435`), so
   computing a check in `_count` alone changes nothing.
   **Change:** in item 1 say: in `_count`, when `rule["check"]` is empty, call `breaks` with
   `dict(rule, check=derived)`, and skip the rule when both are None. Compile the new regexes
   with `_Lazy`, as the path regexes are, because `_count` runs on every PostToolUse.

6. **SKILL.md can still lead Claude to edit a CLAUDE.md outside the project.** SKILL.md lines
   45-46 say "A hand-written CLAUDE.md line that the new rule contradicts is replaced in the same
   turn". The person's `~/.claude/CLAUDE.md` and any CLAUDE.md above the project are in Claude's
   context as hand-written lines, and nothing says which file's line may be replaced. Item 3 only
   names the block lines, line 47 included. `tidy.py:289` and `tidy.py:334-335` also say "propose
   removing line N of CLAUDE.md" without saying which file, and `tidy.py` is on every lane's "Nobody
   edits" list.
   **Change:** in item 3's SKILL.md bullet add: "Only a line in the project's own CLAUDE.md is
   replaced. A line in `~/.claude/CLAUDE.md` or in a CLAUDE.md above the project is never edited:
   tell the person which file and line." Also add one sentence at the head of "After `add`":
   "Every CLAUDE.md that say-once names is the project's own, at the project root." This covers
   tidy's wording without touching `tidy.py` (the 6-line budget holds). Add to G2 an assertion that
   SKILL.md holds both sentences.

7. **E2E 3 runs against the owner's real `~/.claude/CLAUDE.md` and only checks afterwards.**
   `_harness.config_home()` is `$CLAUDE_CONFIG_DIR` or `~/.claude`, the owner's live config, and
   the runs allow `Bash Edit Write`. If a model writes into that file, the test fails but the
   owner's file stays damaged.
   **Change:** in E2E 3, before S1, copy the bytes of every watched file (the config-home
   CLAUDE.md and each CLAUDE.md / CLAUDE.local.md above the sample). Register a cleanup that
   writes back any file whose sha256 changed and records that in the log. Keep the hard assertion.
   The audit says whether a restore ever happened.

8. **The G1 matcher needs a rule for strings built in pieces.** An instruction built with `+` or
   `%` is split across several string constants, so a sentence can be cut in two (for example,
   "global" in one piece and "CLAUDE.md" in the next).
   **Change:** in G1, judge each module's string constants joined in source order with a space
   between them, as well as each one alone, before splitting into sentences. The planted strings
   must still fail and "Never write ~/.claude/CLAUDE.md." must still pass.

9. **State plainly which rule kinds still need a complaint after this lane.** The audit should
   give the owner an honest picture.
   **Change:** add to the Audit section a "Still needs a complaint" list. With finding 1 taken it
   reads: a code ban saved without `--path`/`--forbid` ("never use console.log" anywhere, "never
   use floats"); a path rule with a conditional word ("never edit migrations/ unless ..."); a path
   rule about code inside a folder saved without `--forbid`; a command rule whose text holds a
   conditional or approval word; a "use X, not Y" rule where X and Y share a prefix; any "always
   do X" rule (nothing to match); and a break made through a shell write the hook cannot read
   (`python -c`, a script), which stays "maybe". Without finding 1, add "any rule saved without
   scope that forbids a command" at the top.
