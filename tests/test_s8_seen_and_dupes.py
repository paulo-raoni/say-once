"""S8 seen-and-dupes: a rule saved twice under another scope spelling is flagged, and the session
that saved a scoped rule is not refused on its first in-scope write."""

import json
import os
import subprocess
import sys
import unittest

from support import UUID, ProjectCase, hard_off

from say_once import store as store_mod, tidy

OTHER = "223e4567-e89b-42d3-a456-426614174111"
OLD = "Use named exports, no default exports"
NEW = "No default exports in this repo; use named exports only"
TEXT = "Run the tests with make test before pushing"


class Spelling(unittest.TestCase):
    def test_path_key_joins_spellings_and_keeps_others_apart(self):
        key = store_mod.scope_path_key
        self.assertEqual({key(p) for p in ("src", "src/", "./src", "src/**", "src//", "src\\")},
                         {"src"})
        self.assertEqual(key("src/utils/**"), "src/utils")
        self.assertNotEqual(key("src"), key("src/*"))
        self.assertNotEqual(key("src"), key("srcx"))


class Dupes(ProjectCase):
    def save(self, text, *scope, **env):
        r = self.cli("add", "--text", text, "--why", "agreed", "--quote", "q", "--by", "person",
                     *scope, **env)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def post_add(self, out):
        r = self.hook("PostToolUse", {"tool_name": "Bash",
                                      "tool_input": {"command": "say-once add --text x"},
                                      "tool_response": {"stdout": out, "stderr": ""}})
        return r.stdout

    def test_add_names_the_older_rule_under_another_spelling(self):
        old, _ = self.save(TEXT, "--path", "src/")
        _, out = self.save(TEXT, "--path", "src")
        self.assertIn("overlapping scope", out)
        self.assertIn(old, out)

    def test_spellings_that_differ_stay_apart(self):
        self.save(TEXT, "--path", "src")
        _, out = self.save(TEXT + " now", "--path", "src/*")
        self.assertNotIn("overlapping scope", out)
        _, out = self.save(TEXT + " again", "--path", "srcx")
        self.assertNotIn("overlapping scope", out)

    def test_tidy_reports_the_repeat_across_spellings(self):
        a, _ = self.save(TEXT, "--path", "src/")
        b, _ = self.save(TEXT, "--path", "src/**")
        out = self.cli("tidy").stdout
        self.assertIn("Duplicate rules", out)
        self.assertIn(a, out)
        self.assertIn(b, out)

    def test_hook_names_the_older_keyword_rule_for_a_near_pair(self):
        old, _ = self.save(OLD, "--keyword", "export")
        new, out = self.save(NEW, "--path", "src/")
        self.assertEqual(tidy.same(tidy.Text(OLD), tidy.Text(NEW)), "near")
        ctx = json.loads(self.post_add(out))["hookSpecificOutput"]["additionalContext"]
        self.assertIn(old, ctx)
        self.assertIn("another scope", ctx)

    def test_hook_is_silent_for_unrelated_text_in_another_scope(self):
        self.save("Never commit .env files", "--keyword", "export")
        _, out = self.save(TEXT, "--path", "src/")
        self.assertEqual(self.post_add(out).strip(), "")

    def test_tidy_report_still_does_not_compare_across_scopes(self):
        self.save(OLD, "--keyword", "export")
        self.save(OLD, "--path", "src/")
        self.assertNotIn("Duplicate rules", self.cli("tidy").stdout)


class Contradiction(ProjectCase):
    def test_contradicting_rules_in_two_scopes_get_no_merge_advice(self):
        r = self.cli("add", "--text", "Use pnpm, not npm", "--why", "a", "--quote", "q",
                     "--by", "person", "--keyword", "install")
        self.assertEqual(r.returncode, 0, r.stderr)
        r = self.cli("add", "--text", "Use npm, not pnpm", "--why", "a", "--quote", "q",
                     "--by", "person", "--path", "src/")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(tidy.same(tidy.Text("Use pnpm, not npm"), tidy.Text("Use npm, not pnpm")),
                         "near")
        out = Dupes.post_add(self, r.stdout)
        self.assertNotIn("merge", out)
        self.assertNotIn("say the same", out)


class OwnText(unittest.TestCase):
    def test_the_other_scope_message_adds_nothing_to_own_text(self):
        lib = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "solution", "lib")
        code = ("import sys, glob, importlib, os\n"
                "sys.path.insert(0, %r)\n"
                "for f in sorted(glob.glob(os.path.join(%r, 'say_once', '*.py'))):\n"
                "    importlib.import_module('say_once.' + os.path.basename(f)[:-3])\n"
                "import say_once.secrets as s\n"
                "print('another scope:' in s.own_text() or 'saved with another' in s.own_text())\n"
                % (lib, lib))
        out = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(out.stdout.strip(), "False", out.stderr)


