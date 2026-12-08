# Audit: item 8, auto-allow (Revision 2)

Findings only. Live check (Revision 1, bare form, Sonnet): `say-once list` not denied, chained form denied, x absent. The bare form is no longer allowed; the live check was not repeated.

Residual risks, for the owner:
1. Claude can now save a rule in the person's name (`add --by person`) with no prompt, on any turn, subagents included.
2. `add` with `--path` or `--forbid`, and `check`, run `git ls-files`. That honours a `core.fsmonitor` command already in `.git/config`, now with no prompt.

Also: the skill's own grant still lets `add --supersedes` through inside the skill's turn (unchanged); the two tests changed in the first commit were restored, since a bare call is no longer allowed.
