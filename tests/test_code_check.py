"""ext-2: a rule about code inside a folder carries a check (`--forbid`) and `say-once check`."""

import contextlib
import io
import json
import os
import shutil
import subprocess
import unittest
from unittest import mock

from support import gh_token, needs_git

from say_once import enforce, main, secrets, state, store
from test_enforce import EnforceCase

CODE = "print("


# A reminder first, then two strikes (ADR 0010): "don't" is not an absolute. Worded with "never",
# the rule is a block from its save under the shipped options (ADR 0022, AbsoluteCode below).
def rule_args(*extra, text="In api/ don't use print(; use logging", path="api/**", forbid=CODE):
    args = ["add", "--text", text, "--why", "stdout is lost in production", "--quote",
            "no print in api", "--by", "person"]
    if path:
        args += ["--path", path]
    if forbid is not None:
        args += ["--forbid", forbid]
    return args + list(extra)


class CodeCase(EnforceCase):
    git = True

    def setUp(self):
        super().setUp()
        self.users = self.write("api/users.py", "def find_user(uid):\n    return uid\n")
        self.debug = self.write("api/debug.py", "import os\nprint(os.name)\n")
        self.write("web/app.js", "print(1)\n")
        secrets.clear_env_cache()

    def fast(self, *args):
        out, err = io.StringIO(), io.StringIO()
        env = {"SAY_ONCE_PROJECT": self.proj}
        with mock.patch.dict(os.environ, env), contextlib.redirect_stdout(out), \
                contextlib.redirect_stderr(err):
            code = main.run_cli(list(args))
        return subprocess.CompletedProcess(args, code, out.getvalue(), err.getvalue())

    cli = fast

    def saved(self, *extra, **kw):
        r = self.fast(*rule_args(*extra, **kw))
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1], r

    def raw(self, rid):
        with open(self.rule_path(rid)) as f:
            return f.read()

    def rule_path(self, rid):
        return os.path.join(self.proj, ".say-once", "rules", rid + ".json")

    def api_edit(self, new, old="x", hook="post"):
        ti = {"file_path": self.users, "old_string": old, "new_string": new}
        return self.pre("Edit", **ti) if hook == "pre" else self.post("Edit", **ti)

    def shown_rule(self, **kw):
        rid, _ = self.saved(**kw)
        self.pre("Read", file_path=self.users)
        state.add_item(self.ctx(), "shown", rid)
        return rid

    def blocked_rule(self):
        rid = self.shown_rule()
        self.api_edit("print(x)")
        self.prompt("go on")
        out = self.api_edit("print(x)")
        self.assertEqual(self.strikes(rid), (2, "block"), out)
        return rid


class Saving(CodeCase):
    def test_add_stores_the_check_and_says_so(self):
        rid, r = self.saved()
        self.assertEqual(self.read_rule(rid)["check"],
                         {"tool": "Write", "glob": "api/**", "forbid": CODE})
        self.assertIn("backed by a check: a write that adds `print(` under `api/**`", r.stdout)
        self.assertIn("api/debug.py:2", r.stdout)
        self.assertIn("Show the person these places", r.stdout)
        self.assertNotIn("web/app.js", r.stdout)

    def test_a_path_rule_with_no_check_is_told_about_forbid(self):
        rid, r = self.saved(forbid=None, path="api/**")
        self.assertIn("`--forbid \"<the code>\"` and `--supersedes %s`" % rid, r.stdout)
        self.assertIsNone(self.read_rule(rid)["check"])  # nothing is derived from the text
        # No hint without a path, with a derived check, or with the code already given.
        for extra in (dict(forbid=None, path=None),
                      dict(forbid=None, path="api/**", text="Never edit api/, it is generated"),
                      dict()):
            self.assertNotIn("--supersedes", self.saved(**extra)[1].stdout, extra)

    def test_only_the_first_path_gets_the_check(self):
        rid, r = self.saved("--path", "web/**")
        self.assertEqual(self.read_rule(rid)["check"]["glob"], "api/**")
        self.assertIn("under `api/**`", r.stdout)

    def test_add_without_a_path_saves_nothing(self):
        r = self.fast(*rule_args(path=None))
        self.assertEqual(r.returncode, 1)
        self.assertIn("--forbid needs --path: the folder where this code is not allowed", r.stderr)
        self.assertEqual(self.rule_files(), [])

    def test_a_secret_as_the_code_saves_nothing(self):
        self.write(".env", "API_TOKEN=%s\n" % gh_token())
        secrets.clear_env_cache()
        r = self.fast(*rule_args(forbid=gh_token()))
        self.assertEqual(r.returncode, 1)
        self.assertIn("a check cannot hold a secret", r.stderr)
        self.assertEqual(self.rule_files(), [])
        self.assertNotIn(gh_token(), r.stdout + r.stderr)

    def test_a_bad_code_saves_nothing(self):
        for bad in (" print(", "print( ", "x", "a" * 81, "two\nlines"):
            with self.subTest(bad=bad):
                r = self.fast(*rule_args(forbid=bad))
                self.assertEqual(r.returncode, 1)
                self.assertEqual(self.rule_files(), [])

    def test_store_refuses_forbid_with_a_prefix(self):
        with self.assertRaises(store.RuleError):
            store.Store(self.proj).add({
                "text": "t", "check": {"tool": "Bash", "prefix": "make", "forbid": CODE}})

    def test_a_rule_without_forbid_loads_as_before(self):
        rid, _ = self.saved(forbid=None, path="api/**")
        self.assertIsNone(self.read_rule(rid)["check"])
        self.assertEqual(self.fast("list").returncode, 0)

    def test_list_shows_the_check(self):
        self.saved()
        out = self.fast("list").stdout
        self.assertIn("    check: forbids print( in api/**", out)

    def test_many_places_are_cut_at_five(self):
        self.write("api/many.py", "".join("print(%d)\n" % i for i in range(8)))
        _, r = self.saved()
        self.assertEqual(r.stdout.count("api/many.py:") + r.stdout.count("api/debug.py:"), 5)
        self.assertIn("and 4 more", r.stdout)


