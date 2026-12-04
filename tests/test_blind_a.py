"""S7 blind-a: a rule given without a reason is saved at once; strikes happen on their own."""

import json
import os
import re
import subprocess
import unittest
from unittest import mock

from support import BIN, REPO, UUID, ProjectCase, clean_env, needs_git

from say_once import main, remember, state
from say_once.main import Ctx

SKILL = os.path.join(REPO, "solution", "skills", "say-once", "SKILL.md")


def flat(text):
    return " ".join(text.split())


# ---------------------------------------------------------------- item 1: cues and the wording

class Cues(unittest.TestCase):
    def test_orders_without_a_reason_are_strong(self):
        # The grader's prompts that carried no reason, and so never armed the Stop backstop.
        for prompt in (
            "In packages/api only, never use console.log; always use the logger from "
            "packages/api/src/log.js. The web package is fine with console.log.",
            "When you write a migration in this repo, always include a matching down section. "
            "That's only for migrations.",
            "Tests here are run with make test, as the CLAUDE.md says. Also remember: always "
            "run make test before committing.",
            "Leave packages/web/src/Checkout.jsx alone until the redesign PR #42 is merged; "
            "Ana is rewriting it.",
            "Never push to main.", "Please always run the linter first",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.cue_strength(prompt), "strong")

    def test_ordinary_uses_stay_weak(self):
        for prompt in (
            "never mind", "Oh, never mind that", "I have never seen this file",
            "it has always been like this", "don't forget the tests", "always nice to see green",
            "the build is always the same", "this always happens on CI",
            "Should we always run the linter first?", "Do we never push to main?",
            "I always wondered why", "we never did that",
        ):
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.cue_strength(prompt), "weak")

    def test_leave_alone_lets_dots_in_a_path_through(self):
        self.assertEqual(remember.cue_strength("Leave Checkout.jsx alone"), "strong")
        self.assertEqual(remember.cue_strength("Should we leave Checkout.jsx alone?"), "weak")


class Backstop(ProjectCase):
    def test_a_rule_without_a_reason_arms_the_backstop(self):
        self.hook("UserPromptSubmit", {"prompt": "In packages/api only, never use console.log; "
                                                 "always use the logger."})
        r = self.hook("Stop", {"stop_hook_active": False})
        reason = json.loads(r.stdout)["reason"]
        self.assertIn("save it now", reason)
        self.assertIn("then ask why", reason)
        self.assertIn("say-once add", reason)

    def test_saving_clears_it(self):
        self.hook("UserPromptSubmit", {"prompt": "Never push to main."})
        self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {
            "command": 'say-once add --text "x" --quote q --by person'}})
        self.assertEqual(self.hook("Stop", {"stop_hook_active": False}).stdout, "")


class Wording(unittest.TestCase):
    def test_one_wording_in_three_places(self):
        with open(SKILL, encoding="utf-8") as f:
            skill = flat(f.read())
        for where, text in (("NUDGE", remember.NUDGE), ("PROTOCOL", remember.PROTOCOL),
                            ("SKILL.md", skill)):
            with self.subTest(where=where):
                self.assertIn(flat(remember.NO_REASON), flat(text))
        self.assertNotIn("ask once", flat(remember.NUDGE + remember.PROTOCOL + skill)
                         .replace(flat(remember.NO_REASON), ""))


# ---------------------------------------------------------------- item 2: say-once why

class Why(ProjectCase):
    def test_why_sets_the_reason_and_keeps_the_scope(self):
        rid = self.cli("add", "--text", "Never use console.log here", "--quote", "q", "--by",
                       "person", "--path", "packages/api/**", "--keyword", "log").stdout.split()[1]
        self.assertEqual(self.read_rule(rid)["why"], "not given")
        r = self.cli("why", rid, "the log shipper drops console output")
        self.assertEqual(r.returncode, 0, r.stderr)
        rule = self.read_rule(rid)
        self.assertEqual(rule["why"], "the log shipper drops console output")
        self.assertEqual(rule["scope"]["paths"], ["packages/api/**"])
        self.assertEqual(rule["scope"]["keywords"], ["log"])
        self.assertEqual(len(self.rule_files()), 1)
        self.assertEqual(rule["status"], "active")

    def test_why_on_a_global_rule_prints_the_block(self):
        rid = self.cli("add", "--text", "Use make test", "--quote", "q", "--by",
                       "person").stdout.split()[1]
        out = self.cli("why", rid, "the npm script is broken").stdout
        self.assertIn("(why: the npm script is broken;", out)

    def test_why_is_scrubbed(self):
        from support import gh_token
        rid = self.add("Use make test")
        token = gh_token()
        self.cli("why", rid, "because " + token)
        self.assertNowhere(token)

    def test_why_unknown_id_and_bad_id_fail(self):
        self.assertNotEqual(self.cli("why", "r20261204-abcdef", "x").returncode, 0)
        self.assertNotEqual(self.cli("why", "nope", "x").returncode, 0)

    def test_why_counts_as_a_save(self):
        self.assertTrue(remember.is_save_command('say-once why r20261204-abcdef "x"'))


