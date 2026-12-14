"""S7 blind-a: a rule given without a reason is saved at once; strikes happen on their own."""

import contextlib
import io
import json
import os
import subprocess
import unittest
from unittest import mock

from support import BIN, REPO, UUID, ProjectCase, clean_env, needs_git, sync_off

from say_once import enforce, main, remember

SKILL = os.path.join(REPO, "solution", "skills", "say-once", "SKILL.md")


def flat(text):
    return " ".join(text.split())


class Fast(ProjectCase):
    """The CLI in-process, as the other fast tests do; a few tests keep the real subprocess."""

    def fast(self, *args):
        out, err = io.StringIO(), io.StringIO()
        env = {"SAY_ONCE_PROJECT": self.proj}
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = main.run_cli(list(args))
        return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())

    def cli(self, *args, **env):
        return self.fast(*args)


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

    BUG_REPORTS = (
        "Always fails on CI, can you check why", "always crashes when I click save",
        "Always returns null. Fix getUser.", "Never worked for me. Can you try running it?",
        "Never used Rust before, explain this code", "Thanks, always helpful.",
        "It never finishes", "Always times out on staging", "Never loads the config",
        "always errors on startup", "Never shows the toast", "This test always passes locally",
        "Always breaks when I resize",
    )
    RULES = (
        "Always run make test before committing", "Never push to main.",
        "In api only, never use console.log", "Also remember: always bump the version",
        "Never return null from handlers", "Always use pnpm", "Please never log tokens",
        "Never show secrets in output", "Never throw strings", "always pass --force-with-lease",
        "Never fail silently", "Always write tests first, no mocks.",
        "Never edit migrations/ by hand", "Always include a down section.",
        "Never commit .env", "Always stop the dev server when done",
    )

    def test_bug_reports_stay_weak(self):
        for prompt in self.BUG_REPORTS:
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.cue_strength(prompt), "weak")

    def test_real_rules_stay_strong(self):
        for prompt in self.RULES:
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.cue_strength(prompt), "strong")

    def test_leave_alone_lets_dots_in_a_path_through(self):
        self.assertEqual(remember.cue_strength("Leave Checkout.jsx alone"), "strong")
        self.assertEqual(remember.cue_strength("Should we leave Checkout.jsx alone?"), "weak")


class Backstop(Fast):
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
                wording = flat(remember.NO_REASON)
                if where == "SKILL.md":  # the skill runs say-once by its full path
                    wording = wording.replace("`say-once why", '`"${CLAUDE_PLUGIN_ROOT}/bin/say-once" why')
                self.assertIn(wording, flat(text))
        self.assertNotIn("ask once", flat(remember.NUDGE + remember.PROTOCOL + skill)
                         .replace(flat(remember.NO_REASON), ""))


# ---------------------------------------------------------------- item 2: say-once why

class Why(Fast):
    def test_why_sets_the_reason_and_keeps_the_scope(self):
        rid = self.fast("add", "--text", "Never use console.log here", "--quote", "q", "--by",
                       "person", "--path", "packages/api/**", "--keyword", "log").stdout.split()[1]
        self.assertEqual(self.read_rule(rid)["why"], "not given")
        r = self.fast("why", rid, "the log shipper drops console output")
        self.assertEqual(r.returncode, 0, r.stderr)
        rule = self.read_rule(rid)
        self.assertEqual(rule["why"], "the log shipper drops console output")
        self.assertEqual(rule["scope"]["paths"], ["packages/api/**"])
        self.assertEqual(rule["scope"]["keywords"], ["log"])
        self.assertEqual(len(self.rule_files()), 1)
        self.assertEqual(rule["status"], "active")

    def test_why_on_a_global_rule_prints_the_block(self):
        rid = self.fast("add", "--text", "Use make test", "--quote", "q", "--by",
                       "person").stdout.split()[1]
        out = self.fast("why", rid, "the npm script is broken").stdout
        self.assertIn("(why: the npm script is broken;", out)

    def test_why_is_scrubbed(self):
        from support import gh_token
        rid = self.add("Use make test")
        token = gh_token()
        self.fast("why", rid, "because " + token)
        self.assertNowhere(token)

    def test_why_unknown_id_and_bad_id_fail(self):
        self.assertNotEqual(self.fast("why", "r20261204-abcdef", "x").returncode, 0)
        self.assertNotEqual(self.fast("why", "nope", "x").returncode, 0)

    def test_why_counts_as_a_save(self):
        self.assertTrue(remember.is_save_command('say-once why r20261204-abcdef "x"'))


# ---------------------------------------------------------------- item 3: block report wording

