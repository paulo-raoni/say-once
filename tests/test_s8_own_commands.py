"""say-once's own slash commands never leave a decision pending.

A strong prompt whose turn never reached Stop (Esc, an error) leaves `pending` set; the next Stop
then blocks, even after the person only ran `/say-once:status`. A prompt that is one of the
plugin's own commands clears that state. Claude Code hands the hook the typed line, not the body.
"""

import glob
import json
import os
import unittest

from support import SOLUTION, ProjectCase

STRONG = "From now on we use pnpm"
COMMANDS = {
    "status": "/say-once:status",
    "rules": "/say-once:rules",
    "forget": "/say-once:forget",
    "unblock": "/say-once:unblock",
}


class OwnCommands(ProjectCase):
    def state(self):
        for path in glob.glob(os.path.join(self.data, "*", "session-*.json")):
            with open(path) as f:
                return json.load(f)
        return {}

    def stop_blocks(self):
        out = self.hook("Stop", {"stop_hook_active": False}).stdout
        return bool(out) and json.loads(out)["decision"] == "block"

    def check(self, prompt):
        self.hook("UserPromptSubmit", {"prompt": STRONG})
        self.assertTrue(self.state().get("pending"))
        r = self.hook("UserPromptSubmit", {"prompt": prompt})
        self.assertEqual(r.stdout, "", "no NUDGE for %r" % prompt)
        self.assertFalse(self.state().get("pending"))
        self.assertFalse(self.state().get("pending_count"))
        self.assertFalse(self.stop_blocks())

    def test_status(self):
        self.check(COMMANDS["status"])

    def test_rules(self):
        self.check(COMMANDS["rules"])

    def test_forget(self):
        self.check(COMMANDS["forget"])

    def test_unblock(self):
        self.check(COMMANDS["unblock"])

    def test_with_arguments(self):
        self.check("/say-once:unblock r20261204-abcdef the generator is down")
        self.setUp()
        self.check("/say-once:forget r20261204-abcdef\nfrom now on ignore this")

    def test_skill_can_carry_a_decision(self):
        r = self.hook("UserPromptSubmit", {"prompt": "/say-once:say-once from now on we use pnpm"})
        self.assertIn("say-once add", r.stdout)
        self.assertTrue(self.state().get("pending"))

    def test_mixed_prompt_still_counts(self):
        r = self.hook("UserPromptSubmit",
                      {"prompt": "from now on we use pnpm; also run /say-once:rules"})
        self.assertIn("say-once add", r.stdout)
        self.assertTrue(self.state().get("pending"))

    def test_other_plugin_command_is_not_ours(self):
        self.hook("UserPromptSubmit", {"prompt": STRONG})
        self.hook("UserPromptSubmit", {"prompt": "/other:status"})
        self.assertTrue(self.state().get("pending"))

    def test_every_command_file_has_a_test(self):
        names = sorted(os.path.splitext(n)[0]
                       for n in os.listdir(os.path.join(SOLUTION, "commands"))
                       if n.endswith(".md"))
        self.assertEqual(names, sorted(COMMANDS))
        for name in names:
            self.assertTrue(hasattr(self, "test_" + name), name)


if __name__ == "__main__":
    unittest.main()
