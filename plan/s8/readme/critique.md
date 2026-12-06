# Critique: S8 lane "readme" task file

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only, on main at
0b58d9c, with `plan/s8/readme/TASK.md` uncommitted. Sources read: `plan/slices.md` (S8 item 6,
"Three additions", "Usability pass", owner answers 05:50, 06:30 and 07:15, the later decisions),
`plan/status.md`, `plan/look.md`, `plan/waiting-for-paulo.md` (with its uncommitted nested-secret
entry), `README.md`, `plan/s8/permission-check.md`, `solution/skills/say-once/SKILL.md`,
`solution/commands/*.md`, `plan/s8/perf/audit.md`, `plan/s8/fix-noise/audit.md`,
`plan/s8/fix-secret-vars/audit.md`, `git log --merges`.

## Verdict: accept with changes

The task covers every README item the owner asked for, and its install claim is true. But it
dictates one false sentence (the first-use approval note), leaves out landed features the README
does not describe yet, and does not name the pending decisions the executor must not write as
done. Findings 1 to 4 must be fixed before dispatch. The rest are smaller.

## Findings

### 1. High: the first-use approval note is false and goes against the owner's later answer

**Evidence.** Task item 3 says: "in Manual permission mode, Claude Code asks the person once to
approve the skill's say-once call. Saving, listing and checking rules run without further prompts
... Forget, supersede and unblock always ask." Against the sources:
- Live verification (`plan/s8/permission-check.md`, table, case a): with the skill, `say-once add`
  was **allowed** with no prompt on both models. Nothing shows a first "once" prompt for the
  say-once call. Usability item 3's wording ("asks to approve ... the first time") came before
  PR #43. The owner's answer of 04:15 UTC (`plan/waiting-for-paulo.md`) replaced it: "'Try it in
  five minutes' then says no prompt when a rule is saved, and a prompt if Claude tries to forget,
  supersede or unblock."
- "Without further prompts" holds only in the turn where the skill was invoked. Permission-check
  item 3 records the gap: a later turn's `say-once why` prompts unless the skill is invoked again.
- "Forget ... and unblock always ask" is false when the person types `/say-once:forget` or
  `/say-once:unblock`. Those commands pre-approve their own subcommand, and cases e and f were
  allowed with no prompt. It is also false for `add --supersedes`, which supersedes with no prompt
  (the owner's known limit), and in auto mode, where the classifier decides (owner answer 05:50,
  item 2).
- The live runs used `claude -p` with `permissionMode` `default` on 2.1.337, not an interactive
  session. Whether an interactive session asks before the Skill tool call itself was not verified.

**Change.** Replace the note with the owner's 04:15 wording, made exact: "When Claude saves, lists
or checks rules through the skill, Claude Code does not ask. When Claude itself tries to forget,
supersede or unblock a rule, Claude Code asks you first in Manual mode. Typing `/say-once:forget` or
`/say-once:unblock` is your own request, so it runs without asking." Add the two limits (a later
turn without the skill may ask; `add --supersedes`; auto mode), and say it was verified in
`claude -p` on 2.1.337. Have the executor cite the permission-check row for each clause.

### 2. High: landed features that the README does not describe are not asked for

**Evidence.** The task says "keep what is true in today's README", but today's README predates
several landed PRs. `grep` finds no mention of:
- written rules (PR #40: concrete never / don't / "use X, not Y" lines in CLAUDE.md,
  CLAUDE.local.md and `.claude/rules/*.md` enforced as remind-only rules, which end when the line
  changes, with one line at session start on rules that ended);
