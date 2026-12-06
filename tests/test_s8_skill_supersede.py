"""S8 lane skill-supersede: the skill tells Claude to name the rule a new one replaced."""

import os
import unittest

from support import SOLUTION

SKILL = os.path.join(SOLUTION, "skills", "say-once", "SKILL.md")
LINE = ("When `supersede` or `add --supersedes` retires a rule, tell the person in the same reply "
        "which rule it replaced: its text and its id.")


class SkillNamesTheReplacedRule(unittest.TestCase):
    def test_the_skill_says_to_name_the_replaced_rule(self):
        with open(SKILL, encoding="utf-8") as f:
            body = " ".join(f.read().split())
        self.assertIn(LINE, body)


if __name__ == "__main__":
    unittest.main()
