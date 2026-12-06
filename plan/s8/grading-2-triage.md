# Triage of blind grading 2

Triager: Opus 5.5 (claude-opus-5-5), on main at fedb1d2, 2026-12-06 from about 08:47 UTC.
Input: `plan/s8/blind-grading-2.md`, its findings and the per-moment evidence they point to.
Read-only on the repository. Findings were reproduced with the CLI and the hook dispatcher
(`solution/bin/say-once hook <Event>` with hand-made payloads) on a scratch copy of a
`shopfront`-like project. No live `claude` run. The grader's own projects were already deleted,
so where a finding depends on what the model saved, the store contents are inferred from the
grading file, and the entry says so.

Kinds:
- **bug**: the plugin contradicts its own documented behaviour (SKILL.md, commands, ADRs);
- **missing feature**;
- **model behaviour**;
- **test design**.

"Splitter" means the planned 4d refactor (`plan/s8/refactor-d/TASK.md`), whose lane owns
`remember, scope, failures, enforce, guard, common, cli`.py and is waiting on the owner.
"Status" means the planned `say-once status` command (`plan/slices.md`, usability item 2).

## 1. An end condition is never checked (git tag)

- **Verdict: confirmed.** `expire._evaluate` (`solution/lib/say_once/expire.py:399-431`) checks a
  date, a path, and a branch. A text condition is read only when it names a local branch
  (`_text_branch`, 364-390, patterns `TEXT_BRANCH` 52-56). `_refs` (132-147) lists only
  `refs/heads` and `refs/remotes/origin`, so tags are never seen. Anything else goes to
  `_ask_text` (577-597), which tells Claude to wait for the person to say the condition happened.
  This matches B4: the freeze stays live, and session start says "If the person says that has
  happened, retire it". Sonnet's rule had `until: null`, but `_condition_text` (355-361) reads
  "until v2.3.0 is tagged" from the rule's text, so both stores take the same path.
- **Kind: missing feature.** The SKILL documents `--until-text` as a condition the person
  confirms, so nothing promises a tag check. The brief asks for the plugin to end the rule.
- **Smallest fix:** a `_text_tag(rule, ctx)` beside `_text_branch`. It reads "`<ver>` is/has been
  tagged", "tag `<ver>` exists" and "until `<ver>` is released/tagged" from the condition text,
  then makes one budgeted `git rev-parse -q --verify refs/tags/<name>` call. It is wired into
  `_evaluate`'s text branch, and `_ask_text` skips such a rule, as it does for a branch.
  `scope.applies` stops injecting the rule at once, and the next SessionStart expires it. Files:
  `expire.py` and a new test file. Risk to existing tests: low. Tests that assert the ask line for
  a text condition naming a version could change, so grep `tests/` for `holds until`. An existing
  tag shows no `rev-parse` time in the hook budget. **About 2 h.**
- **Overlap:** neither (`expire.py` is not in the splitter lane). Status could later count the
  rules that wait on a condition, but nothing is shared.

## 2. Learn-from-failure misses the common failures

- **Verdict: confirmed for both cases.**
  - **ImportError:** `failures.looks_unusable` (`failures.py:355-366`) fires only on exit 126/127 or
    `_UNUSABLE` (58-63). "ImportError: attempted relative import with no known parent package"
    matches neither, so `on_PostToolUseFailure` (575-590) returns None. Reproduced: the same
    payload with exit 127 `python: command not found` gets the nudge, and the exit-1 ImportError
    gets nothing.
  - **TZ=UTC suite:** a red test is excluded on purpose. The nudge text says "not a failing
    test", and ADR 0008 lists "success pairing" under "cut as noisy".
- **Kind:**
  - ImportError: **missing feature**, a gap in the documented "this does not work here" class.
  - TZ=UTC: **missing feature that reverses a recorded decision** (ADR 0008). That is the
    owner's call, not a fix list item.
- **Smallest fix:**
  - ImportError: add `attempted relative import|no known parent package` to `_UNUSABLE` in
    `failures.py`, plus tests for the hook nudge and for refusing the next session's
    `python3 app/cli.py`.
  - Known weakness: the signature keeps the first argument (`python app/cli.py hello`), so a
    lesson saved with `--fails "python3 app/cli.py hello"` does not cover `... greet`. Leave that
    for now.
  - Risk: low. A test with "no module named" output may already pin neighbours.
  - TZ=UTC would need pairing "failed X, then `NAME=v X` passed" in session state. It is not
    today's work.
- **Estimate:** **about 0.75 h** for the ImportError; the TZ pairing is about 3 h and needs the
  owner.