- "PR #N was merged" ending its rule, a reason saved as "not given" with Claude asking for it, and
  a piped failing test being noticed (PR #42);
- the person-only forget (PR #43, #47);
- the tidy check of scoped rules against hand lines (PR #49);
- the supersede line the skill now says (PR #48).

slices.md "readme-2" also lists "the CLAUDE.md scan lane's README line" as owed. Item 11 already
asks for limits of written rules and flag rules, but no item asks for the features themselves.

**Change.** Add an item: "Describe every landed user-facing behaviour from PRs #36 to #57 in the
job sections, the table and Commands. At least: written rules, the PR-merged end, the 'not given'
reason, the piped test, the person-only forget, tidy for scoped rules. List each one in the audit
with its PR."

### 3. High: pending decisions are not named, so they could be written as done

**Evidence.** The task names only the status command. It does not mention:
- **8b**, the first `npm test` refused once: held, waiting for the owner (`fix-noise/audit.md`
  lines 1, 9 and 39). The danger is real. `status.md`'s PR #41 row says "a command the rule
  recommends runs", but a rule's exact own command is still refused once. An executor copying
  status.md writes a false sentence.
- **The nested-secret leak** (`fix/s8-secret-nested`, not landed, uncommitted entry in
  `waiting-for-paulo.md`). `config: DB_PASSWORD=...`, `env:GITHUB_TOKEN=...` and tokens inside
  URLs are kept whole on main today. The task's secret limits name only PRs #54 and #57, so this
  current leak would be left out.
- **The grading-2 features** (git-tag end, ImportError learning, stale learned rules after a
  rename, "who" other than the typing person, contradictions with CLAUDE.md, the repeated
  stale-line question). None is built. An example sentence in the six-jobs table could claim one,
  for instance an ImportError under "learn from failures", a tag under "end".
- **The 4d splitters** (no user-facing effect, but a refactor PR count could be claimed) and the
  **owner's three defaults** already built and still listed as open (a plain `.env` word, short
  PW/PIN words, an obeyed command rule never reaching a block). These are current behaviour and
  belong in the limits.

**Change.** Add a "Not landed; do not claim" list: status command, 8b, the nested-secret fix, the
six grading-2 features, 4d. State the current behaviour for each one that is visible: 8b means a
rule's own command is refused once at first use; the nested-secret leak goes in the secret
limits. Add the three owner defaults to item 11. Tell the executor that the merge-main re-check
also covers these. If one lands while the lane runs, the README follows main; if not, the limit
stays.

### 4. Medium: today's README has a secret limit that a landed PR fixed; item 11 should name it

**Evidence.** README.md, "Known limits": "a `Bearer` token under 20 characters ... are not caught."
PR #54 (`fix-secret-vars/audit.md` lines 12-14) now scrubs 8 to 19 characters after `Bearer`. The
task's rule "do not list a limit a landed PR has since fixed" covers it in principle. But "keep
what is true / do not drop facts" pulls the other way, and the executor may keep the old line.

**Change.** Name it as an example of a removal. Have the audit list every limit line of today's
README with "kept", "reworded" or "removed (fixed by PR #N)".

### 5. Medium: the gates cannot catch a false sentence; only the reviewer can

**Evidence.** The gates are `./check`, plugin validate, CLI examples run, links resolve, Mermaid
renders. None ties a behaviour sentence, a limit or a diagram arrow to the code. Item 5 says
"every arrow must exist in the code", but nothing asks for proof.

**Change.** Require a claim table in the audit: each behaviour sentence, each limit line and each
Mermaid arrow → `file:function` or a test name or a plan record (PR, audit line). The fresh
reviewer then samples it and checks every permission and install sentence. Add a grep gate:
`grep -n -i -E 'say-once status|/say-once:status|git tag|ImportError'` on README.md returns
nothing, unless the line is in the limits. Add one more: `grep -n 'Bearer.*under 20'` returns
nothing.

### 6. Medium: the hook timings need two facts the task does not name

**Evidence.** `plan/s8/perf/audit.md`, line 34: microsoft/TypeScript, shallow clone, 69,823 files,
median of 5, WSL2. Line 55: after the fix, SessionStart (about 270 ms) is still over the 200 ms
target, and Stop with no rules (201 ms) is at the line. Line 37: noise on this machine is large,
100 to 190 ms for the same row. The numbers were taken at PR #44. Refactors #50 to #52 and the fix
lanes landed after, and nobody measured again.

**Change.** Require the README to say which hooks miss the target (SessionStart), that the noise is
large, and that the numbers are from PR #44 (commit fcc7719), before the later refactors.

### 7. Medium: the six-jobs table has no source fixed for its examples, and the before/after needs a pinned moment

**Evidence.** Item 4 takes the before/after from the two gradings. Grading-2 scored some jobs 0 or
1, for example "learn from what went wrong", Opus 0. A moment picked from a failing case would
show a "with" that main does not produce.

**Change.** The before/after uses a moment that passed on both models in a grading, named by its
moment id in the audit. Take each table example from the job sections, which are checked against
the code, not from grading-2 moments that scored low.

### 8. Low: `plan/look.md` step 5 goes stale when the first line changes

**Evidence.** `look.md` step 5 calls `/plugin install say-once --marketplace ...` "the README's
current one-line form" and says "the README's first line is set from what you see". The task
(rightly, per usability item 1) makes the first line a verified shell form. After this lane, step 5
names a form the README no longer leads with.

**Change.** The author updates `look.md` step 5 when this lane lands (not the executor: plan files
are outside its boundary). The task should say that the in-session forms appear in Install only as
"not verified yet; the owner tests them Monday".

### 9. Low: ADR updates by the executor may break the role split

**Evidence.** The task lets the executor add "Update (2026-12-06)" lines to `docs/adr/*.md`. The
standing contract (C-05) says decision documents are written by the role that authors tasks, and the
executor writes code and the documentation that describes code. The update lines describe code, so
they are arguably allowed, but an ADR is a decision record.

**Change.** Either keep them and say in the task why they count as documentation of the code
(state of the code, never the Decision), or have the executor list the outdated facts in its audit
and the author write the lines. The executor must name the conflict either way (C-16).

### 10. Low: no visible result is named (C-76)

**Evidence.** The task names gates but no visible result and no way to see it. The value of a
README is how it renders: badges, Mermaid, the table, the GIF placeholder.

**Change.** Name the visible result: the README rendered, for example with the branch pushed as a
backup and viewed on GitHub, or a local Markdown and Mermaid preview with a screenshot in scratch,
and the audit says where it was seen. If the Mermaid CLI is not available offline, the GitHub view
is the only real render check, so say which one was used.

### 11. Low: smaller precision points

- Item 3: usability item 3 places the note "before the first rule is saved". The task should say
  where it goes (before step 2).
- Item 11, `add --supersedes`: owner answer 05:50 item 3 and PR #48 add that Claude tells the person
  in the same turn which rule was replaced. The limit line should say so.
- Item 10: name the live e2e tests that still fail on main (tidy npm→pnpm and merged-PR on Sonnet,
  `status.md` "Next" item 3), or confirm they now pass. Otherwise "Sonnet and Opus live e2e runs"
  reads as all green.
- Item 1 says macOS is needed or supported, and item 10 says macOS was not run. Ask for one phrase
  that holds both: "built for macOS and Linux; run on Linux (WSL2) only".
- Item 14: the copyright holder "paulo-raoni" is the owner's to confirm (the git user matches; no
  recorded owner decision names it).

## Coverage against slices.md, word for word

| Owner's item | In the task |
|---|---|
| Item 6: pitch, honest badges (plugin, 3.9+, no network, MIT), LICENSE, Mermaid of a rule's life, short before/after, GIF spot, fresh-agent check | yes (items 1, 4, 5, 6, 14; Source) |
| Additions: Why Python, six-jobs table with one example each, verified / not verified (Claude Code version, models, Python versions, Linux; macOS not run), Design decisions link | yes (7, 8, 10, 13) |
| Usability 1: lead Install with what was verified, which form on which version, first line must not error | yes (2) |
| Usability 3: first-use approval note | present, but false as written (finding 1) |
| Usability 4: one Needs line; Troubleshooting near the end, linked, nothing removed | yes (1, 12) |
| Usability: hook timings with the 200 ms target | yes (9), incomplete (finding 6) |
| Owner 05:50 item 2: auto mode and unblock limit | yes (11) |
| Owner 05:50 item 3: `add --supersedes` limit | yes, missing the "Claude says which" part (finding 11) |
| Owner 07:15: tidy widening limit if dropped | covered by "tidy wording limits (PR #49)"; the widening landed in #49 |
| S8 item 1: shell trickery stays a known limit | yes (11) |

Added beyond the owner's words, all harmless: native Windows not supported, no-tracking badges, the
diagram's stages, the ADR update lines (finding 9).

## Install and timings claims

- Install: true. `status.md` and `look.md` both record the two shell forms run for real on 2.1.336
  and 2.1.337 with an empty `CLAUDE_CONFIG_DIR` and no sign-in, and the in-session forms as not
  verified. The one-line shell form `claude plugin install say-once --marketplace
  paulo-raoni/say-once` is one of them.
- Timings source: true, `plan/s8/perf/audit.md` has the machine, the repo and the before and after
  numbers (finding 6 for what is missing).
- Merge policy: "merge main in, never rebase" agrees with the repo's own rule (`plan/slices.md`
  line 29, ADR 0017), which wins over the owner's global rebase default for this challenge.
