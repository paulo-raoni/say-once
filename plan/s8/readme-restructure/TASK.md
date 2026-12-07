# S8 lane "readme-restructure": a short README, the details in docs/

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main (read `git log -1`).

Source: the owner, 2026-12-06: the README keeps the pitch, the hero GIF, install, try-it, a six-job
table, a simple five-step diagram and links, under 200 lines; the details move to `docs/`, with
`docs/how-it-works.md` holding the Mermaid diagram; then a fresh agent verifies that every moved fact
is still true. Order item 6 ("once (2) has landed": the fail-open line landed as #86).

## Setup
Branch `docs/s8-readme-restructure`, worktree `.worktrees/readme`, from main. Audit
`plan/s8/readme-restructure/audit.md`, committed, model recorded. Owns `README.md` and new files under
`docs/` (not `docs/adr/`, except links into it). No code, no tests, no plan files. Never `git stash`.
Do not push.

## Change
1. README.md, under 200 lines, in this order: title and pitch (as today, tightened); a slot for the
   hero GIF (an HTML comment naming the file `docs/img/hero.gif` that a later lane records; no broken
   image link); the CI badge; Install (keep every platform line, Windows included, updated as in 3);
   Try it in five minutes; the six jobs as one table (job, one line, link to its docs section); a
   simple five-step text or Mermaid diagram of a rule's life; "What it writes, and where" in short
   (`./check` requires the README to say what it does, how to install it, what it writes and where);
   Verified and not verified, in short; links to the docs pages; License.
2. Move, do not delete: every other section goes to a page under `docs/` with its text unchanged
   except links and headings: for example `docs/how-it-works.md` (a rule's life, the six jobs in
   full, the Mermaid diagram), `docs/commands.md`, `docs/secrets.md`, `docs/storage.md` (what it
   writes, network, extensions, why Python, hook timings), `docs/limits.md` (known limits,
   troubleshooting), `docs/design.md` (design decisions, how it is built, uninstall if long). Choose
   the split; record a table in the audit: every old heading -> its new place. Nothing of today's
   README may be lost: the audit proves it (for example every old paragraph found verbatim, or with
   only link changes, in the new files; a script in your scratchpad, its result in the audit).
3. Bring these facts up to date while moving, each checked against the code on main:
   - Install, Windows: since #86, on native Windows without Git Bash every hook exits 0 silently, so
     tool calls are not blocked and say-once is off; native Windows support is planned on branch
     `feat/win-native` (decision Tuesday 12:00 CET); WSL2 works. Read `docs/adr/0018-hooks-polyglot-line.md`.
   - Since #87: a command a rule plainly recommends goes through on first use (the shapes in
     `solution/lib/say_once/scope.py` `_plain_shape`); other wordings refuse once; known limit: a
     one-word alternative that is really a condition ("not yet", "not locally") passes on first use.
     Find and fix every README sentence that says otherwise.
   - Do not describe PR #88 (not landed); leave the redaction limit as it is on main.
4. Every relative link resolves (a script checks it; result in the audit); anchors into moved
   sections are updated, including links from `docs/adr/*.md`, `plan/look.md` and other files that
   point at README anchors (grep the repo; report links from files you do not own instead of editing
   them).

## Gates
`./check`, a link check over README.md and docs/, `wc -l README.md` < 200, `git merge-tree` against
origin/main. Conventional Commits (`docs:`), no attribution, clean tree. Aim for 3 hours.

---

## Revision 1 (author, after `plan/s8/readme-restructure/critique.md`; this section wins)

Read the critique at `/home/raoni/projects/say-once/plan/s8/readme-restructure/critique.md` (main
checkout, read-only) in full; every finding's "Change wanted" applies. Where a finding needs a link
target fixed in a file the lane does not own (`docs/adr/*.md`, `plan/look.md` and the others the
critique lists), the lane may change the link target only, nothing else in those files, and lists each
in the audit. The README keeps a Troubleshooting section, short, so the message and test that point
there stay true (finding 2), and all five badges (finding 3). No product code or test changes.

---

## Revision 2: the fix round (author, after the landing review in the audit; this section wins)

Read `plan/s8/readme-restructure/audit.md`, "## Landing review". Fix, in the README and docs pages
only, each against the code with the reviewer's evidence:
- findings 1 and 2 (introduced by this lane);
- findings 3 to 8 and 10 to 13 (false on main, moved unchanged): correct each sentence to what the
  code does, briefly;
- finding 9 in `docs/commands.md` only (the same gap in `solution/commands/rules.md` and `--help` is
  product text: list it in the audit as a follow-up, do not change it);
- the minor ones (duplicate headings, "Start a new session" said twice, the audit's line counts);
- README:35-36 "The owner tests them on Monday": reword so it does not go stale (what is verified and
  what is not, no day).
Re-run the nothing-lost and link scripts and `./check`. Commit (`docs:`), no attribution, no push.

---

## Revision 3 (author, after the re-review; this section wins)

Two clauses only, from the audit's "## Re-review", so that no false sentence lands (the same call as
readme-4): R1, `docs/how-it-works.md:112`: "in a sentence that is not a question"; R2,
`docs/how-it-works.md:98-100`: say Claude is asked once either way. R3: "up to 23" in
`docs/secrets.md:14`. Nothing else. `./check`, commit (`docs:`), no attribution, no push.
