"""Review finding 1: a capture that may hold a credential is never saved by say-once itself.

The scrubber only knows some secret shapes; "log in to staging as admin with hunter2-Pa55word" is
none of them, and it reached the versioned CLAUDE.md. The capture screen is conservative: a
credential word, or a token that mixes letters and digits, looks random or carries symbols, is a
doubt. A doubted prompt is not written to disk at all; Claude is told to save the rule itself
without the credential, after asking the person. Runs with the options as shipped.

Every secret-shaped value is built at runtime by concatenation.
"""

import json
import os
import unittest

from support import UUID, ProjectCase, hard_on, sync_on

OTHER = "223e4567-e89b-42d3-a456-426614174001"


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


def shapes():
    """(name, prompt, needle): each prompt has a strong cue and holds a credential."""
    return [
        ("login with a mixed word", "From now on log in to staging as admin with hunter2-"
         + "Pa55word, always.", "Pa55word"),
        ("password of plain letters", "From now on the staging password is plumtree" + "walk.",
         "plumtreewalk"),
        ("token of plain letters", "From now on use token qwertyuiop" + "asdfgh for the API.",
         "qwertyuiopasdfgh"),
        ("pass with symbols", "From now on connect as deploy with pass Tr0ub4" + "dor&3.",
         "Tr0ub4dor"),
        ("passphrase of words", "From now on the passphrase is correct horse " + "battery staple.",
         "battery staple"),
        ("assignment", "From now on set ADMIN_PWD=Zebra" + "77 before the deploy.", "Zebra77"),
        ("random value, no credential word", "From now on send the header value zK8sP2qL"
         + "mN4vX7cRt9 to staging.", "zK8sP2qLmN4vX7cRt9"),
        ("email and password", "From now on sign in as ana@example.com with Winter" + "2024!",
         "Winter2024"),
        ("api key of hex", "From now on the api key is ab12cd34" + "ef56.", "ab12cd34ef56"),
        ("login pair", "From now on the login is admin/letme" + "in.", "letmein"),
        ("named secret", "From now on use the secret moonlight-" + "otter for webhooks.",
         "moonlight-otter"),
    ]


class Doubted(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def rules(self):
        return [self.read_rule(os.path.basename(p)[:-5]) for p in self.rule_files()]

    def claude_md(self):
        path = os.path.join(self.proj, "CLAUDE.md")
        if not os.path.exists(path):
            return ""
        with open(path, encoding="utf-8") as f:
            return f.read()

    def test_at_least_eight_shapes(self):
        self.assertGreaterEqual(len(shapes()), 8)

    def test_a_doubted_capture_is_never_kept_promoted_or_written(self):
        for name, prompt, needle in shapes():
            with self.subTest(name=name):
                r = self.hook("UserPromptSubmit", {"prompt": prompt})
                said = context(r)
                # Claude is still told to save the rule, but told say-once kept nothing.
                self.assertIn("say-once add", said)
                self.assertIn("may hold a credential", said)
                self.assertNotIn("saves them as a rule at the next session start", said)
                self.assertNotIn(needle, self.stored_text())
                self.hook("Stop", {"stop_hook_active": False})
                self.hook("SessionEnd", {"reason": "prompt_input_exit"})
                ctx = context(self.hook("SessionStart", {"source": "startup",
                                                         "session_id": OTHER}))
                self.assertEqual(self.rules(), [])
                self.assertNotIn(needle, self.stored_text())
                self.assertNotIn(needle, self.claude_md())
                self.assertNotIn(needle, ctx)

    def test_a_plain_rule_is_still_captured(self):
        r = self.hook("UserPromptSubmit", {"prompt": "From now on use pnpm, not npm."})
        self.assertIn("saves them as a rule at the next session start", context(r))
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": OTHER})
        (rule,) = self.rules()
        self.assertEqual(rule["text"], "From now on use pnpm, not npm.")
        self.assertEqual(rule["source"]["session_id"], UUID)


class Screen(unittest.TestCase):
    def test_shapes_are_doubted_and_plain_rules_are_not(self):
        from say_once import remember
        for name, prompt, _ in shapes():
            with self.subTest(name=name):
                self.assertTrue(remember.may_hold_credential(prompt))
        for text in ("From now on use pnpm, not npm.", "Never edit anything in legacy/",
                     "We always deploy with ./deploy.sh, never kubectl apply",
                     "Always run the tests before you push."):
            with self.subTest(text=text):
                self.assertFalse(remember.may_hold_credential(text))


if __name__ == "__main__":
    unittest.main()
