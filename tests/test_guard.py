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


class BashIntoInstructions(GuardCase):
    """Review findings 4 and 7: the Bash guard is as strong as the Write/Edit guard."""

    KEY = "aB3dE5gH7jK9mN1pQ2rS4tU6vW8xY0z"  # 31 mixed-case characters, no shape of its own

    def test_entropy_in_heredoc(self):
        reason = self.bash("cat >> CLAUDE.md <<'EOF'\nstaging key " + self.KEY + "\nEOF")
        self.assertIn("secret", reason or "")
        self.assertNotIn(self.KEY, reason)

    def test_phrasings_in_heredoc(self):
        for name, text, needle in support.phrasing_cases():
            with self.subTest(case=name):
                reason = self.bash("cat >> CLAUDE.md <<'EOF'\n" + text + "\nEOF")
                self.assertIn("secret", reason or "")
                self.assertNotIn(needle, reason)

    def test_secret_sources_refused(self):
        for cmd in ("cat .env >> CLAUDE.md", "cat apps/api/.env.local >> CLAUDE.local.md",
                    "cp .env CLAUDE.md", "cp .envrc .claude/rules/env.md",
                    "printf '%s' \"$API_TOKEN\" >> CLAUDE.md",
                    "echo ${DB_PASSWORD} >> .claude/rules/db.md",
                    "echo \"token: $TOKEN\" | tee -a CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.assertIsNotNone(self.bash(cmd))

    def test_ordinary_commands_allowed(self):
        sha = "0123456789abcdef0123456789abcdef01234567"
        for cmd in ("git diff " + sha + " -- CLAUDE.md", "git log --oneline -- CLAUDE.md",
                    "grep -n make CLAUDE.md", "cat CLAUDE.md",
                    "echo '- use make test' >> CLAUDE.md",
                    "git show 123e4567-e89b-42d3-a456-426614174000 CLAUDE.md",
                    "cat >> CLAUDE.md <<'EOF'\nThe token is in .env as API_TOKEN.\nEOF",
                    "grep \"$PATTERN\" CLAUDE.md", "cat .env.example"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class BashIntoStore(GuardCase):
    def test_store_writers_refused(self):
        for cmd in ("cp /tmp/x.json .say-once/rules/x.json", "mv a.json ./.say-once/rules/",
                    "ln -s /tmp/x .say-once/rules/x.json", "rm -rf .say-once",
                    "rm .say-once/rules/r20261204-abcdef.json",
                    "dd if=/tmp/x of=.say-once/rules/x.json",
                    "install -m 644 x.json .say-once/rules/", "rsync -a x/ .say-once/",
                    "cd .say-once/rules && echo x > a.json", "cd ./.say-once",
                    "python3 -c \"open('.say-once/rules/a.json','w').write('x')\"",
                    "node -e \"require('fs').writeFileSync('.say-once/x','y')\"",
                    "perl -e 'open F, \">.say-once/x\"'", "sudo cp x .say-once/rules/"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)

    def test_store_readers_allowed(self):
        for cmd in ("cat .say-once/rules/x.json", "ls .say-once", "git add .say-once",
                    "say-once add --text 'see .say-once/' --quote q --by person",
                    "python3 -m json.tool < x.json", "cp a b", "rm -rf build"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


if __name__ == "__main__":
    unittest.main()