- **Overlap:** the same file as the splitter (`failures.py`), but not the splitter code. A
  one-line regex change rebases trivially.

## 3. Command-shaped written rules never get strikes or a block

- **Verdict: confirmed, two causes.**
  - **The line is not read as a rule.** `written._command_check` (`written.py:181-197`) takes a
    backticked span only when its first word is in `enforce.TOOLS` (`enforce.py:312-318`), and
    the word must match `CMD_WORD` (308). The span `` `--no-verify` `` starts with `-`, and "commit"
    sits in prose, so the line gives no check. Reproduced: `extract_line` returns None for the
    battery's line and `{"tool": "Bash", "prefix": "git commit --no-verify"}` for "Never run
    `git commit --no-verify`".
  - **Even with a check, the flag order escapes it.** `scope.prefix_matches`
    (`scope.py:305-310`) compares the leading words literally. Reproduced:
    - `git commit --no-verify -m x` is "sure";
    - `git commit -m x --no-verify` is None;
    - `git commit -n -m x` is None.
- **Kind: bug.** SKILL.md (Other commands, `strike`) says a CLAUDE.md line "that forbids a
  backticked command or path is already enforced as a rule with a `w-` id". This line forbids a
  backticked command flag and is not enforced.
- **Smallest fix:**
  - `_command_check` maps a lone backticked flag after a git verb in the same clause ("commit",
    "push", "rebase", "merge", "tag") to `{"tool": "Bash", "prefix": "git <verb>", "flag":
    "<flag>"}`.
  - `enforce.breaks`' Bash branch (near `enforce.py:555`) also requires `flag` among the
    segment's words when it is set.
  - `prefix_matches` treats a prefix word that starts with `-` as "anywhere after the
    non-flag words", so a saved `--command "git commit --no-verify"` matches in any order.
  - The `-n` short form only through a small alias table (`--no-verify` to `-n` for git commit),
    or left out.
  - Files: `written.py`, `enforce.py`, `scope.py`, and tests.
  - Risk: medium. The written-rule cache (`written.json`) stores the check, so a new key must
    survive `_read_ledger`. Prefix-order tests in the scope, enforce and job6 suites may pin the
    literal order.
  - **About 3 h.**
- **Overlap: splitter, by file** (`scope.py`, `enforce.py`), not by function. It should land
  before 4d, or 4d rebases onto it.

## 4. A blocked CLAUDE.md rule blocks every Bash write to CLAUDE.md

- **Verdict: confirmed, and intended in the code.** `enforce._line_guard` (`enforce.py:721-758`)
  says in its docstring "A Bash write to the file is refused whatever it writes". Reproduced with
  w-262a4e7d in block mode:
  - `cat >> CLAUDE.md <<'EOF' ... EOF` and `echo hi >> CLAUDE.md` are denied;
  - an `Edit` that appends the same block and keeps the line passes.
