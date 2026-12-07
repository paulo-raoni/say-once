# Audit: readme-restructure

Executor model: Sonnet 5.5 (`claude-sonnet-5-5`). Branch `docs/s8-readme-restructure`, from main d216744.
Nothing pushed. Files: `README.md`, new `docs/*.md`, this audit. No code, tests or other files changed.

## New structure

| File | Lines | Holds |
|---|---|---|
| README.md | 154 | pitch, hero slot (HTML comment for `docs/img/hero.gif`), five badges, install line, Install, Try it, six-job table, five steps, What it writes (short), Troubleshooting (short), Verified (short), likely limits (7), links, License |
| docs/how-it-works.md | 157 | Before and after, A rule's life (Mermaid), The six jobs in full |
| docs/commands.md | 26 | Commands |
| docs/secrets.md | 45 | Secrets |
| docs/storage.md | 128 | What it writes, Network, Extensions, Why Python, Hook timings |
| docs/permissions.md | 18 | the permission-prompt block of Try it |
| docs/verified.md | 28 | Verified and not verified (full) |
| docs/limits.md | 227 | Known limits, Troubleshooting (full) |
| docs/design.md | 25 | Design decisions, Uninstall, How it is built |

## Old heading to new place

| Old heading | New place |
|---|---|
| title, pitch, badges, install line | README.md (hero slot comment added) |
| Contents | dropped; replaced by README "More" |
| Install | README.md#install |
| Try it in five minutes | README.md#try-it-in-five-minutes; the permission block to docs/permissions.md |
| Before and after | docs/how-it-works.md |
| A rule's life | docs/how-it-works.md#a-rules-life (diagram); README has five text steps |
| Demo GIF placeholder | README hero comment |
| The six jobs (table) | README.md table, each row linked; also in docs/how-it-works.md |
| Jobs 1 to 6 | docs/how-it-works.md |
| Commands | docs/commands.md |
| Secrets | docs/secrets.md |
| What it writes, and where | docs/storage.md (README: short version) |
| Network, Extensions, Why Python, Hook timings | docs/storage.md |
| Verified and not verified | docs/verified.md (README: short version) |
| Known limits | docs/limits.md (README: 7 one-line limits) |
| Troubleshooting | docs/limits.md (README keeps a short `## Troubleshooting`, finding 2) |
| Design decisions, Uninstall, How it is built | docs/design.md |
| License | README.md |

Not grouped: the limits keep their existing groups and order. "Before and after" moved (not in the owner's list).

## Nothing lost

Script: scratchpad `lost.py`. It splits the old README into paragraphs, table rows and headings, normalizes
each (whitespace collapsed, `[text](target)` to `text`, heading markers dropped) and looks for it in the
normalized concatenation of README.md and `docs/*.md`. Result: 145 units, 136 matched, 9 unmatched, all
listed here. Planted failure: removing one Secrets paragraph from a copy raised the unmatched count from 9 to
10 (the check can fail).

| Unmatched old text | New text | Why |
|---|---|---|
| Contents (heading and link list) | README "More" | structure change |
| Bold Windows sentence in Install | Install, Windows paragraph | fact update, see below |
| Demo GIF comment and line | README hero comment | task item 1 |
| Job 2 "A rule's own command" bullet, last sentence | same bullet, plain shapes sentence | fact update, #87 |
| Verified table, Operating system row | same row | fact update, Windows |
| Tests paragraph | same paragraph, 1,171 | fact update, test count |
| Known limits "Reminders and blocks", first limit | rewritten, plus one new limit | fact update, #87 |
| "Seventeen records ... `docs/adr/`" | "Eighteen records ..." | fact update (ADR 0001 to 0018) |
| (heading change only) | | |

## Facts updated, and how each was checked

- Plain recommendation (#87): ran `scope.recommends` on `scope.py` at main: "Use `npm test`", "Use
  `npm test`, not `yarn test`", "Instead of yarn, use `npm test`", "Use them with `npm test`" go through;
  "Always use `npm test` before pushing", "npm test requires approval", "Please use `npm test`" refuse. "Use
  `npm test`, not yet" and "not locally" also pass (the known limit, now in docs/limits.md). The shapes were
  read from `_plain_shape` and `_VERB`.
- Windows: ADR 0018, `solution/hooks/hooks.json` (polyglot line on all six events), `state.py:11` `import fcntl`,
  branch `feat/win-native` exists. No clock time is written (critique 5). With Git Bash: only "not supported
  (it needs `fcntl`)". ADR 0018 says it was run in real PowerShell 5.1 and 7, not inside Claude Code; the
  text says so.
- Test count: ran `python3 -B -m unittest discover -s tests` on this tree: 1171 tests OK (2 skipped), 53 s.
  Was 1,146.
- ADR count: `ls docs/adr` shows 0001 to 0018.
- Also checked, unchanged: six hook events (`main.EVENTS`), module order (`main.MODULES`), skill allowed-tools
  list, the slash commands present, the CLI command list (`say-once --help`).
- Not changed, flagged for the final README pass: the claim that `tests.e2e.test_s3_failures` fails on
  Sonnet (docs/verified.md), which #87 may have changed; not run here. PR #88 is not described.

## Links

Script `links.py`: resolves relative file targets and `#anchor`s (GitHub slug rule) in README.md and `docs/*.md`.
Result: 51 links checked, 0 bad. Planted bad anchor (`#a-rule-life`) gave 1 bad. External URLs not fetched.

Files outside the boundary that name README sections in prose (no link, none edited): ADR 0001 ("Network"
section, now docs/storage.md#network), ADR 0002 (the requirement, now README Troubleshooting and
docs/limits.md), ADR 0003 (README "says so", now docs/storage.md), ADR 0005 (shell-trickery limits, now
docs/limits.md), ADR 0015 (known limits, now docs/limits.md), `plan/look.md` step 5 (the README leads with
the shell form: still true, README Install). `git grep -E 'README(\.md)?#'` outside README.md finds nothing,
so no link target changed. `solution/bin/say-once:45` and `tests/test_s8_status.py:181` say "Troubleshooting in
the README": the README keeps `## Troubleshooting`.

## Visible result

README rendered with `gh api markdown` (GFM) to HTML in the scratchpad: ten sections, the table, the badges
and the install block present. Mermaid is not rendered by that API; the diagram text is unchanged from main
and was not seen rendered.

## Gates

`./check` all PASS (README 154 lines); `wc -l README.md` 154 < 200; `git merge-tree --write-tree HEAD
origin/main` clean (tree 796da85). Link and nothing-lost scripts as above. Fast suite 1171 OK before the
edit (docs only change).

## Conflicts with the contract

The task asks for the Windows planning time; Revision 1 and critique 5 drop it; followed the revision.
