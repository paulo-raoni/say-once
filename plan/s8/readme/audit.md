# Audit: S8 lane "readme"

Executor model: Sonnet 5.5 (claude-sonnet-5-5). Branch `docs/s8-readme` from main 0b58d9c (main has not moved; nothing to merge in).
Owned files only: `README.md`, `LICENSE`, `docs/img/.gitkeep`, nine ADR update lines. No code, no tests.

## Gates

- `./check`: all PASS. `claude plugin validate solution`: passed (inside `./check`).
- Fast suite `python3 -B -m unittest discover -s tests`: 1046 OK (1 skipped), 41 s.
- `tests/run-py39`: first run had 1 failure caused by a `__pycache__` folder I made with `python3 -I` probes in `solution/lib`; folder deleted, rerun after deleting it: 1046 OK (skipped 78), exit 0.
- Grep gates: `say-once status|/say-once:status|git tag|ImportError` hits only lines inside Known limits (3 lines); `Bearer.*under 20` returns nothing.
- Links: every relative link exists; the ADR index lists all 17 ADRs.
- Mermaid: `npx @mermaid-js/mermaid-cli` is not available offline, so the diagram was NOT rendered. Syntax kept to flowchart basics. Visible result (C-76): the README rendered on GitHub is the only real check, and the owner or reviewer must look (not done by me).

## CLI examples run (scratch project, git user set)

`add` (saved + CLAUDE.md block printed), `list`, scoped `add` ("This rule is scoped"), `strike` x2 ("strike 1 of 2", then "now a block"), `unblock` ("it is a reminder again"), `why`, `check` (exit 0 with no code check; exit 1 with a `--forbid` hit), `tidy` ("nothing to tidy"), `block`, `forget`, `forget` on an ended rule ("already ended ... nothing changed"), `supersede`, `add --supersedes` (old rule listed `[superseded]`), `list --all`, `add --until-branch`, `add --fails`. Empty project `list`: "No active rules." All matched the README.
Also run: hook probes (written rule line in CLAUDE.md gave "strike 1 of 2" and a `w-` file); scrub probes for the nested-secret leak; a planted `core.fsmonitor` ran from say-once's own SessionStart git call (marker file created).

## Limit lines of the old README

