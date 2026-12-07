# Critique: plan/s8/readme-short/TASK.md

Verdict: **accept with changes.** The owner's eight-part structure is clear and the right homes mostly
exist, but the task leaves several destinations for the executor to choose, states one false premise
about #106, and gives a broken render command. The executor could lose facts or make up a destination.
Checked against main at 88ae0c0, the open PRs (#106, #109) and `origin/feat/win-native`.

## Claims checked

| Claim in the task | True? |
|---|---|
| README is 172 lines | Yes |
| `docs/how-it-works.md`, `docs/verified.md`, `docs/limits.md` exist | Yes |
| A diagram exists to link to | Yes: a mermaid flowchart at `docs/how-it-works.md#a-rules-life` (line 18) |
| Badges | Five, four shields plus the tests badge. The task names no count, so all five stay |
| Caption "Recorded with vhs from real sessions" | That is #109's text (open, not merged). Main still says "a real session" |
| "the `timeout` wrapper is fixed by #106" | Half true. #106 does unwrap `timeout`, `eval`, `bash -c`, `sudo` and literal text piped to `sh`. But it is **open, not merged**, so on main the limit still holds. A command built from a string or decoded (`base64 -d \| sh`) is still open after #106 |
| `./check` might refuse `docs/troubleshooting.md` | False premise. `./check` has no Markdown allow-list (it checks the plugin, that README is non-empty, the worklog and secrets). No test polices doc files either. The file is also unnecessary: see 3 |
| `gh api markdown -f text=@README.md` | Wrong. `-f` sends the literal string `@README.md`. Only `-F` reads the file |
| `feat/win-native` edits the Windows paragraph | Yes, and also README lines 21, 46-48, 138-141 and 156, `docs/limits.md`, `docs/verified.md` and `docs/storage.md` |

## Findings

1. **Troubleshooting has a home already.** `docs/limits.md#troubleshooting` (line 219) is the page
   the README already links to. Name it and drop the `docs/troubleshooting.md` / `./check` branch.
   Three README facts are not yet there and must be added:
   - "For a first-time reminder" (the retry only clears a reminder).
   - "A block stays until `/say-once:unblock`".
   - "A refusal that names no rule (an edit inside `.say-once/`, a secret headed for CLAUDE.md, Claude
     lifting a block itself) is not lifted by retrying".

   Item 7 must keep a heading named "Troubleshooting" in README. `solution/bin/say-once:49` prints
   "See Troubleshooting in the README.", and `tests/test_s8_status.py:181` asserts "Troubleshooting".
2. **#106 is open.** "Drop any limit that a merged or open PR fixes" is the owner's rule, so leave it
   as written. But the task must say that #106 is unmerged and only partly fixes the guard limit.
   Tell the executor not to edit the wrapper lines in `docs/limits.md` (#106 rewrites them, and an edit
   would conflict). The guard limit then simply is not one of the README's three.
3. **Install details have no named home.** The task says "move to docs" without naming a page. Proposed:
   - **Two-step form and the `/plugin` forms:** `docs/verified.md`. Its Claude Code row has neither
     command, nor the "empty `CLAUDE_CONFIG_DIR`, no sign-in, 'Successfully installed plugin:
     say-once@say-once (scope: user)', `claude plugin list` showed it enabled" evidence. Add a short
     "Install forms" paragraph under the table.
   - **Windows paragraph:** already in `docs/verified.md` line 11 (Git Bash off, PowerShell 5.1 and 7,
     ADR 0018, `fcntl`, `feat/win-native`) and in `docs/limits.md:221` ("Needs"). Nothing new to
     write. Say so, so the executor adds no third copy.
   - **`./try-plugin`:** `docs/design.md` "How it is built", one line.

   Also, `docs/limits.md:239` links `../README.md#install`. If the Install heading survives, the
   anchor still works, but the line's target is gone. Point it at the new paragraph in `verified.md`.
