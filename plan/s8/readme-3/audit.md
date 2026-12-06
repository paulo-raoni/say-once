# Audit: readme-3

Executor: Sonnet 5.5 (claude-sonnet-5-5). Branch `docs/s8-readme-3`. README.md only. Not pushed.

## Claim table (README sentence -> evidence)

| README change | Evidence |
|---|---|
| Data folder: `storewatch.json` is a file of its own, not session state | `store.py` `_FINGERPRINT` (line 702) and its path in the data dir (line 775) |
| Commands table: `add` lists `--said-by` | said-by audit; `solution/skills/say-once/SKILL.md` lines 26-27 |
| Known limits, `--by`: `--said-by` (80 printable characters, only with `--by person`), else git user | said-by audit, "What changed" and "Fix round" |
| Job 3: a text condition naming a tag ends the rule; phrasings and "next session start or commit" | git-tag audit, "Phrasings" and "Mechanism and limits"; `expire.py` `TEXT_TAG`; run in a scratch project: "say-once: rule ended: Do not touch web/ until v2.3.0 is tagged (tag v2.3.0 exists)." |
| Tag limits: local tags only; "and" read as "or"; stop words; other moving names; other product's version; quoted name not read; glued `# = non-ASCII` | git-tag audit: Mechanism, fix round, re-review findings 5-8 |
| Job 4: failed relative import gets the nudge | `failures.py` `_UNUSABLE` (`attempted relative import`, `no known parent package`); learn-import audit Part A; run in scratch: nudge for `python3 app/cli.py hello` |
| Limit: ImportError other than a relative import is not noticed; assertion text that quotes the words nudges | learn-import audit, landing review findings 2-3 |
| Part B cut: a rule's own exact command is refused once (unchanged lines in "A rule's own command" and in the limits) | `scope.py` line 378 still `len(words) <= len(want)`; learn-import audit, landing review finding 1 |
| Secrets: nested `config: DB_PASSWORD=`, `env:GITHUB_TOKEN=`, `?access_token=` are scrubbed (limit removed) | fix-secret-nested audit; run in scratch: all three became `[secret]` |
| Secrets, still kept: `redis://:v@h`, `sig=`, `NAME : value`, `\tiger99`, entropy-cut `.lowpart99`; per-value cap | fix-secret-nested audit "Known limits (pinned)" and re-review finding 1; run with `secrets.scrub`: `redis://`, `sig=` and `DB_PASSWORD : v` came out unchanged |
| Own-text limit: a `.env` value of 24 characters or fewer that is a phrase of the plugin's text is not redacted outside rule fields. The old sentence said "redacts that word in its refusals", which was backwards | `secrets.py` `output_env_values` and `_OWN_WORD_MAX = 24`; status-cmd landing review finding 6 |
| Status limits: no flag for a missing root or unreadable rule files; "Hooks ran" only means the variable is set; written rules not counted | status-cmd audit "Definitions" and landing review finding 4 |
| `/say-once:status` runs without asking, seen once in `claude -p` on Sonnet, mode not recorded | status-cmd landing review finding 7 (no permission denial); mode not stated there |
| "Not built" no longer lists status, git-tag end or a who other than the typist | said-by, git-tag, status-cmd audits |

## Run in a scratch project (git user "Typist")

- `say-once status`: 10 lines, "Hooks ran this session: not seen (SAY_ONCE_PROJECT is not set)", 0 rules.
- `say-once add ... --by person --said-by Marta` then `list`: `(why: stability; Marta, 2026-12-06)`.
- Tag rule, then `git tag v2.3.0`, then SessionStart: "rule ended: ... (tag v2.3.0 exists)"; `list --all` shows `[expired]`.
- Rule text with the three nested secrets: stored as `config: [secret] and env:[secret] and https://x.io/?access_token=[secret]`.
- PostToolUseFailure with the relative-import error: "`python3 app/cli.py hello` failed here. ... save the lesson: ...".

## Gates

- `./check`: All good (plugin valid, README 675 lines, no secrets).
- Relative links and in-page anchors: all resolve (script run, 0 bad).
- No code, no tests changed; the unit suite was not run (README only).
- Scratch folder removed.

## Not verified

- `/say-once:status` permission behaviour in Manual mode or an interactive session.
- The 40-minute aim and merge with origin/main: see below.
