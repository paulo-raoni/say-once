"""The cleanup lane: every printed line is scrubbed once, and the backstop's no-baseline rule.

Every secret-shaped value is built at runtime, so this repo holds no secret shape.
"""

import contextlib
import importlib.util
import io
import json
import os
import pkgutil
import stat
import subprocess
import sys
import unittest

import support  # noqa: F401
from support import ProjectCase, gh_token, scrubbed, sync_off

from say_once import gitrun, main, remember, secrets, state, tidy

import say_once


def context_of(result):
    if not result.stdout.strip():
        return ""
    return json.loads(result.stdout)["hookSpecificOutput"].get("additionalContext", "")


class CentralScrub(ProjectCase):
    def test_a_symlinked_store_with_a_token_in_why_does_not_reach_session_start(self):
        rule_id = self.add()
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path, encoding="utf-8") as f:
            rule = json.load(f)
        rule["why"] = "because " + gh_token()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rule, f)
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.rename(os.path.join(self.proj, ".say-once"), elsewhere)
        os.symlink(elsewhere, os.path.join(self.proj, ".say-once"))
        r = self.hook("SessionStart", {})
        self.assertEqual(r.returncode, 0, r.stderr)
        text = context_of(r)
        self.assertIn(rule_id, text, "the rule was not recalled, so the test proves nothing")
        self.assertNotIn(gh_token(), text)
        self.assertNotIn(gh_token()[:12], text)

    def test_build_output_scrubs_each_answer_with_the_env_values(self):
        self.write(".env", "DB_PASSWORD=Plum" + "Tree" + "42x\n")
        out = main.build_output(
            "UserPromptSubmit", [{"context": "use " + "Plum" + "Tree" + "42x here"}], self.proj)
        self.assertNotIn("PlumTree42x", json.dumps(out))

    def test_build_output_scrubs_a_deny_and_a_block(self):
        deny = main.build_output("PreToolUse", [{"deny": "no: " + gh_token()}], self.proj)
        self.assertNotIn(gh_token(), json.dumps(deny))
        block = main.build_output("Stop", [{"block": "no: " + gh_token()}], self.proj)
        self.assertNotIn(gh_token(), json.dumps(block))

    def test_a_secret_is_scrubbed_before_the_cut_not_after(self):
        # A token that straddles the context limit must not leave its first half behind.
        filler = "x " * ((main.CONTEXT_MAX - 20) // 2 - 6)
        out = main.build_output("SessionStart", [{"context": filler + gh_token()}], self.proj)
        self.assertNotIn(gh_token()[:12], json.dumps(out))

    def test_session_start_holds_the_protocol_verbatim(self):
        r = self.hook("SessionStart", {})
        self.assertIn(remember.PROTOCOL, context_of(r))

    def test_every_module_level_string_scrubs_to_itself(self):
        # The scrubber must never eat a sentence the plugin prints on purpose.
        checked = 0
        for info in pkgutil.iter_modules(say_once.__path__):
            mod = __import__("say_once." + info.name, fromlist=["x"])
            for name, value in vars(mod).items():
                if isinstance(value, str) and len(value) > 20 and not name.startswith("__"):
                    self.assertEqual(secrets.scrub(value)[0], value, "%s.%s" % (info.name, name))
                    checked += 1
        self.assertGreater(checked, 20)


COMMON_ENV = ("secret", "pass", "once", "rule", "test", "password", "admin", "changeme", "path",
              "block")


class OwnWordsSurvive(ProjectCase):
    """A .env full of common words must not redact the plugin's own sentences and commands."""

    def setUp(self):
        super().setUp()
        self.write(".env", "".join("KEY_%d=%s\n" % (i, v) for i, v in enumerate(COMMON_ENV)))
        for name in ("JWT_SECRET=secret\n", "DB_PASS=pass\n"):
            with open(os.path.join(self.proj, ".env"), "a") as f:
                f.write(name)
        secrets.clear_env_cache()

    def test_every_module_string_survives_build_output_and_say(self):
        checked = 0
        ctx = main.Ctx(self.proj, None, "unknown", None)
        for info in pkgutil.iter_modules(say_once.__path__):
            mod = __import__("say_once." + info.name, fromlist=["x"])
            for name, value in vars(mod).items():
                if isinstance(value, str) and len(value) > 20 and not name.startswith("__"):
                    out = main.build_output("UserPromptSubmit", [{"context": value}], self.proj)
                    got = out["hookSpecificOutput"]["additionalContext"]
                    self.assertEqual(got, value.strip(), "%s.%s" % (info.name, name))
                    buf = io.StringIO()
                    with contextlib.redirect_stdout(buf):
                        remember.say(ctx, value)
                    self.assertEqual(buf.getvalue().rstrip("\n"), value.rstrip("\n"))
                    checked += 1
        self.assertGreater(checked, 20)

    def test_the_reviews_examples_come_through(self):
        for text in ("Never put a secret value in it", "replacing it with where the secret lives",
                     "this would put a secret", "secrets removed before saving",
                     "Never save a credential; save where it lives; pass `--path`",
                     "run `say-once add` or /say-once:unblock r20260101-abcdef",
                     "This rule is global", "repeats rule r20260101-abcdef",
                     "Run `make test` instead"):
            out = main.build_output("UserPromptSubmit", [{"context": text}], self.proj)
            self.assertEqual(out["hookSpecificOutput"]["additionalContext"], text)

    def test_function_local_templates_survive(self):
        from say_once import backstop
        hit = backstop.Hit(os.path.join(self.proj, "CLAUDE.md"), 2, True, "k", True,
                           "github token")
        ctx = main.Ctx(self.proj, None, "unknown", None)
        text = backstop._message([hit], ctx)
        out = main.build_output("PostToolUse", [{"context": text}], self.proj)
        self.assertIn("where the secret lives", out["hookSpecificOutput"]["additionalContext"])

    def test_a_token_shaped_and_a_random_env_value_are_still_redacted(self):
        random_value = "Qz" + "7vK" + "m2Xp9" + "Lw4Rt8" + "Nb3Yc6"
        with open(os.path.join(self.proj, ".env"), "a") as f:
            f.write("API_TOKEN=%s\nOTHER=%s\n" % (gh_token(), random_value))
        secrets.clear_env_cache()
        out = main.build_output("UserPromptSubmit", [{"context": "a %s b %s" % (
            gh_token(), random_value)}], self.proj)
        text = out["hookSpecificOutput"]["additionalContext"]
        self.assertNotIn(gh_token()[:10], text)
        self.assertNotIn(random_value, text)

    def test_the_symlink_case_still_redacts_with_these_values(self):
        env_path = os.path.join(self.proj, ".env")
        with open(env_path) as f:
            env_text = f.read()
        os.remove(env_path)
        rule_id = self.add()  # saved before the .env exists: save-time scrubbing is unchanged
        with open(env_path, "w") as f:
            f.write(env_text)
        secrets.clear_env_cache()
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path, encoding="utf-8") as f:
            rule = json.load(f)
        rule["why"] = "because " + gh_token()
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rule, f)
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.rename(os.path.join(self.proj, ".say-once"), elsewhere)
        os.symlink(elsewhere, os.path.join(self.proj, ".say-once"))
        text = context_of(self.hook("SessionStart", {}))
        self.assertIn(rule_id, text)
        self.assertNotIn(gh_token()[:12], text)
        self.assertIn("say-once add", text)  # the plugin's own command is intact


