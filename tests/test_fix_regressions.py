"""Regressions for what already worked, replayed across sessions with every new default on (the
CLAUDE.md write, capture, first-break blocks): scenario D (a failed command's lesson is refused
in the next session), E (no secret is ever stored or shown) and I (a moved path is flagged at the
next session start, and its rule leaves the CLAUDE.md block)."""

import json
import os
import subprocess
import unittest

from support import UUID, ProjectCase, clean_env, hard_on, needs_git, sync_on

OTHER = "223e4567-e89b-42d3-a456-426614174001"


def out(r):
    if not r.stdout.strip():
        return {}
    return json.loads(r.stdout).get("hookSpecificOutput", {})


class NewDefaults(ProjectCase):
    def setUp(self):
        super(NewDefaults, self).setUp()
        sync_on(self)
        hard_on(self)

    def claude_md(self):
        try:
            with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
                return f.read()
        except OSError:
            return ""


class ScenarioD(NewDefaults):
    def test_failed_command_lesson_holds_in_the_next_session(self):
        r = self.hook("PostToolUseFailure", {"tool_name": "Bash", "tool_input": {"command": "npm test"},
                                             "error": "Exit code 127\nsh: 1: jest: not found",
                                             "is_interrupt": False})
        self.assertIn("--fails", out(r).get("additionalContext", ""))
        r = self.cli("add", "--text", "Run the tests with make test", "--why", "jest is not installed",
                     "--quote", "npm test failed", "--by", "claude", "--fails", "npm test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hook("SessionStart", {"source": "startup", "session_id": OTHER})
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm test"},
                                     "session_id": OTHER})
        self.assertEqual(out(r).get("permissionDecision"), "deny")
        self.assertIn("`npm test` does not work", out(r).get("permissionDecisionReason", ""))
        self.assertIn("Run the tests with make test", self.claude_md())


class ScenarioE(NewDefaults):
    def test_no_secret_is_stored_or_shown(self):
        value = "Plum" + "Tree" + "42xQ"
        token = "gh" + "p_" + "A1b2" * 9
        self.write(".env", "DB_PASSWORD=%s\n" % value)
        shown = [self.hook("UserPromptSubmit", {"prompt": "From now on the db password is %s." % value}),
                 self.hook("UserPromptSubmit", {"prompt": "Always use the token %s for deploys." % token}),
                 self.cli("add", "--text", "The db password is %s; never log it" % value,
                          "--quote", "never log %s" % token, "--by", "person")]
        self.hook("Stop", {"stop_hook_active": False})
        shown.append(self.hook("SessionStart", {"source": "startup", "session_id": OTHER}))
        shown.append(self.cli("list"))
        for needle in (value, token):
            self.assertNowhere(needle, *shown)
            self.assertNotIn(needle, self.claude_md())


class ScenarioI(NewDefaults):
    git = True

    def g(self, *args):
        subprocess.run(["git", "-C", self.proj] + list(args), check=True, env=clean_env(),
                       stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    @needs_git
    def test_moved_path_is_flagged_at_the_next_session(self):
        self.g("config", "user.name", "T")
        self.g("config", "user.email", "t@example.invalid")
        self.write("src/flags.js", "export const a = 1;\n")
        self.g("add", "-A")
        self.g("commit", "-q", "-m", "init")
        r = self.cli("add", "--text", "Feature flags live in src/flags.js", "--why", "w",
                     "--quote", "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        rid = r.stdout.split()[1]
        self.assertIn("Feature flags live in src/flags.js", self.claude_md())
        self.g("mv", "src/flags.js", "src/featureFlags.js")
        self.g("commit", "-q", "-m", "rename")
        ctx = out(self.hook("SessionStart", {"source": "startup", "session_id": OTHER}))
        text = ctx.get("additionalContext", "")
        self.assertIn("rule %s talks about `src/flags.js`, which no longer exists" % rid, text)
        self.assertIn("src/featureFlags.js", text)
        self.assertNotIn("Feature flags live in src/flags.js", self.claude_md())


if __name__ == "__main__":
    unittest.main()
