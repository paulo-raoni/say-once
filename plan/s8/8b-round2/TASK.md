# S8 lane "8b-round2": a recommended command goes through on first use (second round)

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main.

Source: the owner's answers of 2026-12-06: "8b: yes. A recommended command goes through on first
use, and test 23 changes by this ruling. A forbidding rule still refuses: add a test and
mutation-check the polarity." And, about 21:00 UTC: "8b, a second round ... The macOS fix no longer
holds its file."

History (on branch `feat/s8-learn-import`, kept unlanded): part B is commits 63e444f ("let a
recommended command equal to the rule's prefix through on first use") and 3d58d58 ("refuse a
conditional rule's bare command once, as main did"), in `solution/lib/say_once/scope.py` and
`tests/test_s8_decisions.py`. Its re-review (`plan/s8/learn-import/audit.md` on main, "Re-review
after the fix round") said land part A only, because:
- finding 2: `_ALTERNATIVE` cuts from "not" / "instead of" / "rather than" to the end of the sentence
  (`[^.;!?]*`), commas included, so a condition after the rejected alternative is erased. Allowed,
  but refused once on main: "Use `npm publish`, not `yarn publish`, and only after approval"; "Use
  `npm publish` instead of yarn, but only with the owner's approval"; "Run them with `npm test`, not
  Jest, and only in CI". Fix wanted: stop the cut at a comma too (`[^.,;!?]*`), and pin these.
- finding 3: synonyms slip past `_CONDITION_WORDS` ("provided", "as long as", "pending", "has to
  okay it" in a second sentence, a dash): a word list's open end. A known limit, listed later by the
  README lane, not here.
- finding 4: the grading case ("Run them with `npm test`, not Jest", scoped to `npm test`) and "Use
  `npm publish`" are allowed on first use, as wanted.

## Setup
Branch `feat/s8-8b`, worktree `.worktrees/8b`, from main. Bring part B in with
`git cherry-pick 63e444f 3d58d58` (resolve against main if needed; the macOS fix changed
`relpath_of` in scope.py, a different function). Audit `plan/s8/8b-round2/audit.md`, committed,
model recorded. Owns `scope.py` (the recommend/condition code only) and `tests/test_s8_decisions.py`
plus one new test file if needed. Not README.md. Never `git stash`.

## Change
1. Finding 2's fix: the alternative cut stops at a comma; pin the three texts as must-refuse-once and
   the grading case and "Use `npm publish`" as allowed.
2. Add the common synonyms the re-review found where a word is enough ("provided", "as long as",
   "pending", "unless", "approval", "approve", "okay"): refuse once on first use. A condition in a
   second sentence stays a known limit; say so in the audit with one pinned example (as allowed, with
   a comment that it is the known limit, not desired).
3. The forbid polarity (the owner's words): a forbidding rule ("never run X", "don't use X") still
   refuses on first use. A test for each polarity; the mutation flips the polarity check.
Prediction written first for each mutation, then revert.

## Gates
The suite (timed, 60 s), `SAY_ONCE_TEST_NO_GIT=1`, `tests/run-py39`, `./check`, `git merge-tree`.
Live on Sonnet: `tests.e2e.test_s2_scope` (one run). Conventional Commits, no attribution, clean
tree, no push. Aim for 90 minutes.

---

## Revision 1 (author, after `plan/s8/8b-round2/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/8b-round2/critique.md` (main checkout,
read-only) in full; every finding's change applies. In particular:
- The cherry-pick's only conflict is `plan/s8/learn-import/audit.md`: keep main's side.
- Owns also `tests/test_s8_learn_import.py` (63e444f changes it).
- Synonyms: add only the missing ones; match "as long as" as a phrase.
- Drop the "second sentence" limit; the pinned known-limit example is a synonym outside the list.
- Live gate: instead of `test_s2_scope`, run the hook on a scratch project for the pinned texts (one
  allowed, one refused once, one forbidding) and record the outputs.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

The review found that a deny-list of condition words cannot be closed: colons, dashes, brackets and a
bare "and" after the alternative cut the condition away; consequences ("it breaks") and spellings
("OK", "okayed", "needed") slip through. All of these were refused once on main. Switch the first-use
pass from a deny-list to an **allow-list of shapes**: a rule's command goes through on first use only
when the whole rule text (case-insensitive, trailing period allowed) is one of:
- `<verb> <cmd>` where verb is one of: use, run, prefer, always use, always run;
- `<verb> them with <cmd>` / `<verb> it with <cmd>`;
- either of the above followed by exactly one rejected alternative: `, not <alt>`, ` not <alt>`,
  ` instead of <alt>`, ` rather than <alt>`; or `instead of <alt>, <verb> <cmd>`;
where `<cmd>` is the backticked command equal to the rule's command and `<alt>` is one backticked
command or one bare word (letters, digits, `.`, `-`, `_`). Anything else, any extra word or
punctuation, refuses once exactly as on main. Keep the existing deny-side code only if it is still
needed for something the allow-list does not cover; say which in the audit, and remove what becomes
dead.
Tests: keep every pinned allowed text that fits the shapes (the grading case "Run them with `npm
test`, not Jest" and "Use `npm publish`"); every text in the landing review's findings 1-4 becomes a
must-refuse-once row (take them from the audit, at least 15); the forbid-polarity tests stay. The
known-limit example changes: say in the audit what the allow-list now misses (recommendations phrased
any other way are refused once, as on main: safe, possibly annoying) with one pinned example.
Mutation, prediction first: widen the allow-list by one shape (for example allow any trailing text)
and show the review's texts go red. Real hook runs for five of the review's texts and the two allowed
ones. Gates as before; keep the suite under 60 s (it is at about 54 s; time it). One fix round; aim
for 90 minutes.
