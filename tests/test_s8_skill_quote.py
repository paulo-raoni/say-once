"""S8 lane skill-quote: the skill quotes the glob it passes to --path."""

import os
import re
import unittest

from support import SOLUTION

SKILL = os.path.join(SOLUTION, "skills", "say-once", "SKILL.md")


class SkillQuotesPathGlob(unittest.TestCase):
    def test_every_path_with_a_glob_is_followed_by_a_quote(self):
        with open(SKILL, encoding="utf-8") as f:
            body = f.read()
        found = re.findall(r"--path <", body)
        self.assertEqual(found, [], "unquoted --path glob in SKILL.md")
        self.assertGreaterEqual(len(re.findall(r"--path '<glob>'", body)), 2)


if __name__ == "__main__":
    unittest.main()
