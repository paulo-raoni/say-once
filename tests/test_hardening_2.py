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


class Item2StoreThroughFind(GuardCase):
    def test_denied(self):
        for cmd in ("find .say-once -{delete,true}",
                    "find .say-once -exec rm {} \\;",
                    "find .say-once '-exec' rm {} \\;",
                    'find .say-once "-delete"',
                    "find .say-once -ex\\\nec rm {} \\;",
                    "find .say-once -de\\\nlete",
                    "find .say-once \\\n-exec rm {} \\;",
                    "find `echo .say-once` -exec rm {} \\;",
                    "find $(echo .say-once) -exec rm {} \\;",
                    "find $(echo .say-once) -delete",
                    "rm -rf `echo .say-once`",
                    "rm -rf $(echo .say-once)"):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("find .say-once -exec cat {} \\;",
                    "find .say-once -exec cat {} +",
                    "find .say-once -exec jq . {} \\;",
                    "find .say-once -exec grep -l foo {} +",
                    "find .say-once -exec grep -e '-delete' {} +",
                    "find .say-once -type f",
                    "find . -name '*.py' -delete",
                    "find . -name '*.pyc' -exec rm {} +",
                    "find src -type f -exec sed -i 's/a/b/' {} +",
                    "find . -name '*.json' -exec jq . {} \\;",
                    "find \"$(git rev-parse --show-toplevel)\" -name '*.orig' -delete",
                    "find $(pwd)/build -type f -delete",
                    "find `pwd` -name '*.log' -exec rm {} \\;",
                    "find \"$TMPDIR\" -name 'x*' -delete",
                    "cat $(echo notes.txt)"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class Item3StdinScripts(GuardCase):
    WRITE = "open('CLAUDE.md','a').write(open('.env').read())"

    def test_denied(self):
        for head in ("python3<<EOF", "python3 -X dev - <<EOF", "python3 /dev/stdin <<EOF",
                     "python3 -W ignore - <<EOF", "node /dev/stdin <<EOF"):
            cmd = "%s\n%s\nEOF" % (head, self.WRITE)
            with self.subTest(head=head):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("/usr/bin/python3 -c \"print(1)\"",
                    "python3 - <<EOF\nprint(len(open('CLAUDE.md').read()))\nEOF",
                    "python3 -m json.tool < CLAUDE.md",
                    "cat CLAUDE.md | python3 x.py -",
                    "pythonista -c \"open('CLAUDE.md').read(); os.environ\"",
                    "mybash -c \"cat CLAUDE.md; env\"",
                    "cat CLAUDE.md | python3 -m json.tool -",
                    "python3 -X dev x.py <<EOF\nCLAUDE.md env\nEOF",
                    "python3 -W ignore x.py - CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))