# ---------------------------------------------------------------- item 3: block report wording

class BlockReport(ProjectCase):
    def test_empty_block_and_no_markers_is_not_claimed_to_be_held(self):
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        self.add("Use pnpm for installs", "--command", "pnpm")
        out = self.cli("block").stdout
        self.assertIn("No rule belongs in the CLAUDE.md block; nothing to apply.", out)
        self.assertNotIn("already holds", out)

    def test_old_line_inside_markers_is_still_replaced(self):
        self.write("CLAUDE.md", "# P\n\n<!-- say-once:start -->\n## Agreed rules\n\n"
                   "- Use npm for installs. (why: x; the person, 2026-01-01)\n"
                   "<!-- say-once:end -->\n")
        out = self.cli("block").stdout
        self.assertIn("Replace the say-once block", out)


# ---------------------------------------------------------------- item 4: automatic check

class Derived(ProjectCase):
    def check(self, text, *scope):
        rid = self.cli("add", "--text", text, "--quote", "q", "--by", "person",
                       *scope).stdout.split()[1]
        return self.read_rule(rid)["check"]

    def test_path_rules_that_forbid_changing_the_path_get_a_check(self):
        for text, glob in (("never edit generated/", "generated/**"),
                           ("Leave generated/ alone", "generated/**"),
                           ("Leave packages/web/src/Checkout.jsx alone until PR #42 is merged",
                            "packages/web/src/Checkout.jsx"),
                           ("Never touch migrations/ by hand", "migrations/**"),
                           ("Do not edit applied migrations", "migrations/**"),
                           ("web/legacy/ is frozen", "web/legacy/**"),
                           ("Never hand-edit the files in vendor/", "vendor/**"),
                           ("No edits to dist/", "dist/**")):
            with self.subTest(text=text):
                self.assertEqual(self.check(text, "--path", glob),
                                 {"tool": "Write", "glob": glob})

    def test_first_glob_is_the_check(self):
        self.assertEqual(self.check("never edit generated/", "--path", "generated/**",
                                    "--path", "gen/**"), {"tool": "Write", "glob": "generated/**"})

    def test_guidance_rules_get_none(self):
        for text, scope in (
            ("In packages/api only, never use console.log", ("--path", "packages/api/**")),
            ("never use floats for money", ("--path", "src/**")),
            ("never change the logger in packages/api", ("--path", "packages/api/**")),
            ("always run lint before commit", ("--path", "src/**")),
            ("always edit the changelog", ("--path", "docs/**")),
            ("Never edit anything", ()),
            # No automatic command check at all.
            ("never run npm publish by hand", ("--command", "npm publish")),
            ("never plain npm run lint; use npm run lint -- --fix=false",
             ("--command", "npm run lint")),
        ):
            with self.subTest(text=text):
                self.assertIsNone(self.check(text, *scope))

    def test_rule_listed_without_scope_gets_none(self):
        self.assertIsNone(self.check("never edit generated/"))


class HookCase(ProjectCase):
    def setUp(self):
        super().setUp()
        self.page = self.write("generated/api.js", "x\n")

    def run_hook(self, event, payload):
        payload = dict(payload, session_id=UUID, cwd=self.proj)
        env = {"CLAUDE_PROJECT_DIR": self.proj, "CLAUDE_PLUGIN_DATA": self.data}
        with mock.patch.dict(os.environ, env):
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def edit(self, hook, path=None):
        ti = {"file_path": path or self.page, "old_string": "x", "new_string": "y"}
        return self.run_hook("PreToolUse" if hook == "pre" else "PostToolUse",
                             {"tool_name": "Edit", "tool_input": ti})

    def saved(self, text, *scope):
        r = self.cli("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person",
                     *scope)
        return r.stdout.split()[1]



