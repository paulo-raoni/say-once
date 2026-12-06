# Audit: readme-4

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch docs/s8-readme-4. Changed: README.md only.

## Changes
1. Job 3 text: one sentence says a rule saved without `--anchor` anchors up to 3 files.
2. Job 1 "You see": the extra "anchored to ..." line.
3. Known limits: the old "not marked stale when renamed" bullet replaced by an Anchors group (what is
   anchored, stale on the default branch only, one line per moved file with no cap, no git, bare
   names, rules with a check, `--fails` rules).
4. "Not built": learning from other failures stays; stale detection for learned rules is now "partly built".

## Claim table (run in a scratch project, wrapper bin/say-once, git repo with main)
| Claim | Evidence |
|---|---|
| add without --anchor prints "anchored to `a`: if a file is renamed or removed, the rule is flagged stale." | run; also remember.py:353 |
| first 3 distinct files, text order; backticks, link, word with "/" | remember.py:29-37, 22-24 |
| bare name anchored only in backticks/link and at root; plain `flags.js` not | run: plain "flags.js" not anchored, backticked `b.js` anchored |
| --anchor given: only those | remember.py:321-323; run: rule anchored to flags.js only |
| `--forbid` rule gets no anchor | run |
| text forbidding a command (`--command npm`, "Do not use npm in `b.js`") gets no anchor | run |
| `--fails` rule is anchored if text names a file | run: anchored to `b.js` |
| `--path` glob alone does not stop anchoring | run: anchored |
| rename on main: rule stale, no longer shown, one line with "It may now be `src/z.js`" | run SessionStart hook; status stale 1; list omits it |
| rename only on a feature branch: line shown once, rule stays active | run |
| no git: not marked stale, no hint | audit auto-anchor items 10 and Other findings; not re-run |
| no cap on lines, 30 files gave 31 lines about 8 KB | auto-anchor audit, not re-run |
| file back: rule active again | expire._anchors code; not run |

## Not verified
No git case, the 30-file number and the file-comes-back case are from code or the earlier audit, not run here.

## Gates
See the final run of ./check in the report.

## Landing review

Reviewer: Opus 5.5 (claude-opus-5-5), fresh context. Diff read against main (864e947). Every claim
below was run in scratch git and non-git projects with the plugin's hooks fed by hand
(CLAUDE_PLUGIN_DATA set, so PreToolUse enforces).