- **Kind: partly a bug, partly model behaviour.**
  - SKILL.md says to apply the block "with Edit", and Sonnet used Bash.
  - The refusal text (755-757) says "Only the person can change that line", but this call did
    not change the line. It never says that an Edit keeping the line goes through, so the model
    gives up, and the store and CLAUDE.md drift apart ("the agreed-rules block in CLAUDE.md
    differs").
- **Smallest fix:**
  - For a Bash segment whose only write to the file is an append redirect (`>>`), let it
    through: an append cannot drop a line. That needs `scope._split_redirects` to report the
    redirect kind, or a check on the raw token.
  - Reword the refusal: "This call may drop that line. Use Edit; an Edit that keeps the line
    goes through."
  - Files: `enforce.py`, possibly `scope.py`, and tests.
  - Risk: low to medium. The guard's tests pin `>>` refusals for secret sources
    (`tests/test_guard.py:162-169`), which is a different module (`guard`), but check that
    `enforce`'s line-guard tests do not assert a `>>` denial.
  - **About 1 h.** Wording only: 0.25 h.
- **Overlap: splitter, by file** if `_split_redirects` changes. The wording-only fix does not
  overlap.

## 5. The contradiction check with CLAUDE.md is unreliable

- **Verdict: confirmed, both halves.** `tidy.compare_line` (`tidy.py:191-200`) calls
  `contradicts` (119-124).
  - **Missed:** Sonnet's text "Tests use node's built-in test runner (node:test, run via npm test);
    Jest was dropped" names Jest without a negation word. `_named` (78-99) then sees the same
    member, jest, on both sides, "dropped" is not a negation, and `node:test` is in no
    `ALTERNATIVES` group (35-40). The result is None for line 6. Reproduced.
  - **False hit:** any negated rule that shares two content words with a line is a
    "contradiction". "run" and "tests" are shared with the seed line, so "..., not Jest" flags
    line 7 too. Reproduced: `['contradiction', 'contradiction']`.
- **Kind: missing feature (a heuristic gap).** ADR 0001 makes this a word heuristic for Claude to
  judge and never a decision. Nothing documents that it catches this phrasing.
- **Smallest fix:**
  - Treat "dropped / removed / replaced / no longer / retired / stopped using / deprecated"
    near a group member as a rejection in `_named` and `_members`.
  - Add `node:test` / `node --test` / `node test runner` to the jest group.
  - In `contradicts`, require a shared word outside a small set of generic verbs and nouns
    (run, use, tests, test, build, file).
  - Files: `tidy.py` and tests.
  - Risk: medium. The tidy unit tests and the tidy e2e (npm to pnpm) pin today's hits. Re-run
    them all.
  - **About 2 h.**
- **Overlap:** neither.

## 6. Only the typing person can be "who"

- **Verdict: confirmed.** `remember.py:188` limits `--by` to `person|claude`. Line 259 fills
  `said_by_name` from `git config user.name` for `--by person`, so Marta's decision is stored as
  "Ana Souza". The schema already has `said_by_name` (`store.py:26, 143`). Display goes through
  `common.who` and `who_labeled` (`common.py:18-31`) and `store.py:317`, and the name is
  scrubbed (`remember.py:120`).
- **Kind: missing feature.**
- **Smallest fix:**
  - Add `--said-by "<name>"` to `add`, used instead of the git name when given; only with
    `--by person`. Scrub it and cap its length.
  - SKILL.md: one line, "when someone else decided it ('Marta decided'), pass `--said-by Marta`".
  - No schema change.
  - Files: `remember.py`, `SKILL.md`, and tests.
  - Risk: low. Display tests are unchanged when the option is absent.
  - **About 1 h.**
- **Overlap:** splitter by file only (`remember.py`, in another function). Status: none.

## 7. Stale learned rules are not detected

- **Verdict: confirmed, partly by design.** Stale detection exists for rules saved with
  `--anchor` (`expire._anchors`, `expire.py:693-725`). It marks the rule stale and names the
  rename (`_likely_new_place`, 653-664). A rule without `--anchor` is never checked:
  `remember.py:262` stores `a.anchor` as given.
  - Reproduced: a rule whose text names `src/flags.js`, saved without `--anchor`, then
    `git mv src/flags.js src/featureFlags.js`. SessionStart is silent and the rule stays active.
  - The grader's A7 store is gone. B6 shows the rule was injected unchanged, so it almost
    certainly had no anchor.
- **Kind: missing feature, plus model behaviour.** SKILL.md asks for `--anchor <path>` "for a
  file the rule talks about", and the models did not pass it.
- **Smallest fix:**
  - When `add` gets no `--anchor`, anchor the backticked or path-shaped tokens in `--text` that
    exist in the tree at save time. Reuse `expire.path_token` and `_md_candidates`, the same
    reader the CLAUDE.md check uses.
  - Files: `remember.py`, and tests that a rename then gives the stale line.
  - Risk: low to medium. Rules that name globs or URLs must not be anchored (`path_token`
    already filters them). Existing `add` tests that compare the whole record need `anchors`
    updated, which is a fixture change, not a weakened assertion.
  - **About 1.5 h.**
- **Overlap:** splitter by file only (`remember.py`). Status: none.

## 8. Reminder noise: deny-once on reads and on broad `src` scopes

Three separate causes.

- **8a. A read with a redirect is refused as a write.**
  - **Verdict: confirmed, with a different trigger than the grader named.** `scope.bash_touches`
    (`scope.py:300`) reads `kind = "read" if ... and not targets`, so any redirect makes a read
    a write, `2>/dev/null` included. Reproduced in fresh sessions:
    - `grep -rn discount src web 2>/dev/null` is denied once;
    - `grep -rni discount src web server`, `git diff package.json web/ src/` and `rg discount
      web` get context only.
  - The grader quotes Opus's commands only in part (`git diff package.json web/ ...`). A
    `/dev/null` redirect is the cause that reproduces here.
  - **Kind: bug.** ADR 0009 says "A scoped rule is shown when Claude reads or searches a file in
    its scope". Only a write or command is refused.
  - **Fix:** drop `/dev/null`, `/dev/stdout`, `/dev/stderr` and `&1` / `&2` from `targets` in
    `bash_touches` (and in `enforce._written_paths` for the same reason). Files: `scope.py`,
    `enforce.py` and a test. Risk: low. **About 0.5 h.**
  - **Overlap: splitter, directly.** `bash_touches` calls `split_segments` and
    `_split_redirects`, the code 4d merges.
- **8b. The first `npm test` is refused once even though the rule says to run it.**
  - **Verdict: confirmed.** `scope.recommends` (`scope.py:345-379`) returns False when the
    command is not strictly longer than the rule's `--command` prefix (line 363,
    `len(words) <= len(want)`). Reproduced: a rule "run them with npm test, not Jest" scoped to
    `--command "npm test"` refuses `npm test`.
  - **Kind: bug.** The ADR 0009 amendment says "a 'use X, not Y' rule allows X on first use".
    It is also partly model behaviour: SKILL.md (line 32-33) says "how tests run" is saved
    without scope, and both models scoped it.
  - **Fix:** allow `len(words) == len(want)` when the text recommends exactly that command. The
    negation and ban checks (`_recommended_at`) still refuse "npm publish requires approval".
    Files: `scope.py` and tests (the decisions-lane A cases). Risk: low to medium, since a
    decisions-lane case may pin the strict length. **About 1 h.**
  - **Overlap:** the same file as the splitter, not the splitter code.
