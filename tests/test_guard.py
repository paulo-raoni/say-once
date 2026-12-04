"""The guard in-process: what it refuses and what it lets through."""

import os
import shutil
import tempfile
import unittest

import support
from support import UUID

from say_once import guard
from say_once.main import Ctx


class GuardCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-guard-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def pre(self, tool, tool_input):
        ans = guard.on_PreToolUse({"tool_name": tool, "tool_input": tool_input}, self.ctx)
        return (ans or {}).get("deny")

    def bash(self, command):
        return self.pre("Bash", {"command": command})


class Phrasings(GuardCase):
    def test_phrasings_into_claude_md(self):
        for name, text, needle in support.phrasing_cases():
            with self.subTest(case=name):
                for tool, ti in (
                        ("Write", {"file_path": "CLAUDE.md", "content": text}),
                        ("Edit", {"file_path": ".claude/rules/a.md", "old_string": "x",
                                  "new_string": text})):
                    reason = self.pre(tool, ti)
                    self.assertIn("secret", reason or "")
                    self.assertNotIn(needle, reason)


if __name__ == "__main__":
    unittest.main()