4. **Step 4 block walkthrough** goes to `docs/how-it-works.md` §6 ("Block a rule that keeps being
   broken"), as a short "To see it" example. §6 already covers strike-without-complaint, the complaint
   and the block. The new parts are:
   - the `--path 'generated/**'` demo;
   - "refuses the first write once";
   - "Claude usually declines";
   - the `say-once strike <id> --path ...` form.
5. **Facts the structure drops that the task does not route.** Name a home for each:
   - **"Most of what say-once prints goes to Claude, not to you"** (README 74-75) → the intro of
     `how-it-works.md`.
   - **Step 1's detail** (status shows the Python, the project folder and the counts, "Hooks ran this
     session: yes") → `docs/commands.md` already says this in part, so check it.
   - **The permissions pointer** ("before the first rule, read what Claude Code asks you") → keep in
     item 8's links, or the owner loses a pre-first-rule warning.
   - **Step 3's detail** (the example id `r20261207-b47703.json`; "accept the CLAUDE.md change Claude
     proposes"; "a scoped rule stays out of CLAUDE.md") → `how-it-works.md` §1 or §5.
6. **"A rule's life" bullets.** All five are covered by the diagram plus the line under it
   (`how-it-works.md:34-35`), including stale-on-rename. One exception: the README's "forbid a
   backticked command or path" qualifier is not on that page. Keep it in the README's one line, as
   item 4 asks.
7. **The "Verified" section is dropped by the structure.** Its 1,339-test count lives nowhere else
   (`verified.md` has no count). Move the count to `verified.md` and re-measure it there. "Rounded the
   way the README rounds" is moot: the README gives the exact number.
8. **What it writes.** `rulepaths.json`, `.say-once/written/`, the two `CLAUDE_ENV_FILE` lines and
   Edit-or-Write are all in `docs/storage.md` (lines 10-13, 57-61). The disguised-secret-reported-after
   fact is in `docs/secrets.md:39` (the backstop). So nothing needs moving; the link suffices.
9. **The three limits a user will actually hit:**
   - (a) A rule scoped to a wide folder such as `src` comes up on unrelated edits.
   - (b) A hold-until condition other than a branch, a date, a path, a pull request or a tag is not
     ended by the plugin; it asks once per session.
   - (c) A rule Claude always obeys never reaches a block.

   For (c), `limits.md:33` says "a command rule"; the README says "a rule". Use the docs wording or
   check the code. Not in the three:
   - the guard and wrapper limit (adversarial; see 2);
   - plain-word passwords and hash-named folders (rare);
   - native Windows (covered by the Install line).

   The task is ambiguous about whether "keep only rules in `.say-once/`" is a fourth line under Limits
   or goes in "What it writes". Say which.
10. **Softening the `.say-once/` deletion warning: a question for the owner, not a change.** The watcher
    really deletes a user's other files there. The owner chose advice wording. The fact itself must
    stay word for word in `how-it-works.md` §6 and `limits.md:202`, and the task should say so. Raise
    with the owner that the README will no longer warn about data loss.
11. **Item 1 caption vs #109.** If #109 is not merged first, the executor writes the same line, and
    the two PRs conflict trivially. Say that this is expected, or land #109 first.
12. **"Start by merging `origin/main`"** contradicts the canon (C-41: rebase, never merge the base
    in). The worktree already exists on `docs/s8-readme-short` at 88ae0c0, which is main. Say "rebase
    onto `origin/main`".
13. **Render check.** Use `gh api markdown -F text=@README.md -f mode=gfm -f context=paulo-raoni/say-once`,
    then open the HTML and look at it (C-33).
14. **Audit location.** "beside this file in the worktree": `TASK.md` sits at the worktree root,
    while the original is in `plan/s8/readme-short/`. Name the path.
15. **Scope is fully and only the owner's eight parts** except where findings 5 and 7 show it is
    silent: those facts need routing, not new README lines. Nothing asks for more than the owner
    gave.