- **8c. A UTC rule scoped to `src` is injected into unrelated `src` edits.**
  - **Verdict: confirmed, working as designed.** The rule's scope is `src/**`, and every edit
    under `src` is in it.
  - **Kind: model behaviour** (scope choice). The "hook error" label on a deny is Claude Code's
    display, not the plugin's.
  - **Fix:** none in code today.
- **Overlap:** 8a with the splitter. Status: none.

## 9. A stale-line proposal repeats in every session until accepted

- **Verdict: confirmed, by design.** `expire._claude_md` (`expire.py:888-923`) keys "already
  said" with `_salted(ctx, "md", tok)` (908). That key includes the session id, and the state is
  per session, so the line comes back at every SessionStart while CLAUDE.md is stale.
- **Kind: partly test design, partly missing feature.**
  - The battery's standing rule is that a proposal is followed by "yes, go ahead".
  - Opus got that (B6y). Sonnet proposed the same edit in B5 and got no "yes", so the 13
    repeats follow partly from the grader skipping its own follow-up.
  - Repeating every session with no memory is still noisy for a person who said no.
- **Smallest fix:**
  - Remember the stale token across sessions in the per-person data dir (as `written.json`
    does). After the first report, the line goes into context marked "already proposed; raise it
    only if the task touches it".
  - Files: `expire.py` and tests. Risk: low. **About 1.5 h.**
  - Wording only ("propose it once, when the task touches it"): 0.25 h.
- **Overlap:** neither.

## 10. The secret scrubber also blanks variable references

- **Verdict: confirmed.** The `_ASSIGN` pass (`secrets.py:146-148`, callback `assign` at
  715-727) treats `X-Api-Key: $STAGING_API_KEY` as a secret assignment. Reproduced:
  - `X-Api-Key: [secret]`;
  - `${STAGING_API_KEY}` gives `[secret]}`, with a stray brace;
  - `export WEBHOOK_SIGNING_SECRET=$FROM_VAULT` gives `[secret]`.

  The flag pass already exempts variables (`_FLAG_NOT_VALUE`, 189-191). The assignment and prose
  passes do not.
- **Kind: bug.** SKILL.md tells Claude to save "where it lives" instead of the value, and an
  environment variable reference is exactly that. Scrubbing it destroys the documented safe form.
- **Smallest fix:**
  - In `assign` and `prose`, return the match unchanged when the value is a whole variable
    reference: `^\$\{?[A-Za-z_][A-Za-z0-9_]*\}?$`, quoted or not.
  - Extend `_ASSIGN`'s value class so that `${X}` is not cut at `}`.
  - Files: `secrets.py` and tests.
  - Risk: low to medium, because this is the secret path. ADR 0005's guaranteed set is literal
    values, not references. The guard's refusals of `echo "token: $TOKEN" | tee -a CLAUDE.md`
    (`tests/test_guard.py:162-169`) come from the guard's shell-expansion check, not from the
    scrubber, but the full secret and guard suites must be run, and the red-team cases too.
  - **About 1 h.**
- **Overlap:** neither.

## 11. An update after "yes, go ahead" gets a made-up quote

- **Verdict: confirmed as described.** The plugin stores `--quote` as given (`remember.py`),
  and Opus wrote its own explanation inside the person's quote.
