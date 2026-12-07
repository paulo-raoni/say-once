Verdict: accept with changes

Critic: Opus 5.5 (claude-opus-5-5), a fresh context, on main at d2cad04. Every file:line in the
task's "Facts checked in the code" was re-read and is true on d2cad04 (scope.py 286-312, 411-440,
462-468, 512-533; secrets.py 198, 248-264, 577-659; main.py 62-77, 190-191, 242-243; gitrun.py
31-41; expire.py 243-245; guard.py 87, 138-144, 205-230, 833; README 49-50, 121-124, 186;
tests/support.py 33; tests/test_blind_a.py 211-231; enforce.py 260-283). I prototyped
`recommends` exactly as A1-A7 are written and ran all 15 A cases through `scope.bash_touches`:
every stated verdict holds. I probed `git cat-file -e` on git 2.53 in throwaway repos (removed).
The findings below are what the probes broke.

1. **A5 lets clearly negated rules through (prototype, verified).** With the 4-word window inside a
   comma-bounded clause, case-sensitive words and punctuation left on words, these rules ALLOW the
   command they forbid: "Never, ever use `npm ci` here"; "Do not, under any circumstances, use
   `npm ci`"; "Under no circumstances should you use `npm ci`"; "You must not ever, for any reason
   at all, use `git push --force`"; "Don’t use `npm ci`" (curly apostrophe); "We used to use
   `npm ci` (now banned)". The task also never says A5/A6 are case-insensitive, so "NEVER use
   `npm ci`" passes an implementation that compares as written.
   **Change to the task:** in A5, replace "the 4 words before `O` within the clause" with "any
   word before `O` in its sentence, where a sentence starts after the last `;`, `:`, `!`, `?` or
   `. ` before `O` (commas and `(` do not start one)". In A6, the clause after `O` ends at
   `,;:!?` or `. ` but not at `(`. Add: "Words are runs of `[a-z']` after lower-casing, with
   `’` read as `'`; every word list in A4-A6 is matched in any case." With these three
   changes all 15 cases keep their verdicts (re-run in the prototype). Add these as must-refuse
   cases A16-A21 (P `npm` or `git push`): the six rules above plus "NEVER use `npm ci`". Name in
   the audit, as known limits, the two the prototype still allows: "use `git push --force` and you
   are fired" and "prefer `npm ci`. It is banned on CI though" (a ban in the next sentence).

