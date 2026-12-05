# Status: Saturday 5 December, about 06:30 UTC (07:30 CET)

## Landed on main since Friday night, each through its own PR merged with a merge commit

| PR | What |
|---|---|
| [#16](https://github.com/paulo-raoni/say-once/pull/16) | The secrets backstop: a secret written into an instruction file is reported, and Stop blocks once. |
| [#17](https://github.com/paulo-raoni/say-once/pull/17) | Extension 1: retire unused rules. |
| [#19](https://github.com/paulo-raoni/say-once/pull/19) | The README, the plugin's own. |
| [#20](https://github.com/paulo-raoni/say-once/pull/20) | Code a judge can read; every output line scrubbed on its way out; recalled rules scrubbed field by field. |
| [#22](https://github.com/paulo-raoni/say-once/pull/22) | Extension 2: a code rule can carry the code it forbids. `say-once check` lists breaks; after two strikes only adding that code is refused. |
| [#23](https://github.com/paulo-raoni/say-once/pull/23) | Hardening 1: interpreter writes to CLAUDE.md; more password shapes; fast-forward merges end branch rules; `find` reads of the store; old session files pruned. |
| [#24](https://github.com/paulo-raoni/say-once/pull/24) | Hardening 2: `.env` bracket globs; an allow-list for `find` on the store; reasons no longer cut short; placeholders keep punctuation. |
| [#26](https://github.com/paulo-raoni/say-once/pull/26) | Hardening 3: a redacted reason in CLAUDE.md now matches the store; pipes and substitutions on lines naming the store are judged. |

PRs #18, #21 and #25 carry the plan records and the work log. There are no third or later extensions:
the feature freeze is Sunday 23:00 CET, and no candidate was worth the risk.

**State of main:** 653 fast tests pass, in about 29 s. `./check` is all good.

## In flight

Nothing. [#27](https://github.com/paulo-raoni/say-once/pull/27) narrowed the README's guard sentences to what the code holds.

## Waiting for you (`plan/waiting-for-paulo.md`, nine items)

The two with the most effect:
- **The fast suite** takes about 29 s, against the 10 s budget. Raise the budget, or spend time
  speeding it up.
- **A rule that names a command:** should the exact command it recommends be refused? Today it is
  refused once.

The rest each carry a default that is already built:
- hash redaction;
- Stop blocking once or every time;
- a plain word in a failure signature;
- Claude declining to remove a secret when told "do nothing else";
- the hint line after `add`;
- readers found through PATH.

## Decided alone (`plan/slices.md`, "Decided while Paulo was away")

The ones worth a look:
- **Extra review rounds** beyond your one-round rule for cleanup and hardening-2. Cleanup had a
  regression and a secret path. Hardening-2 had the store guard, which deny patterns could not
  finish, so it moved to an allow-list.
- **H2 landed with one backstop test's glob forms swapped,** keeping every assertion.
- **The hint line after `add`.**

## Lessons

A guard on shell text cannot be finished by deny patterns. Hardening-2 needed ten review rounds
until it switched to an allow-list. Hardening-3 started from one and took three.

## Left on this machine

- the `python:3.9-slim` docker image, kept until Tuesday's last 3.9 run;
- `/tmp/say-once-test-csqtg4e4`, not shown to be ours and left alone;
- two older data folders under `~/.claude/plugins/data/say-once-inline/`, not shown to be ours.
