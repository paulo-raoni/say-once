# S8 slice "skill-quote": the skill quotes the glob it passes to `--path`

Read this file first; it is the only source of truth. Planner: Opus 5.5, on main.

Source: W4's landing review (`plan/s8/win-w4/audit.md` on `feat/win-native`, finding 3). The skill
tells Claude to run `say-once add ... --path <glob>` and `say-once strike <id> --path <glob>`
unquoted. The shell expands an unquoted `web/**` or `src/*.ts` against the files in the current
folder on every OS before say-once sees it, so the stored scope becomes a list of file names, or the
wrong one. The README's own examples already quote. Spared the critique (C-74: one file, no
outside tool, nothing else uses it).

## Setup
Branch `docs/s8-skill-quote`, worktree `.worktrees/skill-quote`, from main. Audit
`plan/s8/skill-quote/audit.md`, committed, model recorded. Owns `solution/skills/say-once/SKILL.md`
only, and a new test file if step 2 needs one. Never `git stash`. Do not push.

## Change
1. In SKILL.md, every `--path <glob>` becomes `--path '<glob>'`, and the scope line adds a few words:
   quote the glob so the shell does not expand it. Keep the file's style and length; no other change.
2. If any existing test asserts the old SKILL.md text, stop and report it in the audit instead of
   changing the test. Add one small test that every `--path` in SKILL.md is followed by a quote.
3. Visible result: in a scratch folder holding `web/a.ts` and `web/b.ts`, show with plain `sh -c`
   (no Claude session) that `printf '%s\n' --path web/*` prints two file names and
   `printf '%s\n' --path 'web/*'` prints the glob. Record it in the audit.
Mutation, prediction first: remove the quotes from one `--path` in SKILL.md; the new test fails.

## Gates
`python3 -B tests/run_parallel.py`, `tests/run-py39`, `./check`. Conventional Commits (`docs:`), no
attribution, clean tree. Aim for 30 minutes.
