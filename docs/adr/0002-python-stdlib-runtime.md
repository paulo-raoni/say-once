# 0002. Python 3.9 standard library as the runtime

**Status:** Accepted, 2026-12-04, by the author (the planning session), after taking it from the
planning draft the owner pasted; confirmed by the design critique.

## Context

Every hook runs a program on every tool call, on machines the plugin does not control: a clean
macOS, a Linux box, an empty folder. The runtime must already be there, start fast, parse JSON
safely and need no install step. The first plan (v1) picked Node 18 with no dependencies.

## Decision

The plugin runs on Python 3.9 or later, standard library only, no third-party packages. A POSIX
`sh` wrapper (`solution/bin/say-once`) finds a Python 3.9+; on macOS it never calls the
`/usr/bin/python3` shim unless `xcode-select -p` says the Command Line Tools are installed (the
shim would open an install dialog). Without Python every hook exits 0 and SessionStart says
"say-once is off".

## Alternatives considered

- **Node 18** (plan v1). Reversed: Claude Code ships as a native binary, so node is not
  guaranteed, and where it exists it often comes from a version manager a non-login shell does not
  see. On macOS, git (which the challenge requires) comes from the Command Line Tools, which also
  install Python 3.9.
- **bash without jq**: JSON handling would be fragile.
- **perl**: most portable, least readable.
- Other runtimes such as Rust are not discussed in any record.

## Consequences

- No install step beyond Python; the README states the requirement (macOS or Linux, `fcntl`).
- Python 3.9 limits: no recursive `**` glob in the stdlib, so the plugin has its own matcher; no
  YAML parser, which shaped ADR 0003.
- **Differs from a record:** the S7 fix-lane list carried "when Python is missing, CLI calls print
  one line and exit 1". It is not built: `bin/say-once` exits 0 silently for CLI calls too
  (noted again in `plan/hardening.md`, "readme critique").

## Decided in

- `plan/plan.md`, section 1 "Shape" (Node, v1) and section 7 "Against the planning draft"
  ("Runtime reversed to Python 3"), commit a70d716, before the first pull request.
- `plan/critique.md`, Q4 E1 (keep Python; the macOS shim hazard).
- `plan/slices.md`, S7 "S7 fix lanes" (the exit-1 item).