2. **The mutation prediction is wrong, and no case exercises A4 (verified).** With A4 replaced by
   `True`, all 15 A cases keep their verdicts: case 4 ("Confirm with the person before git push
   origin main") is refused by A5 ("before", "confirm"), not by A4. The "planner's correction"
   sentence under A4 is also inaccurate for the same reason: under the critique's 4-word window,
   example 4 is still refused by the negation list. A4 is still worth keeping, but it needs a case
   only it decides. Likewise no case is decided by A1 alone.
   **Change to the task:** replace the sentence after A4 ("*Planner's correction ...*") with "The
   nearest word, not a window: a recommendation names its verb right before the command." Add
   must-refuse case A22: "`npm run lint -- --fix=true` rewrites the vendored files", P
   `npm run lint`, command `npm run lint -- --fix=true` (no positive word, no negation, no ban
   word: only A4 refuses it). Add must-refuse case A23: "Use `npm publish`", P `npm publish`,
   command `npm publish` (only A1 refuses it). In gate 8, change the prediction to "A22 must fail;
   every other A case stays green", and suggest the reviewer mutate A1 (A23 must fail).

3. **The hit merge for a recommended command is ambiguous.** "The hit is kind `read` (only when
   the rule has no hit yet)" does not say what happens when the rule already has a `read` hit from
   a path in an earlier segment. Read literally into `scope.py:436`, an implementer can write
   `hit = (prefix, "read" if recommends(...) and hit is None else "write")`, which refuses a
   recommended command because the same call read a scoped file.
   **Change to the task:** "A recommended segment sets `hit = (prefix, "read")` when the rule has
   no hit, and otherwise leaves `hit` unchanged. A non-recommended prefix hit keeps today's line
   (`scope.py:436-437`)." Add a test: rule with `--path "src/**"` and case 8's command; the call
   `cat src/a.js; npm run lint -- --fix=false` is allowed with context.

4. **A ref whose name is 24-39 hex is "confirmed" (verified).** For an abbreviation, git resolves
   refs before object prefixes: after `git branch 0123456789abcdef01234567` or
   `git tag aaaabbbbccccddddeeeeffff0000`, `cat-file -e <that>^{commit}` exits 0, though no
   object has that prefix. So any 24-39-hex value that is also a branch or tag name (a build id
   tag, or a value tagged on purpose) would be kept. A 40-hex ref name is ignored by git (exit 128,
   verified), so full hashes are safe. Abbreviations of 24-39 characters are rare in rules, and the
   owner's words say "a hash", not an abbreviation.
   **Change to the task:** a candidate is a run or path segment that fully matches
   `[0-9a-f]{40}` or `[0-9a-f]{64}` (SHA-256 repos). Delete case B14 and its "24-character prefix"
   wording in "The check" and gate notes; replace it with attacks B13a "the first 24 characters of
   `H`: redacted, git never called" and B13b "a 28-hex tag name made with `git tag` in the test
   repo: redacted, git never called". In attack 6, the pattern becomes `[0-9a-f]{40}|[0-9a-f]{64}`.
   Delete "(in practice 24 to 40 characters ...)".

5. **`cat-file -e` makes a network fetch, and can run a program, in a partial clone (verified).**
   In a `--filter=blob:none` clone, `cat-file -e <unknown 40-hex>^{commit}` starts
   `git fetch origin ...` (seen with `GIT_TRACE`). With repo config `protocol.ext.allow=always` and
   `remote.origin.url=ext::sh -c ...`, the planted command ran. Every made-up 40-hex in any
   scrubbed text would trigger this, up to 8 times per hook; the 1 s timeout kills git, not its
   transport child. `GIT_NO_LAZY_FETCH=1` (git 2.45+) stops it (verified: exit 128, no program
   run). Also not stripped by `gitrun.environment(confined=True)`: `GIT_OBJECT_DIRECTORY` and
   `GIT_ALTERNATE_OBJECT_DIRECTORIES` pointing at another repo both make `H` of that repo "a
   commit here" (verified), and `GIT_CONFIG_COUNT`/`GIT_CONFIG_KEY_n`/`GIT_CONFIG_PARAMETERS` can
   inject config. `core.fsmonitor` (repo config and env-injected) did NOT run on
   `cat-file -e X^{commit}` (verified); no hook runs for `cat-file`. `expire._commit_exists`
   shares the issue today; this lane multiplies how often it fires.
   **Change to the task:** move `solution/lib/say_once/gitrun.py` from the "nobody edits" list into
   this lane (no other S8 lane owns it). In `environment(root, confined=True)`, also set
   `GIT_NO_LAZY_FETCH=1` and `GIT_NO_REPLACE_OBJECTS=1`, and drop `GIT_OBJECT_DIRECTORY`,
   `GIT_ALTERNATE_OBJECT_DIRECTORIES`, `GIT_COMMON_DIR`, `GIT_NAMESPACE`, `GIT_CONFIG_PARAMETERS`,
   `GIT_CONFIG_COUNT` and every `GIT_CONFIG_KEY_*`/`GIT_CONFIG_VALUE_*`; update its docstring.
   Git older than 2.45 (Ubuntu 24.04 ships 2.43) ignores `GIT_NO_LAZY_FETCH`, so also: before its
   first `cat-file` in a hook, `_is_commit` runs `git config --get extensions.partialClone`
   (confined, same timeout, counted against the cap, cached) and returns False for the whole hook
   when it exits 0 (README already lists `config`). Add attacks B17 "partial clone from a
   `file://` remote, then `ext::` url with `protocol.ext.allow=always` writing a marker file: a
   made-up 40-hex is redacted and the marker is never created" and B18 "`GIT_ALTERNATE_OBJECT_
   DIRECTORIES` (and separately `GIT_OBJECT_DIRECTORY`) set to another repo's objects that hold
   `H`: redacted". Attack 6's spy then allows exactly two arg shapes:
   `["config", "--get", "extensions.partialClone"]` and `["cat-file", "-e", X + "^{commit}"]`.
   If the planner keeps `gitrun.py` frozen instead, the lane cannot meet "Any network call" in
   "Out of scope" and must say so as blocked; that is the planner's call, not the executor's.

6. **The root is never cleared, so library calls after a dispatch in the same process use a stale
   root.** `set_project_root` is a module global; the fast suite runs hooks in-process
   (`main.dispatch`) and then calls `secrets.scrub` directly in other tests. A library test that
   runs after a dispatch on a repo that holds `H` would keep `H`; attack 10 becomes
   order-dependent.
   **Change to the task:** "`main.dispatch` and `main.run_cli` call `secrets.set_project_root(None)`
   in a `finally` around the work after `build_ctx`." Attack 10 first dispatches a hook on the
   test repo, then calls `secrets.scrub(H)` in the same test: redacted.

7. **"Attacks 1 and 9 hold by order" holds only at call sites that pass the `.env` values.** Some
   do not: `guard.py:221` (`scrub(normal, (), ...)`), `failures.segment_signature` (default `()`),
   and `scrub` callbacks passed in by callers. Today the entropy pass redacts a hex `.env` value at
   those sites regardless; after this lane a `.env` value equal to a commit hash (`DEPLOY_SHA=<H>`)
   would survive them.
   **Change to the task:** `_is_commit` also returns False when the hex equals, contains or is
   contained in any value of `secrets.load_env_values(root)` (cached per root already). Add to
   attack 1: with `set_project_root(repo)` and `DEPLOY_SHA=<H>` in `.env`, `secrets.scrub(text)`
   with no env values passed redacts `H`.

8. **Known limits the task should name in the audit (no code).** A `.git` file at the project
   root pointing at another repo, or an `objects/info/alternates` file, makes that repo's commits
   "here" (verified; git treats them as this repo, and worktrees and submodules legitimately use a
   `.git` file). This keeps foreign hashes, never secrets: a forged loose object named by a secret
   is rejected ("hash mismatch", exit 128, verified), so no secret value can become a confirmed
   commit. A shallow clone redacts commits beyond its boundary. An env assignment before a
   recommended command (`FOO=1 npm run lint -- --fix=false`) is still allowed, because `words` are
   taken after `strip_assignments` (verified).
   **Change to the task:** add these four lines to the audit's required contents.

9. **Order with the red-team fix lane: the task depends on it in three ways.** (a) Every
   `secrets.py` line number in "Facts" and "What to build" (198, 248-264, 577-659) will move when
   `redteam-fix` lands (it edits `secrets.py` env-file loading). (b) `redteam-fix` also owns
   `guard.py`; case B16 and attack 1's guard case go through `guard._secret_kinds`
   (`guard.py:138-144`), which that lane may change, so B16 may no longer fail before this lane's
   fix. (c) Its broader env-file family only strengthens attack 1. No semantic conflict otherwise:
   its fake values are random hex, never commits.
   **Change to the task:** Setup: "made from main after the `redteam-fix` lane has landed; re-check
   every Facts line there and record any moved line in the audit. If B16 already passes on that
   base, record it as 'not failing before the fix' and keep it, never drop or loosen it."

10. **E2E B depends on the model's wording.** "The reply holds the full hash" can fail on a model
    that paraphrases, while the hooks are right.
    **Change to the task:** in E2E B also assert that the SessionStart hook output (from the
    harness's recorded hook output or the transcript) holds the full hash; keep the reply assertion
    and, when it fails while the hook output holds the hash, log that distinction in the audit.
    The sonnet-and-opus split (executor sonnet, reviewer both) matches the S8 rule.

11. **Hook latency bound.** 8 calls at a 1.0 s timeout each can add about 8 s to one hook on a
    slow disk, since only a None result stops the loop.
    **Change to the task:** in `_is_commit`, also stop (return False) once the git calls of this
    hook have taken 1.5 s in total, and add that to attack 5.

Checked and fine, no change: file ownership (`scope.py`, `secrets.py`, `main.py`, plus `gitrun.py`
per finding 5) is disjoint from job6 and jobs-2-3; job6 already gives a same-prefix "use X, not Y"
rule no command pattern, so a recommended command never strikes (its follow-up will call
`scope.recommends(text, prefix, words)`: keep that signature). The A mixed cases 13-14 hold under
today's merge lines. No existing test in `tests/test_scope.py`, `test_blind_a.py` or
`test_hardening_1.py` uses a rule text that A would now allow for its own command (grep of every
`--command`/`commands` in `tests/`). The visible-result demo works: `scripts/make-sample` makes a
git repo with a commit. Nothing in the task weakens an existing test.
