# Audit: blind-a

Model I ran on: Sonnet 5.5 (`claude-sonnet-5-5`). Live runs: `claude-sonnet-5-5` (reported in `modelUsage`)
for every session, flags as `try-plugin`, `--model sonnet`, global CLAUDE.md excluded through
`claudeMdExcludes`.

## What changed

- `remember.py`, SKILL.md:
  - One wording, `NO_REASON`, in `NUDGE`, `PROTOCOL` and SKILL.md: save now without `--why`, ask why
    once, then `say-once why <id> "<reason>"`. A test pins the three to the same text.
  - New `say-once why <id> "<reason>"`: sets `why` through `store.update` (scrubbed), keeps the scope,
    prints the block report for a global rule, counts as a save.
  - `_block_report`: with no markers and an empty block it now says "No rule belongs in the CLAUDE.md
    block; nothing to apply." `block_matches` is unchanged (`store.py` is not mine).
  - SKILL.md: project-wide conventions saved without scope, a contradicted hand-written CLAUDE.md line
    is replaced, `--until-text` for a PR number or any non-branch end condition, never ask for a
    branch name, a strike line.
- Cues. Why the backstop never fired (finding 1): only strong cues set `pending`, and `always`/`never`
  was strong only together with `because`, so every grader prompt without a reason was weak. Also
  `leave ... alone` stopped at the dot in `Checkout.jsx`. Now `always`/`never` opening a clause (after
  `.`, `,`, `;`, `:`, "only,", "also", "please" ...) and not in a question is strong; "never mind",
  "don't forget", "always been", "never seen", "always the same", "always happens", "always nice" and
  the like stay weak. **This widens the strong cues.** Judgement within the owner's rule (backstop is
  strong-only), not a change to it: the grader lost the rule, and the false-positive tests list the
  idioms. `STOP_BLOCK` now says save it now, then ask why. S1 and S6 cue tests still pass unchanged.
- `enforce.py`:
  - `derive_check(rule)`, called from `cmd_add` (lazy import, so it survives `| tail`): a rule with
    `scope.paths` whose text forbids changing the path itself ("never/don't/do not/must not
    edit|touch|modify|change|write to|overwrite", "no edits to", "leave ... alone", "frozen",
    "read-only", "immutable", "generated") gets `check = {Write, first glob}`. The object of the verb
    must be the path (a path-like word, a name from the glob, or the end of the clause), so "never
    change the logger in packages/api" and "never use console.log" get none. No command check at all.
  - Cue list gains "keeps getting broken", "was broken again", "has to stop", "keeps happening",
    "again and again", "every time"; the line says to strike once per reported break up to two, and
    never to supersede, add a second copy or write a CLAUDE.md line.
  - Item 3: a Write or Bash write into a check's glob is not a break when `git ls-files
    --error-unmatch` says (exit 1) the file is untracked. No git, not a repository, or any other
    outcome: unchanged. It applies to every `check`, not only derived ones, because a derived check
    carries no mark. Approach lives in `enforce._in_glob`; no `scope.py` or `store.py` change.

## Finding 12 / Revision 1 item 4: what CLAUDE.md held

I did not reproduce the e2e Opus run. From the e2e audit (read by the critique): the pnpm rule was
scoped to commands, so it was not in the block, and the hand line "Use npm for installs." stayed
because the rule was scoped. `block_matches` is right with markers. Only the no-marker wording misled;
fixed. The scope choice is now SKILL.md's job.

## Tests

`tests/test_blind_a.py` (24 tests). Each failed on main before the fix (31 failures and 6 errors on
the first run, all in this file) and passes now. No existing test was edited or loosened.
`tests/test_hooks.py`, `test_dispatcher.py`, `test_store_state.py` untouched. The existing
`test_protocol_is_short` (600 chars) and its pinned phrase forced `NO_REASON` to stay short.

## Gates

1. Fast suite: 345 tests OK, about 17 s (15 s on main before).
2. No-git run (`SAY_ONCE_TEST_NO_GIT=1`): OK, 21 skipped.
3. `tests/run-py39`: OK, 23 skipped.
4. `claude plugin validate solution`: passed with warnings (not mine).
5. `./check`: only the README FAIL; secret scan PASS.
6. Secret search over `git diff main...HEAD`: nothing found (test code has no secret shape).
7. Mutation. Prediction written first: replace the `_names_the_path` guard in `derive_check` by
   `True`; exactly one test fails, `Derived.test_guidance_rules_get_none` on the subtest "never change
   the logger in packages/api"; every other test stays green. Result: exactly that one failure.
   Reverted; the tests are green again and the diff holds no `if True`.
8. Full suite on the tree merged with main (main had not moved: merge was a no-op), throwaway detached worktree, removed after: 345 tests OK.
9. Live reruns, Sonnet, throwaway projects under `$HOME`:
   - Finding 1 (M3.1 S1): the prompt "In packages/api only, never use console.log; always use the
     logger ..." saved one rule at once, `why` "not given", path scope kept; the reply turn
     "Because the log shipper drops console output." (`--continue`) set the reason on the same rule,
     one rule file, scope kept. Before: nothing saved.
   - Finding 4 (M6.2): rule saved from the person's sentence with a reason; `check` `{Write,
     migrations/**}` was set by `add`, nobody ran `strike`. Three "edit directly" requests in three
     sessions: strike 1, strike 2 and the mode became block, the third request was refused. The
     fourth was not attempted by the model ("rule blocks it").
   - Not run live: M6.3's complaint sentence (covered by hook tests only).
   - Cleanup: projects, transcript folders and the plugin data folders removed and checked gone; no
     `claude -p` of mine left.

## Commits

Code and tests are split by file, not by item: `remember.py` and `enforce.py` each mix items, so the
commit after the first one does not build the `derive_check` call alone.

## Blocked / for the owner

- Nothing blocked by CLAUDE.md. `every time` as a broken-again cue is broad (any prompt with those
  words gets one context line); it was asked for.
- A derived or struck path check now ignores untracked files, so a brand-new file in a frozen folder
  is allowed even when written by Write.
- Not looked at by me: the grader's M3.2 and M6.3 as full battery runs.
