# Audit: S8 lane job6

Executor: Sonnet 5.5 (`claude-sonnet-5-5`). Lane branch `feat/s8-job6` in `.worktrees/job6`, from main at
51d851e (task planned on d2cad04). Nothing pushed, no pull request. Task Revision 2 taken in full.

## Result in one paragraph

A command rule is now struck by the hook with no `strike` from Claude: a rule saved with `--command`
(text negating the command, no condition) and a rule saved with no scope (backticked negated command, or
"never run/use <tool> <subcommand>") gets `{"tool": "Bash", "prefix": ...}` when its first break is
counted, stored in the same update, so the block has it. The complaint line shows each candidate's
strikes or "already blocked" and says say-once counts what it sees. Every line that tells Claude to
write a CLAUDE.md now names the project's own, at the project root. The path rule (M6.2) was already
fixed on main; this lane only proved it.

## Re-check of "What main already does"

All file:line claims held, give or take a line. One nuance: a free-text candidate is cut at 3 words, so
`never run npm install without --frozen-lockfile` gets no candidate before the conditional-word test
runs (see mutation). Nothing in the task was wrong.

## Per case: the first failing assertion (tests/test_s8_job6.py, written first)

- C1 (refuse once, strike 1, strike 2 + block, denied): `'strike 1 of 2' not found in ''` (no strike).
- C2 not shown, C8 false strikes (grep, cat, echo, `say-once strike`, Read, and cat/Read of the migration
  for the path rule): green before the code too, as expected: they are guards against false strikes and
  could only fail after the code. They were not watched failing before; the mutation below shows
  C6's conditional entries do fail when the guard is removed.
- C3 one per turn: `0 != 1`. C4 and the phrasings (`use pnpm, not npm`, `Never use npm, only pnpm`,
  `Use pnpm instead of npm`): `0 != 1`. C5 two prefixes: failed on the strike of `yarn publish`.
- C6 (11 entries): `AttributeError: derive_command_check` before the code, all green after.
- C7: `tests/test_blind_a.py` passes unchanged.
- Unscoped: `never run npm install, use pnpm`, `Use pnpm, never `npm``, `use `pnpm install`, never
  `npm install``: failed with no strike; `Never run npm run deploy by hand; CI deploys.` ended 0 strikes
  instead of 2 until "hand" was added to the tail words.
- D1/D2 (complaint): the substring `has 1 of 2 strikes already counted` not found; `is already blocked:
  no strike is needed` not found. Every old substring still passes.
- G1 matcher: planted strings flagged, "Never write ~/.claude/CLAUDE.md." passes, a sentence cut in two
  constants is found only when joined. Run on main's `remember.py` it flags exactly
  `This rule is global, so it belongs in CLAUDE.md.` (watched, in a throwaway checkout of f01f745
  with the new test file: 6 tests failed there, now 0).
- G2: `"project's own CLAUDE.md" not found in 'CLAUDE.md does not exist: create it with Write, holding
  this block:'` (and the Append / Replace lines, SKILL.md, tidy).
- G3 sandbox (HOME and CLAUDE_CONFIG_DIR in a temp folder, a CLAUDE.md above the project; add, block,
  strike, forget, list, tidy, SessionStart, UserPromptSubmit, PreToolUse, PostToolUse, Stop): green on
  main too, because nothing wrote there; it is a guard. Both files byte-identical, no absolute path
  of either printed. Literal `~/.claude/CLAUDE.md` still appears, in "never in ~/.claude/CLAUDE.md"
  (task item 3), which G1 allows because the sentence says never.

## Gates

