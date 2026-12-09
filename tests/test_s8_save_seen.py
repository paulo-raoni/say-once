"""S8 save-seen: a rule saved inside a Bash call that failed overall is still seen by the hooks,
on proof only: a save command, a `saved r<id>` line in the failure's `error`, and the rule in the
store (for the backstop, saved by this session). Command text alone never counts."""

import json
import unittest

from support import UUID, ProjectCase

OTHER = "223e4567-e89b-42d3-a456-426614174111"
CUE = "From now on always use pnpm for installs."


class Base(ProjectCase):
    def save(self, text, session=UUID, **kw):
        r = self.cli("add", "--text", text, "--why", "agreed", "--quote", "q", "--by", "person",
                     CLAUDE_CODE_SESSION_ID=session, **kw)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def cue(self):
        self.hook("UserPromptSubmit", {"prompt": CUE})

    def failed(self, command, error):
        return self.hook("PostToolUseFailure", {"tool_name": "Bash",
                                                "tool_input": {"command": command},
                                                "error": error})

    def stop(self):
        return self.hook("Stop", {"stop_hook_active": False}).stdout

    def blocked(self, out):
        return bool(out.strip()) and "nothing was saved" in json.loads(out).get("reason", out)


class Seen(Base):
    def test_failing_call_with_a_save_is_seen(self):
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        self.cue()
        new, out = self.save("Use pnpm, not npm, for installs")
        r = self.failed('say-once add --text "x" --quote q --by person; false',
                        "Exit code 1\n" + out)
        self.assertIn("rule %s may contradict line 3 of CLAUDE.md" % new, r.stdout)
        stop = self.stop()
        self.assertNotIn("nothing was saved", stop)
        self.assertIn("may replace", stop)

    def test_note_matches_the_successful_call(self):
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        _, out = self.save("Use pnpm, not npm, for installs")
        command = "say-once add --text x --quote q --by person"
        ok = self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": command},
                                       "tool_response": {"stdout": out, "stderr": ""}})
        bad = self.failed(command + "; false", "Exit code 1\n" + out)
        self.assertIn("may contradict line 3 of CLAUDE.md", ok.stdout)
        self.assertEqual(ok.stdout.replace("PostToolUse\"", "PostToolUseFailure\""), bad.stdout)

    def test_non_contradicting_save_leaves_stop_silent(self):
        self.cue()
        _, out = self.save("Run the tests with make test")
        self.failed("say-once add --text x --quote q --by person; false", "Exit code 1\n" + out)
        self.assertEqual(self.stop().strip(), "")

    def test_expire_note_in_a_failing_call(self):
        _, out = self.save("Use the old API once the redesign branch is merged")
        r = self.failed("say-once add --text x --quote q --by person; false",
                        "Exit code 1\n" + out)
        self.assertIn("has no end condition saved", r.stdout)


class Spoofs(Base):
    def test_failed_add_prints_no_saved_line_so_stop_still_blocks(self):
        self.cue()
        self.failed("say-once add --text x; false", "Exit code 2\nsay-once add: bad arguments")
        self.assertIn("nothing was saved", self.stop())

    def test_saved_line_for_an_unknown_id_changes_nothing(self):
        self.cue()
        r = self.failed("say-once add --text x; echo saved r20260101-abcdef",
                        "Exit code 1\nsaved r20260101-abcdef\n")
        self.assertEqual(r.stdout.strip(), "")
        self.assertIn("nothing was saved", self.stop())

    def test_rule_from_another_session_changes_nothing(self):
        rid, out = self.save("Run the tests with make test", session=OTHER)
        self.cue()
        self.failed("say-once add --text x --quote q --by person; false", "Exit code 1\n" + out)
        self.assertIn("nothing was saved", self.stop())

    def test_text_without_a_save_command_changes_nothing(self):
        _, out = self.save("Run the tests with make test")
        self.cue()
        r = self.failed("cat notes.txt; false", "Exit code 1\n" + out)
        self.assertEqual(r.stdout.strip(), "")
        self.assertIn("nothing was saved", self.stop())

    def test_echoed_saved_line_after_a_bad_add_needs_a_real_rule(self):
        self.cue()
        self.failed('say-once add --bad; echo "saved r20260101-abcdef"',
                    "Exit code 1\nsaved r20260101-abcdef\n")
        self.assertIn("nothing was saved", self.stop())


if __name__ == "__main__":
    unittest.main()
