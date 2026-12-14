"""Gap 4: say-once keeps its own managed block in the project's CLAUDE.md in step with the
unscoped rules, so the file shows the current rules even if Claude applies nothing. The block is
replaced in place between its markers, never added twice, and nothing outside it changes."""

import json
import os
import stat
import unittest

from support import ProjectCase, sync_on

from say_once import store as store_mod

HAND = "# Project\n\nHand-written line one.\n\n## Notes\nKeep this.\n"


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class Block(ProjectCase):
    def setUp(self):
        super(Block, self).setUp()
        sync_on(self)

    def claude_md(self):
        path = os.path.join(self.proj, "CLAUDE.md")
        if not os.path.exists(path):
            return None
        with open(path, encoding="utf-8") as f:
            return f.read()

    def save(self, text, *extra):
        r = self.cli("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person", *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def test_add_writes_the_block_and_keeps_hand_lines(self):
        self.write("CLAUDE.md", HAND)
        rid, out = self.save("Use pnpm for installs")
        text = self.claude_md()
        self.assertTrue(text.startswith(HAND.rstrip("\n")))
        self.assertEqual(text.count(store_mod.BLOCK_START), 1)
        self.assertIn("- Use pnpm for installs (why: w;", text)
        self.assertIn("say-once wrote", out)
        self.assertNotIn("Append this block", out)

    def test_creates_claude_md_when_missing(self):
        self.save("Use pnpm for installs")
        self.assertIn("- Use pnpm for installs (why: w;", self.claude_md())
        mode = stat.S_IMODE(os.stat(os.path.join(self.proj, "CLAUDE.md")).st_mode)
        self.assertTrue(mode & stat.S_IROTH, oct(mode))

    def test_replace_in_place_never_duplicates(self):
        self.write("CLAUDE.md", HAND)
        old, _ = self.save("Use npm for installs")
        self.save("Run the tests with make test")
        self.save("Use pnpm, not npm, for installs", "--supersedes", old)
        text = self.claude_md()
        self.assertEqual(text.count(store_mod.BLOCK_START), 1)
        self.assertEqual(text.count(store_mod.BLOCK_END), 1)
        self.assertNotIn("Use npm for installs", text)
        self.assertEqual(text.count("Run the tests with make test"), 1)
        self.assertEqual(text.count("Use pnpm, not npm, for installs"), 1)
        self.assertIn("Hand-written line one.", text)

    def test_forget_removes_the_line(self):
        rid, _ = self.save("Use pnpm for installs")
        self.assertEqual(self.cli("forget", rid).returncode, 0)
        self.assertNotIn("Use pnpm for installs", self.claude_md())

    def test_two_blocks_on_disk_become_one(self):
        rid, _ = self.save("Use pnpm for installs")
        block = self.claude_md()
        self.write("CLAUDE.md", HAND + "\n" + block + "\nmiddle\n" + block)
        self.save("Run the tests with make test")
        text = self.claude_md()
        self.assertEqual(text.count(store_mod.BLOCK_START), 1)
        self.assertIn("middle", text)

    def test_scoped_rule_does_not_create_claude_md(self):
        self.save("API uses snake_case", "--path", "api/**")
        self.assertIsNone(self.claude_md())

    def test_session_start_syncs_when_claude_did_nothing(self):
        self.write("CLAUDE.md", HAND)
        store = store_mod.Store(self.proj)
        store.add({"text": "Use pnpm for installs", "source": {"session_id": "unknown",
                                                               "quote": "q"}})
        self.assertNotIn(store_mod.BLOCK_START, self.claude_md())
        ctx = context(self.hook("SessionStart", {"source": "startup"}))
        self.assertIn("- Use pnpm for installs", self.claude_md())
        # The session may have read CLAUDE.md before the hook wrote it: the rule is told once.
        self.assertIn("Use pnpm for installs", ctx)

    def test_opt_out(self):
        self.write("CLAUDE.md", HAND)
        r = self.cli("add", "--text", "Use pnpm for installs", "--why", "w", "--quote", "q",
                     "--by", "person", SAY_ONCE_CLAUDE_MD="off")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.claude_md(), HAND)
        self.assertIn("Append this block", r.stdout)

    @unittest.skipIf(os.name == "nt", "symlinks need a privilege on Windows")
    def test_never_writes_through_a_link(self):
        target = os.path.join(self.tmp, "elsewhere.md")
        with open(target, "w") as f:
            f.write("outside\n")
        os.symlink(target, os.path.join(self.proj, "CLAUDE.md"))
        self.save("Use pnpm for installs")
        with open(target) as f:
            self.assertEqual(f.read(), "outside\n")

    def test_no_secret_reaches_claude_md(self):
        value = "Plum" + "Tree" + "42xQ"
        self.write(".env", "DB_PASSWORD=%s\n" % value)
        self.save("The db password is %s, keep it out of logs" % value)
        self.assertNotIn(value, self.claude_md())


if __name__ == "__main__":
    unittest.main()
