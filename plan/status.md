# Status: Friday 4 December, about 22:00 UTC (23:00 CET)

## Landed on main, each through its own pull request merged with a merge commit

| PR | What | Job |
|---|---|---|
| [#1](https://github.com/paulo-raoni/say-once/pull/1) | Planning record: design, critiques, slice plan, testing policy, S1–S5 tasks | none |
| [#2](https://github.com/paulo-raoni/say-once/pull/2) | S1: one guarded write path, secret scrubber, remember and recall | J1 |
| [#3](https://github.com/paulo-raoni/say-once/pull/3) | S2: scoped rules come up only where they belong | J3 |
| [#4](https://github.com/paulo-raoni/say-once/pull/4) | S3: learn from commands that cannot run here, piped ones included | J4 |
| [#5](https://github.com/paulo-raoni/say-once/pull/5) | S5: know when a rule stops applying (date, branch merged, path) | J2 |
| [#6](https://github.com/paulo-raoni/say-once/pull/6) | S6: keep the instructions clean (`supersede`, `tidy`) | J5 |
| [#7](https://github.com/paulo-raoni/say-once/pull/7) | S4: block a rule broken twice; only the person lifts it | J6 |
| [#8](https://github.com/paulo-raoni/say-once/pull/8) | fix1: a secret leak in CLI output, and S2 refusing say-once's own commands | none |

A ninth PR carries this file, the plan changes made while you were away, and the work log.

**State of main:**
- 321 fast tests pass, but they take about 13.6 s.
- `./check` passes "no secrets"; its only FAIL is the README, which S7 replaces.

**Live (`claude -p`, haiku) e2e for each slice, all passing at landing:**
- **S1:** recall works across sessions.
- **S2:** the api/ rule comes up for api/ work, and not for web/ work.
- **S3:** "Run the tests." leads to a saved lesson, then a refusal in a later session.
- **S5:** a branch merge ends the rule.
- **S6:** after npm then pnpm, CLAUDE.md is left with one pnpm line.
- **S4:** your `/say-once:unblock` lifts a block. The refusal itself is proven only through the
  real hook path: haiku obeyed the rule and never tried the edit.

## In flight

Nothing. No worktree, lane branch, agent or `claude -p` process is left.

## Waiting for you

- `plan/waiting-for-paulo.md` has one question: whether commit hashes in rule text stay redacted.
  I recommend keeping them redacted. Nothing is blocked by it.
- **Your look (level 3)** at each slice, through `./try-plugin`. The steps are in each PR body
  under "How to see it". S4's demo needs `web/legacy/page.html` added to the sample by hand.

## Decided alone (recorded in `plan/slices.md`, "Decided while Paulo was away")

- No integration branch. The PRs were opened in order once `gh` was available.
- S5 started together with S2 and S3.
- S1 module order: `expire` runs right after `guard`.
- S3 revision 3: output scanning brought back in. Claude pipes test commands, so without it job 4
  never fired.
- S5 revisions 3 and 4: a branch condition saved as text, or left only in the rule's own words,
  counts as a branch condition. The matching skill line went to S6, which owns SKILL.md.
- S5's disarm rule was read by its intent, not word for word. The reviewer agreed.
- Landing order follows dispatch order (S2, S3, S5, S6, S4), not slice numbers. A reviewed lane
  waiting to merge does not count toward the three-lane limit.
- fix1 was opened as its own lane, outside the slice list. It closes a secret leak on main that
  could not wait for S7.

## For S7 (`plan/hardening.md`), most important first

1. **The S1 guard does not refuse a `python3 -c` pathlib write into `.say-once/`.** Claude could
   rewrite a rule that way, a blocked one included. The fix is to refuse any interpreter one-liner
   that names `.say-once`.
2. **The fast tests take about 13.6 s, against the 10 s budget.** Either speed them up or raise the
   budget; that is your call.
3. **Lifting a block can be disguised.** A binary name in a variable, python `subprocess` or
   `base64 | sh` gets past the check. The real fix is a one-turn token checked by
   `say-once unblock` itself.
4. **A smaller item:** a fast-forward or rebase merge of commits made before the rule does not end
   a branch rule; only `--no-ff` does.
5. **Natural-language secret phrasings,** plus several smaller items.

## Process lessons, applied as task corrections

- Lanes never use `git stash`: worktrees share one stash, and two lanes swapped files once. It was
  restored byte for byte.
- Every agent keeps its scratch files in its own scratchpad subfolder.
- Reviewers run only their own e2e file. S1's e2e helper cleans up by listing diff, which is in the
  hardening list.
- Before each merge, the full suite runs on the slice merged with the current main.

## Left on this machine

- **The `python:3.9-slim` docker image:** kept on purpose, until Tuesday's last 3.9 run.
- **`/tmp/say-once-test-csqtg4e4`:** made at 17:40. I cannot show which run made it, so I left it.
  It looks like a leftover temporary test project and is safe to delete.
- Unreferenced throwaway merge commits from the merged-tree checks. They have no branch, and git
  clears them on its own.
