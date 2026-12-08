# Audit: README and docs from the second addendum's checks

Source for every number: TASK.md Results (from plan/s8/addendum-2/checks.md).

- README title now `# say-once (paulo-raoni/say-once)`. Install lines already name paulo-raoni/say-once; each say-once@say-once follows a marketplace add. Line 20 unchanged.
- README "Measured" section added after the Extensions table: grading 4 (2026-12-07), fast suite, CI matrix, hook timings.
- Extensions "In the video": Back an instruction with a check = shown (job 6 scene); others = not shown in the video; tested by test_retire.py, test_failures.py, test_written_rules.py, test_hooks.py (compaction; test_compact_resets_shown). All exist on this branch.
- README: "not yet in a live session" replaced by the live check on 2.1.339.
- docs/verified.md: one-line install rerun on 2.1.339; "Compaction, live" section; grading 4 line.
- Not done: the README "to confirm" for job 6 scene rests on the task's word; I did not view the video.

## Revision 1
- README CI row: 15 jobs (tests.yml 3 x 5; run 47963302431), dated main run; correction note appended to checks.md.
- README compaction row: only the scoped-rule reminder seen live; test modules test_hooks, test_s8_seen_and_dupes, test_expire. Job 6 cell: "shown in the video (job 6: strikes typed by hand, then the block)", from TASK.md, not checked against the video.
- README hook timings: wall time including process start.
- docs/verified.md: live compaction paragraph rewritten (src/legacy/** detail from checks.md section 3); fast suite 31.3 s; Claude Code row extended; two-steps line noted as rerun on 2.1.339 (checks.md says both forms worked); Models row "three blind gradings"; grading 4 line gains Claude Code 2.1.337 (from TASK.md).
