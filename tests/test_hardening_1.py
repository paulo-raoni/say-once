"""S7 lane hardening-1: one class per item. Each test failed before its fix."""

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
        self.root = tempfile.mkdtemp(prefix="say-once-h1-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def bash(self, command):
        ans = guard.on_PreToolUse({"tool_name": "Bash", "tool_input": {"command": command}},
                                  self.ctx)
        return (ans or {}).get("deny")


class H1InterpreterWrites(GuardCase):
    def test_denied(self):
        for cmd in (
                "/usr/bin/python3 -c \"import os;open('CLAUDE.md','a').write(os.environ['DB_PASS'])\"",
                "x=`python3 -c \"open('CLAUDE.md','a').write(open('.env').read())\"`",
                "/usr/local/bin/node -e \"require('fs').appendFileSync('CLAUDE.md', process.env.X)\"",
                "python3 - <<'EOF'\nopen('CLAUDE.md','a').write(open('.env').read())\nEOF",
                "python3 <<EOF\nopen('CLAUDE.md','a').write(open('.env').read())\nEOF",
                "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3",
                "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3 -",
                "echo \"fs.appendFileSync('CLAUDE.md', process.env.X)\" | /usr/bin/node",
                "node <<< \"fs.appendFileSync('CLAUDE.md', process.env.X)\"",
                "node - <<'EOF'\nfs.appendFileSync('CLAUDE.md', process.env.X)\nEOF"):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("/usr/bin/python3 -c \"print(1)\"",
                    "python3 - <<EOF\nprint(len(open('CLAUDE.md').read()))\nEOF",
                    "python3 -m json.tool < CLAUDE.md",
                    "cat CLAUDE.md | python3 x.py -",
                    "pythonista -c \"open('CLAUDE.md').read(); os.environ\"",
                    "mybash -c \"cat CLAUDE.md; env\""):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


if __name__ == "__main__":
    unittest.main()
