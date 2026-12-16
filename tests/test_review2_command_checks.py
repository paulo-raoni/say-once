"""Second review: a command rule with a qualifier, or a flag past two words, is not precise.

"Never run kubectl in production" (or "on the prod cluster", "Never call terraform from your
shell") saved with --command on the tool derived the bare prefix: the check cannot see production,
the cluster or the shell, so a first-strike block on it refused every `kubectl` call. Such a rule
stays a reminder with two strikes (ADR 0010). "Never docker compose down -v" derived
`docker compose down` (two words past the prefix) and blocked the plain `down`; the flag is now part
of the check. Runs with the options as shipped.
"""

import unittest

from support import hard_on, sync_on
from test_review_first_strike import scoped
from test_s8_job6 import HookBase

from say_once import enforce

QUALIFIED = (
    ("Never run kubectl in production", "kubectl", "kubectl get pods"),
    ("Never run kubectl on the prod cluster", "kubectl", "kubectl get pods"),
    ("Never call terraform from your shell", "terraform", "terraform plan"),
)


class Shipped(HookBase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)
        self.turn("start")

    def test_a_qualified_rule_keeps_two_strikes(self):
        for text, prefix, command in QUALIFIED:
            with self.subTest(text=text):
                rid = self.saved(text, "--command", prefix)
                _, post = self.run_in_turn(command)
                self.assertIn("strike 1 of 2", post.get("additionalContext", ""))
                self.assertEqual(self.read_rule(rid)["mode"], "remind")
                self.turn()
                self.assertNotEqual(self.pre(command).get("permissionDecision"), "deny")
                self.fast("forget", rid)

    def test_compose_down_without_the_flag_is_no_break(self):
        rid = self.saved("Never docker compose down -v", "--command", "docker")
        for command in ("docker compose down", "docker compose down --remove-orphans"):
            with self.subTest(command=command):
                first, _ = self.run_in_turn(command)
                self.assertNotEqual(first.get("permissionDecision"), "deny")
                self.assertEqual(self.strikes(rid), 0)
        _, post = self.run_in_turn("docker compose down -v")
        self.assertIn("strike 1 of 1", post.get("additionalContext", ""))
        self.turn()
        self.assertEqual(self.pre("docker compose down -v").get("permissionDecision"), "deny")
        self.assertNotEqual(self.pre("docker compose down").get("permissionDecision"), "deny")


class Unit(unittest.TestCase):
    def test_qualified_is_not_precise(self):
        for text, prefix, _ in QUALIFIED:
            with self.subTest(text=text):
                check = enforce.derive_command_check(scoped(text, prefix))
                self.assertEqual(check, {"tool": "Bash", "prefix": prefix})
                self.assertFalse(enforce.precise({"text": text}, check))

    def test_unscoped_qualified_text_gives_no_check(self):
        rule = {"text": "Never run kubectl in production", "check": None,
                "scope": {"commands": [], "paths": [], "keywords": []}}
        self.assertIsNone(enforce.derive_command_check(rule))

    def test_the_flag_is_part_of_the_check(self):
        text = "Never docker compose down -v"
        check = enforce.derive_command_check(scoped(text, "docker"))
        self.assertEqual(check, {"tool": "Bash", "prefix": "docker compose down -v"})
        self.assertTrue(enforce.precise({"text": text}, check))
        self.assertFalse(enforce.precise({"text": text},
                                         {"tool": "Bash", "prefix": "docker compose down"}))

    def test_a_command_cut_short_is_not_precise(self):
        text = "Never aws s3 rm recursive things"
        check = enforce.derive_command_check(scoped(text, "aws"))
        self.assertFalse(enforce.precise({"text": text}, check))


if __name__ == "__main__":
    unittest.main()
