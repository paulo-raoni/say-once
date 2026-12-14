"""Review finding 3: a one-off task next to a rule is never captured as a rule.

"From now on use pnpm, not npm. Also delete the dist folder and run the build." stored "Also delete
the dist folder and run the build": rule_sentences kept every imperative sentence. Only a sentence
that carries a rule cue (from now on, always, never, don't, we use, must ...) is kept. Runs with
the options as shipped.
"""

import os
import unittest

from support import ProjectCase, hard_on, sync_on

from say_once import remember

B = "223e4567-e89b-42d3-a456-426614174001"


class Sentences(unittest.TestCase):
    def test_only_the_cue_sentence(self):
        for prompt, kept in (
            ("From now on use pnpm, not npm. Also delete the dist folder and run the build.",
             "From now on use pnpm, not npm."),
            ("Delete the dist folder. From now on use pnpm, not npm.",
             "From now on use pnpm, not npm."),
            ("Run the build now. We decided to deploy only on Tuesdays. Then push.",
             "We decided to deploy only on Tuesdays."),
            ("Fix the typo in the README! Never edit anything in legacy/. Thanks",
             "Never edit anything in legacy/."),
            ("In this project we use tabs. Please format main.py and commit it.",
             "In this project we use tabs."),
            ("Remember that main is read-only. Open a PR for this change.",
             "Remember that main is read-only."),
            ("From now on, don't touch the lockfile; regenerate the client and run the tests.",
             "From now on, don't touch the lockfile;"),
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.rule_sentences(prompt), kept)

    def test_a_sentence_for_this_turn_only_is_not_a_rule(self):
        """Found live with claude -p: "do not run any tool and do not save anything yet" was kept
        next to the real rule. A "don't" bound to this turn (yet, for now, this time, in this
        reply, right now) is not a standing rule."""
        for prompt, kept in (
            ("From now on we use 4 spaces in Python files. Do not run any tool and do not save "
             "anything yet.", "From now on we use 4 spaces in Python files."),
            ("We use tabs here. Don't commit for now.", "We use tabs here."),
            ("Never edit legacy/. Don't push this time.", "Never edit legacy/."),
            ("Don't write any code in this reply. We deploy only on Tuesdays.",
             "We deploy only on Tuesdays."),
            ("Don't touch the tests right now.", ""),
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.rule_sentences(prompt), kept)

    def test_a_standing_rule_with_a_strong_cue_is_kept_whatever_else_it_says(self):
        self.assertEqual(remember.rule_sentences("From now on, never deploy on Fridays, not even "
                                                 "for now."),
                         "From now on, never deploy on Fridays, not even for now.")

    def test_cue_sentences_are_all_kept(self):
        self.assertEqual(
            remember.rule_sentences("From now on use pnpm. Never commit the lockfile by hand."),
            "From now on use pnpm. Never commit the lockfile by hand.")


class Hook(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def test_the_task_is_not_saved(self):
        self.hook("UserPromptSubmit", {"prompt": "From now on use pnpm, not npm. Also delete the "
                                                 "dist folder and run the build."})
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        (path,) = self.rule_files()
        rule = self.read_rule(os.path.basename(path)[:-5])
        self.assertEqual(rule["text"], "From now on use pnpm, not npm.")
        self.assertNotIn("dist", self.stored_text())
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            self.assertNotIn("dist", f.read())


if __name__ == "__main__":
    unittest.main()
