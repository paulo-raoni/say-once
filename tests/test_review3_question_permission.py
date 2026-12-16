"""Third review, M1: a request phrased as a question is not a permission.

"Can you update the README that explains legacy?" shares "legacy" with "Never edit anything in
legacy/", holds "can" and names "update", an action of the forbidden kind, so it counted as a
contradiction, and for that turn Claude's `unblock`, `forget` and `--supersedes` calls on the rule
were let through. "Can you ..." asks Claude for a task; it grants nothing. A clause asked as a
question (a "can you", "could we", "may I" anywhere in it, or one that ends in "?") lifts a rule
only when it asks Claude for the lift itself ("Can you lift the legacy rule?"), not when it asks
about one ("Did you lift the legacy rule?"). A new line starts a new clause. Runs with the options
as shipped.
"""

import unittest

import test_review_reaffirm as reaffirm

from say_once import enforce

RULE = reaffirm.RULE

ASKED = (
    "Can you write a summary of what legacy does?",
    "Can you update the README that explains legacy?",
    "Can you remove the legacy section from the docs?",
    "Could you fix the typo in the comment about legacy, please",
    "Is it ok to edit legacy/ now?",
    "Hi Claude can you update the legacy README",
    "So can you update the legacy README",
    "Quick one\ncan you update the legacy readme",
    "Did you lift the legacy rule?",
    "Why did you lift the legacy rule?",
    "Should we retire the legacy rule?",
    "Can you explain what lifting the legacy rule would do?",
    "Could you show me how to unblock the legacy rule?",
    "can u update the legacy readme",
    "You may edit legacy/ again - no, never mind",
    "Can I lift the legacy rule?",
)


class AskedNotGranted(reaffirm.Reaffirm):
    def test_a_request_never_lifts(self):
        for prompt in ASKED:
            with self.subTest(prompt=prompt):
                self.assertEqual(self.lift(prompt), ["deny", "deny", "deny"])

    # The parent's tests run here too: the lifts and contradictions it lists still lift.


class Unit(unittest.TestCase):
    def test_not_a_contradiction(self):
        for prompt in ASKED:
            with self.subTest(prompt=prompt):
                self.assertFalse(enforce.contradicts(prompt, {"text": RULE}))

    def test_still_a_contradiction(self):
        for prompt in (
            "You can edit legacy/ again.",
            "Can you summarise the docs? You may edit legacy/ again, we own it now.",
            "Can you lift the legacy rule?",
            "Yes, you can edit legacy/ again.",
            "Lift the\nlegacy rule",
            "You may edit\nlegacy/ again",
            "Unblock the legacy rule please?",
            "Can you just lift the legacy rule?",
        ):
            with self.subTest(prompt=prompt):
                self.assertTrue(enforce.contradicts(prompt, {"text": RULE}))


if __name__ == "__main__":
    unittest.main()
