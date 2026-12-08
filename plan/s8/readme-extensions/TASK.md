# Task: README extensions table, install forms verified, subagent limit

Branch `docs/s8-readme-extensions`, worktree `.worktrees/readme-extensions`. Docs only (README.md,
docs/*.md). Executor: Sonnet. After the feature freeze; owner-approved as docs-only.

## Why (owner, 2026-12-08)

1. In-session install forms: if both forms work, mark them verified in the README and
   docs/verified.md. Both worked (see `plan/look.md`, "Verified (2026-12-08 ...)": exact outputs,
   Claude Code 2.1.339).
2. Add a short "Extensions" table to the README, with an "In the video" column. List:
   - the extensions in docs/storage.md "Extensions";
   - the enforcing of rules already written in CLAUDE.md;
   - the re-serving of rules after compaction.
   expire.py and remember.py handle `source=compact`: say it, as checked.
3. Subagents: write one line in docs/limits.md for what does not reach a subagent's tool calls.
   This is not a feature.
(The video link goes near the top later, when the owner uploads it. Do not add a placeholder.)

## Facts (read them all, cite nothing beyond them)

- `plan/s8/readme-extensions/facts.md`: compaction (§1), subagents (§2), hand-written CLAUDE.md
  rules (§3), the extension names (§4).
- `plan/s8/video/script-check.md`: what the video shows, with timestamps, including its last
  section "v2 audio kept, fixed on screen".
- The video shows these in footage:
  - job 4, a failing command turned into an instruction;
  - job 6, an instruction backed by a check (strikes typed by hand).
  It names, on a card only, "Enforces simple rules already in your CLAUDE.md". It does not show
  compaction or "retire instructions that never matter".

## What to do

1. **Install.** In `README.md`, the Install section may mention the in-session form in one line
   (`/plugin marketplace add paulo-raoni/say-once`, then `/plugin install say-once@say-once`) as
   verified. Keep the shell form first. In `docs/verified.md`:
   - move "The in-session `/plugin` install forms" from not verified to verified (2.1.339, by an
     agent on the owner's config, once);
   - rewrite line 24's "Not verified yet" paragraph. Only `/plugin marketplace add` then
     `/plugin install say-once@say-once` was run. If line 25 lists another form
     (`--marketplace`), keep that one as not verified.
2. **Extensions table** in `README.md`, after the six-jobs table. Columns: Extension | What it
   does | In the video. Rows:
   - the three from docs/storage.md, by their names there;
   - "Enforce rules already written in CLAUDE.md": only lines that ban a backticked command or
     path, or say "use X, not Y"; struck, then blocked after two breaks;
   - "Rules come back after a compaction": the rules marked as already shown are cleared, so a
     scoped rule is refused or reminded again; unscoped rules missing from the CLAUDE.md block
     are listed again; CLAUDE.md itself is reloaded by Claude Code.
   "In the video" is "yes (job N)", "named on a card", or "no", exactly per the facts above. Each
   row is one short line. Link docs/storage.md#extensions.
3. **docs/limits.md**: one line in Known limits on subagents, from facts.md §2:
   - blocks and path refusals apply to a subagent's tool calls;
   - keyword reminders (they fire on the person's prompt) and the Stop "save it" note do not;
   - whether a subagent shares the session's "already shown" marks is not verified.
   Plain words.
4. **README length.** The README stays short: about 85 lines or less. Check the six-jobs table is
   untouched.
5. **Gates:** `./check`. One commit, `docs: extensions table, install forms verified, subagent
   limit`. No attribution, no push, no stash, no worklog entries. Never edit or delete TASK.md.
6. **Audit** at `plan/s8/readme-extensions/audit.md`: each claim added, with its source (facts.md
   section or plan/look.md line).


## Revision 1 (author, after reading the diff; this section wins)

The "about 85 lines" cap in step 4 was the author's mistake: drop it. The README may grow by the
new lines. Restore, word for word as on main (`git show main:README.md`), everything that was only
reshaped to fit:
- the rules.png image under step 3;
- "## What it writes" as its three bullets and its paragraph;
- "## Limits" with all three bullets (the always-obeyed command rule included) and "Keep only rules
  in `.say-once/`...";
- "## Troubleshooting" with its "**Without Python 3.9+:**" paragraph;
- the "More" link list;
- the Windows requirement sentence exactly as on main, "(the Native Windows group)" included.
Keep only these changes:
- the one-line in-session install;
- the Extensions table;
- the removal of the sentence "Lines you already wrote in CLAUDE.md that forbid a command or path in
  backquotes are enforced too." (now a table row).
Check with `git diff main -- README.md`: only those three changes remain. docs/ changes stay. A new
commit, `docs: keep the README as it was around the new table`. Update the audit.


## Revision 2 (author, from the independent review; this section wins)

Apply these exact wordings. The review checked them against the code and the final cut.
- **README, compaction row.** Drop the `[details]` link from its first cell, and use:
  `| Rules come back after a compaction | When SessionStart reports a compaction, the "already shown" marks are cleared, so scoped rules are reminded or refused again and a failing command is refused once more; unscoped rules missing from the CLAUDE.md block are listed again, and "holds until" questions are asked again. Checked by running the hooks, not yet in a live session. | no |`
- **README, under "## Extensions", before the table.** One line: `The first three are the brief's extensions; more in [Extensions](docs/storage.md#extensions).`
- **README, job 4 row, "In the video".** `named on a card (over a dimmed still of job 4)`. The author's task text was wrong: job 4 has no footage in the cut.
- **README, CLAUDE.md row, "What it does".** `Only lines that ban a backticked command or path, or say "use X, not Y" for two known tools (npm, pnpm, ...): each break is a strike, and the second makes it a block.`
- **docs/limits.md, the subagent line.** `- Subagents (from the Claude Code docs and the code, not run live): a block applies to a subagent's tool calls; path reminders and first-use refusals fire there too, but may be skipped if the rule was already shown in the session, since whether a subagent shares those marks is not verified. Keyword reminders (they fire on your prompt) and the Stop "save it" note do not reach a subagent.`
- **docs/limits.md, the in-session install line.** `- **The in-session install forms:** `/plugin marketplace add` then `/plugin install say-once@say-once` is verified; `/plugin install say-once --marketplace ...` is not. See [Install forms](verified.md#install-forms).`
A new commit, `docs: say only what was checked in the extensions table`. Update the audit. Run ./check.


## Revision 3 (author, from the owner, 2026-12-08; this section wins)

1. **README Extensions table, "In the video" column.** The final cut is not made yet. Put "to
   confirm" in every cell of that column, and keep the column. The owner names the scenes later.
2. **docs/verified.md: the Claude Code version for every check.** The owner asked for this. Each
   verified item that ran inside Claude Code names the Claude Code version it ran on:
   - the shell install forms;
   - the in-session install (2.1.339);
   - permission behaviour;
   - the live end-to-end runs on each model;
   - each blind grading;
   - the native Windows look (2.1.336).
   Take each version only from what the repository records. Search plan/ (plan/look.md,
   plan/look-windows.md, plan/status.md, plan/s8/*/audit.md and the grading folders) and docs/. Where
   no version is recorded, write "version not recorded". Never guess or fill one in. List each
   version and its source file:line in the audit.
A new commit, `docs: name the Claude Code version for each check`. Run ./check.
