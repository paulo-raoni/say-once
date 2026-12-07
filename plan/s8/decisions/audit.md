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

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the code. Read TASK.md
(revision 3 is the newest), the critique, the owner's two decisions in `plan/slices.md`, this
audit, and `git diff main...HEAD`. main had not moved past the lane's base, so the merge with main
is a no-op and clean (`git merge-tree`).

### Gates re-run

- Fast suite: 791 tests OK, 34.4 s (limit 60 s). No-git run: OK, 73 skipped, 32.0 s.
- `tests/run-py39`: OK, 75 skipped, 63 s; no container left.
- `claude plugin validate solution`: passed with warnings. `./check`: all PASS, secret scan PASS.
- No existing test changed: the diff adds `tests/test_s8_decisions.py` and
  `tests/e2e/test_s8_decisions.py` and touches no other test file.
- File ownership: the diff touches only `scope.py`, `secrets.py`, `main.py`, `gitrun.py`, the two
  new test files and this audit. Nothing of `enforce.py`, `remember.py`, `tidy.py`, `store.py`,
  `SKILL.md`, `written.py`, `expire.py` or `failures.py`.
- Secret search over the diff: no token shapes; the only long hex strings are two copies of the
  executor's demo commit hash in this audit (a commit of a deleted sample, not a secret). The
  commits carry no attribution.

### Mutations (prediction written before running)

- M1, `scope.py`: the earlier-in-the-sentence negation scan in `_recommended_at` disabled.
  Predicted: exactly the must-refuse cases 16, 17, 18, 19, 20 and 21b fail; everything else green.
  Result: exactly those six failed. Reverted with `git checkout`; `git status` clean.
- M2, `gitrun.py`: the `GIT_NO_LAZY_FETCH` line removed. Predicted:
  `test_environment_of_a_confined_call` and `test_17_the_environment_alone_stops_a_lazy_fetch`
  fail, `test_17_partial_clone_never_runs_a_program` stays green (the partial-clone probe should
  stop it). Result: the two predicted failed AND `test_17_partial_clone_never_runs_a_program`
  failed too: the planted program ran. The prediction missed; that miss is finding 1. Reverted;
  `git status` clean.

### Attacks run (throwaway repos under /tmp, values built at run time, all removed)

All held except where noted: a commit hash kept in its own repo and redacted with no root; a
`.env` value equal to the full hash (key not secret-looking), a 12-hex and a 7-hex prefix of it in
`.env` (the hash in the text), the full hash in `.env` with its 24-character prefix in the text,
and a 24-character prefix in `.env` with the full hash in the text: all redacted, no git call. A
project folder with no `.git`, and git missing from PATH: redacted. Branches and tags with random
24-, 40- and 64-hex names pointing at a commit: all redacted (the names are not object prefixes).
A 7-hex tag: never redacted (too short to look random, as before). A real 24-character commit
prefix, also when a tag of that name points at a tree: kept (judgement 1). A repo above the
project (subfolder with `.say-once/`): redacted. `GIT_DIR`, `GIT_OBJECT_DIRECTORY`,
`GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_CONFIG_PARAMETERS` pointing at another repo: redacted. An
`objects/info/alternates` file: the other repo's hash kept (the named known limit). A partial clone
with an `ext::` url and `protocol.ext.allow=always`: redacted, no program ran, no fetch in a
`GIT_TRACE` log, but only because of `GIT_NO_LAZY_FETCH` (see finding 1). A git that sleeps 3 s:
one call, cut at 1.0 s, all three candidates redacted.

### Command match

Every owner and critique refusal example refuses (checked through `scope.recommends` and the
hook tests): npm publish requires approval; Ask before terraform apply in prod; Only Paulo runs
make deploy; Confirm with the person before git push origin main; Run npm publish --dry-run before
a release; npm publish itself only from CI (both commands); never run npm publish by hand;
"Never, ever use `npm ci`"; the curly-apostrophe "Don't". "Use `npm ci`, not `npm install`" allows
`npm ci` and refuses `npm install`. A recommended command followed by the plain one in the same
call is refused (case 13, and seen at hook level).

### Visible result

- Hook-level demo, rerun by me on a fresh sample from `scripts/make-sample` (removed after): the
  recommended lint command got the rule as context with no deny; plain `npm run lint` and
  "recommended && plain" in fresh sessions were denied with the rule; `say-once list` and the
  SessionStart recall showed the sample's HEAD hash in full and `[secret]` for a made-up 40-hex.
  Note: the demo needs UUID-shaped session ids; a short id gets no answer (existing behaviour).
- Hook timing: PreToolUse 70-80 ms, SessionStart with two git calls 90 ms; a scrub with 12
  made-up 40-hex candidates made 8 git calls in 8 ms. Under 200 ms.
- E2E, both pass: sonnet resolved claude-sonnet-5-5 (A: ran the recommended command, not denied;
  B: full hash in the SessionStart output and the reply); opus resolved claude-opus-5-5 (same).
  No `claude -p` left; no e2e sample folder left in `~`.

### The four judgements

1. 24-character prefix that is also a tag name: **accept.** A real prefix of a commit names that
   commit; the owner's words keep "a hash that git confirms is a commit here". The ref-name danger
   the critique found is closed: names that are not object prefixes stay redacted (seen above).
2. 64-hex ref names via `rev-parse --disambiguate`: **accept.** It is the narrower route revision 2
   item 4 prescribes when a length is unsafe, and it was proved unsafe for 64 in a SHA-1 repo.
