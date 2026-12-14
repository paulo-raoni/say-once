"""Second review: code fences and indented markers in CLAUDE.md (ADR 0024, amended by ADR 0026).

An unclosed code fence (`# P`, a line with three backticks and `bash`, `npm test`, never closed)
hid the say-once block written after it, so every SessionStart appended one more block. A fenced
example of the block inside a four-backtick fence was taken as the real block, because a line of
three backticks closed the outer fence. A marker indented by four spaces is an indented code block,
not a marker. On any such doubt say-once refuses to write and leaves the file byte for byte.
Runs with the options as shipped.
"""

import os
import unittest

from support import ProjectCase, hard_on, sync_on

from say_once import store as store_mod

S, E = store_mod.BLOCK_START, store_mod.BLOCK_END
FENCE = "```"
UNCLOSED = "# P\n\n" + FENCE + "bash\nnpm test\n"
EXAMPLE = (S + "\n## Agreed rules (say-once)\n\n- An example line. (why: x; the person, 2026-01-01)\n"
           + E + "\n")


class Fences(ProjectCase):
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

    def test_unclosed_fence_is_never_written_and_never_grows(self):
        before = self.put(UNCLOSED)
        out = self.save("Use pnpm for installs")
        self.assertEqual(self.raw(), before)
        self.assertIn("did not write CLAUDE.md", out)
        self.assertIn("code fence", out)
        for _ in range(3):
            self.hook("SessionStart", {"source": "startup"})
            self.assertEqual(self.raw(), before)

    def test_unclosed_fence_after_a_written_block_is_left_alone(self):
        # The block was written before the person opened a fence above it and never closed it.
        self.put("# P\n")
        self.save("Use pnpm for installs")
        text = self.raw().decode("utf-8")
        before = self.put(text.replace("# P\n", "# P\n\n" + FENCE + "bash\nnpm test\n", 1))
        self.assertIn("did not write CLAUDE.md", self.save("Run the tests with make test"))
        self.assertEqual(self.raw(), before)
        for _ in range(3):
            self.hook("SessionStart", {"source": "startup"})
            self.assertEqual(self.raw(), before)
        self.assertEqual(self.raw().count(S.encode()), 1)

    def test_example_inside_a_four_backtick_fence_is_not_the_block(self):
        example = "# P\n\n````markdown\n" + FENCE + "\n" + EXAMPLE + FENCE + "\n````\n"
        self.put(example)
        self.save("Use pnpm for installs")
        text = self.raw().decode("utf-8")
        self.assertTrue(text.startswith(example), "the fenced example was changed")
        self.assertIn("An example line.", text)
        self.assertEqual(text.count(S), 2)
        self.assertIn("Use pnpm for installs", text[len(example):])
        self.save("Run the tests with make test")
        again = self.raw().decode("utf-8")
        self.assertTrue(again.startswith(example))
        self.assertEqual(again.count(S), 2)
        self.assertIn("Run the tests with make test", again[len(example):])

    def test_a_three_backtick_line_with_an_info_string_does_not_close_a_fence(self):
        example = "# P\n\n" + FENCE + "\n" + FENCE + "bash\n" + EXAMPLE + FENCE + "\n"
        self.put(example)
        self.save("Use pnpm for installs")
        text = self.raw().decode("utf-8")
        self.assertTrue(text.startswith(example))
        self.assertIn("Use pnpm for installs", text[len(example):])

    def test_markers_indented_by_four_spaces_are_text(self):
        indented = "# P\n\nAn example:\n\n" + "".join("    " + line + "\n"
                                                   for line in EXAMPLE.splitlines()) + "\n"
        self.put(indented)
        self.save("Use pnpm for installs")
        text = self.raw().decode("utf-8")
        self.assertTrue(text.startswith(indented), "the indented example was changed")
        self.assertIn("Use pnpm for installs", text[len(indented):])
        self.save("Run the tests with make test")
        self.assertEqual(self.raw().decode("utf-8").count("\n" + S + "\n"), 1)


class Spans(unittest.TestCase):
    def test_unclosed_fence_is_a_problem(self):
        spans, problem = store_mod.block_spans(UNCLOSED + "\n" + EXAMPLE)
        self.assertIn("code fence", problem or "")
        self.assertIn("line 3", problem)

    def test_closing_fence_needs_the_same_length(self):
        spans, problem = store_mod.block_spans("````\n```\n" + EXAMPLE + "```\n````\n")
        self.assertEqual((spans, problem), ([], None))

    def test_tilde_and_backtick_fences_do_not_close_each_other(self):
        spans, problem = store_mod.block_spans("~~~\n```\n" + EXAMPLE + "~~~\n")
        self.assertEqual((spans, problem), ([], None))

    def test_indented_markers(self):
        self.assertEqual(store_mod.block_spans("    " + S + "\n    " + E + "\n"), ([], None))
        spans, problem = store_mod.block_spans("   " + S + "\n" + E + "\n")
        self.assertEqual((len(spans), problem), (1, None))


if __name__ == "__main__":
    unittest.main()
