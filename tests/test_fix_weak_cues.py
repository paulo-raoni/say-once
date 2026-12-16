"""Gap 7: a weak cue word (don't, because, always, never, until, actually ...) nudges only in a
rule-shaped sentence: an order, or a statement of how the project works. A question, a bug report
or a plain statement that merely holds the word gets no nudge."""

import unittest

from support import ProjectCase

from say_once import remember

QUIET = (
    "Why don't the tests pass?",
    "why don't you check the logs",
    "It failed because the database was down.",
    "Is it always this slow?",
    "I never liked that library.",
    "Does this never return null?",
    "we waited until the build finished, then it crashed",
    "Can you explain why it always fails on CI?",
    "Actually, what does this function do?",
    "never mind",
)
NUDGED = (
    "Actually, use yarn.",
    "Don't touch the legacy folder.",
    "We use pnpm here.",
    "No, run it with make test.",
    "Do not commit generated files.",
    "Wait until the migration lands before you deploy.",
    "Use the logger because console.log is noisy.",
    "Please don't push to main",
)


class Shape(unittest.TestCase):
    def test_quiet(self):
        for prompt in QUIET:
            with self.subTest(prompt=prompt):
                self.assertFalse(remember.rule_shaped(prompt))

    def test_rule_shaped(self):
        for prompt in NUDGED:
            with self.subTest(prompt=prompt):
                self.assertTrue(remember.rule_shaped(prompt))


class ThroughTheHook(ProjectCase):
    def test_no_nudge_on_ordinary_questions(self):
        for prompt in QUIET:
            with self.subTest(prompt=prompt):
                self.assertEqual(self.hook("UserPromptSubmit", {"prompt": prompt}).stdout, "")

    def test_nudge_on_rule_shaped_sentences(self):
        for prompt in NUDGED:
            with self.subTest(prompt=prompt):
                self.assertIn("say-once add", self.hook("UserPromptSubmit",
                                                        {"prompt": prompt}).stdout)


if __name__ == "__main__":
    unittest.main()
