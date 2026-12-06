# S8 lane "adr": audit

Model: Opus 5.5 (claude-opus-5-5). Branch `docs/adr`, from main at 121e21e. Documentation only;
no code changed, nothing new decided. Not pushed.

## What was written

`docs/adr/README.md` (index) and 17 ADRs:

| ADR | Decision | Decided by |
|---|---|---|
| 0001 | No model calls, no network calls | author (design); owner kept it in the S8 README item |
| 0002 | Python 3.9 stdlib runtime over Node, bash, perl | author (design, after the planning draft) |
| 0003 | One JSON file per rule in `.say-once/`, committed | author (layout); owner (committed) |
| 0004 | Hooks notice, Claude writes, one guarded write path | author (design and critique) |
| 0005 | Secret policy: guaranteed classes, prose best effort, S8 blocker rule | owner, with the author's scrubber design |
| 0006 | `.env` value rules and harmless exceptions | owner; one narrowing by the author while away |
| 0007 | Commit hashes redacted unless git confirms a commit | owner, 2026-12-05 |
| 0008 | Failures keep the signature only, never output | author (design and critique) |
| 0009 | Refuse once, narrowly; "use X" amendment | owner, 2026-12-04 and 2026-12-05 |
| 0010 | Remind, two strikes block, only the person lifts | author (design, S4); owner extended in S8 |
| 0011 | Stop backstop at most once per turn | owner, 2026-12-04; confirmed 2026-12-05 |
| 0012 | The plugin never rewrites CLAUDE.md itself; never leads to the global one | author; confirmed and extended by owner 2026-12-05 |
| 0013 | Scoped rules only in `.say-once/`, not `.claude/rules` | author (plan section 8); recorded as owner decision |
| 0014 | Allow-list guard over deny patterns (the hardening lesson) | author while the owner was away; PATH limit by owner |
| 0015 | One fix round per slice | owner, 2026-12-04 |
| 0016 | `plan/` committed, task and audit files included | owner, 2026-12-04 |
| 0017 | Merge commits only; never squash, rebase or force-push | owner (and the challenge brief) |

Each ADR's "Decided in" names files, sections, and the commit or pull request found with
`git blame` and `git log --merges`. Commit a70d716 is one of PR #1's commits
(corrected in the fix round; it did not land directly on main).

## Where the code disagrees with a recorded decision (checked against main at 121e21e)

1. ADR 0002: the S7 item "without Python, CLI calls print one line and exit 1" is not built;
   `bin/say-once` exits 0 silently for CLI calls too.
2. ADR 0005: the S8 red team's blockers BL1-BL4 (ordinary routes for a `.env` value into an
   instruction file) are open on main; the `redteam-fix` lane is planned, not landed.
3. ADR 0006: the code narrows the owner's rule: short suffix words (PW, PIN, PAT, SEED and others)
   mark a key secret only as its last part, and a letters-only value under 6 characters under such
   a key is not matched. Recorded as an author decision while the owner was away (secrets-instr
   revision 3), but it differs from the owner's line "always redacted under a key that looks
   secret". "Short letters-only word" is up to 16 letters in the code.
4. ADR 0007: the commit-hash exception is not built; the S8 `decisions` lane (item B) builds it.
5. ADR 0009: the "use X, not Y allows X" amendment is not built; a command that follows the rule
   is still refused once (S8 `decisions` lane, item A).
6. ADR 0010: command rules get no check at `add`, so the hook never strikes them by itself, against
   the owner's S8 "strikes without a complaint" (S8 `job6` lane).
7. ADR 0012: `remember.py` still prints "This rule is global, so it belongs in CLAUDE.md", which can
   read as the person's global file (S8 `job6` lane).

## Not traced to a source

- Rust as a runtime alternative: no record discusses it. ADR 0002 lists only the alternatives the
  records name (Node, bash without jq, perl) and says so.
- The owner's request also named "Python stdlib over Node or Rust"; that phrasing is the owner's
  message to this lane, not a record.

## Gates

- `./check`: all PASS, no FAIL, run with the ADRs staged and again after this audit.
- Every ADR describes secret shapes in words; no literal token prefix or private-key header.

## Landing review

Model: Opus (claude-opus-5-5), a fresh context that did not write the lane.

Checked:
- Scope: `git diff main...HEAD --stat` touches only `docs/adr/` (17 ADRs and README.md) and
  `plan/s8/adr/audit.md`. No code changed.
- Required topics: all covered (0001, 0002, 0003, 0004, 0005, 0009, 0010, 0012, 0013, 0014, 0017).
- Every "Decided in" pointer opened: `plan/plan.md`, `plan/critique.md`, `plan/slices.md` (with
  `git blame` to its commits and `git log --ancestry-path` to the first merge), the S7/S8 task,
  critique and red-team files, the earlier `plan/waiting-for-paulo.md` (e884967), the challenge
  brief at 2f0587b, and the plan files each PR touched (`gh pr view <n> --json files`).