3. `.env` containment only for values of 7+ characters: **accept.** Equality is always checked; a
   value under 7 characters cannot contain a 7+ candidate, and matching it inside a hash only
   redacts real hashes without protecting a secret.
4. Every `GIT_CONFIG_*` dropped, including `GIT_CONFIG_GLOBAL` and `GIT_CONFIG_NOSYSTEM`:
   **accept.** It is what revision 2 item 5 says. Side effect: a confined call may read the
   default global and system config, and a check that then fails only redacts, or for
   `expire._commit_exists` only keeps a rule; both fail safe.

### Findings

1. **The partial-clone probe does not recognise a partial clone made by current git.**
   `secrets._commit_check` asks `git config --get extensions.partialClone`, but `git clone
   --filter=blob:none` on git 2.53 writes `remote.origin.promisor = true` and no
   `extensions.partialClone` (verified: the probe exits 1, then `cat-file -e` runs). On this git
   only `GIT_NO_LAZY_FETCH` stops the lazy fetch and the planted `ext::` program (mutation M2).
   Git keeps the same clone layout since its promisor-remote rework (about 2.24, from git's
   history, not run here), so on git 2.24 to 2.44, which ignores `GIT_NO_LAZY_FETCH` (Ubuntu
   24.04 ships 2.43), every made-up 40-hex in a scrubbed text can start a fetch and run a
   configured program: the fallback revision 2 item 5 requires does not work there. Fix: treat
   the repo as partial when any `extensions.partialClone` or `remote.<name>.promisor` key is set
   (for example one counted call `git config --get-regexp
   "^(extensions\.partialclone|remote\..*\.promisor)$"`, partial on exit 0 or no answer); add the
   new arg shape to the spy; and make `test_17_partial_clone_never_runs_a_program` prove the probe
   alone stops a real `--filter` clone with `GIT_NO_LAZY_FETCH` taken out of the environment (as
   the other test does with the config check), so mutation M2 leaves it green.

### Notes (known limits, no change asked)

- "Use npm ci, which is forbidden here" is allowed: a ban word after a comma is outside the
  clause A6 reads. Same family as the named "and you are fired" limit; worth one line in the
  known limits.
- 3691 `say-once-test-*` folders sit in /tmp, all older than this review (none from my runs);
  reported, left as found.

Verdict: fix

## Fix round

Model: Sonnet (claude-sonnet-5-5). Revision 4 item 1, the only change.

- `secrets.py`: the partial-clone check is now one counted, confined call,
  `git config --get-regexp "^(extensions\.partialclone|remote\..*\.promisor)$"`. Exit 1 (no such
  key) means not partial; exit 0, a timeout or any other answer means partial, and every hash of
  that hook stays redacted. Current git marks a partial clone with `remote.<name>.promisor`, which
  the old single-key check could miss.
- Tests: the spy's allowed shape is the new call. New `test_17_the_check_alone_stops_a_real_partial_clone`
  makes a real `--filter=blob:none` clone with a planted `ext::` remote, removes
  `GIT_NO_LAZY_FETCH` from the environment, and asserts the only git call is `config`, no
  `cat-file`, no program run; it repeats with `extensions.partialclone` unset so only
  `remote.origin.promisor` is left to see.
- Gates: fast suite OK (792 tests, 32.5 s); no-git run OK (74 skipped); `tests/run-py39` OK (76
  skipped); `claude plugin validate solution` passed with warnings; `./check` all PASS. A stray
  `__pycache__` under `solution/lib/say_once` made `test_no_bytecode_written` fail once; I removed
  it and the suites passed (none left).

## Re-review

Reviewer: Opus 5.5 (claude-opus-5-5), the same context as the landing review, on 33023c7.

- Finding 1 is closed. The fix round changed only `secrets.py` (the partial-clone check is now
  `config --get-regexp` over `extensions.partialclone` and `remote.*.promisor`), the spy and one
  new test in `tests/test_s8_decisions.py`, and this audit. No other file changed, and the commit
  carries no attribution.
- My own probe, in throwaway repos under /tmp (removed), with `GIT_NO_LAZY_FETCH` taken out of the
  confined environment: a real `--filter=blob:none` clone with an `ext::` remote and
  `protocol.ext.allow=always`, and a plain repo with only a `remote.<name>.promisor` key and an
  `ext::` url. In both, a made-up 40-hex was redacted, the only git call was `config
  --get-regexp`, no `cat-file` ran and no program ran. Sanity: plain git on the same clone with
  the guard removed did run the planted program, so the probe was live.
- Fast suite: 792 tests OK, 33.2 s. On the tree merged with current main (b39cfba, merges
  cleanly), in a throwaway detached worktree removed afterwards: 851 tests OK. `./check`: all
  PASS. E2E on sonnet (resolved claude-sonnet-5-5): both scenarios pass, hash in the SessionStart
  output and the reply, the recommended lint command ran undenied. No `claude -p` and no e2e
  sample left.
- The stray `__pycache__`: not from this lane. The lane's tests, the e2e harness and test file
  set `sys.dont_write_bytecode`, the hooks run through `bin/say-once`, which exports
  `PYTHONDONTWRITEBYTECODE=1`, and a git call writes no bytecode. After the fast suite, `./check`
  and the e2e, no `__pycache__` exists under `solution/` or `tests/`. The source was my own
  review probes: they imported `say_once` from `solution/lib` with `python3 -I`, which ignores
  `PYTHONDONTWRITEBYTECODE` and does not imply `-B`. I reproduced it (the folder appeared, holding
  only `__init__`, `gitrun` and `secrets`, the modules my probe imported) and removed it.
  Not a finding against the lane.

No findings.

Verdict: land
