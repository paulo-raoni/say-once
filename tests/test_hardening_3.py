"""S7 lane hardening-3. Item 1: a block with a redacted reason matches the store. Each test
failed before its fix, except the two marked as passing on main."""

import json
import os
import sys
import unittest

import support
from support import ProjectCase

from test_hooks import context

API_RULE = ("Never print the API key in logs", "CI injects it into every job")
PASSWORD_RULE = ("Keep the password out of the repo, use vault", "Audit found one last year")
MARK = "<!-- say-once:start -->"


class BlockCase(ProjectCase):
    def add_rule(self, text, why):
        r = self.cli("add", "--text", text, "--why", why, "--quote", "from the person",
                     "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    def printed_block(self):
        out = self.cli("block").stdout
        return out[out.index(MARK):]

    def apply_block(self):
        block = self.printed_block()
        self.write("CLAUDE.md", "# P\n\n" + block)
        return block

    def start(self):
        return context(self.hook("SessionStart", {"source": "startup"}))


class Item1RedactedReason(BlockCase):
    def test_api_key_rule_matches_after_apply(self):
        rule_id = self.add_rule(*API_RULE)
        self.assertIn("(why: [secret]", self.printed_block())  # the scenario runs
        self.apply_block()
        self.assertIn("already holds", self.cli("block").stdout)
        ctx = self.start()
        self.assertNotIn("Never print the API key", ctx)
        self.assertNotIn("differs from the store", ctx)
        self.assertNotIn(rule_id, ctx)

    def test_password_rule_matches_after_apply(self):
        self.add_rule(*PASSWORD_RULE)
        self.assertIn("[secret]", self.printed_block())
        self.apply_block()
        self.assertIn("already holds", self.cli("block").stdout)
        ctx = self.start()
        self.assertNotIn("Keep the password out", ctx)
        self.assertNotIn("differs from the store", ctx)

    def test_both_rules_and_a_later_add(self):
        self.add_rule(*API_RULE)
        self.add_rule(*PASSWORD_RULE)
        self.apply_block()
        self.assertIn("already holds", self.cli("block").stdout)
        self.add_rule("Run the tests with make test", "the npm script is broken")
        self.assertIn("Replace the say-once block", self.cli("block").stdout)

    def test_forget_a_rule_left_out_of_the_block_prints_the_report(self):
        rule_id = self.add_rule(*API_RULE)
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["said_at"] = "2020-01-01T00:00:00Z"
        with open(path, "w") as f:
            json.dump(rec, f)
        self.assertIn("(why: [secret]", self.printed_block())
        self.apply_block()
        for i in range(25):
            self.add_rule("Rule number %02d is about layout" % i, "the person asked")
        self.assertIn("Not in CLAUDE.md", self.cli("block").stdout)
        self.assertIn(rule_id, self.cli("block").stdout)
        out = self.cli("forget", rule_id).stdout
        self.assertIn("retired", out)
        self.assertIn(MARK, out)

    def test_hand_edited_reason_still_differs(self):
        """Passes on main by design: a hand edit cannot hide behind [secret]."""
        rule_id = self.add_rule(*API_RULE)
        self.apply_block()
        block = self.printed_block()
        self.write("CLAUDE.md", "# P\n\n" + block.replace("(why: [secret] injects",
                                                            "(why: [secret] reads"))
        self.assertIn("Replace the say-once block", self.cli("block").stdout)
        self.assertIn(rule_id, self.start())
        self.write("CLAUDE.md", "# P\n\n" + block.replace("in logs", "in [secret]"))
        self.assertIn("Replace the say-once block", self.cli("block").stdout)


class Item1ScrubAlone(unittest.TestCase):
    """The line scrubbed alone equals its line inside the printed block (the two task rules)."""

    def test_line_alone_equals_line_in_block(self):
        import tempfile
        from say_once import store
        root = tempfile.mkdtemp(prefix="say-once-h3-")
        try:
            rules = []
            for n, (text, why) in enumerate((API_RULE, PASSWORD_RULE)):
                rules.append({"text": text, "why": why, "said_by": "person",
                              "said_by_name": "", "said_at": "2026-12-0%dT10:00:00Z" % (n + 1),
                              "status": "active", "scope": {"global": True}, "id": "r%d" % n})
            lines = [store.rule_line(r) for r in rules]
            block = store.printed_block(root, rules)
            for line in lines:
                alone = store.printed(line, root)
                self.assertIn("[secret]", alone)
                self.assertNotEqual(alone, line)
                self.assertIn(alone, block.splitlines())
        finally:
            import shutil
            shutil.rmtree(root, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
