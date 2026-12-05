"""S7 lane hardening-2: one class per item. Each test failed before its fix."""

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
        self.root = tempfile.mkdtemp(prefix="say-once-h2-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def bash(self, command):
        ans = guard.on_PreToolUse({"tool_name": "Bash", "tool_input": {"command": command}},
                                  self.ctx)
        return (ans or {}).get("deny")


class Item1BracketClasses(GuardCase):
    def test_classes_are_refused_where_env_is(self):
        self.assertTrue(self.bash("cat .env >> CLAUDE.md"))
        for form in (".[ef]nv", ".[!x]nv", ".[^x]nv", ".[[:alpha:]]nv", ".[]e]nv", ".[a-z]nv"):
            with self.subTest(form=form):
                self.assertTrue(self.bash("cat %s >> CLAUDE.md" % form))

    def test_controls_allowed(self):
        for cmd in ("cat docs/[a-z]*.md >> CLAUDE.md",
                    "cat .*v >> CLAUDE.md", "cat .*[v] >> CLAUDE.md",
                    "echo '- [ ] todo, see [x]' >> CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))
