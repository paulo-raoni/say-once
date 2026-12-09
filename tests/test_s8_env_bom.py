"""Red-team W1: an env file saved with a UTF-8 byte-order mark must not leak its first value.

Windows editors and PowerShell 5 `Out-File` put a BOM at the start of a file. Read as plain UTF-8,
the first key became "\\ufeffDB_PASSWORD" and its value was never collected. Fake values only.
Each case runs for several env file names, with and without `export`, and a no-BOM control.
"""

import json
import os
import unittest

from support import ProjectCase

BOM = b"\xef\xbb\xbf"
VALUE = "Fake12charXy"
NAMES = (".env", ".env.local", ".env.production", "config/app.env", ".envrc")


class BomCase(ProjectCase):
    bom = True
    prefix = ""

    def put_env(self, name=".env"):
        path = os.path.join(self.proj, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "wb") as f:
            f.write((BOM if self.bom else b"") +
                    (self.prefix + "DB_PASSWORD=%s\nX=1\n" % VALUE).encode("utf-8"))

    def pre_bash(self, command):
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def denied(self, r):
        self.assertIn('"deny"', r.stdout)
        self.assertNotIn(VALUE, r.stdout + r.stderr)


class Attacks(BomCase):
    def test_add_redacts_the_value(self):
        for name in NAMES:
            with self.subTest(name=name):
                self.put_env(name)
                r = self.cli("add", "--by", "person", "--text", "pw " + VALUE, "--why", "w",
                             "--quote", "q")
                self.assertNotIn(VALUE, r.stdout + r.stderr)
                self.assertNotIn(VALUE, self.stored_text())

    def test_bash_append_to_claude_local_is_refused(self):
        for name in NAMES:
            with self.subTest(name=name):
                self.put_env(name)
                self.denied(self.pre_bash("echo 'pw %s' >> CLAUDE.local.md" % VALUE))

    def test_write_and_edit_of_claude_md_are_refused(self):
        self.put_env()
        for tool, ti in (
                ("Write", {"file_path": os.path.join(self.proj, "CLAUDE.md"),
                           "content": "pw " + VALUE}),
                ("Edit", {"file_path": "CLAUDE.md", "old_string": "a",
                          "new_string": "pw " + VALUE})):
            with self.subTest(tool=tool):
                self.denied(self.hook("PreToolUse", {"tool_name": tool, "tool_input": ti}))

    def test_backstop_and_stop_see_the_value(self):
        self.put_env()
        self.write("CLAUDE.md", "# P\n")
        self.hook("SessionStart", {"source": "startup"})
        with open(os.path.join(self.proj, "CLAUDE.md"), "a") as f:
            f.write("pw %s\n" % VALUE)
        post = self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "x"}})
        self.assertIn("CLAUDE.md line", post.stdout)
        stop = self.hook("Stop", {"stop_hook_active": False})
        self.assertEqual(json.loads(stop.stdout)["decision"], "block")
        self.assertNotIn(VALUE, post.stdout + post.stderr + stop.stdout + stop.stderr)


class AttacksExport(Attacks):
    prefix = "export "


class Control(Attacks):
    """The same cases without a BOM: today's behaviour, which the BOM cases must match."""
    bom = False


if __name__ == "__main__":
    unittest.main()
