# Critique: plan/s8/readme-restructure/TASK.md

Critic: Opus 5.5 (`claude-opus-5-5`), fresh context, did not write the task. Read-only on main at
d216744; no scratch files were created.

## Verdict: accept with changes

The repo claims hold: #86 and #87 are what the task says, neither touched README.md, and the
structure fits under 200 lines with room to spare. The lane does not share a file with the lanes in
flight. Two claims are wrong (which files link to README anchors, and what `./check` requires).
Four gaps would let a correct executor produce a wrong README: the user-facing "See Troubleshooting
in the README" message, the "no network" badge promise, the 5 to 7 user limits in the plan, and the
with-Git-Bash Windows case. The "nothing lost" proof needs a tolerance rule to be workable.

## What was checked and holds

- #86 (merge 44b7ea4) changed `hooks.json`, ADR 0018, `docs/adr/README.md`, `plan/look.md` and
  tests, and did not touch README.md. ADR 0018 says that without Git Bash, PowerShell reads the
  polyglot line, exits 0 with empty stdout, and say-once is "silently off". The task's Install fact
  is right.
- #87 (merge d216744) changed only `scope.py` and tests. At equal length, `recommends` now returns
  `_plain_shape(...)`: the whole text is `<verb> [them|it with] `cmd``, optionally followed by one
  alternative after `, not` / ` not` / ` instead of` / ` rather than`, or written as
  `instead of <alt>, <verb> `cmd``. `_ALT` accepts one bare word, so "use `x`, not yet" passes. The
  known limit in the task is right.
- README line 174 ("The rule's exact own command is still refused once.") is now false for the
  plain shapes. Neither PR updated the README, so the task's "find and fix" is needed.
- 200 lines: today's Install is 22 lines and Try it is 37. The task's list adds up to about 140 to
  150 lines, and about 160 with the limits block of finding 4. It fits.
- File-disjoint: `fix/s8-redact-middle` touches `secrets.py`, `tests/test_s8_redact_paths.py` and
  its audit, and its task says "Not README.md". `feat/win-native` touches `state.py`,
  `tests/test_s8_win_lock.py` and its audit. Neither touches README.md or `docs/`. Worktree
  `.worktrees/readme` exists at d216744 on `docs/s8-readme-restructure`. It has `TASK.md` at its
  root (ignored), but not `plan/s8/readme-restructure/` (untracked on main).
- Gates: `./check`, `wc -l` and `git merge-tree` all run. The link check has no tool in the repo,
  so the executor writes it (see finding 7).

## Findings

1. **Wrong claim: no file links to a README anchor.** Evidence: `git grep -nE 'README(\.md)?#' --
   ':!README.md'` finds nothing. The ADRs and `plan/look.md` name README sections in prose only:
   0001:27 "The README's 'Network' section", 0015:25 "the README's known limits", 0002:32, 0003:35,
   0005:26, and look.md:29-31. Change wanted: in item 4, replace "anchors ... including links from
   `docs/adr/*.md`, `plan/look.md`" with: "No file outside README.md links to a README anchor (as of
   d216744). These files name README sections in prose: ADR 0001, 0002, 0003, 0005, 0015 and
   `plan/look.md` step 5. List each one in the audit with the section's new place. Do not edit
   them." The in-README anchors (Contents, and the links to `#install`, `#troubleshooting` and
   `#known-limits` at lines 18-30, 50, 59, 70, 182, 313, 314 and 690) become cross-page links.

2. **Gap: a user-facing message and a test point at "Troubleshooting in the README".** Evidence:
   `solution/bin/say-once:45` prints "say-once is off: Python 3.9+ not found. See Troubleshooting
   in the README.", and `tests/test_s8_status.py:181` asserts "Troubleshooting". The executor may
   not touch either, and `feat/win-native` will later own `bin/say-once`. If Troubleshooting moves
   wholly to `docs/limits.md`, that message points nowhere. Change wanted: README.md keeps a
   `## Troubleshooting` heading. It holds at least the "Python 3.9+ not found" case, or one line that
   links to the full page. The audit records why.

3. **Gap: the "no network" badge is a recorded promise.** Evidence: ADR 0001 line 4 keeps no-network
   "as a public promise in the S8 README item ('no network' badge, recorded with the owner decisions
   of 2026-12-05)", and `plan/s8/readme/TASK.md:44` lists the four honest badges. Item 1 of the task
   names only "the CI badge", so an executor could drop the other four. Change wanted: "the five
   badges as today (plugin, Python 3.9+, no network, MIT, tests)". The README also keeps one plain
   sentence that it makes no network calls, with a link to the Network section's new place.