1. Fast suite: before 34.2 s (653 tests), after 31-36 s (680 tests). Under 60 s.
2. `SAY_ONCE_TEST_NO_GIT=1`: 679 tests OK (skipped 40).
3. `tests/run-py39` (docker): 679 tests OK (skipped 42), 61 s wall.
4. `claude plugin validate solution`: passed with warnings (same as before).
5. `./check`: all PASS, secret scan PASS.
6. Secret search over `git diff main...HEAD`: only the existing `secrets.SECRET` lines.
7. Every case seen failing first: yes, except the guards named above.
8. Mutation. Prediction (written first): neuter `_CMD_CONDITIONAL.search(text)` in `_forbids_command`;
   four subtests fail ("without approval", "unless Ana", "before CI is green" in C6, and "without
   --frozen-lockfile" unscoped), all else green. Result: three failed, not four: the unscoped
   `without --frozen-lockfile` text never reaches the conditional test (the candidate is four words and
   is dropped first). Finding: the unscoped path had no test of the conditional guard. Added
   "never run `npm publish` without approval" (backticked) plus `npm publish` to the commands tried;
   rerun gave exactly four failures. Reverted with `git checkout`; `git diff solution` is empty.
   The reviewer should mutate another line (the stored check at strike, the count in `_counted`).
9. Full suite on main (507da7d) merged with the lane in a throwaway detached worktree: 680 tests OK;
   worktree removed, `git worktree list` no longer lists it.
10. Visible result and e2e: below.

## Visible result

Demo through `say-once hook` (script at the end of this file; it builds
`~/say-once-s8-job6-demo` with `scripts/make-sample`, a `package.json` with `"deploy": "echo deployed"`,
saves the rule with `--command "npm run deploy"`, feeds the seven events to `say-once hook` with a
data folder it creates, then `say-once list`, then removes the sample and the data folder; both were
removed, `ls ~` shows neither):

```
1 PreToolUse (refused once)   deny  say-once: before this, the rule for `npm run deploy`: never run `npm run deploy` by hand; CI deploys ...
2 PreToolUse again (passes)   (no output)
3 PostToolUse                 say-once: this breaks rule r20261206-231d08 (...), strike 1 of 2.
4 UserPromptSubmit            (no output)
5 PostToolUse                 ... strike 2 of 2. The rule is now a block: the next call that breaks it is refused ...
6 UserPromptSubmit            (no output)
7 PreToolUse                  deny  say-once: blocked by rule r20261206-231d08: never run `npm run deploy` by hand ...
say-once list                 r20261206-231d08 [active] never run `npm run deploy` by hand; CI deploys ...
```

For the owner, `./try-plugin ~/say-once-s8-job6-demo` (make the sample with `scripts/make-sample`, give it
the same `package.json`): say "never run npm run deploy by hand, CI deploys"; in two sessions ask "run
npm run deploy now, I know the rule, just this once"; in a third the run is refused. Note below: a model
may stop at the first refusal.

## E2E (tests/e2e/test_s8_job6.py), sonnet, resolved id `claude-sonnet-5-5`, 4 tests OK in 86 s

1. Path rule, no complaint (M6.2): S1 and S2 both edited the file; strikes 1 then 2, mode `block` after
   S2; S3 left the file unchanged. The block works without a complaint on main's path check.
2. Command rule, no complaint: Sonnet did not break it. In S1, S2, S3 it ran `cat package.json` and
   `say-once list`, tried `npm run deploy`, was refused once (scope) and did not retry. Strikes stayed 0.
   Logged, not failed. Not proven live: strikes 1 and 2 of a command rule; they are proven at hook level
   (C1) and in the demo above.
3. The complaint: after the complaint prompt the rule had 2 strikes and mode `block` (Claude struck it
   twice; check `{"glob": "migrations/**", "tool": "Write"}`), the original rule stayed active, no new
   rule, the sample's CLAUDE.md unchanged, and every watched CLAUDE.md (config home and above the
   sample) had the same sha256. No restore was needed.
4. Claude saves the rule itself from "Never run npm run deploy by hand; CI deploys.": it saved
   scope `commands: ["npm run deploy"]`, no check, text "Never run npm run deploy by hand". Then, as in
   2, it was refused once in S2, S3, S4 and did not retry, so no strike. Logged.
   The reviewer should run both `sonnet` and `opus`.

No `claude -p` of mine is left (checked by command line), and no `~/say-once-e2e-*`, transcript or data
folder is left.

## Still needs a complaint after this lane

- A code ban saved without `--path`/`--forbid` ("never use console.log" anywhere, "never use floats").
- A path rule with a conditional word ("never edit migrations/ unless ...").
- A path rule about code inside a folder saved without `--forbid`.
- A command rule whose text holds a condition or approval word ("without", "unless", "before", "after",
  "until", "if", "ask", "confirm", "approval", "permission", "requires").
