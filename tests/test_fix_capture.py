"""Gap 1: capture does not depend on the model. A rule-shaped prompt is recorded by the
UserPromptSubmit hook as a pending rule (who, when, the person's words). If the session saves a
rule, the capture is dropped; if not, the next SessionStart saves it and says so."""

import json
import os
import unittest

from support import UUID, ProjectCase, needs_git

OTHER = "223e4567-e89b-42d3-a456-426614174001"
PROMPT = "From now on, use pnpm instead of npm. Thanks!"


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class Capture(ProjectCase):
    def rules(self):
        return [self.read_rule(os.path.basename(p)[:-5]) for p in self.rule_files()]

    def next_session(self):
        # The session that captured ends first: a live session's capture waits (ADR 0023).
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        return context(self.hook("SessionStart", {"source": "startup", "session_id": OTHER}))

    def test_unsaved_decision_is_promoted_at_the_next_session(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.hook("Stop", {"stop_hook_active": False})
        self.hook("Stop", {"stop_hook_active": True})
        self.assertEqual(self.rules(), [])
        ctx = self.next_session()
        (rule,) = self.rules()
        self.assertEqual(rule["text"], "From now on, use pnpm instead of npm.")
        self.assertEqual(rule["source"]["quote"], "From now on, use pnpm instead of npm.")
        self.assertEqual(rule["source"]["session_id"], UUID)
        self.assertEqual(rule["said_by"], "person")
        self.assertRegex(rule["said_at"], r"^\d{4}-\d{2}-\d{2}T")
        self.assertIn(rule["id"], ctx)
        self.assertIn("forget", ctx)
        # Promoted once: a third session does not add it again.
        self.hook("SessionStart", {"source": "startup", "session_id": OTHER})
        self.assertEqual(len(self.rules()), 1)

    def test_a_save_in_the_session_drops_the_capture(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.hook("PostToolUse", {"tool_name": "Bash",
                                  "tool_input": {"command": 'say-once add --text "Use pnpm" '
                                                            '--quote q --by person'},
                                  "tool_response": {"stdout": "saved r20261214-abcdef\n"}})
        self.next_session()
        self.assertEqual(self.rules(), [])

    def test_dismiss_drops_the_capture(self):
        self.hook("UserPromptSubmit", {"prompt": "We decided the office is closed on Friday."})
        r = self.cli("dismiss")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "say-once dismiss"},
                                  "tool_response": {"stdout": r.stdout}})
        self.next_session()
        self.assertEqual(self.rules(), [])

    def test_questions_and_chatter_are_not_captured(self):
        for prompt in ("Why don't the tests pass?", "Should we always run the linter first?",
                       "never mind", "It failed because the DB was down."):
            self.hook("UserPromptSubmit", {"prompt": prompt})
        self.next_session()
        self.assertEqual(self.rules(), [])

    def test_a_secret_is_never_captured(self):
        value = "Plum" + "Tree" + "42xQ"
        self.write(".env", "DB_PASSWORD=%s\n" % value)
        self.hook("UserPromptSubmit", {"prompt": "From now on the db password is %s." % value})
        self.hook("UserPromptSubmit", {"prompt": "From now on use the key sk-" + "Qw8" * 10})
        self.assertNowhere(value)
        self.assertNowhere("Qw8Qw8Qw8")
        self.next_session()
        self.assertEqual(self.rules(), [])
        self.assertNowhere(value)

    @needs_git
    def test_who_is_the_git_user(self):
        import subprocess
        from support import clean_env
        subprocess.run(["git", "init", "-q", self.proj], check=True, env=clean_env())
        subprocess.run(["git", "-C", self.proj, "config", "user.name", "Ana Lima"], check=True,
                       env=clean_env())
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.next_session()
        (rule,) = self.rules()
        self.assertEqual(rule["said_by_name"], "Ana Lima")


if __name__ == "__main__":
    unittest.main()