- Code claims read on main (121e21e): `bin/say-once`, `hooks.json`, `main.py` (module order, env
  file, scrub of every answer), `gitrun.py`, `secrets.py` (harmless values, suffix-only keys,
  `_MIN_PLAIN_WORD`, forms), `guard.py` (`_FIND_READERS`, `xargs`), `store.py` (watch, unlink),
  `remember.py`, `tidy.py`, `backstop.py`, `enforce.py`, `failures.py`.
- Rust: appears in no record (only as test prompts); ADR 0002 says so plainly and lists only the
  recorded alternatives. Correct handling.
- Index matches the 17 files, numbers, titles and status dates.
- Names: "Paulo" appears only inside quoted section titles and the file name
  `plan/waiting-for-paulo.md`, which the pointers need. No pronouns guessed. The secret-shape grep
  hits only the word "task-" in ADR 0016 (prose about the pattern, not a secret).
- `./check`: all PASS.

Findings:
1. False pointer: commit a70d716 did not land "directly, before the first pull request"; it is one
   of PR #1's commits (`gh pr view 1`) and is not on main's first-parent line. ADR 0001 line 35:
   "(commit a70d716, before the first pull request)" -> "(commit a70d716, PR #1)". ADR 0002 line
   42: "commit a70d716, before the first pull request." -> "commit a70d716, PR #1.". The audit's
   sentence "Lines from commit a70d716 landed on main directly, before the first pull request, so
   they carry a commit, not a PR number." is wrong the same way.
