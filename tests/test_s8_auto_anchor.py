"""A rule saved without --anchor anchors the project files its text names (auto anchors)."""

import contextlib
import io
import os
import unittest

import support
from support import needs_git

from say_once import expire, remember
from test_expire import ExpireCase, ctx_text


class AutoAnchor(ExpireCase):

    def save(self, text, *extra):
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            code = remember.cmd_add(["--text", text, "--why", "w", "--quote", "q", "--by",
                                     "person"] + list(extra), self.ctx())
        self.assertEqual(code, 0, out.getvalue())
        rid = out.getvalue().split()[1]
        return self.get(rid), out.getvalue()

    def anchors(self, text, *extra):
        return self.save(text, *extra)[0]["anchors"]

    @needs_git
    def test_rename_makes_the_rule_stale_and_names_the_new_place(self):
        self.write("src/flags.js", "export const a = 1;\n")
        self.repo()
        rule, out = self.save("Feature flags live in src/flags.js")
        self.assertEqual(rule["anchors"], ["src/flags.js"])
        self.assertIn("anchored to `src/flags.js`", out)
        self.git("mv", "src/flags.js", "src/featureFlags.js")
        self.git("commit", "-q", "-m", "rename")
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("rule %s talks about `src/flags.js`, which no longer exists" % rule["id"],
                      text)
        self.assertIn("It may now be `src/featureFlags.js`.", text)
        self.assertEqual(self.get(rule["id"])["status"], "stale")

    def test_saved_with_the_anchor_even_without_git(self):
        self.write("src/flags.js")
        self.assertEqual(self.anchors("Feature flags live in src/flags.js"), ["src/flags.js"])

    def test_not_anchored(self):
        self.write("src/flags.js")
        self.write("src/a.js")
        self.write("docs/guide.md")
        os.makedirs(os.path.join(self.tmp, "etc"))  # src/../../etc/hosts is a real file outside
        with open(os.path.join(self.tmp, "etc", "hosts"), "w") as f:
            f.write("x")
        os.symlink(os.path.join(self.root, "nowhere.txt"), os.path.join(self.root, "src/dead"))
        cases = {
            "glob": "Edit `src/*.js` with care",
            "url": "See https://example.com/src/flags.js for flags",
            "missing": "Flags live in src/missing.js",
            "folder": "Code lives in `src/` and `src`",
            "bare name in a subfolder": "Flags live in `flags.js`",
            "dangling symlink": "Look at src/dead",
            "outside by dots": "Never read src/../../etc/hosts",
            "plain prose": "Flags are fine as they are",
        }
        for name, text in cases.items():
            self.assertEqual(self.anchors(text), [], name)

    def test_a_symlink_out_of_the_project_is_not_anchored(self):
        outside = os.path.join(self.tmp, "outside")
        os.makedirs(outside)
        with open(os.path.join(outside, "secret.txt"), "w") as f:
            f.write("x")
        os.symlink(outside, os.path.join(self.root, "link"))
        self.assertEqual(self.anchors("Do not read link/secret.txt"), [])

    def test_a_bare_name_at_the_root_and_a_link_target_are_anchored(self):
        self.write("Makefile.md")
        self.write("docs/guide.md")
        self.assertEqual(self.anchors("Run the steps in `Makefile.md` and [guide](docs/guide.md)"),
                         ["Makefile.md", "docs/guide.md"])

    def test_the_cap_keeps_the_first_three_distinct_in_text_order(self):
        for n in "abcd":
            self.write("src/%s.js" % n)
        got = self.anchors("src/b.js src/a.js src/b.js src/c.js src/d.js")
        self.assertEqual(remember.AUTO_ANCHOR_MAX, 3)
        self.assertEqual(got, ["src/b.js", "src/a.js", "src/c.js"])

    def test_a_secret_shaped_path_is_dropped_not_stored_scrubbed(self):
        name = "s" + "k-" + "Qw8" * 10
        self.write("keys/%s.json" % name)
        self.write("src/ok.js")
        rule, _ = self.save("Keys at keys/%s.json and src/ok.js" % name)
        self.assertEqual(rule["anchors"], ["src/ok.js"])

    def test_explicit_anchor_is_unchanged(self):
        self.write("src/flags.js")
        self.write("src/other.js")
        rule, out = self.save("Flags are in src/flags.js", "--anchor", "src/other.js")
        self.assertEqual(rule["anchors"], ["src/other.js"])
        self.assertNotIn("anchored to", out)
        rule, _ = self.save("Flags are in src/flags.js", "--anchor", "src/gone.js")
        self.assertEqual(rule["anchors"], ["src/gone.js"])

    def test_a_rule_that_gets_a_check_is_not_anchored(self):
        self.write("src/flags.js")
        rule, out = self.save("Leave src/flags.js alone", "--path", "src/flags.js")
        self.assertTrue(rule.get("check"))
        self.assertEqual(rule["anchors"], [])
        self.assertNotIn("anchored to", out)
        self.assertEqual(self.anchors("Flags live in src/flags.js", "--path", "src/flags.js"),
                         ["src/flags.js"])


if __name__ == "__main__":
    unittest.main()
