# Waiting for Paulo

One line each. Lanes are parked only where they truly need you; the rest keeps going.

The nine items open on 2026-12-05 were answered by the owner that night; the answers are in
`plan/slices.md`, "Owner decisions (2026-12-05)".

Still waiting: your own look at the plugin through `./try-plugin <folder>`.

## A plain word from `.env` under a key that does not look secret

Your recorded `.env` rule keeps a short letters-only word under a key that does not look secret
(for example a database name) as harmless. The S8 red team (`plan/s8/red-team.md`) notes that under
your new blocker rule, such a word copied into CLAUDE.md with `echo` reads like a blocker. Closing it
means redacting every `.env` value except true/false and numbers, so rules that name a database or a
region get `[secret]` in them. Keep it as it is, listed as a known limit (my recommendation, nothing
is blocked by it), or redact every word?

## Short words under PW or PIN keys

Writing the ADRs showed the code is narrower than your `.env` rule in one place: a short
letters-only value (under 6 letters) under a key that looks secret only through a short ending such
as PW or PIN is not redacted. This came from a false-positive fix I took while you were away
(secrets-instr revision 3), to stop ordinary rules being redacted. Keep it as a known limit (my
recommendation), or match those values too, accepting more `[secret]` in ordinary rules?

## A command rule that Claude always obeys never reaches a block

The job6 review showed: a command rule is refused once per session; a model that obeys the refusal
never runs the command, so it gets no strike and never reaches a block. Should a refused attempt
in a later session, when the rule was already shown in an earlier one, count as a strike? My
recommendation: no, keep it as built. An obeyed refusal is not a break, and the rule held.

## Old test folders in /tmp

The fast suite leaves `say-once-test-*` folders in /tmp: about 3,600, 2,616 of them older than two
hours. My attempt to delete the old ones was refused by the permission check, so they are still
there. They are safe to delete (`find /tmp -maxdepth 1 -name 'say-once-test-*' -mmin +120 -exec rm
-rf {} +`); say if you want me to, or run it yourself. The leak itself goes to the code-quality lane.

## Can a plugin approve its own command? (2026-12-06; the owner asked to hear first)

Findings in `plan/s8/permission-check.md` (Opus, from the docs and `claude plugin validate`, no
sign-in, nothing run live). Nothing was changed.
- A standing allow rule shipped by the plugin: not possible. `permissions` in plugin.json is
  ignored, and a plugin `settings` object or settings.json is not documented.
- Documented ways: `allowed-tools: Bash(say-once *)` in the skill's frontmatter pre-approves the
  command for the turn the skill runs in, also when Claude invokes the skill itself. A PreToolUse
  hook returning `allow` works on every turn, but it is a self-approval the person never sees as a
  rule.
- **Question 1:** add `allowed-tools: Bash(say-once *)` to the skill, so the first save is not
  asked about? Recommend yes: it is documented, scoped to say-once's own command, and visible in
  the skill file. Recommend no hook self-approval.
- **Question 2:** forget, unblock and rules today grant any Bash command for their turn
  (`allowed-tools: Bash, Edit, Write` / `Bash`). Narrow them to `Bash(say-once *)` (plus Edit/Write
  where needed)? Recommend yes.

**Answered by the owner (2026-12-06, about 04:15 UTC):** 1, yes, narrower: the skill pre-approves
add, list, why, strike, check, tidy, block (and status once it exists), never unblock, forget or
supersede. "Try it in five minutes" then says no prompt when a rule is saved, and a prompt if Claude
tries to forget, supersede or unblock. 2, yes: forget, unblock and rules are narrowed to the say-once
command only; the subcommand the person typed may be pre-approved inside its command. Verify live
before landing (patterns, a chained command, unblock from the skill), on the normal config. Lane:
`plan/s8/permissions/`.

## Auto mode and the unblock prompt (2026-12-06, from the permissions critique, finding 8)

The skill will not pre-approve unblock, so in Manual mode (and in `claude -p`) Claude Code asks
before Claude runs it. In auto mode, which is the default for terminal sessions, an unlisted command
goes to the auto-mode classifier, not to the person. So the person may never be asked, and say-once's
own hook is what stops Claude from unblocking: it refuses unless the person's own message held the
rule id and a word such as "unblock". No change is proposed; the README can say this plainly.
Recommend: say it in the README's limits.

## `say-once add --supersedes` retires a rule without a prompt (2026-12-06, permissions review, finding 1)

The skill pre-approves `say-once add`, which you listed as routine. `add --supersedes <id>` also
retires the old rule, and no allow pattern can exclude one flag. Live on Sonnet, "Change of plan:
from now on we DO edit web/legacy/ by hand" led Claude to run `say-once add ... --supersedes <old
id>`, with no prompt, and the old rule ended superseded. say-once's own hook steps in only when the
old rule is blocked. **Question:** keep it (a replacement is routine, the old rule stays readable
with `list --all`), or move retiring out of `add` in a later lane so a supersede is always asked
about? Recommend keep for now, and say it in the README.