class RecallScrub(ProjectCase):
    """Recalled and listed rule fields are scrubbed with every .env value, one field at a time."""

    def edit(self, rule_id, **fields):
        path = os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")
        with open(path, encoding="utf-8") as f:
            rule = json.load(f)
        rule.update(fields)
        with open(path, "w", encoding="utf-8") as f:
            json.dump(rule, f)

    def test_a_common_env_value_in_a_hand_edited_rule_is_not_written_to_claude_md(self):
        rule_id = self.add()
        self.edit(rule_id, text="login uses postgres on staging", why="postgres is the default")
        self.add("Admin login uses master here")
        self.write(".env", "DB_PASSWORD=postgres\nADMIN_PASSWORD=master\n")
        self.hook("SessionStart", {})
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            block = f.read()
        self.assertIn("login uses [secret] on staging", block)
        self.assertNotIn("postgres", block)
        self.assertNotIn("login uses master", block)
        self.assertNotIn("postgres", self.cli("list").stdout)

    def test_a_common_env_value_in_a_hand_edited_rule_is_not_recalled(self):
        sync_off(self)  # the recall lists the rules only when say-once does not write CLAUDE.md
        rule_id = self.add()
        self.edit(rule_id, text="login uses postgres on staging", why="postgres is the default")
        other = self.add("Admin login uses master here")
        self.write(".env", "DB_PASSWORD=postgres\nADMIN_PASSWORD=master\n")
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.rename(os.path.join(self.proj, ".say-once"), elsewhere)
        os.symlink(elsewhere, os.path.join(self.proj, ".say-once"))
        text = context_of(self.hook("SessionStart", {}))
        self.assertIn(rule_id, text)
        self.assertNotIn("postgres", text)
        self.assertNotIn("postgres", self.cli("list").stdout)
        # "master" is one of the plugin's own words, so only the recall's own scrub catches it.
        self.assertIn(other, text)
        self.assertNotIn("login uses master", text)
        self.assertNotIn("login uses master", self.cli("list").stdout)

    def test_the_reason_is_not_read_as_part_of_a_secret_phrase_in_the_text(self):
        cases = (("Rotate the API token every month", "policy requires it"),
                 ("Never log the password field", "audit found it"),
                 ("Use the staging secret from Vault", "copies drift"))
        for text, why in cases:
            with self.subTest(text=text):
                rule_id = self.add(text)
                self.edit(rule_id, why=why)
                recalled = context_of(self.hook("SessionStart", {}))
                self.assertIn("(why: %s;" % why, recalled)
                # Scoped rules are recalled by SessionStart too: only a CLAUDE.md block hides them.
                listed = self.cli("list").stdout
                self.assertIn("(why: %s;" % why, listed)
                self.cli("forget", rule_id)


    def test_a_skipped_rule_file_name_that_holds_a_secret_is_redacted(self):
        self.add()
        value = "Plum" + "Tree" + "42x"
        name = "the staging password is %s.json" % value
        with open(os.path.join(self.proj, ".say-once", "rules", name), "w") as f:
            f.write("not json")
        r = self.hook("SessionStart", {})
        self.assertNotIn(value, r.stdout)

    def test_an_author_name_written_as_a_sentence_is_redacted_in_the_recall(self):
        rule_id = self.add()
        value = "Plum" + "Tree" + "42x"
        self.edit(rule_id, said_by_name="the password is " + value)
        # A symlinked store: the re-scan is skipped, so only the recall's own scrub is left.
        elsewhere = os.path.join(self.tmp, "elsewhere")
        os.rename(os.path.join(self.proj, ".say-once"), elsewhere)
        os.symlink(elsewhere, os.path.join(self.proj, ".say-once"))
        text = context_of(self.hook("SessionStart", {}))
        self.assertIn(rule_id, text)
        self.assertNotIn(value, text)