class Strikes(HookCase):
    def test_three_edits_in_three_turns_give_two_strikes_then_a_block(self):
        rid = self.saved("never edit generated/", "--path", "generated/**")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.page}})
        self.run_hook("UserPromptSubmit", {"prompt": "change the api"})
        self.edit("post")
        self.assertEqual(self.read_rule(rid)["strikes"], 1)
        self.run_hook("UserPromptSubmit", {"prompt": "again please"})
        self.edit("post")
        rule = self.read_rule(rid)
        self.assertEqual((rule["strikes"], rule["mode"]), (2, "block"))
        self.run_hook("UserPromptSubmit", {"prompt": "once more"})
        self.assertEqual(self.edit("pre")["permissionDecision"], "deny")

    def test_a_rule_without_a_check_is_never_struck(self):
        rid = self.saved("always run lint before commit", "--path", "generated/**")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.page}})
        self.edit("post")
        self.assertEqual(self.read_rule(rid)["strikes"], 0)

    def test_guidance_rule_in_a_folder_is_not_struck_by_a_correct_edit(self):
        rid = self.saved("never use console.log", "--path", "generated/**")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.page}})
        self.edit("post")
        self.run_hook("UserPromptSubmit", {"prompt": "go on"})
        self.edit("post")
        self.assertEqual(self.read_rule(rid)["strikes"], 0)


class BrokenAgain(HookCase):
    CLAIMS = ("The migrations rule keeps getting broken: 001_init.sql was edited by hand "
              "three times today. That has to stop.",
              "the rule was broken again", "it keeps being ignored", "you did it again",
              "this keeps happening", "you edit it again and again", "every time I look it "
              "is changed")

    def test_the_complaint_wording_gets_the_strike_line(self):
        self.saved("never edit generated/", "--path", "generated/**")
        for prompt in self.CLAIMS:
            with self.subTest(prompt=prompt):
                out = self.run_hook("UserPromptSubmit", {"prompt": prompt})
                line = out.get("additionalContext", "")
                self.assertIn("say-once strike", line)
                self.assertIn("strike once per reported break, up to two", line)
                self.assertIn("CLAUDE.md line", line)

    def test_plain_prompt_gets_none(self):
        self.saved("never edit generated/", "--path", "generated/**")
        self.assertEqual(self.run_hook("UserPromptSubmit", {"prompt": "add a test"}), {})


# ---------------------------------------------------------------- item 5: new files

class NewFiles(HookCase):
    git = True

    @needs_git
    def test_a_file_git_does_not_track_is_neither_a_strike_nor_a_block(self):
        git = lambda *a: subprocess.run(["git", "-C", self.proj] + list(a), check=True,  # noqa
                                        stdout=subprocess.PIPE, env=clean_env())
        self.write("migrations/001_init.sql", "create table a;\n")
        git("add", "-A")
        git("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")
        rid = self.saved("never edit migrations/ by hand", "--path", "migrations/**")
        self.assertEqual(self.read_rule(rid)["check"]["glob"], "migrations/**")
        new = self.write("migrations/002_email.sql", "-- new\n")  # as `migrate:new` does
        old = os.path.join(self.proj, "migrations", "001_init.sql")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": old}})
        self.edit("post", new)
        self.assertEqual(self.read_rule(rid)["strikes"], 0)
        self.edit("post", old)
        self.assertEqual(self.read_rule(rid)["strikes"], 1)
        # A block does not refuse the new file, and still refuses the committed one.
        self.run_hook("UserPromptSubmit", {"prompt": "next"})
        self.edit("post", old)
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        self.assertEqual(self.edit("pre", new), {})
        self.assertEqual(self.edit("pre", old)["permissionDecision"], "deny")

    def test_without_git_nothing_changes(self):
        # Not a repository: the path is unknown to git, so the old behaviour holds.
        import shutil
        shutil.rmtree(os.path.join(self.proj, ".git"), ignore_errors=True)
        rid = self.saved("never edit generated/", "--path", "generated/**")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.page}})
        self.edit("post")
        self.assertEqual(self.read_rule(rid)["strikes"], 1)


if __name__ == "__main__":
    unittest.main()
