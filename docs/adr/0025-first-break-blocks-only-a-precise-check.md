# 0025. A first break blocks only through a check that names exactly what is forbidden

**Status:** Amended 2026-12-14 by [ADR 0026](0026-hooks-remind-claude-saves.md) (a qualified command is not precise; a permission must name the forbidden action). Before that: Accepted, 2026-12-14, by the owner (the review of branch `fix/capture-scope-tidy`,
findings 5 and 7). Amends [ADR 0022](0022-absolute-rules-block-the-first-break.md).

## Context

ADR 0022 made a rule worded as never, always or forbidden a block from its save when `add` could
give it a check. For command rules `add` called `derive_command_check` itself, which bypassed the
rule from main that `add` gives a command rule no automatic check (the guidance exemption in
`tests/test_blind_a.py`, `test_guidance_rules_get_none`), and the check it derived was the scope's
bare prefix. "We always deploy with ./deploy.sh, never kubectl apply" saved with `--command kubectl`
then refused `kubectl get pods` and `kubectl logs`.

## Decision

- **No command check at `add` (finding 5).** As on main, `add` stores no check for a command rule;
  the check is derived when a break is first counted (ADR 0010), and a scoped rule's first call is
  still refused once (ADR 0009). The only command check `add` keeps is the one gap 2 turns a dropped
  tool `--command` into ("use pnpm, not npm"); it is never a block at save. A rule is a block at
  save only with a path check (a forbidden folder, `--forbid` code, or an unscoped "never touch
  legacy/").
- **The derived command is the one the text forbids.** `derive_command_check` carries the prefix on
  with the subcommand and flag words that follow its negated mention in the same clause (at most
  two): `--command kubectl` with "never kubectl apply" gives `kubectl apply`. When two mentions
  forbid different commands ("never kubectl apply or kubectl delete") the prefix stays as given.
- **One strike only when precise.** An absolute blocks after one counted break only when its check
  is precise (`enforce.precise`): a path check, or a command prefix equal to every command the text
  forbids. Otherwise it keeps two strikes, like a softer rule.
- **Only a lift or a contradiction lets Claude replace a block by wording (finding 7).** ADR 0022
  let Claude supersede a block that came from the wording alone when the prompt held a strong cue or
  a word such as "actually" or "instead" and shared one word with the rule. "Instead of touching
  legacy, put the change in src/" passed that test for "Never edit anything in legacy/", although it
  repeats the rule. Now a clause of the prompt that shares a word with the rule must lift it ("no
  longer", "lift the rule"), or contradict it: permit what a forbidding rule forbids ("you may edit
  legacy/ again", "from now on we use npm") in a clause with no negation, or, for a rule that
  requires something, say not to do it after a decision cue. "instead of", "rather than", "away
  from", "leave", "frozen" and other negations in the clause mean the prompt repeats the rule.
  `enforce.contradicts` holds the test; a block earned by strikes still needs the person's unblock.

## Alternatives considered

- Keep the bare prefix and two strikes: two `kubectl get` calls would still make `kubectl` a block.
- Born blocks for precise command checks: the guidance exemption exists because a command named in
  a rule is often allowed in some form (by the release script, with a flag); the scope's one refusal
  already stops the first call.

## Consequences

- A command rule's prefix can be longer than on main ("never run npm install; pnpm only" with
  `--command npm` checks `npm install`, so `npm ci` is no longer a break). It refuses less, never more.
- `SAY_ONCE_HARD_RULES=off` still keeps ADR 0010 for every rule.
