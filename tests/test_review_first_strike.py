"""Review finding 5: a never/always rule about a command blocks only the command it names.

"We always deploy with ./deploy.sh, never kubectl apply" saved with --command kubectl blocked
`kubectl get pods` and `kubectl logs`: `add` derived a command check (bypassing main's rule that
`add` gives a command rule no automatic check) and the check was the bare prefix `kubectl`. Now `add`
stores no command check again, the check derived at a break is the forbidden command as the text
names it (`kubectl apply`), and a rule blocks on its first counted break only when that check is
precise. Runs with the options as shipped.
"""

import unittest

from support import hard_on, sync_on
from test_s8_job6 import HookBase

from say_once import enforce

DEPLOY = "We always deploy with ./deploy.sh, never kubectl apply"


def scoped(text, prefix):
    return {"text": text, "scope": {"commands": [prefix], "paths": [], "keywords": []},
            "check": None}


class Shipped(HookBase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)
        self.turn("start")

    def test_add_gives_a_command_rule_no_check(self):
        for text, prefix in ((DEPLOY, "kubectl"), ("never run npm publish by hand", "npm publish")):
            with self.subTest(text=text):
                rid = self.saved(text, "--command", prefix)
                rule = self.read_rule(rid)
                self.assertEqual((rule["check"], rule["mode"]), (None, "remind"))
                self.fast("forget", rid)

    def test_a_tool_choice_keeps_its_check_but_is_not_a_block_at_save(self):
        # Gap 2 turns the dropped --command into the rule's check; it is still no block at save.
        rid = self.saved("Never use npm, only pnpm", "--command", "npm")
        rule = self.read_rule(rid)
        self.assertEqual((rule["check"], rule["mode"]),
                         ({"tool": "Bash", "prefix": "npm"}, "remind"))

    def test_kubectl_get_and_logs_are_never_blocked(self):
        rid = self.saved(DEPLOY, "--command", "kubectl")
        for command in ("kubectl get pods", "kubectl logs api-0", "kubectl get pods -w",
                        "kubectl describe pod api-0"):
            with self.subTest(command=command):
                first, _ = self.run_in_turn(command)
                self.assertNotEqual(first.get("permissionDecision"), "deny")
                self.assertEqual(self.strikes(rid), 0)
        self.assertEqual(self.read_rule(rid)["mode"], "remind")

    def test_kubectl_apply_blocks_after_its_first_break(self):
        rid = self.saved(DEPLOY, "--command", "kubectl")
        _, post = self.run_in_turn("kubectl apply -f deploy.yaml")
        self.assertIn("strike 1 of 1", post.get("additionalContext", ""))
        rule = self.read_rule(rid)
        self.assertEqual((rule["mode"], rule["check"]),
                         ("block", {"tool": "Bash", "prefix": "kubectl apply"}))
        self.turn()
        self.assertEqual(self.pre("kubectl apply -f x.yaml").get("permissionDecision"), "deny")
        self.assertNotEqual(self.pre("kubectl get pods").get("permissionDecision"), "deny")

    def test_an_imprecise_check_keeps_two_strikes(self):
        rid = self.saved("never kubectl apply or kubectl delete", "--command", "kubectl")
        _, post = self.run_in_turn("kubectl delete pod api-0")
        self.assertIn("strike 1 of 2", post.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["mode"], "remind")


class Derive(unittest.TestCase):
    def test_the_check_is_the_command_the_text_forbids(self):
        for text, prefix, want in (
            (DEPLOY, "kubectl", "kubectl apply"),
            ("never run npm install; pnpm only", "npm", "npm install"),
            ("Never use npm, only pnpm", "npm", "npm"),
            ("Use pnpm instead of npm", "npm", "npm"),
            ("never run npm publish by hand", "npm publish", "npm publish"),
            ("never git push --force to main", "git", "git push --force"),
            ("never kubectl apply or kubectl delete", "kubectl", "kubectl"),
        ):
            with self.subTest(text=text):
                self.assertEqual(enforce.derive_command_check(scoped(text, prefix)),
                                 {"tool": "Bash", "prefix": want})

    def test_precision(self):
        self.assertTrue(enforce.precise({"text": DEPLOY},
                                        {"tool": "Bash", "prefix": "kubectl apply"}))
        self.assertFalse(enforce.precise({"text": DEPLOY}, {"tool": "Bash", "prefix": "kubectl"}))
        self.assertFalse(enforce.precise({"text": "never kubectl apply or kubectl delete"},
                                         {"tool": "Bash", "prefix": "kubectl"}))
        self.assertTrue(enforce.precise({"text": "Never edit legacy/"},
                                        {"tool": "Edit", "glob": "legacy/**"}))


if __name__ == "__main__":
    unittest.main()
