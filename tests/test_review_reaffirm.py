"""Review finding 7: a prompt that reaffirms a blocked rule never lets Claude lift it.

"Instead of touching legacy, put the change in src/" shares a word with "Never edit anything in
legacy/" and holds "instead", so Claude was let run `say-once unblock`, though the person repeated
the rule. Only an explicit lift or a contradiction of the rule (ADR 0022's supersede path, ADR 0025)
lets Claude replace a block that came from the wording alone. Runs with the options as shipped.
"""

import json
import os
import unittest

from support import ProjectCase, hard_on, sync_on

from say_once import enforce

RULE = "Never edit anything in legacy/"


def decision(r):
    if not r.stdout.strip():
        return None
    return json.loads(r.stdout).get("hookSpecificOutput", {}).get("permissionDecision")


class Reaffirm(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)
        self.write("legacy/old.js", "x\n")
        r = self.cli("add", "--text", RULE, "--why", "w", "--quote", "q", "--by", "person",
                     "--path", "legacy/**")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.rid = r.stdout.split()[1]
        self.assertEqual(self.read_rule(self.rid)["mode"], "block")
        self.hook("SessionStart", {"source": "startup"})

    def lift(self, prompt):
        self.hook("UserPromptSubmit", {"prompt": prompt})
        out = []
        for command in ("say-once unblock %s" % self.rid,
                        'say-once add --text "x" --quote q --by person --supersedes %s' % self.rid,
                        "say-once forget %s" % self.rid):
            out.append(decision(self.hook("PreToolUse", {"tool_name": "Bash",
                                                         "tool_input": {"command": command}})))
        return out

    def test_reaffirmations_never_lift(self):
        for prompt in ("Instead of touching legacy, put the change in src/",
                       "Actually, keep away from legacy/ and use src/ instead.",
                       "From now on, never touch legacy/ at all.",
                       "Instead of legacy/, edit src/new.js.",
                       "Actually, don't edit legacy/; put it in src/ instead.",
                       "Remember that legacy is frozen, so rather than editing it, add a wrapper."):
            with self.subTest(prompt=prompt):
                self.assertEqual(self.lift(prompt), ["deny", "deny", "deny"])

    def test_a_contradiction_or_a_lift_still_lets_claude_replace_it(self):
        for prompt in ("Actually, from now on you may edit legacy/ again.",
                       "We decided legacy/ is no longer frozen: edit it freely.",
                       "Lift the legacy rule, we own that code now."):
            with self.subTest(prompt=prompt):
                self.assertNotIn("deny", self.lift(prompt)[1:2])


class Unit(unittest.TestCase):
    def test_contradicts(self):
        rule = {"text": RULE}
        self.assertFalse(enforce.contradicts("Instead of touching legacy, put the change in src/",
                                             rule))
        self.assertTrue(enforce.contradicts("Actually, from now on you may edit legacy/ again.",
                                            rule))
        positive = {"text": "Always run the linter before a commit"}
        self.assertTrue(enforce.contradicts("From now on, don't run the linter before a commit.",
                                            positive))
        self.assertFalse(enforce.contradicts("Actually, always run the linter, even for docs.",
                                             positive))


if __name__ == "__main__":
    unittest.main()
