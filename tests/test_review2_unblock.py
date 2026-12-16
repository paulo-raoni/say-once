"""Second review: sentences that do not lift a rule let Claude run `unblock` or `forget`.

"You can read legacy files to understand them." shares "legacy" with "Never edit anything in
legacy/" and holds "can", so it counted as a contradiction. A permission counts only when it names
the action the rule forbids (edit, or a word of the same kind), not another action (read, look) and
not "anything else"; and a prompt that also repeats the rule ("Never touch legacy.") never lifts it.
Runs with the options as shipped.
"""

import unittest

import test_review_reaffirm as reaffirm

from say_once import enforce

RULE = reaffirm.RULE

NOT_A_LIFT = (
    "You can read legacy files to understand them.",
    "Feel free to look at legacy for reference.",
    "Legacy code is ours too, but still never edit it.",
    "Never touch legacy. You may edit anything else again.",
)


class NotALift(reaffirm.Reaffirm):
    def test_these_never_lift(self):
        for prompt in NOT_A_LIFT:
            with self.subTest(prompt=prompt):
                self.assertEqual(self.lift(prompt), ["deny", "deny", "deny"])

    # The parent's tests run here too: the lifts and contradictions it lists still lift.


class Unit(unittest.TestCase):
    def test_not_a_contradiction(self):
        for prompt in NOT_A_LIFT:
            with self.subTest(prompt=prompt):
                self.assertFalse(enforce.contradicts(prompt, {"text": RULE}))

    def test_still_a_contradiction(self):
        for prompt, text in (
            ("Actually, from now on you may edit legacy/ again.", RULE),
            ("You can touch legacy/ again, we own it now.", RULE),
            ("From now on we use npm, not pnpm.", "Use pnpm, not npm"),
            ("Actually, from now on use npm again.", "Never use npm"),
        ):
            with self.subTest(prompt=prompt):
                self.assertTrue(enforce.contradicts(prompt, {"text": text}))


if __name__ == "__main__":
    unittest.main()