2. ADR 0001 Status: "2026-12-06 in the record" is wrong: item 6 carries no date and sits under
   "Owner decisions (2026-12-05, about 23:50 UTC)" (13d5459, PR #31); the 2026-12-06 date belongs
   to item 4 and the Three additions. Replace `("no network" badge, 2026-12-06 in the record)` with
   `("no network" badge, recorded with the owner decisions of 2026-12-05)`. In "Decided in", the
   "Three additions" say nothing about network: replace the third bullet with
   "- `plan/slices.md`, "S8: the last feature phase", item 6 (PR #31)."
3. ADR 0001 Decision: "The code runs only local, read-only `git` commands." is a code fact, not a
   recorded decision. Delete it there and add to Consequences: "- Matches the code: the only
   program the plugin runs is `git`, through `gitrun.py`, for read-only calls."
4. ADR 0001 Consequences misses a difference from the record: the critique cut the contradiction
   detector, but since S6 `tidy.py` has a word heuristic (`contradicts`) that points out possible
   contradictions between rules and against hand-written CLAUDE.md lines. Add: "- **Differs from
   the critique's cut:** since S6, `tidy.py` points out possible contradictions with a word
   heuristic (`contradicts`), for Claude to judge; the script never decides that two rules
   contradict."
5. ADR 0003 invents a reason: no record says one `rules.json` was dropped for write contention or
   file-disjoint lanes; plan section 7 only takes "one file per rule" from the planning draft.
   Replace the bullet with "- **One `rules.json`** (plan v1): replaced by one file per rule, taken
   from the planning draft (plan section 7); the record gives no further reason."
6. ADR 0006 "Decided in": the `.env` values line comes from commit f44024e (git blame), not
   a70d716. "(commits a70d716 and 8a33718, PR #1)" -> "(commits f44024e and 8a33718, PR #1)".
7. ADR 0008 Consequences should note the recorded gap: `plan/s8/jobs-2-3/TASK.md` ("The gap,
   probed on main") shows a piped failing test is missed when the output is longer than the
   `tail` window. Add: "- **Not complete today:** a piped failing test whose banner falls outside
   the `tail` window is not noticed; the S8 `jobs-2-3` lane closes it (planned, not landed)."
8. ADR 0010 misreads critique O7: it is about a hand-written CLAUDE.md rule needing three breaks
   before a block, not about a three-strike threshold. Replace "- Three strikes: graders would stop
   at two (critique O7)." with "- Leaving a broken hand-written CLAUDE.md rule out of the store, so a
   block needs three breaks: graders would stop at two (critique O7); the plan imports such a rule
   with one strike (S4)."
9. ADR 0011 says "Matches the code" but misses a Stop block in the code: `tidy.on_Stop` blocks once
   after a save that may contradict another rule (`plan/s6/TASK.md`, the `tidy_pending` item). Add
   to Consequences: "- S6 added one more Stop block: after a save that may contradict another rule,
   `tidy.on_Stop` blocks once. It also yields to `stop_hook_active`, so Stop still blocks at most
   once per turn."
10. ADR 0012 Alternatives: "and a second writer outside the guarded Edit path" is not in the record,
    and the alternative the owner actually weighed is missing. Change the first bullet to "- The CLI
    writes the block into CLAUDE.md directly: no review by the person (plan section 3 J5)." and add
    "- The plugin replaces a secret's line in CLAUDE.md itself: offered to the owner on 2026-12-05
    (`plan/waiting-for-paulo.md` at e884967); the owner kept "it reports, and the person accepts
    the fix"."
11. ADR 0014 pointers are wrong: the stand-alone or `/bin` rule is hardening-2 revision 10 (PATH in
    7-9), and the task files landed through PR #25 and PR #28 (PR #24 and PR #26 touched only the
    audits under `plan/`). Status: "hardening-2 revisions 4 to 6" -> "hardening-2 revisions 4 to
    10". "Decided in": "revisions 4, 5 and 6 (PR #24)" -> "revisions 4 to 10 (PR #25)";
    "`critique.md`, item 2 (PR #26)" -> "`critique.md`, item 2 (PR #28)".
12. ADR 0015 understates and mislabels. hardening-2 ran fix rounds through "fix round 9 review"
    (revisions 2 to 11 of its TASK.md), not "one narrow extra round". Replace "and one narrow extra
    round in hardening-2 that the author chose over landing on a "rework" verdict, recorded in
    "Decided while Paulo was away" as outside the rule." with "and hardening-2, which ran nine
    rounds past the first (revisions 3 to 11 of `plan/s7/hardening-2/TASK.md`); the first of them is
    recorded in "Decided while Paulo was away" as outside the rule." The two-round stop is new in
    S8, not a restatement: "(S8 restatement)" -> "(owner, S8, 2026-12-05)", and add "; extended
    2026-12-05" to the Status line and the index row.
13. ADR 0016 Context invents a reason: no record says "the process is part of what is judged".
    Replace "For a hackathon entry the process is part of what is judged: how the plugin was
    designed, critiqued, built and reviewed." with "For this repository the owner decided
    otherwise; the record states the override, not a reason." Also drop ", and the audit deleted on
    review: leaves no trace of the process" reasoning in Alternatives -> "- The global rule
    (gitignored, audit deleted on review): overridden by the owner for this repository."
14. ADR 0017 Context invents a reason: delete "Squash or rebase merges also flatten or rewrite which
    slice brought which change and when." and in Alternatives replace "flatten or rewrite history"
    with "excluded by the challenge brief".

Verdict: fix

## Fix round

Model: Opus (claude-opus-5-5). Every finding applied with the review's wording; nothing else changed.

1. ADR 0001 and 0002 point to "commit a70d716, PR #1"; the audit's sentence about a70d716 is corrected.
2. ADR 0001 Status dates the badge with the owner decisions of 2026-12-05; its third pointer is item 6 (PR #31) only.
3. ADR 0001: the `git` sentence moved from Decision to Consequences as a code fact (`gitrun.py`).
4. ADR 0001 Consequences: added the difference from the critique's cut (`tidy.py`'s `contradicts` heuristic).
5. ADR 0003: the invented reason for dropping one `rules.json` replaced with the recorded origin only.
6. ADR 0006: the `.env` line's commit is f44024e, not a70d716.
7. ADR 0008 Consequences: added the piped-test gap beyond the `tail` window (S8 `jobs-2-3`).
8. ADR 0010 Alternatives: critique O7 restated as the hand-written CLAUDE.md rule needing three breaks.
9. ADR 0011 Consequences: added `tidy.on_Stop`'s block after a possibly contradicting save.
10. ADR 0012 Alternatives: invented "second writer" reason removed; added the secret-line replacement the owner declined.
11. ADR 0014: revisions 4 to 10; pointers PR #25 and PR #28.
12. ADR 0015: hardening-2's nine extra rounds stated; two-round stop dated to the owner's S8 line; Status and index say "extended 2026-12-05".
13. ADR 0016: invented reason removed from Context and Alternatives.
14. ADR 0017: invented reason removed; the alternative is "excluded by the challenge brief".

## Re-review

Model: Opus (claude-opus-5-5), the same reviewing context as the landing review, not the writer.

Checked `git diff cc9628d..HEAD` (be5ebbf): all 14 findings are applied with the review's wording,
and the README index row for 0015 now says "extended 2026-12-05". Nothing else changed in
`docs/adr/`. The audit changes are the corrected a70d716 sentence and the "## Fix round" section.
No new unrecorded reason appeared. The secret-shape grep still hits only the word "task-" in ADR
0016. `./check`: all PASS.

Non-blocking notes, for a later docs pass if wanted:
- ADR 0015's lead-in "Extra rounds happened only under the stated exceptions" no longer fits its
  own list, which now says that hardening-2's extra rounds were outside the rule. A truer lead-in:
  "Extra rounds are recorded:".
- A few edited lines are not re-wrapped (ADR 0001 Status and Consequences, ADR 0016 Context).
  This is cosmetic.

Verdict: land
