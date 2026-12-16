"""Third review, M2: a CLAUDE.md saved with a UTF-8 byte order mark still syncs.

say-once creates CLAUDE.md with the start marker on line 1. An editor that re-saves it with a byte
order mark (PowerShell 5.1's `-Encoding UTF8` does) put U+FEFF before that marker, so the marker no
longer stood alone on its line: the file was reported as "an end marker with no start marker",
every later sync returned `malformed`, and new rules never reached CLAUDE.md. A fence on line 1
after a mark was likewise taken as no fence, and `tidy` read the block as hand-written lines. The
mark is not part of line 1; it is kept, byte for byte. Runs with the options as shipped.
"""

import os
import unittest

from support import ProjectCase, hard_on, sync_on

from say_once import store as store_mod
from say_once import tidy

S, E = store_mod.BLOCK_START, store_mod.BLOCK_END
BOM = "\ufeff"


class Spans(unittest.TestCase):
    def test_a_mark_before_the_start_marker_is_not_text(self):
        text = BOM + S + "\n- a rule\n" + E + "\n"
        spans, problem = store_mod.block_spans(text)
        self.assertIsNone(problem)
        self.assertEqual(spans, [(1, text.index(E) + len(E))])

    def test_a_fence_on_line_one_after_a_mark_is_a_fence(self):
        text = BOM + "```\n" + S + "\n" + E + "\n```\n"
        self.assertEqual(store_mod.block_spans(text), ([], None))


class TidyLines(unittest.TestCase):
    def test_the_block_after_a_mark_is_not_hand_written(self):
        block = S + "\n## Agreed rules (say-once)\n\n- Use pnpm (why: w)\n" + E + "\n"
        self.assertEqual(tidy.instruction_lines(BOM + block), [])

    def test_a_fence_after_a_mark_hides_its_code(self):
        self.assertEqual(tidy.instruction_lines(BOM + "```\nnever do x\n```\n"), [])


class Synced(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def raw(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), "rb") as f:
            return f.read()

    def save(self, text):
        r = self.cli("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout

    def test_a_file_resaved_with_a_mark_keeps_syncing(self):
        self.save("Use pnpm for installs")
        first = self.raw()
        self.assertTrue(first.startswith(S.encode()))
        with open(os.path.join(self.proj, "CLAUDE.md"), "wb") as f:
            f.write(BOM.encode("utf-8") + first)
        self.assertIsNone(store_mod.block_problem(self.proj))
        out = self.save("Run the tests with make test")
        self.assertNotIn("did not write CLAUDE.md", out)
        after = self.raw()
        self.assertTrue(after.startswith(BOM.encode("utf-8") + S.encode()), after[:40])
        text = after.decode("utf-8")
        self.assertEqual(text.count(S), 1)
        self.assertIn("Use pnpm for installs", text)
        self.assertIn("Run the tests with make test", text)
        self.hook("SessionStart", {"source": "startup"})
        self.assertEqual(self.raw(), after)


if __name__ == "__main__":
    unittest.main()