class Secrets(CodeCase):
    def test_strike_forbid_secret_leaves_the_file_alone(self):
        rid, _ = self.saved()
        self.write(".env", "API_TOKEN=%s\n" % gh_token())
        secrets.clear_env_cache()
        before = self.raw(rid)
        r = self.fast("strike", rid, "--path", "api/**", "--forbid", gh_token())
        self.assertEqual(r.returncode, 1)
        self.assertIn("a check cannot hold a secret", r.stderr)
        self.assertEqual(self.raw(rid), before)

    def test_strike_forbid_needs_a_path(self):
        rid, _ = self.saved()
        r = self.fast("strike", rid, "--command", "make", "--forbid", CODE)
        self.assertEqual(r.returncode, 2 if "usage" in r.stderr else 1)
        self.assertEqual(self.strikes(rid), (0, "remind"))

    def hand_edit(self, rid, code):
        path = self.rule_path(rid)
        with open(path) as f:
            rec = json.load(f)
        rec["check"]["forbid"] = code
        with open(path, "w") as f:
            json.dump(rec, f)

    def test_rescan_scrubs_a_token_shape(self):
        rid, _ = self.saved()
        self.hand_edit(rid, gh_token())
        store.Store(self.proj).rescan()
        self.assertEqual(self.read_rule(rid)["check"]["forbid"], "[secret]")
        for cmd in (("list",), ("check",)):
            r = self.fast(*cmd)
            self.assertNotIn(gh_token(), r.stdout + r.stderr)

    def test_list_and_check_scrub_before_any_rescan(self):
        rid, _ = self.saved()
        self.hand_edit(rid, gh_token())
        for cmd in (("list",), ("check",)):
            r = self.fast(*cmd)
            self.assertNotIn(gh_token(), r.stdout + r.stderr)
        self.assertIn("check: forbids [secret] in", self.fast("list").stdout)

    def test_a_short_env_value_that_is_a_plugin_word(self):
        # `say` leaves such a value out of its own pass; the fields are scrubbed one by one.
        rid, _ = self.saved()
        self.write(".env", "DB_PASSWORD=pass\n")
        secrets.clear_env_cache()
        self.hand_edit(rid, "pass")
        self.assertIn("check: forbids [secret] in", self.fast("list").stdout)
        out = self.fast("check")
        self.assertNotIn("forbids pass", out.stdout)
        self.assertIn("holds a secret", out.stdout)
        self.assertEqual(out.returncode, 0)

    def test_a_token_next_to_the_code_is_never_printed(self):
        self.write("api/leak.py", "print('%s')\n" % gh_token())
        _, added = self.saved()
        r = self.fast("check")
        self.assertIn("api/leak.py:1", r.stdout)
        self.assertNowhere(gh_token(), r, added)


