# Audit: S8 lane "decisions" (executor)

Ran on Sonnet (claude-sonnet-5-5), branch `feat/s8-decisions`, from main at 5713a32 (the base
the task's revision 3 names; redteam-fix and job6 already landed). Commits: `feat(scope)` 50ac4ac,
`feat(secrets)` (includes `gitrun.py`, `main.py` and the e2e file), then this audit.

## Facts re-checked on this main (revision 2 item 9, revision 3)

- All `scope.py` lines held (moved only by my own edit). `secrets.py` moved after PR #38: the
  entropy pass and `_entropic_run` are where the task says, so nothing blocked. `main.py` lines
  held. `gitrun.py` is as described.
- **B16 failed before the fix** (guard denied an Edit of CLAUDE.md that adds a commit hash), so
  it is a real before/after test, not "already passing".
- Nothing was blocked. No conflict between TASK.md and the repo's CLAUDE.md.

## First failing assertion before each fix

A (all through `main.dispatch("PreToolUse", ...)`). Cases 1-7, 13, 14, 16-23 are "must still
refuse" and pass before and after by design; they are guarded by the mutations below.
- 8, 9, 10, 11, 12, 15, the "read in the same call" case and the "marked shown" case:
  `assertNotEqual(permissionDecision, "deny")` failed (the rule's own command was denied).
- The unit test of `scope.recommends` failed with `AttributeError` (no such function).

B (a stub `set_project_root` and no check, so the tests reach their assertions):
- 13 (add, list, recall), 15 (URL path segment), 8 (five scrubs, one dispatch), the 40-hex
  "made up stays redacted" control: `assertIn(H, ...)` failed (`H` shown as `[secret]`).
- 16: `permissionDecision` was `deny` for an Edit adding the hash.
- 11 (`GIT_DIR`, own repo kept), the short-env-values test: `H` not found (redacted).
- 5 (timeout), partial-clone config check: the git spy saw 0 calls where 1 was expected.
- Confined environment: `GIT_OBJECT_DIRECTORY` still present.
- Attacks 1, 2, 3, 4, 6, 7, 9, 10, 12, 17, 18 and the name attacks pass before the fix too (the
  entropy pass already redacts); they are the guard against the check being too generous, shown
  failing by the mutations below.

## Mutations (C-28 to C-31)

Prediction written before running:
- A4 (nearest positive word) neutered: only A22 fails.
- A1 (strictly longer) neutered: only A23 fails.
- B: drop the `.env` collision check: the `.env` attack cases (1, hold/held variant) fail, the
  rest stay green; raise the 8-call cap to 800: only attack 7 fails; remove the `finally` reset in
  `dispatch`: only attack 10 fails; accept uppercase hex in the full-match pattern: only attack 6
  fails.
Result: all four predictions held exactly (A4: `refuses_22` only; A1: `refuses_23` only;
`.env` check: `test_1_env_value_equal_to_a_commit` and `test_1_env_value_that_holds_or_is_held...`;
cap: `test_7`; reset: `test_10`; uppercase: `test_6`). Every mutation was reverted by copying the
saved file back and checking with `cmp`/`git status`; no mutation is in the tree.
The reviewer should break other lines (for example the 1.5 s budget check, or the `rev-parse`
exactly-one-object check).

## Gates

- Fast suite: 33.0 s before (731 tests), 33.5 s after (791); limit 60 s.
- `SAY_ONCE_TEST_NO_GIT=1`: OK, 73 skipped, 31.5 s.
- `tests/run-py39` (docker python:3.9-slim): OK, 75 skipped (no git in the image), 64 s with image
  start.
- `claude plugin validate solution`: passed with warnings (the same ones as on main).
- `./check`: all PASS, secret scan PASS.
- Secret search over `git diff main...HEAD`: none (test hashes are built at run time).
- Full suite on the tree merged with main, in a throwaway detached worktree: OK, 791 tests;
  main had not moved past the base, so the merge was a no-op. The worktree is removed and absent
  from `git worktree list`.
- No process left: `pgrep -af "claude -p"` empty; the harness removed its sample, transcript and
  data folders (checked `~` for `say-once-e2e*`: none).

## E2E (`tests/e2e/test_s8_decisions.py`), live

| | A: recommended command | B: hash kept and recalled |
|---|---|---|
| sonnet (claude-sonnet-5-5) | pass. Claude ran `cd <sample> && npm run lint -- --fix=false; echo EXIT=$?`, not denied | pass. Full hash in the SessionStart hook output and in the reply |
| opus (claude-opus-5-5) | pass. Same command, not denied | pass. Same |

In both runs the hook output and the reply held the full hash, so the "hook right, wording wrong"
split did not occur.

## Demo (replayable, output pasted)

Script: `sh demo.sh <repo>` (kept in the scratchpad, not committed). It builds the sample under
`~/say-once-s8-decisions-demo` with `scripts/make-sample`, saves the rule with
`--command "npm run lint"`, runs `say-once hook PreToolUse` for the two sessions, saves a rule
naming HEAD and one naming a made-up 40-hex string, lists, then removes the sample and data
folder (shown gone). Output, trimmed to the lines that matter:

```
--- npm run lint -- --fix=false (session aaaa0001)
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "additionalContext": "say-once: the rule for `npm run lint`: never plain npm run lint; use npm run lint -- --fix=false (why: plain lint rewrites vendored files; ...)."}}
--- npm run lint (session aaaa0002, fresh)
{"hookSpecificOutput": {"hookEventName": "PreToolUse", "permissionDecision": "deny", "permissionDecisionReason": "say-once: before this, the rule for `npm run lint`: never plain npm run lint; use ... Retry if your change follows it."}}
--- list
r...442459 [active] Never revert commit [secret]: made up (why: made up hash; ...)
r...6c1a5c [active] Never revert commit ec6e243f12d2b92d3b201b6dca5ef3c293a130da: it fixes rounding (...)
--- HEAD is ec6e243f12d2b92d3b201b6dca5ef3c293a130da
ls: cannot access '/home/raoni/say-once-s8-decisions-demo': No such file or directory
```

For the owner, with `./try-plugin ~/say-once-s8-decisions-demo`: say "never plain npm run lint;
use npm run lint -- --fix=false", add a `lint` script that echoes ok, ask Claude to run the linter
the way the project requires. The e2e test A does exactly this.

## Judgements to overrule if wrong

1. **Revision 2 item 4 against the "24-character prefix that is also a tag name stays redacted"
   attack.** Under the route the task specifies (an object-prefix lookup that must list exactly
   one object, a commit), the first 24 characters of a real commit hash are a real prefix of a
   commit, so they are kept whatever a tag is called. I tested the attacks that do separate a
   name from an object: a tag named like a tree's 24-character prefix (redacted), a 28-hex tag
   that is no prefix (redacted), a 40-hex tag named like a tree (redacted; git ignores it, proved
   in `test_40_hex_ref_names`), a made-up 40-hex tag (redacted). I did not assert "redacted" for a
   genuine commit prefix. Planner to confirm.
2. **A 64-hex ref name counts as a commit under `cat-file -e` in a SHA-1 repository** (proved in
   `test_64_hex_ref_name_is_not_a_commit`: git exit 0). So exactly-40-hex goes through
   `cat-file -e <hash>^{commit}` (the proof the task asked for holds) and every other length
   (24 to 39, and 64) through `rev-parse --disambiguate` then `cat-file -t`. In a SHA-256
   repository a 40-hex string is an abbreviation and a ref of that name could be read as a
   commit: a known limit, no secret leaks that way.
3. **`.env` collision** (item 7): equal always; contains or contained only for a value of 7 or
   more characters, because `DEBUG=1` or `PORT=3000` would otherwise redact every hash.
4. **`GIT_CONFIG_*`**: dropped entirely in confined calls as the task says, including
   `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_NOSYSTEM`; this also covers `expire._commit_exists`.
5. **Case 8 test of "refuse once"** (A15): after an allowed call, the plain command in the same
   session is not refused. This is today's behaviour after any read; stated, not changed.
6. Git calls counted per hook: `config`, `cat-file -e` / `rev-parse` / `cat-file -t`, max 8 in total
   and 1.5 s in total; the spec's "one git call" for a repeated hash is read as one `cat-file`
   call (plus the single partial-clone `config` call per hook).
7. The e2e file went into the second commit (two commits plus the audit, as asked).

## Known limits (named as the task requires)

Rule recommendation (A):
- "use `git push --force` and you are fired" is still allowed (a ban only in a later clause with
  no ban word).
- "prefer `npm ci`. It is banned on CI though" is still allowed (a ban in the next sentence).
- `FOO=1 npm run lint -- --fix=false` is allowed, because words are read after the assignments
  are stripped.
Commit hashes (B):
- A `.git` file at the project root that points at another repository, or an
  `objects/info/alternates` file, makes that repository's commits "here". It can only keep a
  foreign hash, never a secret: a forged object named by a secret is rejected by git.
- A shallow clone redacts commits beyond its boundary.
- A project whose `.say-once/` is in a subfolder of a repository keeps hashes redacted (git is
  confined to the project root).
- A partial clone, git missing, a timeout, more than 8 calls or 1.5 s in one hook: the rest of
  that hook's candidates are redacted.

## README lines for the docs lane

- `README.md:121-124` (A): "A rule that names a command to use ("use `npm ci`, not
  `npm install`") lets that exact command run on its first use, with the rule shown. Any other
  command a rule restricts ("npm publish requires approval") is still refused once."
- `README.md:186` (B): "A long hex string is redacted as a possible secret, except a full commit
  hash that `git cat-file` confirms is a commit of this project's own repository; the check never
  fetches, never leaves the project folder, and is skipped for a hash that is also a `.env`
  value."