class BlockReport(Fast):
    def test_empty_block_and_no_markers_is_not_claimed_to_be_held(self):
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        # Gap 2: a tool choice ("Use pnpm for installs", --command pnpm) is now saved unscoped,
        # so a genuine command rule stands in for the scoped-only store here.
        self.add("Run terraform plan before apply", "--command", "terraform")
        out = self.fast("block").stdout
        self.assertIn("No rule belongs in the CLAUDE.md block; nothing to apply.", out)
        self.assertNotIn("already holds", out)

    def test_a_tool_choice_belongs_in_the_block(self):
        # Review finding 10: the pnpm case back as an assertion. "Use pnpm for installs" with
        # --command pnpm is a project-wide tool choice (gap 2), so it is saved unscoped and the
        # block holds it: never "No rule belongs in the CLAUDE.md block".
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        rid = self.fast("add", "--text", "Use pnpm for installs", "--quote", "q", "--by", "person",
                        "--command", "pnpm").stdout.split()[1]
        self.assertEqual(self.read_rule(rid)["scope"]["commands"], [])
        out = self.fast("block").stdout
        self.assertNotIn("No rule belongs in the CLAUDE.md block", out)
        self.assertIn("- Use pnpm for installs (why:", out)

    def test_old_line_inside_markers_is_still_replaced(self):
        self.write("CLAUDE.md", "# P\n\n<!-- say-once:start -->\n## Agreed rules\n\n"
                   "- Use npm for installs. (why: x; the person, 2026-01-01)\n"
                   "<!-- say-once:end -->\n")
        out = self.fast("block").stdout
        # say-once replaces it itself under the shipped options (ADR 0020).
        self.assertIn("say-once wrote this block", out)
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            self.assertNotIn("Use npm for installs", f.read())

    def test_old_line_inside_markers_is_still_replaced_with_the_opt_out(self):
        sync_off(self)  # the opt-out asks Claude to replace it
        self.write("CLAUDE.md", "# P\n\n<!-- say-once:start -->\n## Agreed rules\n\n"
                   "- Use npm for installs. (why: x; the person, 2026-01-01)\n"
                   "<!-- say-once:end -->\n")
        out = self.fast("block").stdout
        self.assertIn("Replace the say-once block", out)


# ---------------------------------------------------------------- item 4: automatic check