class Strikes(CodeCase):
    def test_two_strikes_then_a_deny_naming_the_rule_and_the_code(self):
        rid = self.shown_rule()
        out = self.api_edit("print(x)")
        self.assertIn("strike 1 of 2", out["additionalContext"])
        self.prompt("go on")
        out = self.api_edit("print(x)")
        self.assertIn("strike 2 of 2", out["additionalContext"])
        self.assertEqual(self.strikes(rid), (2, "block"))
        self.prompt("next")
        out = self.api_edit("print(x)", hook="pre")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("blocked by rule %s" % rid, out["permissionDecisionReason"])
        self.assertIn("adding `print(` under `api/**`", out["permissionDecisionReason"])

    def test_other_edits_in_the_folder_go_through(self):
        self.blocked_rule()
        self.assertEqual(self.api_edit("# a comment", hook="pre"), {})
        # An existing line kept: one print( in old_string and in new_string.
        self.assertEqual(self.api_edit("print(y)  # kept", old="print(y)", hook="pre"), {})
        self.assertEqual(self.api_edit("print(a)", old="print(a); print(b)", hook="pre"), {})
        self.assertEqual(self.pre("Edit", file_path=os.path.join(self.proj, "web", "app.js"),
                                  old_string="x", new_string="print(1)"), {})
        self.assertEqual(self.pre("Read", file_path=self.users), {})

    def test_a_second_copy_is_refused(self):
        self.blocked_rule()
        out = self.api_edit("print(a); print(b)", old="print(a)", hook="pre")
        self.assertEqual(out["permissionDecision"], "deny")

    def test_multiedit_sums_its_edits(self):
        self.blocked_rule()
        add = [{"old_string": "a", "new_string": "print(a)"}]
        out = self.pre("MultiEdit", file_path=self.users, edits=add)
        self.assertEqual(out["permissionDecision"], "deny")
        keep = [{"old_string": "print(a)", "new_string": "print(b)"},
                {"old_string": "z", "new_string": "y"}]
        self.assertEqual(self.pre("MultiEdit", file_path=self.users, edits=keep), {})

    def test_a_new_untracked_file_with_the_code_is_denied(self):
        self.blocked_rule()
        new = os.path.join(self.proj, "api", "brand_new.py")
        out = self.pre("Write", file_path=new, content="print(1)\n")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertEqual(self.pre("Write", file_path=new, content="x = 1\n"), {})

    def test_a_write_that_keeps_old_code_is_not_a_break(self):
        self.blocked_rule()
        kept = "import os\nprint(os.name)\nx = 1\n"
        self.assertEqual(self.pre("Write", file_path=self.debug, content=kept), {})
        more = kept + "print(2)\n"
        self.assertEqual(self.pre("Write", file_path=self.debug, content=more)
                         ["permissionDecision"], "deny")

    def test_write_strikes_use_the_original_file_of_the_response(self):
        rid = self.shown_rule()
        post = lambda content, original: self.run_hook("PostToolUse", {  # noqa: E731
            "tool_name": "Write", "tool_input": {"file_path": self.debug, "content": content},
            "tool_response": {"type": "update", "originalFile": original}})
        self.assertIn("strike 1 of 2", post("print(1)\nprint(2)\n", "print(1)\n")
                      ["additionalContext"])
        self.assertEqual(self.strikes(rid), (1, "remind"))
        self.prompt("again")
        # The same count as before: not a strike. A new file (originalFile null): a strike.
        self.assertEqual(post("print(1)\nx\n", "print(1)\n"), {})
        self.assertEqual(self.strikes(rid), (1, "remind"))
        post("print(1)\n", None)
        self.assertEqual(self.strikes(rid), (2, "block"))

    def test_a_write_response_without_original_file_is_no_strike(self):
        rid = self.shown_rule()
        self.run_hook("PostToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": self.debug, "content": "print(1)\n"}})
        self.assertEqual(self.strikes(rid), (0, "remind"))

    def test_bash_is_neither_denied_nor_struck(self):
        rid = self.blocked_rule()
        cmd = "echo 'print(1)' >> api/x.py"
        self.assertEqual(self.pre("Bash", command=cmd), {})
        self.prompt("another turn")
        self.assertEqual(self.post("Bash", command=cmd), {})
        self.assertEqual(self.strikes(rid), (2, "block"))

    def test_instruction_files_are_not_code(self):
        self.blocked_rule()
        md = os.path.join(self.proj, "api", "CLAUDE.md")
        self.assertEqual(self.pre("Write", file_path=md, content="never use print(\n"), {})

    def test_an_edit_without_the_code_is_no_strike(self):
        rid = self.shown_rule()
        self.assertEqual(self.api_edit("# plain"), {})
        self.assertEqual(self.strikes(rid), (0, "remind"))


