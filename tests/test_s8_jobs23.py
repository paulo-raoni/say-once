"""S8 lane jobs-2-3: a merged PR ends its rule, and a piped failing run is noticed.

Item I is at the `expire.on_UserPromptSubmit` hook, item III at `failures.on_PostToolUse`.
"""

import unittest

import test_expire
from test_expire import ctx_text

from say_once import expire
from say_once import store as store_mod

TEXT = "Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; "\
       "Ana is rewriting it."


class MergedPR(test_expire.ExpireCase):
    def prompt(self, text, ctx=None):
        return ctx_text(expire.on_UserPromptSubmit({"prompt": text}, ctx or self.ctx()))

    def status(self, rule):
        return self.get(rule["id"])["status"]

    def rules(self):
        """(a) the grader's rule, no until; (b) saved until text; (c) two PRs."""
        return (self.add(TEXT),
                self.add("Hold it", until={"text": "PR #42 is merged"}),
                self.add("Freeze checkout until PR #42 and PR #43 are merged"))

    # ---- 1-3: what ends a rule

    def test_1_the_grader_moment_ends_the_rule(self):
        a, b, _ = self.rules()
        text = self.prompt("FYI the checkout redesign PR #42 was merged this morning.")
        self.assertEqual(self.status(a), "expired")
        self.assertEqual(self.status(b), "expired")
        self.assertIn("say-once: rule ended: %s (held until 'the redesign PR #42 is merged'; "
                      "the person said PR #42 was merged)." % TEXT, text)
        self.assertIn("say-once: rule ended: Hold it (held until 'PR #42 is merged'; "
                      "the person said PR #42 was merged).", text)
        self.assertNotIn("forget", text)

    def test_1_a_merged_statement_then_a_request_ends_it(self):
        a = self.add(TEXT)
        self.prompt("PR #42 was merged. Can you change the label now?")
        self.assertEqual(self.status(a), "expired")

    def test_the_line_says_so_when_the_rule_is_in_claude_md(self):
        a = self.add(TEXT)
        self.write("CLAUDE.md", "# P\n\n" + self.store().render_block() + "\n")
        self.assertTrue(store_mod.in_block_on_disk(self.root, a))
        text = self.prompt("PR #42 merged")
        self.assertIn("the person said PR #42 was merged); it is still listed in CLAUDE.md.", text)
        self.assertEqual(self.status(a), "expired")

    def test_2_each_way_of_saying_it(self):
        for said in ("PR #42 merged", "#42 is merged", "pull request 42 has been merged",
                     "we merged PR #42 today", "PR #42 landed", "MR 42 was merged",
                     "merge request 42 was merged", "Note: PR #42 was merged."):
            rule = self.add("Hold it", until={"text": "PR #42 is merged"})
            self.prompt(said)
            self.assertEqual(self.status(rule), "expired", said)

    def test_3_two_prs_need_both(self):
        _, _, c = self.rules()
        self.prompt("PR #42 was merged")
        self.assertEqual(self.status(c), "active")
        text = self.prompt("PR #42 and PR #43 were merged")
        self.assertEqual(self.status(c), "expired")
        self.assertIn("the person said PR #42 and PR #43 were merged", text)

    # ---- 4-9: what does not

    def test_4_a_question_ends_nothing(self):
        a = self.add(TEXT)
        for said in ("Is PR #42 merged?", "was PR #42 merged?", "Is PR #42 merged? Let me know."):
            self.prompt(said)
            self.assertEqual(self.status(a), "active", said)

    def test_5_a_clause_ends_nothing(self):
        a = self.add(TEXT)
        for said in ("when PR #42 is merged, tell me", "once PR #42 is merged we can go",
                     "if PR #42 gets merged, update the docs"):
            self.prompt(said)
            self.assertEqual(self.status(a), "active", said)

    def test_6_not_yet_or_not_at_all(self):
        a = self.add(TEXT)
        for said in ("PR #42 isn't merged yet", "PR #42 was not merged", "PR #42 hasn't been merged",
                     "PR #42 will be merged tomorrow", "PR #42 should be merged soon",
                     "PR #42 is about to be merged", "PR #42 was merged and then reverted",
                     "PR #42 was rolled back", "PR #42 wasn’t merged"):
            self.prompt(said)
            self.assertEqual(self.status(a), "active", said)

    def test_7_another_number_or_no_pr(self):
        a = self.add(TEXT)
        for said in ("PR #43 was merged", "PR #420 was merged", "merged 42 files today",
                     "42 files were merged", "PR #4 was merged"):
            self.prompt(said)
            self.assertEqual(self.status(a), "active", said)

    def test_a_bang_ref_counts_only_where_the_condition_used_it(self):
        pr = self.add(TEXT)
        gl = self.add("Hold it", until={"text": "!42 is merged"})
        self.prompt("!42 was merged")
        self.assertEqual(self.status(pr), "active")
        self.assertEqual(self.status(gl), "expired")

    def test_8_a_condition_with_no_merge_word_or_a_second_part(self):
        reviewed = self.add("Hold the page until PR #42 is reviewed")
        closed = self.add("Hold the api until issue #42 is closed")
        both = self.add("Freeze checkout until PR #42 is merged and the release is cut")
        self.prompt("PR #42 was merged")
        for rule in (reviewed, closed, both):
            self.assertEqual(self.status(rule), "active", rule["text"])

    def test_9_an_ended_rule_is_not_ended_twice(self):
        self.add(TEXT)
        first = self.prompt("FYI PR #42 was merged")
        self.assertIn("rule ended", first)
        self.assertEqual(self.prompt("FYI PR #42 was merged"), "")

    def test_a_plain_condition_still_needs_its_key_words(self):
        rule = self.add("Do not touch checkout until the checkout redesign is merged")
        self.assertEqual(self.prompt("FYI the redesign is merged"), "")
        self.assertIn(rule["id"], self.prompt("the checkout redesign is merged"))
        self.assertEqual(self.status(rule), "active")


if __name__ == "__main__":
    unittest.main()
