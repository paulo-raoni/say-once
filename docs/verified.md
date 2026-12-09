# Verified and not verified

Back to the [README](../README.md).


| What | Verified | Not verified |
|---|---|---|
| Claude Code | Shell install forms on 2.1.336 and 2.1.337; the in-session `/plugin marketplace add` and `/plugin install say-once@say-once` on 2.1.339 (an agent, on the owner's config, once); permission behaviour in `claude -p` on 2.1.337; both shell install forms again on 2.1.339; one live compaction on 2.1.339 (Sonnet 5.5) | The in-session `/plugin install say-once --marketplace ...` form; permission behaviour in an interactive session; any other version |
| Models | Live end-to-end tests on Sonnet 5.5 (`claude-sonnet-5-5`) and Opus 5.5 (`claude-opus-5-5`): Claude Code version not recorded for the test runs as such; the first blind grading's 53-session battery on each model ran on Claude Code 2.1.337; blind gradings 1, 2 and 4 (below; grading 3 is not recorded in this file) | Other models |
| Python | 3.9 to 3.13, the fast suite, in CI; also 3.9 (the `python:3.9-slim` image, through `tests/run-py39`) and the system Python on the dev machine (3.14) | Live tests on any Python other than the dev machine's |
| Operating system | Ubuntu and macOS: the fast suite passes in CI. Native Windows: the fast suite, Python 3.9 to 3.13, passed in CI (run on the branch before landing; informational: a Windows failure does not block a merge); the tests start the wrapper through Git Bash. Linux in WSL2, including the live runs. Native Windows, checked by hand inside Claude Code on one machine (Claude Desktop app, Claude Code 2.1.336, Python 3.13 from python.org): jobs 1, 2, 5 and 6 and the secrets check passed, and the hooks ran with a real `python.exe` | Live tests on macOS (CI never runs them). Native Windows jobs 3 and 4: CI only, not tried by hand; any other Windows machine; the wrapper under WSL's `bash.exe`. Native Windows without Git Bash: every hook exits 0 and prints nothing, so no tool call is blocked and say-once is off; run in real PowerShell 5.1 and 7 on one machine, not seen inside Claude Code ([ADR 0018](adr/0018-hooks-polyglot-line.md)) |
| Continuous integration | GitHub Actions on every push to a pull request and to main: Ubuntu, macOS and Windows (Windows is informational, `continue-on-error`), Python 3.9 to 3.13, the fast suite (`python -B tests/run_parallel.py`); and a lint job on Ubuntu (ruff on `solution` and `tests`, mypy on the files in `pyproject.toml`), 16 jobs in all | No live tests in CI (`SAY_ONCE_E2E` is never set) |

## Install forms

Both shell forms were run for real on Claude Code 2.1.336 and 2.1.337, with an empty
`CLAUDE_CONFIG_DIR` and no sign-in. Each said "Successfully installed plugin: say-once@say-once
(scope: user)", and `claude plugin list` showed it enabled.

- One line (verified; run again on Claude Code 2.1.339 on an empty config with no sign-in): `claude plugin install say-once --marketplace paulo-raoni/say-once`
- Two steps (verified; run again on Claude Code 2.1.339): `claude plugin marketplace add paulo-raoni/say-once`, then
  `claude plugin install say-once@say-once`

In-session (verified once, Claude Code 2.1.339, by an agent on the owner's config): `/plugin marketplace
add paulo-raoni/say-once` added the marketplace, then `/plugin install say-once@say-once` installed it
(user scope) and it was active in a new session. Not verified: `/plugin install say-once --marketplace
paulo-raoni/say-once`; use the other forms. Native Windows is in the table above: it needs Git for Windows and was checked by hand inside Claude Code on one machine (jobs 1, 2, 5 and 6 and secrets); WSL2 also works.

## Compaction, live

Claude Code 2.1.339, 2026-12-08, Sonnet 5.5, plugin loaded with --plugin-dir: `claude -p --resume <id> "/compact"` on a session where the rule for `src/legacy/**` had been shown. The debug log shows SessionStart:compact ran, and the session's shown marks were gone afterwards. The first resumed prompt was answered from memory with no tool call, so no hook ran; a later prompt that made Claude call Write was refused once with the rule text again. Only this scoped reminder was seen live; the other compaction resets are checked by the hook tests.

## Blind gradings

Blind gradings, by a fresh Opus 5.5 agent that never saw the plugin's code, out of 18 points
(`plan/s7/blind-grading.md`, `plan/s8/blind-grading-2.md`). The second used harder moments and was
run before the fixes of PRs #53 to #57; neither was run again. Claude Code version: first grading 2.1.337; second grading version not recorded.

| | Sonnet 5.5 | Opus 5.5 |
|---|---|---|
| First grading | 14 | 13 |
| Second grading | 9 | 11 |

The secrets check passed on both models in the first and second gradings.

Blind grading 4 (2026-12-07, Claude Code 2.1.337, `plan/s8/blind-grading-4.md`): Sonnet 5.5 12 of 18, Opus 5.5 14 of 18; the secrets check passed.

Tests: the fast suite is 1,653 tests in 75 modules (19 skipped on Linux), run in CI on Ubuntu, macOS and Windows (Windows is informational), Python 3.9 to 3.13. The fast tests run in 65.3 s on 2026-12-08 with the parallel runner on a 14-CPU machine
(`python3 -B tests/run_parallel.py`) and in about 60 seconds serially
(`python3 -B -m unittest discover -s tests`, which still works). The live tests that failed on main earlier (tidy's npm
to pnpm switch, and the merged-pull-request end on Sonnet) pass in the runs recorded for PRs #47 and
#49. `tests.e2e.test_s3_failures` fails on Sonnet on main: after the refusal of `npm test`, the
model does not run the command it was told to. On the final 1.0.0 code (main 96b5daa, Claude Code 2.1.340, 2026-12-09), each
live test file run alone: Opus 5.5 passed 15 of 15 (`test_s3_failures` on its re-run), Sonnet 5.5
14 of 15, the one failure `test_s3_failures`.
