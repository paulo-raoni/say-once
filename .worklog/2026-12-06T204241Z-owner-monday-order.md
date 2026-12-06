# Owner's answers: fail-open after freeze, redaction middle option, README line, bytecode cause, Monday order

**Their words:**
[pasted: the owner's answers, drafted by the planning session and reviewed, about 30 lines. In short:
1. Build the Windows fail-open after the freeze. First explain in two lines why onFailure "continue" alone is not enough, or whether to use both. Re-run the Linux live tests and macOS CI before landing, add a comment or ADR on the polyglot, and write the live Windows check into plan/look.md.
2. Redaction: estimate a middle option (exists-on-disk at write time, plus no re-scrub of byte-identical stored fields). If it is half a day or less, do it Monday after the items below.
3. The README line before 23:00 CET, in the owner's wording.
4. Fix the cause of the stray __pycache__, not the test: every helper, tool and runner uses -B or PYTHONDONTWRITEBYTECODE=1.
Monday's order: (a) fail-open, (b) README restructure and vhs, (c) the redaction middle option if cheap, (d) native Windows W1 onwards. Put it in plan/status.md.]

**What I did:**
- Wrote two lanes, both spared the critique under C-74:
  - random-path-line: the README line, to land before 22:00 UTC;
  - no-bytecode: the helper scripts and runners.
- Started a Sonnet executor for each.
- Asked the redaction investigator to estimate the middle option, read-only.
- Put Monday's order in plan/status.md (uncommitted).
- Read the fail-open investigation for the onFailure question:
  - alone, it leaves a parse-error notice on every call, and the other five events stay noisy;
  - it needs Claude Code 2.1.295 or later, and older versions are unknown.
  - My recommendation: both, with the polyglot as the fix and onFailure on PreToolUse as a second layer, only if it does not change a deliberate deny.

**Files changed:** plan/status.md, plan/s8/random-path-line/TASK.md and plan/s8/no-bytecode/TASK.md (uncommitted).

**Where it stands:** not finished. Running: random-path-line, no-bytecode and the estimate.
