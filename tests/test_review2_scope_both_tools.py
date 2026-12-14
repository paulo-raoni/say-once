"""Live run of the second review round: "use pnpm, not npm" saved with --command npm --command pnpm.

In two live `claude -p` sessions Claude saved the npm-to-pnpm convention with both tools as command
scopes. Gap 2 dropped the scope only when every --command was the banned tool or the chosen one
alone, so this rule stayed scoped and never reached CLAUDE.md. The scope is now dropped when the
text picks one tool of the group and every other --command is a tool it rejects. Runs with the
options as shipped.
"""

import unittest

from support import sync_on
import test_fix_scope_check as base

from say_once import remember

TEXT = "Use pnpm, not npm, for package management in this project"


class BothTools(base.Visible):
    def setUp(self):
        super().setUp()
        sync_on(self)

    save = base.Normalised.save

    def test_both_tools_named_are_normalised(self):
        rid, out = self.save(TEXT, "--command", "npm", "--command", "pnpm")
        rule = self.read_rule(rid)
        self.assertEqual(rule["scope"]["commands"], [])
        self.assertEqual(rule["check"], {"tool": "Bash", "prefix": "npm"})
        self.assertIn(TEXT, self.visible_at_start())


class Unit(unittest.TestCase):
    def test_convention_commands(self):
        self.assertEqual(remember.convention_commands(TEXT, ["npm", "pnpm"]), ["npm", "pnpm"])
        self.assertEqual(remember.convention_commands("Use pnpm instead of npm", ["pnpm", "npm"]),
                         ["pnpm", "npm"])
        # A third tool the text neither picks nor rejects: the scope stays.
        self.assertEqual(remember.convention_commands("Use pnpm, not npm", ["npm", "pnpm", "yarn"]),
                         [])


if __name__ == "__main__":
    unittest.main()