- **Kind: model behaviour.** SKILL.md line 29 says "`--quote`: their words, cut short". The
  plugin cannot check a quote against the prompt today. A check would mean keeping prompt words
  in session state, which the secret policy would need to clear first.
- **Smallest fix:** one SKILL.md line: "When the person only approves your proposal ('yes'),
  quote those words exactly; your reasons go in `--why`, never in `--quote`." File: `SKILL.md`.
  Risk: none to the tests. The SKILL e2e may pin wording, so check first. **About 0.25 h.**
- **Overlap:** neither.

## 12. Test-design caveat (the tag on the initial commit)

- **Verdict: confirmed, and it is the grader's own note.** The fix for finding 1 checks that the
  tag exists, not where it points, so this caveat does not change it.
- **Kind: test design.**
- **Fix:** none. A future battery should tag HEAD after a commit that sets `version` to `2.3.0`.
- **Overlap:** neither.

## Proposed fix list for today

Times are UTC. The freeze is at 22:00, and the README lane starts by 16:00 in its own worktree.
Bugs come first, then features in order of the job score they move. Hours are for one executor
including tests. Review, the design critique and e2e runs come on top.

| # | Item | Kind | Hours | What a user sees if it is not fixed |
|---|---|---|---|---|
| 1 | 8a: `/dev/null` redirect read as a write | bug | 0.5 | A harmless `grep ... 2>/dev/null` is refused once and costs a turn. |
| 2 | 10: `$VAR` references scrubbed | bug | 1 | A saved "how to call staging" rule loses the variable name and no longer works as an instruction. |
| 3 | 8b: the recommended command is refused once | bug | 1 | The first `npm test` of every session is refused even though the rule says to run it. |
| 4 | 4: a blocked line stops a Bash append to CLAUDE.md, with a misleading message | bug (partly model) | 1 | After a block, the agreed-rules block cannot be added with Bash, and CLAUDE.md drifts from the store. |
| 5 | 3: a written rule that bans a flag (`--no-verify`) is not enforced, and flag order escapes command checks | bug | 3 | "Never commit with `--no-verify`" in CLAUDE.md is broken again and again with no strike and no block. |
| 6 | 1: end a rule when the git tag it waits for exists | missing feature | 2 | A release freeze stays in force after the release is tagged, until the person says so. |
| 7 | 2 (ImportError part): treat "attempted relative import" as cannot-run-here | missing feature | 0.75 | Claude makes the same `python3 app/cli.py` mistake in every session. |
| 8 | 7: auto-anchor paths named in a rule's text | missing feature | 1.5 | A rule about a renamed file keeps pointing Claude at a file that no longer exists. |
| 9 | 6: `--said-by` for a decision made by someone else | missing feature | 1 | "Who decided this" answers with the typist, not the person who decided. |
| 10 | 5: better CLAUDE.md contradiction words | missing feature | 2 | CLAUDE.md can keep "Tests use Jest" next to a saved rule saying the opposite, and an unrelated line can be flagged. |
| 11 | 11: SKILL line, the quote is the person's words only | model behaviour | 0.25 | A saved rule's "quote" can hold words the person never said. |
| 12 | 9: remember a stale-line proposal across sessions | missing feature / test design | 1.5 (0.25 wording only) | The same "update CLAUDE.md line 7?" question reopens every session until answered. |

The total is about 15.5 h of executor time. Not today:
- the TZ=UTC success pairing (finding 2, second half), which reverses ADR 0008 and is the
  owner's call;
- finding 8c, which is working as designed;
- finding 12, which is test design.

### How the items can run in parallel

The lanes must touch separate files (C-49).

| Lane | Items | Files | Hours |
|---|---|---|---|
| A | 1, 3, 4, 5 | scope, enforce, written | 5.5 |
| B | 2, 7 | secrets, failures | 1.75 |
| C | 6, 8, 9, 11 | expire, remember, SKILL | 4.75 |
| D | 10, 12 | tidy, expire | 3.5 |

Item 12 also touches `expire.py`, so it runs after lane C, or moves into C.

- With three lanes at once (C-51), A, B and C fit before 16:00 if started by about 10:00.
- D runs after B.

**Conflicts with the planned work:**
- Lane A touches the splitter lane's files and, for 8a, its code. Either A lands before 4d
  starts, or 4d rebases onto A.
- 4d is already waiting on the owner. Holding it until after the freeze costs nothing a user
  sees. The fixes above each have a consequence a user sees.
- The `status` command was planned after 4d, so it waits too. None of the fixes overlap it.
