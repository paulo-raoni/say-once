"""ADR 0026: the prompt hook only reminds; it never writes the person's words anywhere.

The second review found passwords without a credential shape ("correcthorsebatterystaple",
"mysql -u root -phunter", "admin:swordfish") reaching the versioned CLAUDE.md through auto-capture.
Auto-capture and promotion are gone: a prompt with a rule cue makes the hook tell Claude to save the
rule with `say-once add`, the Stop backstop asks once more if nothing was saved, and Claude decides
what to save (never a credential). Runs with the options as shipped.
"""

import json
import os
import unittest

from support import ProjectCase, hard_on, sync_on

PASSWORDS = (
    ("From now on the staging db password is correcthorsebatterystaple, use it.",
     "correcthorsebatterystaple"),
    ("Always connect with mysql -u root -phunter from now on.", "-phunter"),
    ("We decided the admin login is admin:swordfish, never change it.", "swordfish"),
)


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class Reminder(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)
        self.hook("SessionStart", {"source": "startup"})

    def everything(self):
        """Every byte under the project and the data folder."""
        out = b""
        for top in (self.proj, self.data):
            for dirpath, _, files in os.walk(top):
                for name in files:
                    with open(os.path.join(dirpath, name), "rb") as f:
                        out += f.read()
        return out

    def test_a_password_in_a_prompt_reaches_no_file(self):
        for prompt, secret in PASSWORDS:
            with self.subTest(prompt=prompt):
                r = self.hook("UserPromptSubmit", {"prompt": prompt})
                self.assertIn("say-once add", context(r))
                self.hook("Stop", {"stop_hook_active": False})
                self.hook("SessionStart", {"source": "startup"})
                self.hook("SessionStart", {"source": "startup",
                                           "session_id": "223e4567-e89b-42d3-a456-426614174001"})
                self.assertNotIn(secret.encode(), self.everything())
        self.assertEqual(self.rule_files(), [])
        self.assertFalse(os.path.exists(os.path.join(self.proj, "CLAUDE.md")))

    def test_the_stop_backstop_asks_once(self):
        self.hook("UserPromptSubmit", {"prompt": "From now on use pnpm, not npm."})
        first = self.hook("Stop", {"stop_hook_active": False})
        self.assertIn("say-once add", json.loads(first.stdout)["reason"])
        self.assertEqual(self.hook("Stop", {"stop_hook_active": True}).stdout.strip(), "")
        self.assertEqual(self.hook("Stop", {"stop_hook_active": False}).stdout.strip(), "")

    def test_a_save_clears_the_backstop(self):
        self.hook("UserPromptSubmit", {"prompt": "From now on use pnpm, not npm."})
        self.add("Use pnpm, not npm")
        self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {
            "command": 'say-once add --text "Use pnpm, not npm" --quote q --by person'}})
        self.assertEqual(self.hook("Stop", {"stop_hook_active": False}).stdout.strip(), "")

    def test_dismiss_is_gone(self):
        r = self.cli("dismiss")
        self.assertNotEqual(r.returncode, 0)

    def test_no_session_end_hook(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
                               "solution", "hooks", "hooks.json")) as f:
            self.assertNotIn("SessionEnd", json.load(f)["hooks"])


if __name__ == "__main__":
    unittest.main()