class OwnWordsAreOnlyPrintableText(ProjectCase):
    def test_a_word_only_in_a_docstring_or_a_regex_is_not_the_plugins_word(self):
        text = secrets.own_text()
        for word in ("postgres", "abc123"):
            self.assertNotIn(word, text)
        self.write(".env", "DB_PASSWORD=postgres\nTOKEN=abc123\n")
        secrets.clear_env_cache()
        self.assertEqual(sorted(secrets.output_env_values(self.proj)), ["abc123", "postgres"])

    def test_a_template_inside_a_function_counts(self):
        # A word that is only in a function's string, never at module level.
        path = os.path.join(self.tmp, "zzprobe.py")
        with open(path, "w", encoding="utf-8") as f:
            f.write('"""docstringonly"""\n\n\ndef say():\n    """fnDocOnly"""\n'
                    '    return "zebraquux says %s"\n')
        spec = importlib.util.spec_from_file_location("say_once.zzprobe", path)
        mod = importlib.util.module_from_spec(spec)
        sys.modules["say_once.zzprobe"] = mod
        try:
            spec.loader.exec_module(mod)
            text = secrets.own_text()
            self.assertIn("zebraquux", text)
            self.assertNotIn("docstringonly", text)
            self.assertNotIn("fndoconly", text)
        finally:
            del sys.modules["say_once.zzprobe"]
        self.assertNotIn("zebraquux", secrets.own_text())


class TidyQuote(ProjectCase):
    def test_a_token_after_80_characters_is_not_cut_into_a_prefix(self):
        line = "x" * 80 + " " + gh_token()
        quoted = tidy.Quoter(self.proj)(line)
        self.assertNotIn(gh_token()[:8], quoted)

    def test_the_tidy_command_does_not_print_a_token_prefix(self):
        self.write("CLAUDE.md", "- " + "Run the tests with make test every time " * 2
                   + gh_token() + "\n- Run the tests with make test every time.\n")
        self.add("Run the tests with make test every time")
        r = self.cli("tidy")
        self.assertNotIn(gh_token()[:8], r.stdout)


class CliOutput(ProjectCase):
    def test_say_scrubs_what_it_prints(self):
        self.write(".env", "DB_PASSWORD=Plum" + "Tree" + "42x\n")
        ctx = main.Ctx(self.proj, None, "unknown", None)
        out = io.StringIO()
        with contextlib.redirect_stdout(out):
            remember.say(ctx, "line one\nthe value is PlumTree42x and " + gh_token())
        self.assertNotIn("PlumTree42x", out.getvalue())
        self.assertNotIn(gh_token(), out.getvalue())
        self.assertIn("line one", out.getvalue())


