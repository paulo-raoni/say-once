"""S8 lane "permissions": the skill pre-approves only the routine subcommands, and the three slash
commands pre-approve only their own say-once subcommand.

The files are read as text, because `claude plugin validate` does not check rule syntax.
"""

import os
import re
import unittest

from support import SOLUTION

SKILL = os.path.join(SOLUTION, "skills", "say-once", "SKILL.md")
COMMANDS = os.path.join(SOLUTION, "commands")
ROUTINE = ("add", "list", "why", "strike", "check", "tidy", "block")
FULL = '"${CLAUDE_PLUGIN_ROOT}/bin/say-once"'


def frontmatter(path):
    with open(path, encoding="utf-8") as f:
        text = f.read()
    m = re.match(r"---\n(.*?)\n---\n", text, re.S)
    assert m, "no frontmatter in %s" % path
    return m.group(1)


def allowed(path):
    """The allowed-tools items: a YAML list, or one line split on whitespace outside parentheses."""
    lines = frontmatter(path).split("\n")
    for i, line in enumerate(lines):
        if line.startswith("allowed-tools:"):
            rest = line[len("allowed-tools:"):].strip()
            if rest:
                return re.findall(r"(?:[^\s(]|\([^)]*\))+", rest)
            items = []
            for follow in lines[i + 1:]:
                if not follow.startswith("  - ") and not follow.startswith("- "):
                    break
                items.append(follow.split("- ", 1)[1].strip())
            return items
    return []


class SkillGrant(unittest.TestCase):
    def test_exactly_the_seven_routine_subcommands(self):
        self.assertEqual(allowed(SKILL), ["Bash(%s %s *)" % (FULL, s) for s in ROUTINE])

    def test_never_unblock_forget_or_supersede(self):
        text = " ".join(allowed(SKILL))
        for sub in ("unblock", "forget", "supersede", "status"):
            self.assertNotIn(sub, text)


class CommandGrants(unittest.TestCase):
    def rule(self, sub):
        return "Bash(%s %s *)" % (FULL, sub)

    def test_forget(self):
        self.assertEqual(allowed(os.path.join(COMMANDS, "forget.md")),
                         [self.rule("forget"), self.rule("list")])

    def test_unblock(self):
        self.assertEqual(allowed(os.path.join(COMMANDS, "unblock.md")),
                         [self.rule("unblock"), self.rule("list")])

    def test_rules(self):
        self.assertEqual(allowed(os.path.join(COMMANDS, "rules.md")), [self.rule("list")])


class ModelInvocation(unittest.TestCase):
    """forget and unblock are for the person to type; Claude must not reach them via the Skill tool."""

    def has_flag(self, name):
        return "disable-model-invocation: true" in frontmatter(os.path.join(COMMANDS, name)).split("\n")

    def test_forget_and_unblock_are_person_only(self):
        self.assertTrue(self.has_flag("forget.md"))
        self.assertTrue(self.has_flag("unblock.md"))

    def test_rules_stays_model_invocable(self):
        self.assertFalse(self.has_flag("rules.md"))


class NoBlanketBash(unittest.TestCase):
    def test_no_bare_bash_or_wildcard_grant_under_solution(self):
        seen = 0
        for folder, _, names in os.walk(SOLUTION):
            for name in names:
                if not name.endswith(".md"):
                    continue
                path = os.path.join(folder, name)
                with open(path, encoding="utf-8") as f:
                    if not f.read().startswith("---\n"):
                        continue
                seen += 1
                for item in allowed(path):
                    self.assertNotIn(item, ("Bash", "Bash(*)", "Edit", "Write"), path)
                    self.assertFalse(re.match(r"^Bash\(\*", item), path)
        self.assertGreaterEqual(seen, 4)


if __name__ == "__main__":
    unittest.main()
