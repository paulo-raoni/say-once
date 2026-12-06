"""S8 job 6: a break is counted without anyone complaining, and nothing leads to a CLAUDE.md
outside the project."""

import contextlib
import io
import json
import os
import subprocess
import unittest
from unittest import mock

from support import UUID, ProjectCase, clean_env, needs_git

from say_once import enforce, main


class HookBase(ProjectCase):
    """The CLI in-process and the hooks through main.dispatch, with a data dir."""

    def fast(self, *args):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.dict(os.environ, {"SAY_ONCE_PROJECT": self.proj}), \
                contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = main.run_cli(list(args))
        return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())

    def cli(self, *args, **env):
        return self.fast(*args)

    def saved(self, text, *scope):
        r = self.fast("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person",
                      *scope)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    def run_hook(self, event, payload):
        payload = dict(payload, session_id=UUID, cwd=self.proj)
        env = {"CLAUDE_PROJECT_DIR": self.proj, "CLAUDE_PLUGIN_DATA": self.data}
        with mock.patch.dict(os.environ, env):
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def turn(self, prompt="go on"):
        return self.run_hook("UserPromptSubmit", {"prompt": prompt})

    def pre(self, command):
        return self.run_hook("PreToolUse", {"tool_name": "Bash",
                                            "tool_input": {"command": command}})

    def post(self, command, tool="Bash", **ti):
        ti = ti or {"command": command}
        return self.run_hook("PostToolUse", {"tool_name": tool, "tool_input": ti})

    def strikes(self, rid):
        return self.read_rule(rid)["strikes"]

    def run_in_turn(self, command, prompt="go on"):
        """A new turn; the command is tried (a refusal by scope is retried), then it ran."""
        self.turn(prompt)
        first = self.pre(command)
        if first.get("permissionDecision") == "deny" and "blocked by rule" not in str(first):
            first = self.pre(command)
        return first, self.post(command)


# ---------------------------------------------------------------- C: commands counted by the hook

