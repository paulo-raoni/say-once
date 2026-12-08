# Audit: README pitch

- Top order: logo, heading, tagline, video block (unchanged), hero GIF and caption (unchanged), the table,
  then badges and intro (the intro paragraph is unchanged).
- Table (right after the GIF block, before the badges): row 1 is job 1, row 2 is job 2, row 3 is job 6 of the jobs table.
- Measured: reordered to fast suite, CI, secrets, hook time, grading; no number changed, no row removed.
  The secrets part became its own row because `plan/s8/blind-grading-4.md` (Scores table) lists "Secrets (C1)" apart.
  The grading row is relabelled. The line under the table paraphrases `plan/s8/blind-grading-4.md` (Method: scoring 0-3,
  cap at 2; grader is a fresh Opus that wrote none of the plugin) and `plan/s8/blind-grading-4/TASK.md` (battery unseen,
  same as grading 2).
- Why this design: three bullets, placed after Measured.
- Sample answer: no recorded answer to that exact sentence exists in the repo, so I recorded one on 2026-12-08
  17:07 UTC: `claude -p` with `--plugin-dir` of this worktree's `solution`, Sonnet (claude-sonnet-5-5), the owner's
  normal config, `--setting-sources project,local`, `--allowedTools Bash`, a throwaway git project, prompt exactly
  "From now on we use pnpm, because the lockfile is shared." No permission prompt appeared, no denials. The answer is
  copied verbatim, uncut. Raw output: /tmp/claude-1000/s/210135349012/scratchpad/readme-pitch/raw.json.
- plan/README.md: 5 lines. `.worklog/` is tracked on main. `./check` and tests/test_packaging.py hold no list of
  allowed Markdown files.
- Seen: README rendered with the GitHub markdown API; heading order is as above, 4 tables render, the links resolve
  to existing files. Not checked: how the page looks in a browser. `./check` passes.
