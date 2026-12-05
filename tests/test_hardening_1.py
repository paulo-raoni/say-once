"""S7 lane hardening-1: one class per item. Each test failed before its fix."""

import os
import shutil
import tempfile
import unittest

import support
from support import UUID

from say_once import guard, secrets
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


class H3PasswordEndingInDigits(unittest.TestCase):
    PW = "Xk9#mQ2v!Lp7$Rt4#Wn8zB3@2024"

    def test_password_is_redacted(self):
        for text in ("log in with password %s" % self.PW, "the value is %s here" % self.PW,
                     self.PW):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, ())
                self.assertNotIn("Xk9#mQ2v", clean)
                self.assertTrue(hits)

    def test_versions_are_not_touched(self):
        for text in ("react@18.2.0", "pnpm@9.1.0", "@scope/pkg@^2.0.0-beta.1", "node@>=18",
                     "python@3.11.6", "npm:react@^18.2.0", "pkg@npm:other@^1.2.3",
                     "${PKG}@^1.2.3", "name+tag@^1.2.3", "node:20-alpine@^1.0",
                     "@types/node@^20.11.0", "@babel/core@^7.24.0"):
            with self.subTest(text=text):
                self.assertEqual(secrets.scrub("install " + text + " first", ())[0],
                                 "install " + text + " first")


if __name__ == "__main__":
    unittest.main()
