"""Review finding 2: a capture is promoted only after its session ended, never by a compact or a
resume of the same session, and never on top of a rule already saved for it.

Session B promoted A's capture while A was still mid-turn; a SessionStart with source=compact in A
promoted it and the model's own `add` then made a second active rule, shown twice in the block.
Runs with the options as shipped.
"""

import json
import os
import unittest

from support import UUID, ProjectCase, hard_on, sync_on

B = "223e4567-e89b-42d3-a456-426614174001"
C = "323e4567-e89b-42d3-a456-426614174002"
PROMPT = "From now on use pnpm, not npm."


def context(r):
    return json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"] if r.stdout else ""


class Sessions(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def rules(self, status=None):
        out = [self.read_rule(os.path.basename(p)[:-5]) for p in self.rule_files()]
        return [r for r in out if status is None or r["status"] == status]

    def claude_md(self):
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            return f.read()

    def test_another_session_does_not_promote_a_live_capture(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})  # session A, mid-turn
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertEqual(self.rules(), [])
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})  # A ends
        ctx = context(self.hook("SessionStart", {"source": "startup", "session_id": C}))
        (rule,) = self.rules()
        self.assertEqual(rule["source"]["session_id"], UUID)
        self.assertIn(rule["id"], ctx)

    def test_compact_and_resume_of_the_same_session_never_promote(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        for source in ("compact", "resume", "clear", "startup"):
            with self.subTest(source=source):
                self.hook("SessionStart", {"source": source})
                self.assertEqual(self.rules(), [])

    def test_a_resumed_session_is_live_again(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.hook("SessionEnd", {"reason": "other"})
        self.hook("SessionStart", {"source": "resume"})  # A is back
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertEqual(self.rules(), [])

    def test_compact_then_the_models_add_leaves_one_rule_listed_once(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.hook("SessionStart", {"source": "compact"})
        r = self.cli("add", "--text", "Use pnpm, not npm", "--quote", "use pnpm, not npm",
                     "--by", "person", CLAUDE_CODE_SESSION_ID=UUID)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hook("PostToolUse", {"tool_name": "Bash",
                                  "tool_input": {"command": 'say-once add --text "Use pnpm, not npm"'},
                                  "tool_response": {"stdout": r.stdout}})
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertEqual(len(self.rules("active")), 1)
        self.assertEqual(self.claude_md().count("pnpm"), 1)

    def test_a_rule_saved_in_that_session_settles_the_capture(self):
        # The model saved its own wording in session A, but the PostToolUse that drops the capture
        # never arrived (a hook failed, a timeout): the rule from A, saved after the capture,
        # settles it.
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        r = self.cli("add", "--text", "Install packages with pnpm", "--quote", "pnpm please",
                     "--by", "person", CLAUDE_CODE_SESSION_ID=UUID)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertEqual(len(self.rules()), 1)

    def test_a_capture_already_a_rules_quote_is_not_saved_twice(self):
        # Kills the mutation that drops the text/quote dedupe in promote_captured: the rule was
        # saved from another session (no session id), so only the words match.
        r = self.cli("add", "--text", "Use pnpm, not npm", "--quote", PROMPT, "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertEqual(len(self.rules()), 1)

    def test_a_capture_inside_a_rules_text_is_not_saved_twice(self):
        r = self.cli("add", "--text", "From now on use pnpm, not npm, in every package",
                     "--quote", "q", "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertEqual(len(self.rules()), 1)

    def test_promote_dedupe_unit(self):
        from say_once import remember
        self.assertTrue(remember._same_words("from now on use pnpm not npm",
                                             "from now on use pnpm not npm"))
        self.assertTrue(remember._same_words("use pnpm not npm",
                                             "from now on use pnpm not npm"))
        self.assertFalse(remember._same_words("use pnpm", "never edit legacy"))


if __name__ == "__main__":
    unittest.main()
