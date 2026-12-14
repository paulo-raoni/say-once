"""Review finding 4: a malformed or ambiguous say-once block in CLAUDE.md is never written to.

With the end marker deleted and a section of the person's below it, the second `add` duplicated the
block and the third deleted that section; markers quoted inline in backticks got the block injected
mid-sentence. Markers count only on a line of their own (outside a fenced code block); on any
unmatched or nested marker the file is left byte for byte and the person is told how to repair it.
Runs with the options as shipped.
"""

import json
import os
import unittest

from support import ProjectCase, hard_on, sync_on

from say_once import store as store_mod

S, E = store_mod.BLOCK_START, store_mod.BLOCK_END
OLD = S + "\n## Agreed rules (say-once)\n\n- Use npm for installs. (why: x; the person, 2026-01-01)\n"
MINE = "\n## My notes\nKeep this section, it is mine.\n"


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class Markers(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def raw(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), "rb") as f:
            return f.read()

    def put(self, text):
        with open(os.path.join(self.proj, "CLAUDE.md"), "wb") as f:
            f.write(text.encode("utf-8"))
        return self.raw()

    def save(self, text):
        r = self.cli("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def assertRefused(self, before, out):
        self.assertEqual(self.raw(), before)
        self.assertIn("did not write CLAUDE.md", out)
        self.assertIn("on a line of its own", out)

    def test_deleted_end_marker_three_adds_leave_the_file_alone(self):
        before = self.put("# P\n\n" + OLD + MINE)
        for text in ("Use pnpm for installs", "Run the tests with make test",
                     "Keep the changelog current"):
            with self.subTest(text=text):
                self.assertRefused(before, self.save(text))
        self.assertEqual(len(self.rule_files()), 3)  # the rules are saved, only the file is left

    def test_stray_end_marker(self):
        before = self.put("# P\n\nIntro.\n" + E + "\n" + MINE)
        self.assertRefused(before, self.save("Use pnpm for installs"))

    def test_nested_start_markers(self):
        before = self.put("# P\n\n" + S + "\n" + OLD + E + "\n" + MINE)
        self.assertRefused(before, self.save("Use pnpm for installs"))

    def test_crlf_file_left_byte_identical(self):
        before = self.put(("# P\n\n" + OLD + MINE).replace("\n", "\r\n"))
        self.assertRefused(before, self.save("Use pnpm for installs"))

    def test_session_start_tells_how_to_repair(self):
        before = self.put("# P\n\n" + OLD + MINE)
        store_mod.Store(self.proj).add({"text": "Use pnpm for installs",
                                        "source": {"session_id": "unknown", "quote": "q"}})
        ctx = context(self.hook("SessionStart", {"source": "startup"}))
        self.assertEqual(self.raw(), before)
        self.assertIn("did not write CLAUDE.md", ctx)
        self.assertIn("Use pnpm for installs", ctx)  # the rule still reaches the session

    def test_block_command_tells_how_to_repair(self):
        before = self.put("# P\n\n" + OLD + MINE)
        r = self.cli("block")
        self.assertRefused(before, r.stdout)

    def test_inline_markers_are_text_not_a_block(self):
        line = "The say-once block sits between `%s` and `%s`; do not edit it.\n" % (S, E)
        self.put("# P\n\n" + line + MINE)
        self.save("Use pnpm for installs")
        text = self.raw().decode("utf-8")
        self.assertTrue(text.startswith("# P\n\n" + line + MINE))
        self.assertEqual(text.count("\n" + S + "\n"), 1)
        self.assertIn("- Use pnpm for installs", text.split(line, 1)[1])
        # A second add replaces the real block, never the quoted markers.
        self.save("Run the tests with make test")
        text = self.raw().decode("utf-8")
        self.assertIn(line, text)
        self.assertEqual(text.count("\n" + S + "\n"), 1)

    def test_fenced_example_is_text_not_a_block(self):
        fence = "```\n" + S + "\n(example)\n" + E + "\n```\n"
        self.put("# P\n\n" + fence + MINE)
        self.save("Use pnpm for installs")
        text = self.raw().decode("utf-8")
        self.assertIn(fence, text)
        self.assertIn("(example)", text)
        self.assertIn("- Use pnpm for installs", text)

    def test_crlf_kept_on_a_good_block(self):
        self.put(("# P\n\n" + OLD + E + "\n" + MINE).replace("\n", "\r\n"))
        self.save("Use pnpm for installs")
        raw = self.raw()
        self.assertNotIn(b"Use npm for installs", raw)
        self.assertIn(b"- Use pnpm for installs", raw)
        self.assertEqual(raw.count(b"\n"), raw.count(b"\r\n"))
        self.assertIn(MINE.replace("\n", "\r\n").encode(), raw)


if __name__ == "__main__":
    unittest.main()
