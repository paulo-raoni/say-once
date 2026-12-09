**Their words:**
[pasted: the owner's second addendum, drafted by a planning session and agreed by them, about 40 lines. A new read-only scan of other public entries (ideas only) puts the entry tied for second; the video is the biggest gap. Docs and checks now:
1. run README line 20's install line on a clean config and switch to the two-step form everywhere if it fails;
2. make paulo-raoni/say-once unmistakable in the first line and every install line, without mentioning the other entry;
3. a "Measured" section (grading 4, test count and CI matrix, hook timings), re-measured on main;
4. remove every "to confirm" from the extensions table;
5. check compaction live once;
6. re-run blind-grading B1 live and report;
7. `claude plugin validate --strict`, fixing only docs/manifest issues, and confirm a license.
Separate branches, told to the owner before merging, green by Tuesday 18:00 BRT or out:
8. auto-allow say-once's own harmless commands via PreToolUse;
9. only if B1 fails, bring project-wide rules back at session start;
10. clearer wording for the first harmless edit's refusal.
All before the release PR.]

**What I did:**
- Checked:
  - LICENSE exists and plugin.json has "license": "MIT";
  - README line 20 is the one-line form, which also appears in docs/limits.md, docs/verified.md, the video edit timeline and the closing tape text;
  - grading 4's recorded totals are Sonnet 12/18 and Opus 14/18 (plan/s8/blind-grading-4.md:196);
  - B1 failed there on both models.
- Wrote plan/s8/addendum-2/CHECKS-TASK.md, covering install, numbers, live compaction, live B1 on both models and validate --strict. Started a Sonnet executor on it. The clean-config install check uses an empty CLAUDE_CONFIG_DIR with no sign-in and no credentials, as the earlier verified shell-install runs did; every live session uses the owner's normal config.
- Wrote the queue into plan/status.md: the docs lane after the checks; the code lanes (ruff findings, then items 8 and 10 and maybe 9, then code-quality) after the overnight checks, because they share files.
- Decided to quote grading 4's numbers with their run date rather than re-run the whole grading.

**Files changed:** plan/s8/addendum-2/CHECKS-TASK.md, plan/status.md (main checkout, uncommitted).

**Where it stands:** Not finished. The addendum checks are running; the overnight checks start at 03:01 UTC.