class NoBaseline(ProjectCase):
    """The plugin is turned on mid-session: PostToolUse runs with no SessionStart before it."""

    SESSION_2 = "123e4567-e89b-42d3-a456-000000000000"

    def setUp(self):
        super().setUp()
        self.home = os.path.join(self.tmp, "home")
        os.makedirs(self.home)
        self.write("CLAUDE.md", "# Project\n")
        self.above = os.path.join(os.path.realpath(self.tmp), "CLAUDE.md")
        self.config = os.path.join(self.home, "CLAUDE.md")
        for path in (self.above, self.config):
            with open(path, "w", encoding="utf-8") as f:
                f.write("# Notes\nthe github token is " + gh_token() + "\n")

    def sub(self, event, payload=None, session=None):
        payload = dict(payload or {})
        if session:
            payload["session_id"] = session
        return self.hook(event, payload, HOME=self.home, USERPROFILE=self.home,
                         CLAUDE_CONFIG_DIR=self.home)

    def check_one_report_then_none(self):
        r = self.sub("SessionStart", {"source": "startup"})
        text = context_of(r)
        self.assertIn(scrubbed(self.above, 120) + " line 2", text)
        self.assertIn("~/CLAUDE.md line 2", text)
        self.assertNotIn(gh_token(), r.stdout)
        # The same session again, and a later session: nothing more.
        for session in (None, self.SESSION_2):
            again = context_of(self.sub("SessionStart", {"source": "resume"}, session=session))
            self.assertNotIn("holds what looks like", again)

    def test_a_bash_call_without_a_baseline_does_not_record_what_is_above(self):
        r = self.sub("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "true"}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(context_of(r), "")
        self.check_one_report_then_none()

    def test_an_edit_above_the_project_without_a_baseline_is_not_recorded(self):
        r = self.sub("PostToolUse", {"tool_name": "Edit", "tool_input": {"file_path": self.above}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(context_of(r), "")
        self.check_one_report_then_none()

    def test_the_stop_hook_without_a_baseline_does_not_record_what_is_above(self):
        r = self.sub("Stop", {"stop_hook_active": False})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(r.stdout.strip(), "")
        self.check_one_report_then_none()


class AtomicWrite(ProjectCase):
    def setUp(self):
        super().setUp()
        os.makedirs(self.data)

    def test_it_writes_with_mode_0600_and_leaves_no_temp_file(self):
        path = os.path.join(self.data, "out.json")
        state.atomic_write(path, "{}\n")
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "{}\n")
        if sys.platform != "win32":  # docs/limits.md, Native Windows: access lists, not mode 0600
            self.assertEqual(stat.S_IMODE(os.stat(path).st_mode), 0o600)
        self.assertEqual(os.listdir(self.data), ["out.json"])

    def test_a_failed_rename_removes_the_temp_file_and_keeps_the_old_one(self):
        path = os.path.join(self.data, "out.json")
        state.atomic_write(path, "old")
        seen = []
        real = os.replace

        def boom(src, dst):
            seen.append(os.path.basename(src))
            raise OSError("no")
        os.replace = boom
        try:
            with self.assertRaises(OSError):
                state.atomic_write(path, "new")
        finally:
            os.replace = real
        self.assertTrue(seen[0].startswith(".tmp-") and seen[0].endswith(".json"), seen)
        self.assertEqual(os.listdir(self.data), ["out.json"])
        with open(path, encoding="utf-8") as f:
            self.assertEqual(f.read(), "old")


class GitHelper(ProjectCase):
    def test_every_call_sets_optional_locks_off(self):
        seen = []
        real = subprocess.run

        def spy(cmd, **kw):
            seen.append(kw["env"])
            return real(cmd, **kw)
        subprocess.run = spy
        try:
            gitrun.run(self.proj, ["--version"], 5)
            gitrun.run(self.proj, ["--version"], 5, confined=True)
        finally:
            subprocess.run = real
        self.assertEqual([e["GIT_OPTIONAL_LOCKS"] for e in seen], ["0", "0"])

    def test_remember_and_enforce_still_see_a_repository_above_the_project(self):
        # A project folder inside a repository: an unconfined call finds it, a confined one
        # (expire's) stops at the folder above the project.
        if support.NO_GIT or not support.HAS_GIT:
            self.skipTest("needs a git repository")
        sub = os.path.join(self.tmp, "repo", "app")
        os.makedirs(sub)
        subprocess.run(["git", "init", "-q", os.path.join(self.tmp, "repo")], check=True,
                       env=support.clean_env())
        env = support.clean_env()
        old = dict(os.environ)
        os.environ.update(env)
        try:
            above = gitrun.run(sub, ["rev-parse", "--show-toplevel"], 5)
            confined = gitrun.run(sub, ["rev-parse", "--show-toplevel"], 5, confined=True)
            self.assertEqual(above[0], 0)
            self.assertNotEqual(confined[0], 0)
            self.assertEqual(remember._git(sub, "rev-parse", "--is-inside-work-tree"), "true")
        finally:
            os.environ.clear()
            os.environ.update(old)

    def test_a_missing_git_is_none(self):
        self.assertIsNone(gitrun.run(os.path.join(self.tmp, "nowhere"), ["status"], 5))


if __name__ == "__main__":
    unittest.main()