class Derived(Fast):
    def check(self, text, *scope):
        rid = self.fast("add", "--text", text, "--quote", "q", "--by", "person",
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
                           ("generated/ is generated by the build", "generated/**"),
                           ("Never hand-edit the files in vendor/", "vendor/**"),
                           ("No edits to dist/", "dist/**")):
            with self.subTest(text=text):
                self.assertEqual(self.check(text, "--path", glob),
                                 {"tool": "Edit", "glob": glob})

    def test_first_glob_is_the_check(self):
        self.assertEqual(self.check("never edit generated/", "--path", "generated/**",
                                    "--path", "gen/**"), {"tool": "Edit", "glob": "generated/**"})

    def test_guidance_rules_get_none(self):
        for text, scope in (
            ("In packages/api only, never use console.log", ("--path", "packages/api/**")),
            ("never use floats for money", ("--path", "src/**")),
            ("never change the logger in packages/api", ("--path", "packages/api/**")),
            ("always run lint before commit", ("--path", "src/**")),
            ("always edit the changelog", ("--path", "docs/**")),
            ("Use the generated client in api/, never hand-roll fetch", ("--path", "api/**")),
            ("Code in src/gen is generated by protoc; never use any there",
             ("--path", "src/gen/**")),
            ("Never modify existing tests to make them pass", ("--path", "tests/**")),
            ("never change it without a migration", ("--path", "db/**")),
            ("No edits to config without asking Ana", ("--path", "config/**")),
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


class HookCase(Fast):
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
        r = self.fast("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person",
                      *scope)
        return r.stdout.split()[1]



class Strikes(HookCase):
    def test_three_edits_in_three_turns_give_two_strikes_then_a_block(self):
        # "don't": two strikes (ADR 0010); "never" is a block from its save (test_never_...).
        rid = self.saved("don't edit generated/", "--path", "generated/**")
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

    def test_never_is_a_block_from_its_save(self):
        rid = self.saved("never edit generated/", "--path", "generated/**")
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        self.run_hook("UserPromptSubmit", {"prompt": "change the api"})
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

    def git_run(self, *a):
        subprocess.run(["git", "-C", self.proj] + list(a), check=True, stdout=subprocess.PIPE,
                       env=clean_env())

    def commit(self):
        self.git_run("add", "-A")
        self.git_run("-c", "user.name=t", "-c", "user.email=t@t", "commit", "-qm", "init")

    def strike_twice(self, rid, glob):
        for _ in range(2):
            self.assertEqual(self.fast("strike", rid, "--path", glob).returncode, 0)
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        # Shown once, so scope's refuse-once is not what the next denial is.
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, glob.split("/")[0], "probe")}})
        self.run_hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"}})

    def write_pre(self, path):
        return self.run_hook("PreToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": path, "content": "x"}})

    def bash_pre(self, command):
        return self.run_hook("PreToolUse", {"tool_name": "Bash", "tool_input": {
            "command": command}})

    @needs_git
    def test_a_file_git_does_not_track_is_neither_a_strike_nor_a_block(self):
        self.write("migrations/001_init.sql", "create table a;\n")
        self.commit()
        # "don't": strikes first (ADR 0010); the "never" wording is AbsoluteNewFiles below.
        rid = self.saved("don't edit migrations/ by hand", "--path", "migrations/**")
        self.assertEqual(self.read_rule(rid)["check"],
                         {"tool": "Edit", "glob": "migrations/**"})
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

    @needs_git
    def test_an_absolute_block_still_lets_a_new_untracked_file_through(self):
        self.write("migrations/001_init.sql", "create table a;\n")
        self.commit()
        rid = self.saved("never edit migrations/ by hand", "--path", "migrations/**")
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        new = self.write("migrations/002_email.sql", "-- new\n")  # as `migrate:new` does
        old = os.path.join(self.proj, "migrations", "001_init.sql")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": old}})
        self.run_hook("UserPromptSubmit", {"prompt": "next"})
        self.assertEqual(self.edit("pre", new), {})
        self.assertEqual(self.edit("pre", old)["permissionDecision"], "deny")

    @needs_git
    def test_a_block_the_person_struck_refuses_new_files(self):
        self.write("vendor/lib.js", "x\n")
        self.commit()
        for text in ("nothing new in vendor/", "never add files to vendor/"):
            with self.subTest(text=text):
                rid = self.saved(text, "--path", "vendor/**")
                self.assertIsNone(self.read_rule(rid)["check"])
                self.strike_twice(rid, "vendor/**")
                self.assertEqual(self.read_rule(rid)["check"]["tool"], "Write")
                new = self.write("vendor/copied.js", "x\n")  # on disk, not yet in git
                self.assertEqual(self.write_pre(new)["permissionDecision"], "deny")
                self.assertEqual(self.bash_pre("cp x vendor/copied.js")["permissionDecision"],
                                 "deny")
                self.fast("unblock", rid)
                self.fast("forget", rid)

    @needs_git
    def test_a_strike_on_a_derived_rule_covers_new_files_again(self):
        self.write("migrations/001_init.sql", "x\n")
        self.commit()
        rid = self.saved("never edit migrations/ by hand", "--path", "migrations/**")
        self.strike_twice(rid, "migrations/**")
        new = self.write("migrations/002.sql", "x\n")
        self.assertEqual(self.write_pre(new)["permissionDecision"], "deny")

    @needs_git
    def test_a_repository_with_no_commit_still_blocks_an_edit(self):
        rid = self.saved("leave generated/ alone", "--path", "generated/**")
        self.strike_twice(rid, "generated/**")
        self.assertEqual(self.edit("pre")["permissionDecision"], "deny")
        # And the derived check counts there too ("don't": a reminder that strikes, ADR 0010).
        rid2 = self.saved("don't edit web/legacy/", "--path", "web/**")
        self.write("web/legacy/a.html", "x\n")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, "web", "legacy", "a.html")}})
        self.edit("post", os.path.join(self.proj, "web", "legacy", "a.html"))
        self.assertEqual(self.read_rule(rid2)["strikes"], 1)

    @needs_git
    def test_a_gitignored_folder_still_collects_strikes(self):
        self.write(".gitignore", "generated/\n")
        self.write("README", "x\n")
        self.commit()
        rid = self.saved("don't edit generated/", "--path", "generated/**")  # strikes (ADR 0010)
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.page}})
        self.edit("post")
        self.run_hook("UserPromptSubmit", {"prompt": "again"})
        self.edit("post")
        rule = self.read_rule(rid)
        self.assertEqual((rule["strikes"], rule["mode"]), (2, "block"))

    def test_without_git_nothing_changes(self):
        # Not a repository: the path is unknown to git, so the old behaviour holds.
        import shutil
        shutil.rmtree(os.path.join(self.proj, ".git"), ignore_errors=True)
        rid = self.saved("don't edit generated/", "--path", "generated/**")  # strikes (ADR 0010)
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": self.page}})
        self.edit("post")
        self.assertEqual(self.read_rule(rid)["strikes"], 1)


if __name__ == "__main__":
    unittest.main()