1. **The `--path` question (code bug, medium, outside this lane).** No contradiction: the
   auto-anchor review's finding 8 says "a `--path` glob *that derives a check*" gets no anchor.
   A `--path` rule whose text derives no check is auto-anchored (run: "Ask before touching
   src/legacy/old.js" with `--path 'src/legacy/**'` anchored to `src/legacy/old.js`). The skip is
   decided once, at `add`. `say-once strike` (enforce.cmd_strike) later gives the rule a check and,
   at strike 2, `mode: block`, and keeps the anchor. Run: two strikes, a Write to
   `src/legacy/new.js` is denied; `git mv` of the anchored file on main; next SessionStart marks the
   rule stale with only the usual "ask whether to update or retire it" line, which never says a
   block stopped; the same Write is then allowed. A rename lifts a block that the README and the
   deny text say "only the person can lift". The same holds for any rule given an explicit
   `--anchor` together with `--forbid` (accepted; run). Fix direction for the code: in
   expire._anchors, do not mark a rule with a `check` stale (keep the line), or say in the line that
   its block is off. Not fixed here (README-only lane).
2. **Wording, from 1 (fix).** "A rule that carries a check ... is never auto-anchored: ... a rename
   would quietly switch the block off" and, in Not built, "any rule that carries a check, has no
   anchor and is never marked stale" are too strong: true only at save time. They should say a
   rule that becomes a block later by strikes, or is given `--anchor` with a check, keeps its
   anchor, and a rename then switches its block off.
3. **"One stale line per moved file" is wrong (fix).** It is one line per rule, naming its first
   missing anchor. Run: 13 files moved on main, 10 one-file rules plus one rule anchored to 3 of
   them: 11 stale lines (3.1 KB), not 13. The "30 files gave about 31 lines" figure counts rules
   with one file each; say "one line per stale rule, no cap".
4. **"Without git no new place is suggested" is wrong (fix).** Run in a folder with no git:
   `src/a.js` moved to `lib/a.js` gave "It may now be `lib/a.js`." The hint falls back to a unique
   same-name file in a walk of the tree (expire._likely_new_place, _index). Also "if git finds one"
   in the Anchors bullet should be "if one is found". The rest holds: without git the rule stays
   active and the line is printed once (sessions 2 and 3 printed nothing).
5. **File comes back: holds.** Moving the 3 files back gave "rule ... is active again: the paths it
   talks about exist again." It needs every anchor back, not one; the singular "the file" is
   acceptable.
6. **Holds as written:** the "anchored to ..." line and its text; the first 3 distinct files; plain
   `flags.js` not anchored, backticked `flags.js` at the root anchored; folder, glob, URL, `..` path,
   missing file not anchored; link target anchored; `--anchor` given means no auto anchor and no
   line; `--forbid` and a command-forbidding text get no anchor; `--fails` rule anchored; stale on
   main stops the rule being listed and shown in PreToolUse; Job 3 and "You see" sentences.
7. **Scope and gates.** `git diff main --name-only`: README.md and this audit only. `./check` green.
   The audit's claim table marks unrun rows honestly; three of them (3, 4 above) were wrong.

**Verdict: fix.** Findings 2, 3 and 4 are README sentences to correct before landing. Finding 1 is a
code bug for a separate slice and an owner decision on whether a stale rule may lift a block.

## Fix round

Executor: Sonnet 5.5 (claude-sonnet-5-5). Merged origin/main (PR #75) in; no conflict. README.md only.

Changes (review findings 2, 3, 4, 5 and Revision 1):
- Check rules: skipped by auto anchoring only when a check is derivable at save; a later strike, block mode or `--anchor` with `--forbid` keeps the anchor; such a rule is never marked stale and the line says it stays enforced. Not-built sentence reworded the same way.
- Accepted limit added: derived-only check plus explicit `--anchor`, no strikes: goes stale, stops being shown, command check stops.
- One stale line per rule (first missing file); the 30-file figure dropped.
- Without git a hint can still appear; rule not marked stale. "if git finds one" became "if one is found".
- Active again only when every anchored file exists.

Claim table additions (code is expire._anchors/_enforced after merge):
| Claim | Evidence |
|---|---|
| `--forbid` rule with `--anchor`, file renamed on main: still active, line says "still enforced", `list` shows it with its check | run in scratch project |
| rule with no check, same rename: stale, line without the enforced sentence | run |
| one line per rule, first missing file | expire.py code; run showed one line per rule |
| derived-only check plus `--anchor` goes stale (accepted limit) | _enforced docstring and code (stored check or block only); not run |
| no-git hint, active-again needs all anchors | landing review runs; code `all(...)`; not re-run |

Gates: ./check run after the edit (result in the report).

## Re-review after the fix round

Reviewer: Opus 5.5 (claude-opus-5-5). Diff 2864778..0fba173 read; sentences checked against main
after the merge of PR #75 (expire._enforced, expire._anchors), and run in a scratch git project with
the hooks fed by hand (CLAUDE_PLUGIN_DATA set).

1. **The unrun claim holds.** Run: `--text 'Never run \`npm publish\` here' --anchor src/a.js`, no
   strikes (stored `check` None, mode remind). After `git mv` on main, SessionStart marked it
   `stale` with no "still enforced" sentence. A derived command check counts strikes through
   enforce._count, which reads only active rules, so "its command check stops" is right.
2. **Wording (fix, one word).** "a rule whose only check is derived from its text" is too broad: a
   *path* check derived from the text is stored at `add` (remember.py stores `derive_check`), so it is
   protected. Run: `--text 'Never edit \`src/b.js\`' --path 'src/**' --anchor src/b.js`, renamed on
   main: stayed `active`, the stale line ended with "The rule is still enforced ...", and an Edit of
   `src/b.js` was still denied. Say "whose only check is a command check derived from its text".
3. **Holds:** rules with a stored check or in block mode are never marked stale and the line says so
   (expire._enforced; run in 2); auto-anchor skip only when a check derives at save; `--fails`
   bullet; one stale line per rule naming its first missing file (code: `missing[0]`, run earlier: 11
   lines for 11 rules); without git a new place can be suggested and the rule is not marked stale
   (run earlier); active again only when every anchor exists (code: `all(...)`, run earlier);
   "Not built" text matches expire._enforced.
4. **Nothing else moved.** Against main the branch differs only in README.md and this audit; the
   other files in 2864778..0fba173 come from the merge of origin/main (PR #75 and plan notes).
   `./check` green.

**Verdict: fix**, for finding 2 only (one word). Everything else may land as it is.

Revision 2: in the accepted-limit sentence, "only check is derived" became "only check is a command check derived" (README.md only).
