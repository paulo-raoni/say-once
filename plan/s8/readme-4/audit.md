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
