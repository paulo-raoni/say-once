"""Third review, H2: "with", "as", "like", "outside" and "twice" qualify a command.

"Never run git push with --force", saved with --command git, derived `git push` and took it as the
whole of what the text forbids, so one plain `git push origin main` made the rule a block. The words
after a command decide that: a check is precise only when nothing follows the command in its clause
but a reason ("because ..."); after "or" or "and" a qualifier may still follow. A qualifier also
ends the command, so "pip install outside a venv" no longer derives `pip install outside`. Such a
rule keeps two strikes. Runs with the options as shipped.
"""

import unittest

from support import hard_on, sync_on
from test_review_first_strike import scoped
from test_s8_job6 import HookBase

from say_once import enforce

# (text, --command, the check, a command the check catches that the text does not forbid)
QUALIFIED = (
    ("Never run git push with --force", "git", "git push", "git push origin main"),
    ("Never git commit with the --no-verify flag", "git", "git commit", "git commit -m wip"),
    ("Never npm test with coverage enabled", "npm", "npm test", "npm test"),
    ("Never run docker as root", "docker", "docker", "docker ps"),
    ("Never run git rebase like that", "git", "git rebase", "git rebase main"),
    ("Never pip install outside a venv", "pip", "pip install", "pip install requests"),
    ("Never make deploy twice", "make", "make deploy", "make deploy"),
    ("Never git push or merge directly to main", "git", "git push", "git push origin feature"),
    ("Never git push and merge to main", "git", "git push", "git push origin feature"),
    ("Never npm install using yarn", "npm", "npm install", "npm install"),
    ("Never git push over https", "git", "git push", "git push origin main"),
    ("Never npm install globally", "npm", "npm install", "npm install"),
    ("Never git push either to main or to prod", "git", "git push", "git push origin feature"),
    ("Never npm install please as root", "npm", "npm install", "npm install"),
)


class Derive(unittest.TestCase):
    def test_the_qualifier_ends_the_command(self):
        for text, prefix, want, _ in QUALIFIED:
            with self.subTest(text=text):
                self.assertEqual(enforce.derive_command_check(scoped(text, prefix)),
                                 {"tool": "Bash", "prefix": want})

    def test_a_qualified_command_is_not_precise(self):
        for text, prefix, want, _ in QUALIFIED:
            with self.subTest(text=text):
                check = {"tool": "Bash", "prefix": want}
                self.assertFalse(enforce.precise({"text": text}, check))
                self.assertEqual(enforce.strikes_to_block(scoped(text, prefix), check), 2)

    def test_a_reason_after_the_command_keeps_it_precise(self):
        text = "Never kubectl apply because CI deploys"
        check = enforce.derive_command_check(scoped(text, "kubectl"))
        self.assertEqual(check, {"tool": "Bash", "prefix": "kubectl apply"})
        self.assertTrue(enforce.precise({"text": text}, check))


class Shipped(HookBase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)
        self.turn("start")

    def test_one_plain_call_is_not_a_block(self):
        for text, prefix, _, command in QUALIFIED:
            with self.subTest(text=text):
                rid = self.saved(text, "--command", prefix)
                _, post = self.run_in_turn(command)
                self.assertIn("strike 1 of 2", post.get("additionalContext", ""))
                self.assertEqual(self.read_rule(rid)["mode"], "remind")
                self.turn()
                self.assertNotEqual(self.pre(command).get("permissionDecision"), "deny")
                self.fast("forget", rid)


if __name__ == "__main__":
    unittest.main()
