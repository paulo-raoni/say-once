# Waiting for Paulo

One line each. Lanes are parked only where they truly need you; the rest keeps going.

- Commit hashes and long ids written in rule text are redacted as random-looking strings (S1 review finding 9). Exempting 40-hex hashes would make rules more readable but loosens the secret guard, so it is yours: keep redacting (my recommendation, nothing is blocked by it), or exempt exact 7–40 character hex hashes?
- A secret found in CLAUDE.md after the fact: should Claude be stopped from finishing **every** time until it is removed (it can loop until you interrupt; this reverses your once-per-turn Stop decision), or **once per turn** (the default being built now)?
- A plain word typed as a command's second word (e.g. `deploytool <password> push`) can end up in a saved failure lesson. Cutting unknown tools' lessons to one word would close it but breaks job 4. Accept it as a known limit (the default, nothing changes), or cut?
- Claude itself copies a secret into CLAUDE.md (e.g. you dictate `cp notes.txt CLAUDE.md`): the plugin now tells Claude at once and stops it once, and Claude tells you the line and offers to replace it; in a live run it did not remove it on its own. Keep it this way, where the plugin never writes CLAUDE.md itself and you accept the fix (my recommendation), or let the plugin replace the secret's line in CLAUDE.md itself?


## The hint line after `say-once add` (decided; yours to overrule)

When a rule with a folder is saved without a forbidden code, the plugin prints one line telling
Claude to save it again with the code. Sonnet and Opus never add the code without that line. The
line also appears on plain guidance rules such as "always run lint before commit". I kept it. You
can keep it, reword it, or drop it; dropping it means the code check is rarely used.

## A rule that names a command: refuse the command itself?

Today a rule like "use `pnpm test`, not `npm test`" refuses `npm test` once. The blind grader also
saw the exact command a rule recommends refused. Allowing the named command would fix that, but
then rules such as "npm publish requires approval" or "only Paulo runs make deploy" would let that
very command run, and it changes your "refuse once" decision. I left it unchanged. If you want it,
the critique in `plan/s7/hardening-1/critique.md`, finding 6, has a narrower match.

## The fast test suite takes about 21 s against the 10 s budget

Raise the budget, or spend time making the suite faster. Nothing is blocked by it.

## Readers of the rule store found through PATH

A `find .say-once -exec cat {} \;` runs whichever `cat` comes first in PATH. If a writable folder
such as `~/.local/bin` is early in PATH, Claude could plant a fake `cat` there in an earlier step, and
that fake could rewrite a rule. Two choices:
- (a) require `/bin/cat`-style full paths for every program a store `find` runs. That changes two
  existing tests, which use plain `cat` and `grep`;
- (b) leave it listed as a known limit.

I left it as (b) for now.