class AbsoluteCode(CodeCase):
    def test_a_never_rule_with_code_refuses_the_first_copy(self):
        rid, r = self.saved(text="In api/ never use print(; use logging")
        self.assertEqual(self.strikes(rid), (0, "block"))
        self.assertIn("refused from the first", r.stdout)
        self.prompt("go on")
        out = self.api_edit("print(x)", hook="pre")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertEqual(self.api_edit("# a comment", hook="pre"), {})


class StrikeCli(CodeCase):
    def test_strike_with_another_glob_keeps_the_code(self):
        rid, _ = self.saved()
        r = self.fast("strike", rid, "--path", "api/*.py", "--why", "added a print")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read_rule(rid)["check"],
                         {"tool": "Write", "glob": "api/*.py", "forbid": CODE})

    def test_strike_with_forbid_sets_it(self):
        rid = self.add("Never use print( in api", "--path", "api/**")
        r = self.cli("strike", rid, "--path", "api/**", "--forbid", CODE)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read_rule(rid)["check"]["forbid"], CODE)

    def test_a_command_strike_replaces_the_code_check(self):
        rid, _ = self.saved()
        self.fast("strike", rid, "--command", "make lint")
        self.assertEqual(self.read_rule(rid)["check"], {"tool": "Bash", "prefix": "make lint"})

    def test_strike_forbid_alone_fails(self):
        rid, _ = self.saved()
        r = self.fast("strike", rid, "--forbid", CODE)
        self.assertEqual(r.returncode, 1)
        self.assertIn("--forbid needs --path", r.stderr)

    def test_the_cue_line_teaches_forbid(self):
        self.saved()
        out = self.prompt("you did it again, I told you")
        self.assertIn("add `--forbid", out.get("additionalContext", ""))


class Scan(CodeCase):
    def test_check_lists_the_place_and_exits_1(self):
        self.saved()
        r = self.fast("check")
        self.assertEqual(r.returncode, 1)
        self.assertIn("api/debug.py:2", r.stdout)
        self.assertNotIn("web/app.js", r.stdout)
        self.assertNotIn("os.name", r.stdout)  # no file content

    def test_not_listed(self):
        self.write("api/.env", "print(1)\n")
        self.write("api/CLAUDE.md", "never use print(\n")
        self.write("api/blob.bin", "print(\0\n")
        self.write("api/huge.py", "print(\n" + "x" * (enforce.SCAN_READ_MAX + 10))
        os.symlink(self.debug, os.path.join(self.proj, "api", "link.py"))
        self.write("api/node_modules/m.py", "print(1)\n")
        self.saved()
        r = self.fast("check")
        self.assertEqual([l.strip() for l in r.stdout.splitlines() if ":" in l and "/" in l
                          and l.startswith("  ")], ["api/debug.py:2"])

    @needs_git
    def test_an_ignored_folder_is_not_listed(self):
        self.write(".gitignore", "dist/\n")
        self.write("api/dist/x.py", "print(1)\n")
        self.saved()
        r = self.fast("check")
        self.assertIn("api/debug.py:2", r.stdout)
        self.assertNotIn("dist", r.stdout)

    def test_a_bare_folder_path_finds_the_files(self):
        self.saved(path="api")
        self.assertIn("api/debug.py:2", self.fast("check").stdout)

    def test_exits_0_when_fixed(self):
        self.saved()
        self.write("api/debug.py", "import os\nlogging.info(os.name)\n")
        r = self.fast("check")
        self.assertEqual(r.returncode, 0)
        self.assertIn("no file breaks a code check (1 rule checked)", r.stdout)

    def test_no_code_rule(self):
        r = self.fast("check")
        self.assertEqual((r.returncode, r.stdout.strip()), (0, "no rule has a code check"))

    def test_the_scan_stops_at_its_cap_and_says_so(self):
        self.saved()
        with mock.patch.object(enforce, "SCAN_MAX_FILES", 1):
            r = self.fast("check")
        self.assertIn("The scan stopped early", r.stdout)

    def test_the_walk_outside_git(self):
        # No repository: walk from the glob's folder.
        shutil.rmtree(os.path.join(self.proj, ".git"), ignore_errors=True)
        self.saved()
        r = self.fast("check")
        self.assertIn("api/debug.py:2", r.stdout)
        self.assertNotIn("web/app.js", r.stdout)

    def test_a_forgotten_rule_is_not_checked(self):
        rid, _ = self.saved()
        self.fast("forget", rid)
        self.assertEqual(self.fast("check").stdout.strip(), "no rule has a code check")


if __name__ == "__main__":
    unittest.main()
