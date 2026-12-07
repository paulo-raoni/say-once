# 0014. Guard the store with allow-lists, not deny patterns

**Status:** Accepted, 2026-12-05, by the author while the owner was away (hardening-2 revisions 4
to 10, and the `xargs` reader list in hardening-3). Program paths left as a known limit by the
owner on 2026-12-05 (option b).

## Context

The guard must stop Claude rewriting or deleting `.say-once/` through the shell, or a blocked
rule could be removed past the CLI. Hardening-2 first refused `find` commands by pattern: `$'…'`
quoting, `$"…"`, brace expansion, substitutions. Four review rounds in a row each found a new
shell form that built the same word one character differently.

## Decision

- **The lesson:** the shell has too many ways to build a word; stop listing what to refuse.
- A `find` whose words name the store is allowed only when every word is plain (no `$`, backtick,
  braces other than `{}`, backslash other than the `\;` ending `-exec`) and every predicate is on
  a read-only list, with `-exec`/`-ok` running only a known reader program. Everything else in
  such a `find` is refused.
- A `find` with a write action and any word the guard cannot resolve is refused whatever its
  path ("close the class for `find`, not the next pattern").
- A store `find` that runs a program must stand alone or name the program by a `/bin` or
  `/usr/bin` path. `xargs` fed from the store may run only an allow-listed reader.

## Alternatives considered

- More deny patterns: each round moved the trick by one character.
- Requiring full paths for every reader (option a): changes existing tests; the owner chose to
  list programs found through PATH as a known limit (option b).

## Consequences

- Rare honest commands are refused (`find . -name $'*.py' -delete`,
  `cd x && find .say-once -exec cat {} \;`). Reading through `say-once list` is unaffected.
- Not closed: glob names of the store across every tool (`rm -rf .say-once*`), brace groups and
  function bodies, a planted program early in PATH. These are on `plan/hardening.md`; the
  backstop walker catches what they write.
- Matches the code: `guard.py` keeps `_FIND_READERS`, the plain-word rule and the `xargs`
  allow-list.
- **Update (2026-12-06):** the backstop's read-only list (`backstop.py`, PR #44 and #46) is an allow-list too: only `ls`, `cat`, `head`, `tail`, `wc`, `pwd`, `which`, `stat`, `echo` and a checked `find` skip the scan.

## Decided in

- `plan/s7/hardening-2/TASK.md`, revisions 4 to 10 (PR #25).
- `plan/slices.md`, "Decided while Paulo was away": "hardening-2 closes the class for `find`", "A
  `find` that names the store uses an allow-list", "A store `find` that runs a program must stand
  alone" (PR #25).
- `plan/s7/hardening-3/TASK.md` and `critique.md`, item 2 (PR #28).
- `plan/slices.md`, "Owner decisions (2026-12-05, about 23:50 UTC)", "Programs found through
  PATH" (PR #31).
