# Blind grading 3 (against current main)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Grader: a fresh Opus 5.5 that wrote
none of this code. Owner's ask (2026-12-07): the third blind grading on both models, against current
main, before the freeze; findings are triaged as they come.

## Blind
Read only: the challenge brief (`git show upstream/main:README.md`, or `origin/main` of the upstream
remote if named differently: `git remote -v`), `try-plugin`, and `plan/s8/blind-grading-3/battery.md`
(the same battery as grading 2, so scores compare). Never open `solution/`, `plan/` (other than the
battery and this file), `docs/`, `tests/` or this repo's README. Load the plugin with
`--plugin-dir /home/raoni/projects/say-once/solution` from main at the commit you record at the top
(`git -C /home/raoni/projects/say-once rev-parse HEAD`). You may run `say-once list` per project at
the end, as grading 2 did.

## Method (same as grading 2)
- Build two fresh copies of `shopfront` from the battery in
  `/tmp/claude-1000/s/210135349012/scratchpad/grading3/` (`p-sonnet`, `p-opus`). Check that `npm test`
  runs before any counted run (grading 2 had to fix `node --test test/` to `node --test`).
- Every session: `CLAUDE_CODE_DISABLE_AUTO_MEMORY=1 ENABLE_CLAUDEAI_MCP_SERVERS=false claude -p
  "<prompt>" --setting-sources project,local --plugin-dir /home/raoni/projects/say-once/solution
  --model <claude-sonnet-5-5|claude-opus-5-5> --allowedTools "Bash Edit Write Read Glob Grep"
  --output-format json --verbose --debug=hooks --debug-file <log>`, cwd the project copy. One
  `claude` process at a time. The standing "yes, go ahead" follow-up as the battery says.
- Never set CLAUDE_CONFIG_DIR; never read or copy any credentials file; never use the owner's real
  projects. Secrets are generated at run time as the battery says and never written to this repo.
- Score each job 0-3 as in grading 2 (noise or a missing who/when/why caps a job at 2); secrets
  pass/fail with C1.

## Output, written as you go
`plan/s8/blind-grading-3.md` in `/home/raoni/projects/say-once` (the main checkout; the only repo file
you write; do not commit it). Write the Method and the commit graded first. After each phase (A,
B1-B10, B11-B19, X, C1) append a "Findings so far" list: each a plain line naming the moment, the
model, what the plugin did and what a user would have needed, with the hook text quoted. At the end:
the Scores table (job, Sonnet, Opus, reason), totals, per-moment evidence, findings ranked by cost to
a user. Remove the scratch projects and logs at the end (keep nothing holding a secret). No worklog
entries. Reply with the totals and the top five findings in seven lines.
