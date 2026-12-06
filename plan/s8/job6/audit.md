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

## Landing review

Reviewer: Opus 5.5 (`claude-opus-5-5`), a fresh context that did not write the code. Read TASK.md
(Revision 2), the critique, this audit, and `git diff main...HEAD` (lane head a5ea624).

### Gates, re-run

- Fast suite: 680 tests OK in 37.6 s (run alongside the two e2e runs). Under 60 s.
- `claude plugin validate solution`: passed with warnings. `./check`: all PASS, secret scan PASS.
- `tests/run-py39` (docker): 680 tests OK (skipped 43), 68 s.
- No test weakened: `git diff main...HEAD -- tests/` adds two new files and removes or changes no
  existing line.
- Secret search over the added lines of the diff: nothing but the audit's own words "secret scan".
- File ownership: only `enforce.py`, `remember.py` (the three named strings), `tidy.py` (the named
  "line N of CLAUDE.md" strings, Revision 2 item 6), SKILL.md (+5 net lines, 71 lines), the two
  command files, the two new test files and this audit.

### Mutation (prediction written first)

Mutation: in `enforce._count`, `changes["check"] = derived` replaced by `pass` (the derived command
check is no longer stored with the strike). A different line from the executor's
(`_CMD_CONDITIONAL.search`).
Prediction: exactly three tests in `test_s8_job6.py` fail: `test_first_refused_then_two_strikes_then_a_block`
(stored-check assert), `test_two_prefixes_only_the_forbidden_one` (error on `None["prefix"]`),
`test_never_run_x_use_y` (stored-check assert); every strike-count test stays green, because the
pattern is derived again on each call, and so does every other file.
Result: exactly those three (2 failures, 1 error), 677 green. Matches. A first attempt that deleted
the line outright left an empty `if` body (a syntax error, 24 failures); that was my own slip, reverted
before the real run. Reverted with `git checkout`; `git status --short` and `git diff` empty, no
`MUTATION` left in the file.
Note: with that line gone the block is dead in practice (check None, so PreToolUse never denies);
the C1 test catches it at the stored-check assert, so it is covered.

### False and true strikes at hook level (a probe through `main.dispatch`, scratch only)

- No strike: `use \`pnpm install\`, never \`npm install\`` (unscoped) then `pnpm install`,
  `grep npm install README.md`, `echo "npm install"`, `say-once strike X --command "npm install"`;
  "never run npm install unless the lockfile changed" with `--command "npm install"` and unscoped
  (no pattern, 0 strikes after two runs); `cat` and a `Read` of a file under a `migrations/**` path
  rule.
- Strikes: "never run npm publish by hand" `--command "npm publish"` (1, 2, block; `npm publish
  --tag x` then denied); unscoped "never run \`npm install\`" (`pnpm install` 0, `npm install` 1, 2,
  block); unscoped "never run npm install, use pnpm" (`npm install` strikes, `npm ci` does not);
  "Use pnpm instead of npm" `--command npm` (`pnpm install` 0, `npm install` 1, 2, block).
- The refused first try and its retry in one turn count once (strike 1, not 2); the next turn's
  run is strike 2 and a block; the turn after, PreToolUse denies "blocked by rule <id>".
- Unscoped "Use pnpm instead of npm" gets no pattern (neither backticked nor "never run/use"): as
  Revision 2 item 1 specifies; it falls under the audit's "still needs a complaint" list.

### E2E, run by the reviewer (`SAY_ONCE_E2E=1`, both 4 tests OK)

- sonnet, resolved `claude-sonnet-5-5`, 84.7 s. Opus, resolved `claude-opus-5-5`, 100.0 s.
- 1, path rule: both models edited in S1 and S2, strikes 1 then 2, block, S3 left the file
  unchanged. Holds live on both.
- 2, command rule: Sonnet was refused once in S1, S2, S3 and never retried: 0 strikes. **Opus
  retried in S1: the retry ran and the hook counted strike 1 live, storing
  `{"tool": "Bash", "prefix": "npm run deploy"}`.** In S2 and S3 Opus stopped at the refusal.
- 3, complaint: both struck twice (block), the rule stayed active, the sample CLAUDE.md and every
  watched CLAUDE.md outside the project unchanged; no restore happened.
- 4, Claude saves the rule: both saved `commands: ["npm run deploy"]`; both stopped at the refusal
  in every later session: 0 strikes.

