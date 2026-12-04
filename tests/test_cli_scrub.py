"""fix1: CLI output that holds stored rule content is scrubbed on the way out.

A rule file hand-edited after SessionStart can hold a secret the store never saw; add, list,
block, forget and supersede must not print it.
"""

import json
import os
import unittest

from support import ProjectCase, gh_token


class HandEditedRuleOutput(ProjectCase):
    def setUp(self):
        super().setUp()
        self.env_value = "Plum" + "Harbor" + "93q"
        self.token = gh_token()
        self.write(".env", "DB_PASSWORD=%s\n" % self.env_value)
        self.scoped = self.add("Every handler validates input", "--path", "api/**")
        self.global_ = self.add("Use tabs for indentation")
        dirty = "connect with %s and %s" % (self.env_value, self.token)
        self.hand_edit(self.scoped, text=dirty, keywords=["kw-" + self.token])
        self.hand_edit(self.global_, text=dirty)

    def hand_edit(self, rule_id, text, keywords=None):
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["text"] = text
        if keywords is not None:
            rec["scope"]["keywords"] = keywords
        with open(path, "w") as f:
            json.dump(rec, f)
        self.read_rule(rule_id)  # still valid JSON

    def assertClean(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        for needle in (self.env_value, self.token):
            self.assertNotIn(needle, r.stdout, "found on stdout")
            self.assertNotIn(needle, r.stderr, "found on stderr")

    def test_add_overlap_list(self):
        r = self.cli("add", "--text", "Handlers log every request", "--quote", "q", "--by",
                     "person", "--path", "api/**")
        self.assertClean(r)
        self.assertIn("overlapping scope", r.stdout)
        self.assertIn(self.scoped, r.stdout)
        self.assertIn("connect with [secret] and [secret]", r.stdout)

    def test_add_global_block_report(self):
        r = self.cli("add", "--text", "Write commit messages in English", "--quote", "q",
                     "--by", "person")
        self.assertClean(r)
        self.assertIn(self.global_, r.stdout)
        self.assertIn("connect with [secret] and [secret]", r.stdout)

    def test_list(self):
        r = self.cli("list")
        self.assertClean(r)
        self.assertIn(self.scoped, r.stdout)
        self.assertIn("    scope ", r.stdout)
        self.assertIn("keywords: kw-[secret]", r.stdout)

    def test_block(self):
        r = self.cli("block")
        self.assertClean(r)
        self.assertIn("connect with [secret] and [secret]", r.stdout)

    def test_forget(self):
        other = self.add("Use pnpm, not npm")
        r = self.cli("forget", other)
        self.assertClean(r)
        self.assertIn("connect with [secret] and [secret]", r.stdout)

    def test_supersede(self):
        old = self.add("Use pnpm, not npm")
        new = self.add("Use pnpm 9, not npm")
        r = self.cli("supersede", old, "--by", new)
        self.assertClean(r)
        self.assertIn("superseded %s by %s" % (old, new), r.stdout)
        self.assertIn("connect with [secret] and [secret]", r.stdout)


if __name__ == "__main__":
    unittest.main()
