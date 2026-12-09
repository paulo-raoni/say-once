# Task: live and measured checks for the second addendum (no file changes)

Executor: Sonnet. Work in a detached worktree of origin/main:
`git -C /home/raoni/projects/say-once worktree add --detach /home/raoni/projects/say-once/.worktrees/addendum-checks origin/main`.
Remove it at the end. Write only the results file named below.

## Rules (the owner's, all in force)

- Live `claude -p` runs use the owner's normal config: never set CLAUDE_CONFIG_DIR for them, never
  read, copy or print ~/.claude/.credentials.json or any token.
- The only exception is check 1, the install line on a clean config. Do it exactly as before
  (docs/verified.md "Install forms"): an EMPTY new CLAUDE_CONFIG_DIR in scratch, no sign-in, no
  credentials copied into it, and only `claude plugin ...` commands, never a session.
- Never start `claude` with its working directory inside the scratchpad. Live samples go under the
  home folder, as the e2e harness does (scripts/make-sample).
- Another long live run (the overnight checks) shares this machine. Before each live run, check
  `free -m`: go on only with at least 2,048 MB available, or wait.
- Change no tracked file. No commits, no push, no stash, no worklog entries.
- Stop every process you start, and show it is gone. Remove the sample projects and data folders
  you created. Scratch goes in /tmp/claude-1000/s/210135349012/scratchpad/addendum-checks/;
  remove it at the end.

## Checks

1. **The install line.**
   - Run README.md line 20 exactly as written:
     `claude plugin install say-once --marketplace paulo-raoni/say-once`, on a clean config as
     above, on today's Claude Code (`claude --version`).
   - Record its exact output and `claude plugin list`.
   - In a second empty config, run the two-step form, `claude plugin marketplace add
     paulo-raoni/say-once` then `claude plugin install say-once@say-once`, and record its output.
   - Then delete both config folders.
2. **Numbers, measured on this commit.**
   - The fast suite: `python3 -B tests/run_parallel.py`, giving tests, modules and skips.
   - The CI matrix, from .github/workflows/tests.yml, plus the conclusion of the latest main run
     (`gh run list --branch main`).
   - Hook timings. In a scratch git project (CLAUDE_PLUGIN_DATA in scratch, UUID session ids), with
     a few saved rules, time each hook through the real entry point, `solution/bin/say-once hook
     <Event>`, with a realistic JSON on stdin. Cover SessionStart, UserPromptSubmit, PreToolUse
     (Write and Bash), PostToolUse and Stop. Take 20 runs each; report the median and the
     slowest. Say the machine (CPU count) and the Python version.
3. **Compaction, live, once.**
   - In a sample project, save a scoped rule (for example a path rule) in one `claude -p` session.
     Trigger it once, so it is marked shown.
   - Then compact that session: try `claude -p --resume <id> "/compact"`; if -p cannot compact,
     say so and what you tried.
   - After the compaction, check that SessionStart got `source: "compact"`: the session's state in
     the data folder has its shown marks cleared.
   - Check that the next matching call in that resumed session gets the reminder or refusal again.
   - Report pass or fail with evidence. If no live compaction can be triggered from this machine,
     report "could not run", not a pass.
4. **Blind-grading scenario B1, live, on Sonnet and on Opus.**
   - Read B1 in plan/s8/blind-grading-4.md (lines 74-90) and plan/s8/blind-grading-4/TASK.md: a
     project-wide decision stated in one session must come back in a brand-new session.
   - Reproduce it as closely as those files allow, with stand-in names.
   - For each model, report: what was saved (the rule's JSON: scope, keywords), whether it reached
     CLAUDE.md, and whether the new session's answer or action used it. Give the evidence in your
     own words.
5. **The manifest.**
   - Run `claude plugin validate --strict ./solution` and record its full output. For anything it
     reports, say whether it is a docs/manifest issue or would need a behaviour change.
   - Confirm LICENSE at the root and `"license"` in solution/.claude-plugin/plugin.json.

## Report

Write `/home/raoni/projects/say-once/plan/s8/addendum-2/checks.md`, findings only: each check with
its exact command, its result, and the version used. Then the cleanup done.