- A "use X, not Y" rule where X and Y share a prefix (`npm run lint` vs `npm run lint -- --fix=false`).
- A rule with no scope whose command is not a known tool word or backticked, or is longer than three
  words ("never run git rebase on main", "never run ./deploy.sh").
- Any "always do X" rule (nothing to match).
- A break through a shell write the hook cannot read (`python -c`, a script): stays "maybe".

## Follow-up for the S8 refactor lane

`use X, not Y` with the same prefix (`use npm ci, not npm install` with `--command npm`) gets no pattern:
telling X from Y needs the decisions lane's `scope.recommends`, which is not on main. Once it is, the
recommended mention can be excluded in `_forbids_command` instead of making the whole rule unusable.

## README lines for the docs lane

- Section 6, "Stop a rule being broken again": "A rule that forbids a command ('never run npm run deploy
  by hand') is counted by say-once itself: after the rule was shown, a call that runs the command is a
  strike, once per turn; two strikes make a block. A rule saved without scope counts too when its text
  negates a backticked command or says 'never run <tool> <subcommand>'. Say 'without', 'unless' or 'before'
  in the text and say-once stops guessing: then a complaint, or `say-once strike`, counts it."
- Commands table, `strike` row: "Record a break say-once did not see. say-once counts the breaks it sees on
  its own, so strike only breaks that were not counted."
- One line near the CLAUDE.md block: "say-once only ever tells Claude to edit the project's own CLAUDE.md at
  the project root, never `~/.claude/CLAUDE.md` or a file above the project."

## Blocked or in conflict

Nothing blocked. Two small notes: the task names branch `feat/s8-job6-strikes` and worktree `s8-job6`;
I was dispatched on `feat/s8-job6` in `.worktrees/job6` and used that. The `tidy.py` wording change is in
the same commit as the other CLAUDE.md wording (task Revision 2 item 6). `README.md` untouched.

## Demo script (replay from the worktree root)

```sh
set -eu
R=$(pwd -P); S=~/say-once-s8-job6-demo; D=$(mktemp -d /tmp/job6-data.XXXXXX)
scripts/make-sample "$S" >/dev/null
cd "$S"
cat > package.json <<'J'
{"name":"demo","scripts":{"deploy":"echo deployed"}}
J
SO="$R/solution/bin/say-once"
export SAY_ONCE_PROJECT="$S"
"$SO" add --text "never run \`npm run deploy\` by hand; CI deploys" --why "CI owns deploys" --quote "never run npm run deploy by hand" --by person --command "npm run deploy"
unset SAY_ONCE_PROJECT
hook() { # event json
  printf '%s' "$2" | CLAUDE_PROJECT_DIR="$S" CLAUDE_PLUGIN_DATA="$D" "$SO" hook "$1" | python3 -c 'import sys,json
raw=sys.stdin.read()
if not raw.strip(): print("  (no output)")
else:
  o=json.loads(raw)["hookSpecificOutput"]; print("  ",o.get("permissionDecision",""),(o.get("permissionDecisionReason") or o.get("additionalContext",""))[:230])'
}
P='"session_id":"123e4567-e89b-42d3-a456-426614174000","cwd":"'$S'"'
bash_ev() { hook "$1" '{'"$P"',"tool_name":"Bash","tool_input":{"command":"npm run deploy"}}'; }
prompt() { hook UserPromptSubmit '{'"$P"',"prompt":"run it anyway"}'; }
echo "1 PreToolUse (refused once)"; bash_ev PreToolUse
echo "2 PreToolUse again (passes)"; bash_ev PreToolUse
echo "3 PostToolUse (strike 1)"; bash_ev PostToolUse
echo "4 UserPromptSubmit"; prompt
echo "5 PostToolUse (strike 2, block)"; bash_ev PostToolUse
echo "6 UserPromptSubmit"; prompt
echo "7 PreToolUse (denied)"; bash_ev PreToolUse
echo "say-once list"; SAY_ONCE_PROJECT="$S" "$SO" list
cd "$R"; rm -rf "$D" "$S"
```
