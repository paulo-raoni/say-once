# README short: rewrite README.md to about 70 lines, losing nothing (branch `docs/s8-readme-short`)

## Why (owner, 2026-12-07)

The README is too long for a first-time reader (172 lines, 1,609 words) and repeats itself. Rewrite it
to about 70 lines. Nothing is lost: every detail that leaves goes to the `docs/` page it belongs to,
if it is not there already.

## Structure (the owner's, in this order)

1. Title, badges, the two-sentence pitch, the GIF, caption "*Recorded with vhs from real sessions;
   waits cut.*"
2. Install: the one-line command once, then one line: "macOS or Linux (on Windows, use WSL2), Python
   3.9+. Start a new session after installing." Link to docs/verified.md for what was verified. Move
   the two-step form, the unverified `/plugin` forms, the Windows paragraph and `./try-plugin` to docs.
3. Try it: three steps only. Run `/say-once:status`. Say the pnpm sentence. Run `/say-once:rules`
   (with the image `docs/img/rules.png`). Move the block walkthrough (old step 4) to
   docs/how-it-works.md.
4. The six jobs table, as it is. Drop "A rule's life in five steps"; keep one line linking to the
   diagram, and one line saying rules already written in CLAUDE.md are enforced too.
5. What it writes: three bullets: rules in `.say-once/rules/` (commit them); its own state in the
   plugin data folder; it never edits CLAUDE.md itself, Claude proposes the change. Then: no network,
   no model calls, secrets scrubbed before anything is stored or printed. Links.
6. Limits: the three a user will actually hit, one line each, then the link to docs/limits.md. Drop
   any limit that a merged or open PR fixes (the `timeout` wrapper is fixed by #106). Say "keep only
   rules in .say-once/" as advice, not as a warning about deletion.
7. Troubleshooting: just a link plus the one most common case (no Python 3.9+). The rest of the old
   Troubleshooting section moves to a docs page (an existing one if it fits, else
   docs/troubleshooting.md; check `./check` allows the new file).
8. More: the doc links. License.

## Rules

- Work in `/home/raoni/projects/say-once/.worktrees/readme-short`. Start by merging `origin/main`
  (another PR may have landed the caption).
- Before writing, list every fact, command, number and link in the old README (a table in the
  audit: fact, old README line, where it lives now: README line or docs file:line). Every row must
  land somewhere; a moved fact gets its docs line only if that page does not already say it.
- Check every number and claim against current main: the test count (run `tests/run_parallel.py` and
  use its count, rounded the way the README rounds), Claude Code versions, the hook list, the paths.
  Say nothing the code does not do.
- Do not touch `docs/adr/`. Keep every existing anchor that other pages link to, or fix the links
  (run a relative-link and anchor check over README.md and docs/*.md).
- The README must render on GitHub (check with `gh api markdown -f text=@README.md` or equivalent
  and look at the output).
- Gates: `./check`, the link check, the suite. Commit `docs: shorten the README and move detail to
  docs`. Write `audit.md` beside this file in the worktree. Clean tree; no push.
- Note for the author: `feat/win-native` (not on main) edits the README's Windows paragraph; after
  this lands, its Windows text belongs in the docs page that receives the Windows paragraph.

---

## Revision 1 (author, after `critique.md`, verdict accept with changes; this section wins)

Read `/home/raoni/projects/say-once/plan/s8/readme-short/critique.md` (main checkout, read-only). Decisions:
1. Troubleshooting lives in `docs/limits.md#troubleshooting`; no new page. Add there the three facts
   it lacks (critique 1). The README keeps a heading named exactly "Troubleshooting"
   (`solution/bin/say-once:49` and `tests/test_s8_status.py:181` depend on it).
2. #106 is open and fixes only the wrapper part of the guard limit. The README drops the guard-bypass
   line (it is not among the three); do NOT edit the wrapper lines in `docs/limits.md` (#106 rewrites
   them).
3. Homes for install detail as the critique proposes: two-step form, `/plugin` forms and their evidence
   in `docs/verified.md`; the Windows paragraph is already in docs (write nothing new); `./try-plugin`
   in `docs/design.md` "How it is built". Keep the README heading "Install" so `#install` links hold.
4. Old step 4 goes to `docs/how-it-works.md` section 6 as a short example; "A rule's life" is the
   diagram at `how-it-works.md#a-rules-life`.
5. Route the facts of critique 5: "most output goes to Claude" to how-it-works; steps 1 and 3 detail to
   how-it-works; the permissions pointer in More; the test count to `docs/verified.md` (from a fresh
   `tests/run_parallel.py`).
6. Limits: the three of critique 6, in the docs wording ("a command rule ..."), then one advice line:
   keep only rules in `.say-once/`. The fact that other files placed there are deleted stays word for
   word in docs (check it is there; if not, add it to docs/storage.md).
7. Bring the branch up to date by merging `origin/main` (this repo's rule; never rebase). Render with
   `gh api markdown -F text=@README.md`. Keep all five badges. The caption is #109's wording; if #109
   has landed, merging main brings it.
8. The audit is `plan/s8/readme-short/audit.md` in the worktree, committed with the change.

---

## Revision 2 (author, after the review of fb26a03: fix first; this section wins)

1. Blocker, lost fact: in `docs/storage.md:38` change "new block and Claude applies it with Edit, so
   you see" to "new block and Claude applies it with Edit (or Write, if there is no CLAUDE.md yet), so
   you see" (`remember.py:195`). Correct the audit's row 36.
2. Keep the exact line `say-once status` prints when Python is missing ("say-once is off: Python 3.9+
   not found. See Troubleshooting in the README", `solution/bin/say-once:49`) in `docs/limits.md`
   Troubleshooting.
3. "Secrets scrubbed before anything is stored or printed" overstates `docs/secrets.md` ("again before
   most output"). Make the README say what the code does, e.g. "secrets are scrubbed before anything is
   stored, and from what it shows".
   Check the wording against docs/secrets.md.
4. Cuts, all of them: drop "Each job links to its full section in How it works." and its blank line;
   drop the permissions pointer from Try it step 1 (More has it); fold More into about three lines
   that list only pages not already linked above plus the rest in one run; drop the inline "More: What
   it writes, Network, Secrets" OR the matching More entries, not both; tighten the lines after the
   table to two; fold "This is on purpose." into the limit line.
5. Clarity: name the plugin data folder's location (`~/.claude/plugins/data/`, check the docs say the
   same); say "strikes" in plain words or drop it; avoid "superseded" and "backticked"; use the pnpm
   example at most twice.
Gates as before. Commit `docs: tighten the short README and keep two facts`. Update the audit.
Clean tree; no push.

---

## Revision 3 (author; this section wins)

The owner said the six-jobs table stays "as it is". Restore the table byte for byte from
`origin/main:README.md` (rows 1, 5 and 6 were reworded in e8c9492). Revision 2 item 5's "pnpm at most
twice" does not apply to the table; keep any other change of e8c9492. Show `diff` of the table block
against origin/main is empty. Gates as before. Commit `docs: keep the six-jobs table as it was`.
Update the audit. Clean tree; no push.

---

## Revision 4 (author; this section wins)

Main was merged in (072a654) and now carries #103 and #106: the suite is 1,395 tests (62 modules,
2 skipped). Update every place this branch states the test count (docs/verified.md and anywhere
else; grep for 1,353 and 1353) from a fresh `tests/run_parallel.py`. Nothing else. Gates: ./check.
Commit `docs: update the test count`. Clean tree; no push.
