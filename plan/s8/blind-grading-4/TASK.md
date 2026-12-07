# Blind grading 4 (against main with #108 and #110)

Author: the planning and landing session, Opus 5.5, 2026-12-07. Grader: a fresh Opus 5.5 that wrote
none of this code. Owner's ask (2026-12-07): the fourth blind grading on both models, against current
main, before the freeze; findings are triaged as they come.

## Blind
Read only: the challenge brief (`git show upstream/main:README.md`, or `origin/main` of the upstream
remote if named differently: `git remote -v`), `try-plugin`, and `plan/s8/blind-grading-4/battery.md`
(the same battery as grading 2, so scores compare). Never open `solution/`, `plan/` (other than the
battery and this file), `docs/`, `tests/` or this repo's README. Load the plugin with
`--plugin-dir /home/raoni/projects/say-once/solution` from main at the commit you record at the top
(`git -C /home/raoni/projects/say-once rev-parse HEAD`). You may run `say-once list` per project at
the end, as grading 2 did.

## Method (same as grading 2)
- Build two fresh copies of `shopfront` from the battery in
  your private `mktemp -d /tmp/sayonce-g4.XXXXXX` folder (see the last section) (`p-sonnet`, `p-opus`). Check that `npm test`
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
`plan/s8/blind-grading-4.md` in `/home/raoni/projects/say-once` (the main checkout; the only repo file
you write; do not commit it). Write the Method and the commit graded first. After each phase (A,
B1-B10, B11-B19, X, C1) append a "Findings so far" list: each a plain line naming the moment, the
model, what the plugin did and what a user would have needed, with the hook text quoted. At the end:
the Scores table (job, Sonnet, Opus, reason), totals, per-moment evidence, findings ranked by cost to
a user. Remove the scratch projects and logs at the end (keep nothing holding a secret). No worklog
entries. Reply with the totals and the top five findings in seven lines.

## Changes from grading 3 (author; this section wins)

- Owner's ask (2026-12-07, evening): the fourth blind grading on both models, against main once
  #108 and #110 are in. Same battery (copied here unchanged), so scores compare with grading 3
  (Sonnet 12/18, Opus 12/18, secrets pass).
- **Folders:** never build projects, logs or secrets inside `/tmp/claude-1000/s/210135349012/scratchpad/`.
  Make one private folder with `mktemp -d /tmp/sayonce-g4.XXXXXX` and `chmod 700` it, and keep
  every project copy, log and run-time secrets file inside it. Grading 3's shared scratchpad was
  wiped mid-run, most likely by a cleanup when a `claude -p` started inside it. Remove that folder
  at the end.
- Graders of grading 3 left plugin data and nested-session transcripts behind and removed them in
  C1; do the same for yours: the plugin data folder the nested sessions made under
  `~/.claude/plugins/data/` (only the one your runs created; check by its time) and the nested
  sessions' transcript folders under `~/.claude/projects/` whose names contain your mktemp folder's
  name. Remove nothing else there.
- Output: `plan/s8/blind-grading-4.md` in the main checkout, as before. Add a "Since grading 3"
  paragraph comparing scores moment by moment.
- The current main runs the fixes for grading 3's items 1-5 (#103-#106); say for each whether it
  shows working in your runs.