| Old line | Result |
|---|---|
| Plain-language phrasings: `user:X@host`, "api key (X)" | kept |
| `Bearer` token under 20 characters not caught | reworded; partly removed (fixed by PR #54: 8 to 19 chars with digit or capital are scrubbed; plain-word, quoted, BEARER, `Bearer: tok` still kept) |
| `--password` flag plain word / 1-3 digits / placeholder | kept |
| `.env` value under 4 chars glued | kept |
| `.env` plain word up to 16 letters under non-secret key | kept, plus the echo consequence |
| Plain-word password (`sshpass hunter2`) | kept |
| Guard reads command text; eval, bash -c, source, base64 | kept |
| Glob `.say-once*`, planted PATH program | kept |
| `timeout`, `!`, `coproc`, `{ }`, `${ cmd; }` | kept |
| Copy-into-instruction-file read only when plain (glob, variable, cd, output, 256 KiB) | kept, plus grouping and `bash -c` (hardening row, redteam-fix audit) |
| Backstop catches after the fact; nothing undoes a deletion | kept |

## Claim table (behaviour sentence -> source)

Source codes: P = plan record or audit; T = test file; C = code. "carried" = unchanged from the previous README, which the S7 judge's read checked (`plan/s7/judges-read.md`).

| # | README claim | Source |
|---|---|---|
| 1 | One-line and two-step shell install verified on 2.1.336 and 2.1.337, no sign-in | P `plan/status.md` "Install, verified"; `plan/look.md` step 1 |
| 2 | In-session `/plugin` forms not verified | P same |
| 3 | `try-plugin` loads only this plugin | carried; `try-plugin` |
| 4 | Skill pre-approves add, list, why, strike, check, tidy, block only | C `solution/skills/say-once/SKILL.md` allowed-tools; T `tests/test_s8_permissions.py` SkillGrant |
| 5 | forget/supersede/unblock by Claude are not pre-approved so Manual mode asks | C same list; P `permission-check.md` case c (unblock live); forget/supersede follow from the list, not run live (stated) |
| 6 | Typed `/say-once:forget` and `/say-once:unblock` run without asking; `/say-once:rules` too | P `permission-check.md` cases d, e, f; C `solution/commands/*.md` |
| 7 | Claude cannot invoke forget/unblock commands on its own | C `disable-model-invocation: true`; P case g |
| 8 | Checked in `claude -p`, Manual, 2.1.337, both models; interactive not checked | P `permission-check.md` live table |
| 9 | Step 1 `/say-once:rules` answers "No active rules." | run (empty project) |
| 10 | A scoped rule stays out of CLAUDE.md | C `remember.cmd_add` ("This rule is scoped"); run |
| 11 | An edit after the rule was shown counts as a strike without a complaint | C `enforce._count`, `_in_context`; T `test_s8_job6.py` |
| 12 | Before/after moment A3/A3b/B2 passed on both models; Claude put helper in utils first | P `plan/s8/blind-grading-2.md` Remember section |
| 13 | Diagram: said -> saved (prompt hook, `add`) | C `remember.on_UserPromptSubmit`, `cmd_add` |
| 14 | saved -> shown at SessionStart / PreToolUse | C `remember.on_SessionStart`, `scope.on_PreToolUse` |
| 15 | shown -> strike -> block, STRIKES_TO_BLOCK = 2 | C `enforce.py:34`, `_count`, `cmd_strike` |
| 16 | block -> shown on `/say-once:unblock` ("a reminder again") | C `enforce.cmd_unblock`; run |
| 17 | saved -> expired (date, branch merged, path appears or goes, PR merge said) | C `expire._evaluate`, `_pr_merged` |
| 18 | saved -> stale when an anchor is gone; stale -> saved when the path is back | C `expire._anchors` |
| 19 | saved -> retired (forget), superseded (supersede, `add --supersedes`) | C `remember.cmd_forget`, `tidy.cmd_supersede`; run |
| 20 | Written lines take the same path; ends when line changes | C `written._refresh`, `_end_reason`; P `written-rules/audit.md`; run (hook probe) |
| 21 | Six-jobs table examples | each is the example of its job section below (not from grading-2 moments that scored low) |
| 22 | Stop asks once if nothing was saved | C `remember.on_Stop`, `STOP_BLOCK`; ADR 0011 |
| 23 | No reason: stored "not given", Claude asks once, then `why` | C `store.NOT_GIVEN`; `SKILL.md`; run (`list` shows "why: not given") |
| 24 | Written rules: files read, `w-` id, no copy, flag form, strike/block, SessionStart line on ended | C `written.py` docstring, `_candidates`, `_flag_check`, `session_line`; T `test_written_rules.py`, `test_s8_fix_flag_rules.py` (PR #40, #55) |
| 25 | `2>/dev/null` read still a read | C `scope.py:292`; T `test_s8_fix_noise.py` (PR #53) |
| 26 | Longer recommended command runs first time; exact own command still refused once | C `scope.recommends` (len(words) <= len(want) is False); T `test_s8_decisions.py` RecommendedCommand, MustStillRefuse |
| 27 | PR-merged end conditions (non-question, no "not yet", not inside when/if/once/until/before) | C `expire._merged_in`, `_pr_condition` (PR #42); T `test_s8_jobs23.py` MergedPR |
| 28 | `forget` on an ended rule changes nothing, says so | C `remember.cmd_forget`; run; T `test_s8_forget_ended.py` (PR #47) |
| 29 | Piped failing test read from output | C `failures.attribute`; T `test_s8_jobs23.py` PipedTail (PR #42) |
| 30 | Job 5: compare with hand lines incl. scoped; whole-word command share; Claude names replaced rule | C `tidy._shares_command`, `compare_line`; `SKILL.md`; T `test_s8_tidy_scoped.py`, `test_s8_skill_supersede.py` (PR #48, #49) |
| 31 | Unused-rule nudge numbers (14 days, 10 sessions, 30 days, weekly) | carried; `usage.py` |
| 32 | Job 6: auto strike, command rule gets check on first counted break | C `enforce._count`, `derive_command_check`; `SKILL.md` (PR #36) |
| 33 | Blocked written rule: Bash write to CLAUDE.md refused, Edit keeping the line passes | P `fix-noise/audit.md` (PR #53); C `enforce._line_guard` |
| 34 | Commands table incl. `supersede`, forget leaves ended rules | run; `--help` |
| 35 | Slash `forget`/`unblock` are the person's alone | C `disable-model-invocation` |
| 36 | `$VAR` references kept | P `fix-secret-vars/audit.md` (PR #54); run (`X-Api-Key: $STAGING_API_KEY`) |
| 37 | Hash stays readable only if git confirms a commit here; no git, redacted | C `secrets._commit_check`; T `test_s8_decisions.py` KeptHash, RedactedHash (PR #41); ADR 0007 |
| 38 | Guard paragraph and backstop paragraph | carried (PR #38 text already present); read-only skip: C `backstop.command_is_read_only` |
| 39 | `.say-once/written/<w-id>.json` holds id, mode, strikes only | C `written.py` docstring; `store._keep_written` |
| 40 | Data folder holds `written.json`, no line text | C `written.py` docstring |
| 41 | Block only points at project CLAUDE.md | C `remember.py:303`; run |
| 42 | Reads written-rule files at root only, up to 20 rules files; `git blame` once at SessionStart | C `written._candidates`, `RULES_MAX`, `BLAME_BUDGET` |
| 43 | Network: git command list incl. `blame`; no fetch for hash check; every git call GIT_OPTIONAL_LOCKS=0 | C `gitrun.environment` (all calls go through `gitrun.run`); `secrets._GIT` confined |
| 44 | Why Python (stdlib, no install, 3.9+, off message) | ADR 0002; C `bin/say-once` |
| 45 | Timing table and the three caveats | P `plan/s8/perf/audit.md` lines 34-55; PR #44 fcc7719 |
| 46 | Verified table: versions, models, Python, OS; fcntl | P status.md, permission-check.md; C `state.py:11`; py39 run below |
| 47 | Gradings 14/13 and 9/11, secrets pass | P `plan/status.md` |
| 48 | 1046 fast tests, about 40 s | run (41 s) |
| 49 | Two live tests pass after #47 and #49; `test_s3_failures` fails on Sonnet | P `forget-ended/audit.md` (3 of 3), `tidy-scoped/audit.md`; `hardening.md` refactor-b row |
| 50 | Limits: pre-approval lasts one turn | P `permission-check.md` item 3 |
| 51 | `add --supersedes` retires without prompt; skill says which | P `waiting-for-paulo.md`; C `SKILL.md` |
| 52 | Auto mode; hook refuses unblock unless id and a lift word in the person's prompt; guards blocks only | C `enforce.on_UserPromptSubmit` (`_LIFT_WORDS`), `on_PreToolUse` (`needs_person`); P waiting-for-paulo.md |
| 53 | Disguised lift not caught | P `hardening.md` S4 landing review |
| 54 | Exact own command refused once (8b held) | C `scope.recommends`; P `fix-noise/audit.md` 8b held; run not done, reading of code |
| 55 | Wide-scope noise | P `blind-grading-2.md` finding 8 |
| 56 | Obeyed command rule never blocks, on purpose | P `waiting-for-paulo.md` (recommendation; the owner's default built) |
| 57 | Race, symlink, worktree limits | P `hardening.md` S2 rows |
| 58 | Written-rule limits (wrapped, nested, untracked, id hash, ledger per machine, blame, pull) | P `written-rules/audit.md` "Known limits" |
| 59 | Flag-rule limits (-n, -C, -c, verb as noun, two verbs, duplicate strike) | P `fix-flag-rules/audit.md` "Known limits" and fix round |
| 60 | Blocked-line let-throughs and `ln -s` refusal; `.env` write ends block | P `written-rules/audit.md` notes, `hardening.md` re-review row |
| 61 | Tidy wording limits | P `tidy-scoped/audit.md` re-review findings 5 and 6 |
| 62 | PR-merged limits | P `jobs-2-3/audit.md` notes 1-4 |
| 63 | No git-tag end; asks once per session | P `blind-grading-2.md` finding 1; C `expire._evaluate` has no tag kind |
| 64 | Stale only via `--anchor`; stale-line proposal repeats | C `expire._anchors`; P grading-2 findings 7, 9 |
| 65 | Run-but-fail not learned; piped nudge on `npm ls x \| tail` | P grading-2 finding 2; `jobs-2-3/audit.md` |
| 66 | `--by` only person or claude | C `remember.cmd_add` (`--by` choices); grading-2 finding 6 |
| 67 | Contradiction heuristic; made-up quote after "yes, go ahead" | P grading-2 findings 5, 11 |
| 68 | Bearer, tail, caps limits; accepted over-scrub | P `fix-secret-vars/audit.md`, `fix-secret-tail/audit.md`; run (`TOKEN=abc123;make test`) |
| 69 | Nested secret kept whole (`config: DB_PASSWORD=...`, `env:...`, first URL query token) | run: `secrets.scrub` kept all three; P `fix-secret-nested/TASK.md` (not landed) |
| 70 | Owner defaults (plain word, PW/PIN, own-word redaction) | P `waiting-for-paulo.md`, ADR 0006, `hardening.md` refactor-c row |
| 71 | Hash limits (alternates, shallow) | P `decisions/audit.md` "Known limits (B)" |
| 72 | Grouping, `bash -c`, `sort --o=`, `sed --in-pl`, `>&1/..` pass the guard | run: hook probe returned no deny for each; `cat >>` and `cp` were denied |
| 73 | `core.fsmonitor` runs from say-once's own git call | run: marker created by SessionStart hook; P `perf/audit.md` |
| 74 | Read-only list exact | C `backstop.py:558-560, 595`; P `readonly-list/audit.md`; the `/dev/tcp` note is its finding 3 |
| 75 | Python missing: silent exit 0; session files pruned at 7 days | C `bin/say-once`; P `hardening.md` "readme critique" row; README data-folder text (carried) |
| 76 | Not built list | P `status.md` Next, `waiting-for-paulo.md`, grading-2 |
| 77 | Troubleshooting: Python lookup, Homebrew, CLT, git notes, project root | carried; C `bin/say-once`, `main.project_root` (adds the `.git` case) |

## ADR update lines (docs/adr, under Consequences, "Update (2026-12-06)")

0001 (git calls incl. blame, cat-file), 0005 (redteam-fix landed, scrubber changes), 0007 (built, PR #41), 0008 (piped gap closed, PR #42), 0009 (amendment built, /dev/null), 0010 (job6 landed, written rules), 0012 (wording fixed), 0013 (written rules read, not remind-only), 0014 (read-only list is an allow-list). No Decision changed. Conflict named (C-05, C-16): ADRs are decision records; the lines state only the code's current state, as the task allows. Left as-is: 0006 (its note already matches the code), 0002 (its "Differs" note still true).

## Not verified, or only the owner can confirm

- Mermaid rendering and the badge look: not rendered here. 
- Interactive permission behaviour; macOS; in-session install forms.
- Claim 5 (forget and supersede asking in Manual mode) rests on the allowed-tools list, not a live run.
- Claim 54 and the not-landed list: current when written on main 0b58d9c. If 8b, the nested-secret fix or a grading-2 feature lands first, the README must follow main.
- Copyright holder "paulo-raoni" is the task's text; no recorded owner decision names it.
- The before/after "without" column is inferred (no plugin-free run was graded); the README says so.
- `plan/look.md` step 5 is now stale (README leads with a shell form): the author's to update.

## Cleanup

Scratch `/tmp/claude-1000/s/210135349012/scratchpad/readme-exec/` removed at the end; background test runs finished.
