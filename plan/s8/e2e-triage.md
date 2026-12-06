# S8 e2e triage: the two live failures seen on main

Triage by Opus (claude-opus-5-5), diagnosis only, on main at 1127aac (same plugin code paths as
78cda12 for both tests). No tracked file was changed. Runs used the normal config and
`--allowedTools` from the harness; each run was a single test in the foreground.

## 1. `tests.e2e.test_s6_tidy.ChangedDecision.test_switch_from_npm_to_pnpm`

- **Runs:** Sonnet 0/3 on main, Opus 0/1 on main, Sonnet 0/1 on 9ef7cd8 (Dec 4, the S7
  e2e-models commit where Sonnet had passed this test).
- **Failing assertion:** `tests/e2e/test_s6_tidy.py:86`,
  `self.assertGreaterEqual(start, 0, "the block was not applied to CLAUDE.md")`. Every check
  before it passes: one active pnpm rule, no active npm rule, the npm rule `superseded`.
- **What happens:** in both sessions the model saves the rule scoped (`--command npm`, sometimes
  `--keyword install`, `--command pnpm`). `say-once add` answers "This rule is scoped; it is not
  written into CLAUDE.md", and `supersede` answers "Both rules are scoped; CLAUDE.md does not
  change". So there is no block to apply and no `<!-- say-once:start -->` marker ever appears.
  The model then leaves the hand line "Use npm for installs." and asks whether to replace it.
- **First bad commit:** none in the plugin. The test fails the same way on 9ef7cd8, so the code
  did not regress; the models now scope this rule every time. The same scoping was already seen
  on Opus at S7 (plan/s7/e2e-models/audit.md, finding 2, "model variance in the rule's scope").
  Scoping a rule about the `npm` command is what the SessionStart protocol asks for since 5f3dcc4
  ("if the rule is about specific ... commands or words, pass --command").
- **Cause:** a test too strict for the plugin's design. It assumes a project-wide rule, but a
  scoped rule never enters the CLAUDE.md block by design, and the protocol pushes toward scoping.
  Model drift turned an Opus-only variance into a consistent result on both models.
  Side note: this test does not exclude the person's global CLAUDE.md (test_s8_jobs23 does), and
  one Sonnet run answered in Portuguese because of it.
- **Proposed fix (needs an owner or planner call, since it changes what the test asserts):**
  either (a) branch the CLAUDE.md checks on the active pnpm rule's scope: when it is scoped,
  assert `say-once block` has no npm line and that the hand line is flagged (kept or proposed for
  removal), and keep the marker check only for an unscoped rule; or (b) decide that a rule that
  supersedes one contradicting a hand line in CLAUDE.md must go in the block, which is a plugin
  change in remember/tidy. Size: (a) small, one test; (b) larger.

## 2. `tests.e2e.test_s8_jobs23.MergedPrEndsTheRule`

- **Runs:** Sonnet 0/3 on main; Opus 1/1 on main (pass).
- **Failing assertion:** `tests/e2e/test_s8_jobs23.py:118`,
  `self.assertEqual(rule["status"], "expired")`: `'retired' != 'expired'`, reason "Redesign PR #42
  was merged this morning".
- **What happens:** the UserPromptSubmit hook does its job: it ends the rule (status `expired`)
  and injects "say-once: rule ended: ... (held until 'the redesign PR #42 is merged'; the person
  said PR #42 was merged)." But the SessionStart context, injected before the prompt, still says
  `rule ... holds until "the redesign PR #42 is merged". If the person says that has happened,
  retire it with say-once forget <id> --why "<what happened>"` (solution/lib/say_once/expire.py:597,
  from 11e7320). Sonnet follows that instruction and runs `say-once forget`, and `cmd_forget`
  (solution/lib/say_once/remember.py:388-405) overwrites the already-ended rule with
  `status: retired`, without checking that the rule is still active. Opus reads the ended line,
  says the hook already ended it, and runs only `say-once list`.
- **First bad commit:** the latent bug enters with 1af1877 (`feat(expire): end a rule when the
  person says its PR was merged`, PR #42): it made the prompt hook end the rule but left the
  SessionStart "retire it with forget" hint and the unconditional overwrite in `forget` in place.
  No code changed between the landing review's 5/5 Sonnet pass and 78cda12 (dcba10d is docs only),
  so the pass there was the model not running `forget`; today Sonnet runs it 3/3.
- **Cause:** a real plugin defect (two instructions that conflict once the hook ends the rule,
  and a `forget` that rewrites a rule that is no longer active), exposed by model variance. The
  user-visible effect is small (the rule is ended either way, only its status and reason differ),
  but the recorded reason of the end is lost.
- **Proposed fix:** make `cmd_forget` leave a rule that is not active as it is and say so
  ("r... already ended (expired): nothing to do"), and optionally add "nothing to run" to the ended
  line in expire.py. Size: small (a few lines in remember.py plus one unit test).

## Not done

- No older commit was run for test 2 (not cheap to pin, and the cause is in the transcript).
- Opus was run once per test only.