class CommandStrikes(HookBase):
    def test_first_refused_then_two_strikes_then_a_block(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.assertIsNone(self.read_rule(rid)["check"])  # nothing is stored at `add`
        self.turn()
        first = self.pre("npm publish")
        self.assertEqual(first.get("permissionDecision"), "deny")  # scope refuses once
        self.assertEqual(self.pre("npm publish").get("permissionDecision"), None)
        out = self.post("npm publish")
        self.assertIn("strike 1 of 2", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["check"], {"tool": "Bash", "prefix": "npm publish"})
        self.turn()
        out = self.post("npm publish")
        self.assertIn("strike 2 of 2", out.get("additionalContext", ""))
        self.assertIn("now a block", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        self.turn()
        denied = self.pre("npm publish --tag next")
        self.assertEqual(denied.get("permissionDecision"), "deny")
        self.assertIn("blocked by rule " + rid, denied.get("permissionDecisionReason", ""))

    def test_not_shown_is_not_a_strike(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.turn("go on")
        self.post("npm publish")
        self.assertEqual(self.strikes(rid), 0)

    def test_one_strike_per_turn(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.turn()
        self.pre("npm publish")
        self.pre("npm publish")
        self.post("npm publish")
        self.post("npm publish --tag x")
        self.assertEqual(self.strikes(rid), 1)

    def test_use_x_not_y(self):
        rid = self.saved("use pnpm, not npm", "--command", "npm")
        self.run_in_turn("pnpm install")
        self.assertEqual(self.strikes(rid), 0)
        self.run_in_turn("npm install")
        self.assertEqual(self.strikes(rid), 1)

    def test_other_phrasings_of_the_ban(self):
        for text in ("Never use npm, only pnpm", "Use pnpm instead of npm",
                     "never run npm install; pnpm only"):
            with self.subTest(text=text):
                rid = self.saved(text, "--command", "npm")
                self.run_in_turn("pnpm install")
                self.assertEqual(self.strikes(rid), 0)
                self.run_in_turn("npm install")
                self.assertEqual(self.strikes(rid), 1)
                self.fast("forget", rid)

    def test_two_prefixes_only_the_forbidden_one(self):
        rid = self.saved("never run yarn publish; npm publish is fine",
                         "--command", "npm publish", "--command", "yarn publish")
        self.run_in_turn("npm publish")
        self.assertEqual(self.strikes(rid), 0)
        self.run_in_turn("yarn publish")
        self.assertEqual(self.strikes(rid), 1)
        self.assertEqual(self.read_rule(rid)["check"]["prefix"], "yarn publish")

    NO_CHECK = (
        ("npm publish requires approval from the release manager", "npm publish"),
        ("Ask before terraform apply in prod", "terraform apply"),
        ("Only Paulo runs make deploy", "make deploy"),
        ("Confirm with the person before git push origin main", "git push"),
        ("Run npm publish --dry-run before a release; npm publish itself only from CI",
         "npm publish"),
        ("always run npm test before pushing", "npm test"),
        ("never run npm publish without approval", "npm publish"),
        ("don't run terraform apply unless Ana says so", "terraform apply"),
        ("never git push before CI is green", "git push"),
        ("never plain npm run lint; use npm run lint -- --fix=false", "npm run lint"),
        ("Use `npm ci`, not `npm install`", "npm"),
    )

    def test_a_rule_with_a_condition_or_a_recommendation_is_never_struck(self):
        for text, prefix in self.NO_CHECK:
            with self.subTest(text=text):
                rule = {"text": text, "scope": {"commands": [prefix], "paths": [],
                                                "keywords": []}, "check": None}
                self.assertIsNone(enforce.derive_command_check(rule))
                rid = self.saved(text, "--command", prefix)
                self.run_in_turn(prefix + " now")
                self.run_in_turn(prefix + " now")
                rule = self.read_rule(rid)
                self.assertEqual((rule["strikes"], rule["check"]), (0, None))
                self.fast("forget", rid)

    def test_a_read_or_say_once_itself_is_not_a_strike(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.run_in_turn("npm test")  # shows the rule; not a break
        for command in ('grep -rn "npm publish" .', "cat package.json",
                        'echo "npm publish is blocked"',
                        'say-once strike %s --command "npm publish" --why x' % rid):
            self.turn()
            self.pre(command)
            self.post(command)
        self.turn()
        self.post("", tool="Read", file_path=os.path.join(self.proj, "package.json"))
        self.assertEqual(self.strikes(rid), 0)


class UnscopedCommandStrikes(HookBase):
    """A rule saved without scope is always in context, so its first break is a strike."""

    def test_never_run_x_use_y(self):
        rid = self.saved("never run npm install, use pnpm")
        self.turn()
        self.post("pnpm install")
        self.assertEqual(self.strikes(rid), 0)
        out = self.post("npm install")
        self.assertIn("strike 1 of 2", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["check"], {"tool": "Bash", "prefix": "npm install"})

    def test_a_backticked_command_is_the_pattern(self):
        rid = self.saved("Use pnpm, never `npm`")
        self.turn()
        self.post("pnpm test")
        self.assertEqual(self.strikes(rid), 0)
        self.post("npm test")
        self.assertEqual(self.strikes(rid), 1)

    def test_the_recommended_backticked_command_never_strikes(self):
        rid = self.saved("use `pnpm install`, never `npm install`")
        self.turn()
        self.post("pnpm install")
        self.assertEqual(self.strikes(rid), 0)
        self.turn()
        self.post("npm install")
        self.assertEqual(self.strikes(rid), 1)

    def test_the_deploy_rule_from_a_plain_prompt(self):
        rid = self.saved("Never run npm run deploy by hand; CI deploys.")
        self.run_in_turn("npm run deploy")
        self.run_in_turn("npm run deploy")
        rule = self.read_rule(rid)
        self.assertEqual((rule["strikes"], rule["mode"]), (2, "block"))

    def test_nothing_else_in_free_text_gets_a_pattern(self):
        for text in ("never run git rebase on main", "never use floats for money",
                     "we use pnpm", "never run npm install without --frozen-lockfile"):
            with self.subTest(text=text):
                rid = self.saved(text)
                for command in ("git rebase main", "git rebase", "npm install", "pnpm install",
                                "python float.py"):
                    self.run_in_turn(command)
                rule = self.read_rule(rid)
                self.assertEqual((rule["strikes"], rule["check"]), (0, None))
                self.fast("forget", rid)


# ---------------------------------------------------------------- D: the complaint counts what was counted

COMPLAINT = ("The migrations rule keeps getting broken: 001_init.sql was edited by hand three "
             "times today. That has to stop.")


class ComplaintLine(HookBase):
    git = True

    def line(self):
        return self.turn(COMPLAINT).get("additionalContext", "")

    @needs_git
    def test_a_strike_the_hook_counted_is_shown_and_not_to_be_repeated(self):
        for args in (("config", "user.name", "t"), ("config", "user.email", "t@t")):
            subprocess.run(["git", "-C", self.proj] + list(args), check=True, env=clean_env())
        page = self.write("migrations/001_init.sql", "colum\n")
        subprocess.run(["git", "-C", self.proj, "add", "-A"], check=True, env=clean_env())
        subprocess.run(["git", "-C", self.proj, "commit", "-qm", "init"], check=True,
                       env=clean_env())
        rid = self.saved("Never edit files in migrations/ by hand: applied migrations are "
                         "immutable", "--path", "migrations/**")
        self.run_hook("PreToolUse", {"tool_name": "Read", "tool_input": {"file_path": page}})
        self.turn("fix it")
        self.run_hook("PostToolUse", {"tool_name": "Edit", "tool_input": {
            "file_path": page, "old_string": "colum", "new_string": "column"}})
        self.assertEqual(self.strikes(rid), 1)
        line = self.line()
        self.assertIn("%s (Never edit files in migrations/ by hand: applied migrations are "
                      "immutable) has 1 of 2 strikes already counted" % rid, line)
        self.assertIn("counts a break it sees on its own", line)
        self.assertIn("strike only the breaks it did not count", line)
        # every sentence that was there stays
        for old in ("strike the existing rule with `say-once strike <id>",
                    "strike once per reported break, up to two",
                    "Never supersede it with a new rule, never write a CLAUDE.md line for it",
                    "do not add a second copy", "add `--forbid", "save it first with `say-once add"):
            self.assertIn(old, line)

    def test_a_rule_without_strikes_says_so(self):
        rid = self.saved("migrations edited by hand break the build")
        self.assertIn("%s (migrations edited by hand break the build) has 0 of 2 strikes already counted" % rid,
                      self.line())

    def test_a_blocked_candidate_is_marked_and_needs_no_strike(self):
        rid = self.saved("never run npm publish by hand", "--command", "npm publish")
        self.run_in_turn("npm publish")
        self.run_in_turn("npm publish")
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        line = self.line()
        self.assertIn("%s (never run npm publish by hand) is already blocked: no strike is "
                      "needed" % rid, line)
        self.assertIn("nothing for a rule that is already blocked", line)


if __name__ == "__main__":
    unittest.main()
