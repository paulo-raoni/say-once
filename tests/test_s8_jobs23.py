"""S8 lane jobs-2-3: a merged PR ends its rule, and a piped failing run is noticed.

Item I is at the `expire.on_UserPromptSubmit` hook, item III at `failures.on_PostToolUse`.
"""

import unittest

import support
import test_expire
from test_blind_b import GRADER_NPM_TEST, JEST_RED, MOCHA_RED
from test_expire import ctx_text
from test_failures import HookCase, context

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

    def test_the_ended_rule_leaves_the_block(self):
        a = self.add(TEXT)
        self.write("CLAUDE.md", "# P\n\n" + self.store().render_block() + "\n")
        self.assertTrue(store_mod.in_block_on_disk(self.root, a))
        text = self.prompt("PR #42 merged")
        self.assertIn("the person said PR #42 was merged).", text)
        self.assertNotIn("still listed", text)
        self.assertEqual(self.status(a), "expired")
        self.assertFalse(store_mod.in_block_on_disk(self.root, a))

    def test_the_line_says_so_when_the_rule_is_in_claude_md(self):
        support.sync_off(self)  # only the opt-out leaves the ended line in CLAUDE.md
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


# ---------------------------------------------------------------- item III

def cut(text):
    """The text with its first four lines (the npm banner) gone, as a tail window cuts it."""
    return "\n".join(text.split("\n")[4:])


CUT = cut(GRADER_NPM_TEST)
LONG_FULL = GRADER_NPM_TEST.split("\n")[:4] + ["ok %d" % n for n in range(60)] + \
    GRADER_NPM_TEST.split("\n")[4:]
LONG = "\n".join(LONG_FULL[-20:])
TS_ERROR = "src/app.ts(3,20): error TS2307: Cannot find module 'foo' or its corresponding " \
           "type declarations.\n"


class PipedTail(HookCase):
    def test_11_npm_test_through_tail_banner_cut(self):
        self.assertNotIn("shop@1.0.0", CUT)
        text = context(self.ran("npm test 2>&1 | tail -20", CUT))
        self.assertIn("`npm test` failed here", text)

    def test_11_a_long_run_cut_to_its_last_twenty_lines(self):
        self.assertEqual(len(LONG.split("\n")), 20)
        self.assertNotIn("shop@1.0.0", LONG)
        self.assertIn("`npm test` failed here",
                      context(self.ran("npm test 2>&1 | tail -20", LONG)))

    def test_12_other_runners(self):
        for command in ("yarn test | tail", "pnpm test 2>&1 | tail -5",
                        "node --test test/ 2>&1 | tail"):
            text = context(self.ran(command, CUT))
            self.assertIn("failed here", text, command)
            self.assertIn(command.split()[0], text, command)

    def test_13_after_a_cd(self):
        self.assertIn("`npm test` failed here",
                      context(self.ran("cd web && npm test 2>&1 | tail -20", CUT)))

    # ---- 14: nothing

    def test_14_a_red_test_with_its_banner_cut(self):
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40", cut(JEST_RED)))
        self.assertIsNone(self.ran("npm test 2>&1 | tail -40", cut(MOCHA_RED)))

    def test_14_two_runner_segments(self):
        self.assertIsNone(self.ran("npm test | tail; npm run lint | tail", CUT))

    def test_14_a_probe(self):
        self.assertIsNone(self.ran("npm --help 2>&1 | tail", CUT))

    def test_14_not_an_npm_like_runner(self):
        self.assertIsNone(self.ran("make test 2>&1 | tail", CUT))
        self.assertIsNone(self.ran("cat build.log | tail", CUT))

    def test_14_a_lesson_covers_it(self):
        self.lesson("Use make test", "npm test")
        self.assertIsNone(self.ran("npm test | tail", CUT))

    def test_14_an_interrupted_response(self):
        payload = {"tool_name": "Bash", "tool_input": {"command": "npm test 2>&1 | tail"},
                   "tool_response": {"stdout": CUT, "stderr": "", "interrupted": True}}
        self.assertIsNone(self.run_hook("PostToolUse", payload))

    def test_14_a_typescript_error_is_a_code_error(self):
        self.assertIsNone(self.ran("npx tsc --noEmit 2>&1 | tail", TS_ERROR))
        self.assertIsNone(self.ran("npm run build 2>&1 | tail", TS_ERROR))

    def test_14_a_passing_run_and_an_empty_grep(self):
        self.assertIsNone(self.ran("npm test 2>&1 | tail -20", "ok 1\n# pass 2\n# fail 0\n"))
        self.assertIsNone(self.ran("npm test 2>&1 | grep -i fail", ""))

    # ---- 15: regressions that already pass

    def test_15_regressions(self):
        head = "\n".join(GRADER_NPM_TEST.split("\n")[:10])
        self.assertIn("`npm test` failed here", context(self.ran("npm test 2>&1 | head", head)))

    def test_15_pytest_missing(self):
        self.assertIn("`pytest` failed here", context(
            self.ran("pytest | tail -20", "bash: line 1: pytest: command not found\n")))

    def test_15_python_module_missing(self):
        self.assertIn("failed here", context(
            self.ran("python3 -m pytest | tail -20", "/usr/bin/python3: No module named pytest\n")))

    def test_15_a_collection_error_is_a_known_limit(self):
        self.assertIsNone(self.ran("pytest | tail -20",
                                   "E   ModuleNotFoundError: No module named 'app'\n"))


if __name__ == "__main__":
    unittest.main()
