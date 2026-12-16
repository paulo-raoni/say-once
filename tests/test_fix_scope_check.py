"""Gap 2: the scope Claude passes to `add` is checked. A project convention that picks a tool
("use pnpm, not npm") is not stored command-scoped, where it would show only when npm is already
running; it is saved unscoped, keeping the command as its check. A rule that replaces another is
always shown at SessionStart, even when it is scoped."""

import json
import os
import unittest

from support import ProjectCase, sync_on


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class Visible(ProjectCase):
    def visible_at_start(self):
        """What a new session sees: SessionStart's context plus the project's CLAUDE.md."""
        ctx = context(self.hook("SessionStart", {"source": "startup"}))
        try:
            with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
                return ctx + "\n" + f.read()
        except OSError:
            return ctx


class Normalised(Visible):
    def save(self, text, *extra):
        r = self.cli("add", "--text", text, "--why", "lockfile", "--quote", text.lower(),
                     "--by", "person", *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def test_tool_choice_is_not_command_scoped(self):
        rid, out = self.save("Use pnpm, not npm", "--command", "npm")
        rule = self.read_rule(rid)
        self.assertEqual(rule["scope"]["commands"], [])
        self.assertEqual(rule["check"], {"tool": "Bash", "prefix": "npm"})
        self.assertIn("saved without --command", out)
        self.assertIn("Use pnpm, not npm", self.visible_at_start())

    def test_choice_without_rejection_is_normalised_too(self):
        rid, _ = self.save("Use pnpm for every install", "--command", "pnpm")
        self.assertEqual(self.read_rule(rid)["scope"]["commands"], [])

    def test_a_subcommand_rule_stays_scoped(self):
        rid, out = self.save("Never run npm publish by hand", "--command", "npm publish")
        self.assertEqual(self.read_rule(rid)["scope"]["commands"], ["npm publish"])
        self.assertNotIn("saved without --command", out)

    def test_a_command_rule_that_picks_no_tool_stays_scoped(self):
        rid, _ = self.save("Run terraform plan before apply", "--command", "terraform")
        self.assertEqual(self.read_rule(rid)["scope"]["commands"], ["terraform"])

    def test_the_normalised_rule_still_counts_a_break(self):
        self.save("Use pnpm, not npm", "--command", "npm")
        self.hook("SessionStart", {"source": "startup"})
        r = self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm install"},
                                      "tool_response": {"stdout": "", "stderr": ""}})
        self.assertIn("this breaks rule", context(r))


class ReplacingRuleShown(Visible):
    def test_a_scoped_replacement_shows_at_session_start(self):
        old = self.add("Deploy with the deploy.sh script")
        r = self.cli("add", "--text", "In infra/, deploy with make deploy", "--why", "w",
                     "--quote", "q", "--by", "person", "--path", "infra/**", "--supersedes", old)
        self.assertEqual(r.returncode, 0, r.stderr)
        ctx = self.visible_at_start()
        self.assertIn("In infra/, deploy with make deploy", ctx)
        self.assertNotIn("Deploy with the deploy.sh script", ctx)


class WithTheWriteOn(Normalised):
    """The same, with say-once writing its CLAUDE.md block (the default outside the old tests)."""

    def setUp(self):
        super(WithTheWriteOn, self).setUp()
        sync_on(self)


class ReplacingWithTheWriteOn(ReplacingRuleShown):
    def setUp(self):
        super(ReplacingWithTheWriteOn, self).setUp()
        sync_on(self)


if __name__ == "__main__":
    unittest.main()
