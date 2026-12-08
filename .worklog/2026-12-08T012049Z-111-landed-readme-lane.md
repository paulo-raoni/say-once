**Their words:**
(none since the last entry)

**What I did:**
- All 15 CI jobs passed on #111's last commit (9f88611): Windows, macOS and Ubuntu, Python 3.9-3.13. GitHub reported it mergeable. I merged it alone: confirmed MERGED at 1b0ddf7.
- Removed the win-native worktree and branches, and fast-forwarded the main checkout.
- Created docs/s8-readme-extensions, holding the uncommitted plan files: plan/look.md with the install outputs, the own-commands task and critique, and the extension facts. Also a new task:
  - mark the in-session install form verified in the README and docs/verified.md (only the form that was run);
  - an Extensions table with an "In the video" column, from the facts and the script check;
  - one subagent line in docs/limits.md.
  Started a Sonnet executor. It is docs-only and every claim comes from a checked facts file, so I skipped the pre-critique; the diff gets an independent review before landing.

**Files changed:** plan/s8/readme-extensions/TASK.md; plan/look.md, plan/s8/own-commands/*, plan/s8/readme-extensions/facts.md committed on docs/s8-readme-extensions.

**Where it stands:** Not finished. The README extensions lane is running. The video link waits for the owner's upload. #85 merges last.