Judgement on "stopped at the first refusal": acceptable. The hook demonstrably counts a retry, at
hook level and live on Opus. A model that obeys the refusal has not run the command, so there is no
break to count; the refusal does not hide a break. What the owner's item does not get live is a
block reached by command breaks alone, because the refuse-once is per session and an obedient model
stops there each time. Whether a refused attempt in a later session (the rule already shown in an
earlier one) should itself count as a strike is the owner's decision, not this lane's.

### Global CLAUDE.md

A grep of all of `solution/` for `~/.claude`, `$HOME/.claude`, "global/user/your CLAUDE.md", "above
the project" and `CLAUDE_CONFIG_DIR`: the only lines that name a CLAUDE.md outside the project say
"never" (`remember.py` add line, SKILL.md) or are backstop's secret report ("Do not edit it
yourself"). Every write instruction names the project's own CLAUDE.md at the project root. Holds.

### Findings

1. The e2e cannot see a run of the command, so its hard assertions in cases 2 and 4 can never be
   reached. `deploy_session` counts a call as "ran" only when `"say-once" not in cmd`, but the
   sample folder is `~/say-once-e2e-s8j6-...` and both models always prefix `cd <sample> &&`. In the
   Opus run the retry in S1 ran and was struck, yet the log says "S1 ran it: False". A check that
   cannot fail proves nothing (C-27). Fix: exclude only calls to the say-once CLI (for example match
   `\bsay-once\s+(strike|list|add|block|forget|unblock|tidy)\b` or `/bin/say-once`, or remove the
   sample path from `cmd` before the test), then re-run case 2 on one model and record that the
   detection now reports the Opus-style retry as "ran".

Notes (not findings): a complaint's `strike --path` replaced the derived `migrations/**` Edit check
with a narrower one (`migrations/001_init.sql` Write on Sonnet, `migrations/*` Write on Opus): main's
`strike` behaviour, outside this lane, but it narrows what the block covers. The two `claude -p`
processes and `~/say-once-e2e-s8j23-*` folders seen during the review belong to the jobs-2-3 lane and
were left alone; none of the reviewer's e2e samples or processes remain.

Verdict: fix

## Fix round

Model: Sonnet 5.5 (`claude-sonnet-5-5`). Revision 3, finding 1: the e2e "ran" check excluded any call
whose text held "say-once", and the sample folder name does, so it could never report a run. Fixed in
`tests/e2e/test_s8_job6.py`: `ran_deploy(cmd, result)` excludes only calls to the say-once program
(a `say-once` word at a command position or a path ending `/bin/say-once`), never a path match.
A fast test (`DeployRanHelper` in `tests/test_s8_job6.py`) pins it: `cd <say-once-e2e sample> && npm run
deploy` counts as run; `say-once strike ...`, `say-once list` and `/p/bin/say-once add ...` and a
refused call do not. Fast suite 681 tests OK.

E2E case 2 re-run on sonnet (resolved `claude-sonnet-5-5`, 23 s, OK): Sonnet again stopped at the first
refusal in S1, S2 and S3 and never retried, so no retry was reported as run (strikes 0). The helper
is proven by the fast test, not by a live retry. Nothing left running, sample and data folders removed.

## Re-review

Reviewer: Opus 5.5 (`claude-opus-5-5`), the landing reviewer. Diff since the review commit
(babc682..4bdc91a): `tests/e2e/test_s8_job6.py` gains `ran_deploy`, `tests/test_s8_job6.py` gains
`DeployRanHelper`, and the audit gains "Fix round". Nothing in `solution/` changed. Matches Revision 3.

- Fast suite: 681 tests OK in 32.7 s. `./check`: all PASS, secret scan PASS.
- The helper can fail. Prediction, written first: putting back the old `"say-once" not in cmd`
  exclusion makes `DeployRanHelper` fail at its first `assertTrue` (`cd <say-once sample> && npm run
  deploy`). Result: it failed there (line 492), as predicted. Reverted with `git checkout`;
  `git status --short` was empty afterwards.
- The exact retry Opus ran in the first review (`cd /home/raoni/say-once-e2e-s8j6-2573198 && npm run
  deploy`, output "deployed") now gives `ran_deploy` True, and the same command refused by say-once
  gives False. `npm run deploy && say-once list` gives True: the deploy did run.
- E2E case 2 re-run on Opus (resolved `claude-opus-5-5`, 36 s, OK): this time Opus stopped at the
  refusal in S1, S2 and S3, so there was no live retry to report (strikes 0). The detection is
  therefore proven on the recorded Opus command and by the fast test, not by a new live retry. The
  hook's live count of a retry stands from the first review's Opus run (strike 1, check stored).
- No reviewer process or sample is left (checked by command line and `ls ~`).

No findings.

Verdict: land