class SavedHere(ProjectCase):
    def setUp(self):
        super().setUp()
        self.write("src/utils/a.js", "x\n")

    def save(self, session=UUID, text="Use the helpers in src/utils, not copies"):
        r = self.cli("add", "--text", text, "--why", "copies drifted", "--quote", "q",
                     "--by", "person", "--path", "src/utils/**", CLAUDE_CODE_SESSION_ID=session)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r.stdout

    def posted(self, out, session=UUID, command="say-once add --text x --path src/utils/**"):
        return self.hook("PostToolUse", {"tool_name": "Bash", "session_id": session,
                                         "tool_input": {"command": command},
                                         "tool_response": {"stdout": out, "stderr": ""}})

    def edit(self, session=UUID):
        r = self.hook("PreToolUse", {"tool_name": "Edit", "session_id": session,
                                     "tool_input": {"file_path": os.path.join(
                                         self.proj, "src", "utils", "a.js")}})
        return r.stdout

    def denied(self, out):
        return bool(out.strip()) and \
            json.loads(out)["hookSpecificOutput"].get("permissionDecision") == "deny"

    def test_saving_session_is_not_refused(self):
        _, out = self.save()
        self.posted(out)
        self.assertFalse(self.denied(self.edit()))

    def test_other_session_is_refused_once(self):
        _, out = self.save()
        self.posted(out)
        self.assertTrue(self.denied(self.edit(OTHER)))
        self.assertFalse(self.denied(self.edit(OTHER)))

    def test_rule_saved_by_another_session_is_refused_here(self):
        _, out = self.save(session=OTHER)
        self.posted(out)
        self.assertTrue(self.denied(self.edit()))

    def test_a_command_that_only_prints_a_saved_line_marks_nothing(self):
        _, out = self.save()
        self.posted(out, command="cat notes.txt")
        self.assertTrue(self.denied(self.edit()))

    def test_failed_call_with_a_save_marks_it_too(self):
        _, out = self.save()
        self.hook("PostToolUseFailure", {"tool_name": "Bash",
                                         "tool_input": {"command": "say-once add --text x; false"},
                                         "error": "Exit code 1\n" + out})
        self.assertFalse(self.denied(self.edit()))

    def test_after_a_compaction_the_first_edit_is_refused_again(self):
        _, out = self.save()
        self.posted(out)
        self.assertFalse(self.denied(self.edit()))
        self.hook("SessionStart", {"source": "compact"})
        self.assertTrue(self.denied(self.edit()))
        self.assertFalse(self.denied(self.edit()))

    def test_an_absolute_check_backed_rule_is_a_block_from_its_save(self):
        r = self.cli("add", "--text", "Never call eval in src/utils", "--why", "unsafe",
                     "--quote", "q", "--by", "person", "--path", "src/utils/**",
                     "--forbid", "eval(", CLAUDE_CODE_SESSION_ID=UUID)
        self.assertEqual(r.returncode, 0, r.stderr)
        rid = r.stdout.split()[1]
        self.posted(r.stdout)
        self.assertEqual(self.read_rule(rid)["mode"], "block")  # ADR 0022
        ti = {"file_path": os.path.join(self.proj, "src", "utils", "a.js"),
              "old_string": "x", "new_string": "eval(y)"}
        self.assertTrue(self.denied(self.hook("PreToolUse", {"tool_name": "Edit",
                                                             "tool_input": ti}).stdout))
        ti["new_string"] = "y"
        self.assertFalse(self.denied(self.hook("PreToolUse", {"tool_name": "Edit",
                                                              "tool_input": ti}).stdout))

    def test_a_check_backed_rule_broken_after_its_save_gets_a_strike_not_a_refusal(self):
        hard_off(self)  # the opt-out: a rule saved this turn is counted, never refused at once
        r = self.cli("add", "--text", "Never call eval in src/utils", "--why", "unsafe",
                     "--quote", "q", "--by", "person", "--path", "src/utils/**",
                     "--forbid", "eval(", CLAUDE_CODE_SESSION_ID=UUID)
        self.assertEqual(r.returncode, 0, r.stderr)
        rid = r.stdout.split()[1]
        self.posted(r.stdout)
        ti = {"file_path": os.path.join(self.proj, "src", "utils", "a.js"),
              "old_string": "x", "new_string": "eval(y)"}
        pre = self.hook("PreToolUse", {"tool_name": "Edit", "tool_input": ti})
        self.assertFalse(self.denied(pre.stdout))
        self.hook("PostToolUse", {"tool_name": "Edit", "tool_input": ti})
        rule = self.read_rule(rid)
        self.assertEqual((rule["strikes"], rule["mode"]), (1, "remind"))


if __name__ == "__main__":
    unittest.main()
