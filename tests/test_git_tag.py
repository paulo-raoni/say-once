"""A text condition naming a tag ("v2.3.0 is tagged") ends the rule once that tag exists."""

import unittest
from unittest import mock

import support
from support import needs_git

from say_once import expire
from test_expire import ExpireCase, ctx_text


class TagWrittenAsText(ExpireCase):

    def text_rule(self, text="v2.3.0 is tagged"):
        return self.add(until={"text": text})

    @needs_git
    def test_absent_then_created_ends_the_rule(self):
        self.repo()
        rule = self.text_rule()
        self.assertTrue(expire.applies(rule, self.ctx()))
        self.assertIsNone(expire._text_tag(rule, self.ctx()))
        before = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertNotIn("rule ended", before)
        self.assertEqual(self.get(rule["id"])["status"], "active")
        self.git("tag", "v2.3.0")
        self.assertFalse(expire.applies(rule, self.ctx()))
        after = ctx_text(expire.on_SessionStart({"source": "resume"}, self.ctx()))
        self.assertIn("rule ended: Leave web/index.html alone (tag v2.3.0 exists).", after)
        self.assertEqual(self.get(rule["id"])["status"], "expired")

    @needs_git
    def test_each_phrasing(self):
        self.repo()
        self.git("tag", "v2.3.0")
        self.git("tag", "-a", "-m", "release", "build-7")
        for phrase in ("v2.3.0 is tagged", "v2.3.0 has been tagged", "tag v2.3.0 exists",
                       "tag v2.3.0 is created", "tag v2.3.0 is pushed", "v2.3.0 is released",
                       "V2.3.0 ships", "v2.3.0 is shipped", "build-7 is tagged",
                       "tag build-7 exists", "release v2.3.0 is tagged."):
            self.assertFalse(expire.applies(self.text_rule(phrase), self.ctx()), phrase)

    @needs_git
    def test_lightweight_and_annotated_tags(self):
        self.repo()
        self.git("tag", "light-1")
        self.git("tag", "-a", "-m", "m", "annot-1")
        self.assertEqual(expire._text_tag(self.text_rule("light-1 is tagged"), self.ctx()),
                         "light-1")
        self.assertEqual(expire._text_tag(self.text_rule("annot-1 is tagged"), self.ctx()),
                         "annot-1")

    @needs_git
    def test_text_left_in_the_rule_is_read_too(self):
        self.repo()
        self.git("tag", "v2.3.0")
        rule = self.add("Leave web/index.html alone until v2.3.0 is tagged")
        self.assertFalse(expire.applies(rule, self.ctx()))

    @needs_git
    def test_v_prefix_twin(self):
        self.repo()
        self.git("tag", "2.3.0")
        self.assertEqual(expire._text_tag(self.text_rule("v2.3.0 is tagged"), self.ctx()),
                         "2.3.0")

    @needs_git
    def test_absent_tag_keeps_the_ask_line(self):
        self.repo()
        rule = self.text_rule()
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn('say-once: rule %s holds until "v2.3.0 is tagged"' % rule["id"], text)

    @needs_git
    def test_prefix_of_another_tag_does_not_match(self):
        self.repo()
        self.git("tag", "v2.3.0-rc1")
        self.git("tag", "v2.3.0/x")
        self.assertIsNone(expire._text_tag(self.text_rule(), self.ctx()))
        self.assertTrue(expire.applies(self.text_rule(), self.ctx()))

    @needs_git
    def test_a_noun_that_ships_is_no_tag_lookup(self):
        self.repo()
        self.git("tag", "redesign")
        rule = self.text_rule("the redesign ships")
        with mock.patch.object(expire, "_git", wraps=expire._git) as git:
            self.assertIsNone(expire._text_tag(rule, self.ctx()))
            self.assertTrue(expire.applies(rule, self.ctx()))
        for call in git.call_args_list:
            self.assertNotIn("refs/tags/redesign", call[0])
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn('holds until "the redesign ships"', text)

    @needs_git
    def test_branch_reading_keeps_priority(self):
        default = self.repo()
        self.commit_on("release/2.3", "api/app.py", "app = 2\n", new=True)
        self.git("checkout", "-q", default)
        rule = self.text_rule("release/2.3 is merged")
        with mock.patch.object(expire, "_text_tag") as tag:
            expire.applies(rule, self.ctx())
        tag.assert_not_called()

    @needs_git
    def test_bare_number_is_no_version(self):
        self.repo()
        self.git("tag", "v2")
        self.git("tag", "2")
        for phrase in ("part 2 is released", "phase 2 ships", "Python 2 is released",
                       "step 1 is shipped"):
            rule = self.text_rule(phrase)
            self.assertIsNone(expire._text_tag(rule, self.ctx()), phrase)
            self.assertTrue(expire.applies(rule, self.ctx()), phrase)
        self.assertFalse(expire.applies(self.text_rule("v2 is released"), self.ctx()))
        with mock.patch.object(expire, "_git", return_value=(0, "")) as git:
            expire._text_tag(self.text_rule("2 is tagged"), self.ctx())
        self.assertNotIn("refs/tags/v2", git.call_args[0])

    @needs_git
    def test_moving_or_common_names_never_end_a_rule(self):
        self.repo()
        for name in ("nightly", "release", "latest", "stable", "next", "the", "it"):
            self.git("tag", name)
        for phrase in ("the nightly is tagged", "release is tagged", "latest is tagged",
                       "the stable is tagged", "next is tagged", "it is tagged",
                       "tag release exists", "Nightly has been tagged"):
            rule = self.text_rule(phrase)
            self.assertIsNone(expire._text_tag(rule, self.ctx()), phrase)
            self.assertTrue(expire.applies(rule, self.ctx()), phrase)

    @needs_git
    def test_name_glued_to_a_symbol_is_no_lookup(self):
        self.repo()
        for name in ("bar", "release", "v1", "x", "1"):
            self.git("tag", name)
        for phrase in ("foo~bar is tagged", "x:release is tagged", "v1~1 is tagged",
                       "v1^ is tagged", "a@x is tagged", "v1@{1} is tagged"):
            with mock.patch.object(expire, "_git") as git:
                self.assertIsNone(expire._text_tag(self.text_rule(phrase), self.ctx()), phrase)
            git.assert_not_called()

    def test_hostile_names_never_reach_git(self):
        refused = ("../x is tagged", "tag a..b exists", "tag v1^{tree} exists",
                   "tag x:path exists", "tag @{u} exists", "tag foo.lock exists",
                   "tag foo/ exists", "tag a//b exists", "tag -x exists", "tag .hidden exists",
                   "tag a/.b exists", "tag " + "x" * 3 + "\x00y exists")
        for phrase in refused:
            with mock.patch.object(expire, "_git") as git:
                self.assertIsNone(expire._text_tag(self.text_rule(phrase), self.ctx()), phrase)
            git.assert_not_called()

    def test_option_shaped_text_reaches_git_only_as_a_tag_ref(self):
        with mock.patch.object(expire, "_git", return_value=(0, "")) as git:
            expire._text_tag(self.text_rule("--output=x is tagged"), self.ctx())
        for call in git.call_args_list:
            for arg in call[0][3:]:
                self.assertTrue(arg.startswith("refs/tags/") or arg.startswith("--format="), arg)
                self.assertNotIn("output", arg)

    @needs_git
    def test_name_with_spaces_looks_up_only_the_last_word(self):
        self.repo()
        with mock.patch.object(expire, "_git", wraps=expire._git) as git:
            expire._text_tag(self.text_rule("a name with spaces is tagged"), self.ctx())
        for call in git.call_args_list:
            for arg in call[0][1:]:
                self.assertNotIn(" ", arg)

    @unittest.skipUnless(support.NO_GIT, "the no-git run only")
    def test_no_git_keeps_today_s_ask(self):
        rule = self.text_rule()
        self.assertIsNone(expire._text_tag(rule, self.ctx()))
        self.assertTrue(expire.applies(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn('holds until "v2.3.0 is tagged"', text)

    def test_outside_a_repository_keeps_the_rule(self):
        rule = self.text_rule()
        self.assertIsNone(expire._text_tag(rule, self.ctx()))
        self.assertTrue(expire.applies(rule, self.ctx()))

    def test_git_failure_or_missing_keeps_the_rule(self):
        rule = self.text_rule()
        for result in (None, (1, ""), (128, "refs/tags/v2.3.0\n")):
            with mock.patch.object(expire, "_git", return_value=result):
                self.assertIsNone(expire._text_tag(rule, self.ctx()))

    def test_one_call_serves_two_rules_naming_the_same_tag(self):
        a, b = self.text_rule(), self.text_rule("tag v2.3.0 exists")
        with mock.patch.object(expire, "_git_run", return_value=(0, "")) as run:
            ctx = self.ctx()
            expire._text_tag(a, ctx)
            expire._text_tag(b, ctx)
        self.assertEqual(run.call_count, 1)


if __name__ == "__main__":
    unittest.main()
