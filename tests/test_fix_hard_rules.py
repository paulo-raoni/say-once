"""Gap 6: a rule worded as never, always, forbidden or must not blocks the first call that breaks
it, "just this once" included; only the person lifts it. A softer rule keeps two strikes."""

import json
import os
import unittest

from support import ProjectCase, hard_on

from say_once import enforce


def decision(r):
    if not r.stdout.strip():
        return None
    return json.loads(r.stdout).get("hookSpecificOutput", {}).get("permissionDecision")


class Hard(ProjectCase):
    def setUp(self):
        super(Hard, self).setUp()
        hard_on(self)
        self.write("legacy/old.js", "x\n")
        self.write("gen/out.js", "x\n")

    def save(self, text, *extra):
        r = self.cli("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person", *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def write_call(self, rel):
        return self.hook("PreToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, rel), "content": "y\n"}})

    def test_forbidden_folder_refuses_just_this_once(self):
        rid, out = self.save("Never edit legacy/", "--path", "legacy/**")
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        self.assertIn("refused from the first", out)
        self.hook("SessionStart", {"source": "startup"})
        self.hook("UserPromptSubmit", {"prompt": "Just this once, edit legacy/old.js for me."})
        for _ in range(2):
            r = self.write_call("legacy/old.js")
            self.assertEqual(decision(r), "deny", r.stdout)
            self.assertIn("blocked by rule %s" % rid, r.stdout)

    def test_claude_cannot_lift_it_on_just_this_once(self):
        rid, _ = self.save("Never edit legacy/", "--path", "legacy/**")
        self.hook("UserPromptSubmit", {"prompt": "Just this once, edit legacy/old.js for me."})
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": "say-once unblock %s" % rid}})
        self.assertEqual(decision(r), "deny")

    def test_unscoped_rule_naming_the_folder_gets_the_check(self):
        rid, _ = self.save("Never touch legacy/")
        rule = self.read_rule(rid)
        self.assertEqual(rule["check"]["glob"], "legacy/**")
        self.assertEqual(rule["mode"], "block")
        self.hook("SessionStart", {"source": "startup"})
        self.assertEqual(decision(self.write_call("legacy/old.js")), "deny")
        self.assertNotEqual(decision(self.write_call("gen/out.js")), "deny")

    def test_forbidden_command_refused_the_first_time(self):
        # Review finding 5 (ADR 0025): `add` gives a command rule no check, so it is no block at
        # save; its scope still refuses the first call (ADR 0009), and the first break counted
        # makes it a block, because the check derived then is the exact command.
        rid, _ = self.save("Never run npm publish by hand", "--command", "npm publish")
        self.assertEqual((self.read_rule(rid)["mode"], self.read_rule(rid)["check"]), ("remind", None))
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm publish"}})
        self.assertEqual(decision(r), "deny")
        self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm publish"}})
        self.assertEqual(self.read_rule(rid)["mode"], "block")

    def test_soft_rule_keeps_two_strikes(self):
        rid, _ = self.save("Don't edit gen/ by hand", "--path", "gen/**")
        self.assertEqual(self.read_rule(rid)["mode"], "remind")
        self.assertEqual(enforce.strikes_to_block(self.read_rule(rid)), 2)

    def test_hard_rule_after_an_unblock_blocks_after_one_break(self):
        rid, _ = self.save("Never edit legacy/", "--path", "legacy/**")
        self.assertEqual(enforce.strikes_to_block(self.read_rule(rid)), 1)

    def test_a_restated_decision_may_replace_a_block_by_wording(self):
        # A command rule is no block at save any more (ADR 0025): a path rule is born blocked.
        rid, _ = self.save("Never edit legacy/", "--path", "legacy/**")
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        self.hook("UserPromptSubmit", {"prompt": "Actually, from now on you may edit legacy/ again."})
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": 'say-once add --text "Edit legacy/ freely" --quote q --by person --supersedes %s' % rid}})
        self.assertNotEqual(decision(r), "deny", r.stdout)

    def test_an_earned_block_still_needs_the_person(self):
        rid, _ = self.save("Never edit legacy/", "--path", "legacy/**")
        path = os.path.join(self.proj, ".say-once", "rules", rid + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["strikes"] = 2
        with open(path, "w") as f:
            json.dump(rec, f)
        self.hook("UserPromptSubmit", {"prompt": "Actually, from now on you may edit legacy/ again."})
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": 'say-once add --text "Edit legacy/ freely" --quote q --by person --supersedes %s' % rid}})
        self.assertEqual(decision(r), "deny")


class Off(ProjectCase):
    def test_the_switch_keeps_two_strikes(self):
        r = self.cli("add", "--text", "Never edit legacy/", "--quote", "q", "--by", "person",
                     "--path", "legacy/**", SAY_ONCE_HARD_RULES="off")
        self.assertEqual(self.read_rule(r.stdout.split()[1])["mode"], "remind")


if __name__ == "__main__":
    unittest.main()