4. **Gap against the plan the task cites.** Evidence: `plan/slices.md:520-526` (the session's record
   of this item) says the README "keeps the 5 to 7 limits a user would hit, with a link". It also
   says the full known limits are "grouped by kind" and Windows "works through WSL2 (verified)". The
   task leaves out the 5 to 7 limits. Its "text unchanged except links and headings" forbids
   grouping, unless group headings count as headings. Change wanted: add to item 1 "Limits you will
   likely hit: 5 to 7 one-line limits copied from Known limits, and a link". Say whether grouping
   the moved limits under new subheadings is allowed (it is, as a heading change, with the order
   inside each group kept). I could not find the owner's own words for the 2026-12-06 request in
   `.worklog/` or `plan/`. The task's "Source" line and `plan/slices.md` are session text. If the
   owner's message differs from slices.md, the planner settles it.

5. **Gap: the Windows facts cover only the no-Git-Bash case, and the task adds a planning time.**
   Evidence: README:448 says native Windows is "not supported (it needs `fcntl`)", and
   `state.py:11` imports `fcntl`. With Git Bash the wrapper runs Python and the import fails. Nothing
   on main documents what Claude Code then does, and no test shows it. The task gives the no-Git-Bash
   fact only. It also asks for "decision Tuesday 12:00 CET", a time that goes stale in the hand-in and
   that `plan/status.md:28` already schedules for a final README pass. Change wanted: item 3 also
   updates the Verified table row (README:448), not only Install. For native Windows with Git Bash,
   it states only what is verified ("not supported, it needs `fcntl`"), never a claim about blocking.
   It writes "planned on its own branch" without a clock time, unless the owner asked for the time.

6. **The "nothing lost" proof needs a tolerance rule, or it fails on legitimate changes.** Item 2
   allows link and heading changes, and item 3 rewrites some sentences on purpose (README 47, 49,
   174, 448, and others the executor finds). A verbatim line match also breaks on any rewrap. Change
   wanted: the scratch script splits the old README into paragraphs and table rows, then normalizes
   each one: collapse whitespace, replace `[text](target)` with `text`, and drop heading markers. It
   looks for each in the concatenation of the new README.md and `docs/*.md`, normalized the same
   way. Any unmatched paragraph must appear in an audit table of item 3 rewrites (old text, new text,
   the code line that proves the new text). Any other unmatched paragraph is a failure. Count matched
   and unmatched in the audit, and make the check fail once on a deliberately dropped paragraph
   (C-27).

7. **The link-check gate is underspecified.** No tool in the repo checks links. Change wanted: the
   script resolves relative file targets and `#anchor` fragments with GitHub's slug rule (lowercase,
   punctuation dropped, spaces to `-`, so `A rule's life` -> `a-rules-life`, `What it writes, and
   where` -> `what-it-writes-and-where`). It covers README.md, `docs/*.md` and the moved pages'
   links into `docs/adr/` and `plan/`. It is made to fail once on a planted bad anchor, and its
   output is summarized in the audit.

8. **Wrong claim: what `./check` requires.** Evidence: `check` only fails when README.md is empty
   or starts with `# Never say it twice`. "what it writes and where" is the fix hint, which follows
   the challenge brief. Change wanted: reword item 1 to "the challenge brief, echoed in `./check`'s
   hint, asks the README to say what it does, how to install it, what it writes and where".
   Keeping a short "What it writes" in README.md is still right.

9. **No visible result is named (C-76).** Evidence: the task names gates only. Change wanted: the
   visible result is README.md and `docs/how-it-works.md` rendered, with the Mermaid diagram showing.
   For example, render with `gh api markdown -f mode=gfm -F text=@README.md` to HTML in the
   scratchpad and open it, or view the pushed branch later on GitHub. The audit records where it was
   seen. Mermaid is not rendered by `gh api markdown`, so the diagram is checked by its syntax, and
   the audit says it was not seen rendered.

10. **Small wording conflicts.** (a) "No code, no tests, no plan files", but the audit is
    `plan/s8/readme-restructure/audit.md`: say "no plan files except your audit". (b) The task never
    says to keep "Before and after" in README.md; it is not in the owner's list, so it moves. Say so,
    to avoid a guess. (c) `docs/img/` holds only `.gitkeep`; the hero slot as an HTML comment is
    right. (d) The line in README:465-466 about `tests.e2e.test_s3_failures` failing on Sonnet after
    a refusal of `npm test` may have changed with #87. The executor may not claim it either way
    without a run: move it unchanged and flag it in the audit for the final README pass.
    (e) Follow-up after the lane, not in it: when #88 or `feat/win-native` lands, their README facts
    (the random-path limit and Windows) will live in `docs/limits.md` and the Verified table. Those
    lanes' later doc edits must target the new files.

## Not built beyond the ask

Nothing in the task goes past the request: docs only, no code, no new tooling kept in the repo, and
the scripts stay in the scratchpad. The three-hour aim is reasonable for about 700 lines moved, a
proof script and a link script.
