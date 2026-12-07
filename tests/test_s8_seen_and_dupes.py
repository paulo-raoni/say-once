"""S8 seen-and-dupes: a rule saved twice under another scope spelling is flagged, and the session
that saved a scoped rule is not refused on its first in-scope write."""

import json
import os
import unittest

from support import UUID, ProjectCase

from say_once import store as store_mod, tidy

OTHER = "223e4567-e89b-42d3-a456-426614174111"
OLD = "Use named exports, no default exports"
NEW = "No default exports in this repo; use named exports only"
TEXT = "Run the tests with make test before pushing"


class Spelling(unittest.TestCase):
    def test_path_key_joins_spellings_and_keeps_others_apart(self):
        key = store_mod.scope_path_key
        self.assertEqual({key(p) for p in ("src", "src/", "./src", "src/**", "src//", "src\\")},
                         {"src"})
        self.assertEqual(key("src/utils/**"), "src/utils")
        self.assertNotEqual(key("src"), key("src/*"))
        self.assertNotEqual(key("src"), key("srcx"))


class Dupes(ProjectCase):
    def save(self, text, *scope, **env):
        r = self.cli("add", "--text", text, "--why", "agreed", "--quote", "q", "--by", "person",
                     *scope, **env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def post_add(self, out):
        r = self.hook("PostToolUse", {"tool_name": "Bash",
                                      "tool_input": {"command": "say-once add --text x"},
                                      "tool_response": {"stdout": out, "stderr": ""}})
        return r.stdout

    def test_add_names_the_older_rule_under_another_spelling(self):
        old, _ = self.save(TEXT, "--path", "src/")
        _, out = self.save(TEXT, "--path", "src")
        self.assertIn("overlapping scope", out)
        self.assertIn(old, out)

    def test_spellings_that_differ_stay_apart(self):
        self.save(TEXT, "--path", "src")
        _, out = self.save(TEXT + " now", "--path", "src/*")
        self.assertNotIn("overlapping scope", out)
        _, out = self.save(TEXT + " again", "--path", "srcx")
        self.assertNotIn("overlapping scope", out)

    def test_tidy_reports_the_repeat_across_spellings(self):
        a, _ = self.save(TEXT, "--path", "src/")
        b, _ = self.save(TEXT, "--path", "src/**")
        out = self.cli("tidy").stdout
        self.assertIn("Duplicate rules", out)
        self.assertIn(a, out)
        self.assertIn(b, out)

    def test_hook_names_the_older_keyword_rule_for_a_near_pair(self):
        old, _ = self.save(OLD, "--keyword", "export")
        new, out = self.save(NEW, "--path", "src/")
        self.assertEqual(tidy.same(tidy.Text(OLD), tidy.Text(NEW)), "near")
        ctx = json.loads(self.post_add(out))["hookSpecificOutput"]["additionalContext"]
        self.assertIn(old, ctx)
        self.assertIn("another scope", ctx)

    def test_hook_is_silent_for_unrelated_text_in_another_scope(self):
        self.save("Never commit .env files", "--keyword", "export")
        _, out = self.save(TEXT, "--path", "src/")
        self.assertEqual(self.post_add(out).strip(), "")

    def test_tidy_report_still_does_not_compare_across_scopes(self):
        self.save(OLD, "--keyword", "export")
        self.save(OLD, "--path", "src/")
        self.assertNotIn("Duplicate rules", self.cli("tidy").stdout)


if __name__ == "__main__":
    unittest.main()
