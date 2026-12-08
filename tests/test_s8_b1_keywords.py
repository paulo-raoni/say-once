"""Item 9: keyword-only rules come back as short lines at session start (B1)."""

import json
import unittest

from support import ProjectCase

HEAD = "Rules that apply when these topics come up"


def start(case, source="startup"):
    r = case.hook("SessionStart", {"source": source})
    case.assertEqual(r.returncode, 0, r.stderr)
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout.strip() else ""


class KeywordRules(ProjectCase):
    def test_keyword_rule_is_listed(self):
        self.add("Store every timestamp in UTC.", "--keyword", "timestamp", "--keyword", "created_at")
        ctx = start(self)
        self.assertIn(HEAD, ctx)
        self.assertIn("- Store every timestamp in UTC; keywords: timestamp, created_at", ctx)

    def test_listed_after_compaction_too(self):
        self.add("Store every timestamp in UTC", "--keyword", "timestamp")
        self.assertIn("Store every timestamp in UTC; keywords: timestamp", start(self, "compact"))

    def test_path_and_command_rules_stay_out(self):
        self.add("API uses snake_case", "--path", "api/**")
        self.add("Use pnpm here", "--command", "npm")
        self.add("Path and word rule", "--path", "web/**", "--keyword", "pathword")
        ctx = start(self)
        for word in ("snake_case", "pnpm", "Path and word rule", HEAD):
            self.assertNotIn(word, ctx)

    def test_unscoped_rule_is_not_in_the_topic_list(self):
        self.add("Run the tests with make test")
        self.assertNotIn(HEAD, start(self))

    def test_ended_rule_is_not_listed(self):
        rule_id = self.add("Store every timestamp in UTC", "--keyword", "timestamp")
        self.assertEqual(self.cli("forget", rule_id).returncode, 0)
        self.assertNotIn(HEAD, start(self))

    def test_cap_newest_first_and_more_line(self):
        for i in range(12):
            self.add("Keyword rule number %02d" % i, "--keyword", "word%02d" % i)
        for path in self.rule_files():  # distinct times: the order is by said_at
            with open(path) as f:
                rec = json.load(f)
            rec["said_at"] = "2026-12-08T10:%s:00Z" % rec["text"][-2:]
            with open(path, "w") as f:
                json.dump(rec, f)
        ctx = start(self)
        self.assertEqual(ctx.count("; keywords: "), 10)
        self.assertIn("and 2 more: say-once list", ctx)
        self.assertIn("Keyword rule number 11", ctx)
        self.assertNotIn("Keyword rule number 00", ctx)
        self.assertLess(ctx.index("number 11"), ctx.index("number 02"))

    def test_text_is_cut(self):
        self.add("A" * 120, "--keyword", "word")
        ctx = start(self)
        self.assertIn("A" * 77 + "...;", ctx)
        self.assertNotIn("A" * 78, ctx)

    def test_keyword_and_text_are_scrubbed(self):
        self.write(".env", "API_TOKEN=kw-env-value-91\n")
        rule_id = self.add("Store every timestamp in UTC", "--keyword", "timestamp")
        path = self.rule_files()[0]
        with open(path) as f:
            rec = json.load(f)
        rec["scope"]["keywords"] = ["kw-env-value-91"]
        rec["text"] = "Text with kw-env-value-91 inside"
        with open(path, "w") as f:
            json.dump(rec, f)
        ctx = start(self)
        self.assertNotIn("kw-env-value-91", ctx)
        self.assertIn("keywords: [secret]", ctx)
        self.assertTrue(rule_id)

    def test_list_does_not_push_out_earlier_output(self):
        for i in range(10):
            self.add("Plain convention number %02d " % i + "x" * 250)
        for i in range(11):
            self.add("Keyword rule number %02d " % i + "y" * 250, "--keyword", "w%02d" % i)
        ctx = start(self)
        self.assertNotIn("[say-once: cut]", ctx)
        self.assertLessEqual(len(ctx), 8000)
        self.assertIn("say-once add", ctx)
        self.assertIn("and 1 more: say-once list", ctx)


if __name__ == "__main__":
    unittest.main()
