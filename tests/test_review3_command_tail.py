"""Third review, H1: words after a forbidden command are not part of it.

"Never `git push` straight to main" derived the check `git push straight`, which no real command
starts with, so the rule never counted a strike: the prose after the command was glued into the
check. A command in backticks ends where its backticks end (a tool alone in them carries on to the
next span or word), and outside backticks a word after a flag is not a subcommand. The check is the
command the text names, and since the prose after it says something a prefix cannot see, the rule
keeps two strikes. Prose written without backticks right after a subcommand is still taken as part
of the command: telling the two apart needs a list of every tool's subcommands. Runs with the options as shipped.
"""

import unittest

from support import hard_on, sync_on
from test_review_first_strike import scoped
from test_s8_job6 import HookBase

from say_once import enforce

# (text, --command or None for a rule with no scope, the check, a command that breaks it)
TAILED = (
    ("Never `git push` straight to main", None, "git push", "git push origin main"),
    ("Never `rm -rf` anything outside build/", None, "rm -rf", "rm -rf src"),
    ("Never `git reset --hard` uncommitted work", None, "git reset --hard",
     "git reset --hard HEAD~1"),
    ("Never `git push --force` shared branches", None, "git push --force",
     "git push --force origin dev"),
    ("Never `npm publish` unreviewed builds", "npm publish", "npm publish", "npm publish"),
    ("Never git reset --hard uncommitted work", "git", "git reset --hard", "git reset --hard"),
    ("Never `npm` `publish` unreviewed builds", "npm", "npm publish", "npm publish"),
    ("Never git reset --hard uncommitted work", "git reset --hard", "git reset --hard",
     "git reset --hard HEAD~1"),
    ("Never git push --force shared branches", "git push --force", "git push --force",
     "git push --force origin dev"),
    ("Never rm -rf anything outside build/", "rm -rf", "rm -rf", "rm -rf src"),
)


def rule_for(text, command):
    if command:
        return scoped(text, command)
    return {"text": text, "check": None, "scope": {"commands": [], "paths": [], "keywords": []}}


class Derive(unittest.TestCase):
    def test_the_check_stops_where_the_command_does(self):
        for text, command, want, _ in TAILED:
            with self.subTest(text=text):
                self.assertEqual(enforce.derive_command_check(rule_for(text, command)),
                                 {"tool": "Bash", "prefix": want})

    def test_prose_after_the_command_keeps_two_strikes(self):
        for text, command, _, _ in TAILED:
            with self.subTest(text=text):
                rule = rule_for(text, command)
                check = enforce.derive_command_check(rule)
                self.assertIsNotNone(check)
                self.assertEqual(enforce.strikes_to_block(rule, check), 2)

    def test_a_tool_alone_in_backticks_still_carries_its_subcommand(self):
        for text, command, want in (("Never `git` `push` to main", "git", "git push"),
                                    ("Never ` git ` push to main", "git", "git push"),
                                    ("Never `npm` publish", "npm", "npm publish")):
            with self.subTest(text=text):
                self.assertEqual(enforce.derive_command_check(rule_for(text, command)),
                                 {"tool": "Bash", "prefix": want})

    def test_a_whole_command_is_still_precise(self):
        # A scope that names a command group carries on to the subcommand; inside backticks a flag
        # keeps its value.
        for text, command, want in (("Never npm run deploy", "npm run", "npm run deploy"),
                                    ("Never git stash drop", "git stash", "git stash drop"),
                                    ("Never `npm publish --tag latest`", "npm",
                                     "npm publish --tag latest"),
                                    ("Never `git` `push` `--force`", "git", "git push --force"),
                                    ("Never `git push` --force", "git", "git push --force"),
                                    ("Never `git reset --hard HEAD`", "git",
                                     "git reset --hard HEAD"),
                                    ("NEVER GIT PUSH --FORCE.", "git", "git push --force"),
                                    ("NEVER `GIT` `PUSH`.", "git", "git push"),
                                    ("Never git push --force. NEVER GIT PUSH --FORCE.", "git",
                                     "git push --force"),
                                    ("Never `git branch -D`", "git", "git branch -D"),
                                    ("Never git branch -D", "git", "git branch -D"),
                                    ("Never `kubectl Apply`", "kubectl", "kubectl apply")):
            with self.subTest(text=text):
                rule = rule_for(text, command)
                check = enforce.derive_command_check(rule)
                self.assertEqual(check, {"tool": "Bash", "prefix": want})
                self.assertEqual(enforce.strikes_to_block(rule, check), 1)

    def test_mentions_that_differ_in_case_keep_the_scope(self):
        text = "Never `git push -f`. Never `git push -F`."
        rule = rule_for(text, "git")
        check = enforce.derive_command_check(rule)
        self.assertEqual(check, {"tool": "Bash", "prefix": "git"})
        self.assertEqual(enforce.strikes_to_block(rule, check), 2)

    def test_a_whole_command_in_backticks_is_still_precise(self):
        text = "Never `git push --force`"
        check = enforce.derive_command_check(rule_for(text, None))
        self.assertEqual(check, {"tool": "Bash", "prefix": "git push --force"})
        self.assertEqual(enforce.strikes_to_block({"text": text}, check), 1)


class Shipped(HookBase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)
        self.turn("start")

    def test_the_rule_counts_a_strike_then_blocks(self):
        for text, command, _, breaking in TAILED:
            with self.subTest(text=text):
                rid = self.saved(text, *(("--command", command) if command else ()))
                _, post = self.run_in_turn(breaking)
                self.assertIn("strike 1 of 2", post.get("additionalContext", ""))
                _, post = self.run_in_turn(breaking)
                self.assertIn("strike 2 of 2", post.get("additionalContext", ""))
                self.turn()
                self.assertEqual(self.pre(breaking).get("permissionDecision"), "deny")
                self.fast("forget", rid)


if __name__ == "__main__":
    unittest.main()
