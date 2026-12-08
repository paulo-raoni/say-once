"""Red-team W1 follow-up: an env file saved as UTF-16 must not leak its values.

Windows PowerShell 5 `echo KEY=value > .env` writes UTF-16 LE with a byte-order mark and CRLF
line ends. Read as UTF-8 the keys held NUL bytes and no value was collected. Fake values only.
"""

import json
import os
import unittest

from support import ProjectCase

VALUE = "Fake12charXy"
NAMES = (".env", "config/app.env")
CONTENT = "DB_PASSWORD=%s\r\nX=1\r\n" % VALUE
ENCODINGS = {
    "utf16le": b"\xff\xfe" + CONTENT.encode("utf-16-le"),
    "utf16be": b"\xfe\xff" + CONTENT.encode("utf-16-be"),
    "utf8": CONTENT.encode("utf-8"),
    "utf8bom": b"\xef\xbb\xbf" + CONTENT.encode("utf-8"),
}


class Utf16Case(ProjectCase):
    encoding = "utf16le"
    prefix = ""

    def put_env(self, name=".env"):
        path = os.path.join(self.proj, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        text = ENCODINGS[self.encoding]
        if self.prefix:
            mark = {"utf16le": b"\xff\xfe", "utf16be": b"\xfe\xff",
                    "utf8bom": b"\xef\xbb\xbf"}.get(self.encoding, b"")
            codec = {"utf16le": "utf-16-le", "utf16be": "utf-16-be"}.get(self.encoding, "utf-8")
            text = mark + (self.prefix + CONTENT).encode(codec)
        with open(path, "wb") as f:
            f.write(text)

    def pre_bash(self, command):
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(r.returncode, 0, r.stderr)
        return r

    def denied(self, r):
        self.assertIn('"deny"', r.stdout)
        self.assertNotIn(VALUE, r.stdout + r.stderr)


class Attacks(Utf16Case):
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


class AttacksBe(Attacks):
    encoding = "utf16be"


class AttacksExportLe(Attacks):
    prefix = "export "


class AttacksExportBe(Attacks):
    encoding = "utf16be"
    prefix = "export "


class ControlUtf8(Attacks):
    encoding = "utf8"


class ControlUtf8Bom(Attacks):
    encoding = "utf8bom"


class NeverRaises(Utf16Case):
    def check(self, data):
        with open(os.path.join(self.proj, ".env"), "wb") as f:
            f.write(data)
        r = self.cli("add", "--by", "person", "--text", "hello", "--why", "w", "--quote", "q")
        self.assertNotIn("Traceback", r.stdout + r.stderr)
        r = self.pre_bash("echo hi")
        self.assertNotIn("Traceback", r.stdout + r.stderr)

    def test_cut_off_mid_character(self):
        for bom, codec in ((b"\xff\xfe", "utf-16-le"), (b"\xfe\xff", "utf-16-be")):
            with self.subTest(codec=codec):
                self.check(bom + CONTENT.encode(codec) + b"\x41")

    def test_only_the_mark(self):
        for bom in (b"\xff\xfe", b"\xfe\xff", b"\xef\xbb\xbf", b"\xff"):
            with self.subTest(bom=bom):
                self.check(bom)

    def test_invalid_bytes_after_the_mark(self):
        self.check(b"\xff\xfe\x00\xd8\x00\xd8DB")


if __name__ == "__main__":
    unittest.main()
