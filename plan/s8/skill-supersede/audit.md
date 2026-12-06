# Audit: skill-supersede

Executor: Sonnet 5.5 (claude-sonnet-5-5).

## Done
- One bullet added to solution/skills/say-once/SKILL.md after the contradiction bullet: Claude tells
  the person, in the same reply, which rule `supersede` / `add --supersedes` replaced (text and id).
  Frontmatter and the lines pinned by test_s8_job6 and test_blind_a untouched; no "ask once".
- tests/test_s8_skill_supersede.py: fixed-phrase test. Run against main's SKILL.md (solution stashed)
  it failed: "'When `supersede` ...' not found in ...".
- tests/e2e/test_s8_skill_supersede.py: live case (skipped without SAY_ONCE_E2E=1). Old rule saved
  through the CLI with `--command npm`; the global CLAUDE.md excluded; both rules' scopes, the answer
  (300 chars) and whether the skill loaded are logged to stderr.

## Gates
Unit suite 909 tests OK in 40 s; tests/run-py39 OK; plugin validate passes (warnings only);
./check all PASS.

## Live (normal config, no CLAUDE_CONFIG_DIR)
- sonnet (claude-sonnet-5-5): old rule ended superseded; skill loaded: yes. FAIL on naming: answer
  said 'It replaces the earlier "Use npm for installs" rule' with no id; the stored text ends in a
  period ("Use npm for installs."), so the exact-text match failed.
- opus (claude-opus-5-5): old rule superseded; skill loaded: yes. Same result, same reason.
Both models name the old rule by its text (minus the final period) but never give its id. The check
was not loosened. Owner call: accept text matching without trailing punctuation, or make the line
ask for the id more firmly.
