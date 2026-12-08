"""S2: scoped rules come up only in their scope, and the first write in scope is refused once."""

import json
import os
import unittest
from unittest import mock

from support import UUID, ProjectCase, gh_token

from say_once import main, scope, state, store
from say_once.main import Ctx


class Glob(unittest.TestCase):
    def test_double_star(self):
        self.assertTrue(scope.glob_match("api/**", "api/app.py"))
        self.assertTrue(scope.glob_match("api/**", "api/v1/deep/x.py"))
        self.assertTrue(scope.glob_match("**/*.py", "a/b/c.py"))
        self.assertTrue(scope.glob_match("**/*.py", "c.py"))
        self.assertTrue(scope.glob_match("src/**/test_*.py", "src/test_a.py"))
        self.assertFalse(scope.glob_match("api/**", "web/index.html"))
        self.assertFalse(scope.glob_match("api/**", "apix/app.py"))

    def test_star_and_question_stay_in_one_folder(self):
        self.assertTrue(scope.glob_match("src/*.ts", "src/a.ts"))
        self.assertFalse(scope.glob_match("src/*.ts", "src/a/b.ts"))
        self.assertTrue(scope.glob_match("a?c.py", "abc.py"))
        self.assertFalse(scope.glob_match("a?c.py", "a/c.py"))

    def test_braces(self):
        self.assertTrue(scope.glob_match("src/{api,web}/*.py", "src/web/x.py"))
        self.assertFalse(scope.glob_match("src/{api,web}/*.py", "src/db/x.py"))
        self.assertTrue(scope.glob_match("*.{js,ts}", "a.ts"))

    def test_folder_patterns(self):
        self.assertTrue(scope.glob_match("api/", "api/x/y.py"))
        root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        self.assertTrue(scope.glob_match("tests", "tests/test_scope.py", root))
        self.assertFalse(scope.glob_match("tests", "tests/test_scope.py"))

    def test_outside_root_and_case(self):
        self.assertFalse(scope.glob_match("**", None))
        self.assertFalse(scope.glob_match("**", "../x.py"))
        self.assertFalse(scope.glob_match("API/**", "api/app.py"))

    def test_in_scope_folders(self):
        self.assertTrue(scope.in_scope("api/**", "api"))
        self.assertFalse(scope.in_scope("api/**", ""))
        self.assertFalse(scope.in_scope("api/v1/**", "api"))
        self.assertFalse(scope.in_scope("api/*.py", "api"))

    def test_relpath(self):
        self.assertEqual(scope.relpath_of("/p/api/app.py", "/p"), "api/app.py")
        self.assertEqual(scope.relpath_of("app.py", "/p", "/p/api"), "api/app.py")
        self.assertEqual(scope.relpath_of("..\\api\\x", "/p", "/p/web"), "api/x")
        self.assertIsNone(scope.relpath_of("/other/api/app.py", "/p"))


class Commands(unittest.TestCase):
    def test_segments(self):
        segs = scope.split_segments("a && b || c; d | e\nf")
        self.assertEqual([s[0] for s in segs], ["a", "b", "c", "d", "e", "f"])

    def test_assignments_and_export(self):
        self.assertEqual(scope.strip_assignments(["A=1", "B=x", "make", "deploy"]),
                         ["make", "deploy"])
        self.assertEqual(scope.strip_assignments(["export", "A=1"]), [])
        segs = [scope.strip_assignments(s) for s in
                scope.split_segments("export ENV=prod; DEBUG=1 make deploy")]
        self.assertEqual(segs, [[], ["make", "deploy"]])

    def test_prefix(self):
        self.assertTrue(scope.prefix_matches("make deploy", ["make", "deploy", "-j2"]))
        self.assertFalse(scope.prefix_matches("make deploy", ["make", "deployment"]))
        self.assertFalse(scope.prefix_matches("make deploy", ["make"]))

    def test_read_or_write(self):
        def kinds(cmd):
            return [k for k, _, _ in scope.bash_touches(cmd, "/p", "/p")]
        self.assertEqual(kinds("cd api && cat app.py"), ["cd", "read"])
        self.assertEqual(kinds("cat > api/new.py"), ["write"])
        self.assertEqual(kinds("ls api > out"), ["write"])
        self.assertEqual(kinds("git log -- api/x | head"), ["read", "read"])
        self.assertEqual(kinds("git checkout api/x"), ["write"])
        self.assertEqual(kinds("sed -n 1p api/x"), ["read"])
        self.assertEqual(kinds("sed -i s/a/b/ api/x"), ["write"])
        self.assertEqual(kinds("find api -delete"), ["write"])
        self.assertEqual(kinds("python3 api/app.py"), ["write"])

    def test_paths_in_a_command(self):
        (_, rels, _), = scope.bash_touches(
            "curl https://x.example/api/v1 --out=api/a.json 2>&1", "/p", "/p")
        self.assertEqual(rels, ["api/a.json"])
        _, (_, rels, _) = scope.bash_touches("cd api && cat ./sub/app.py", "/p", "/p")
        self.assertEqual(rels, ["api/sub/app.py"])

    def test_heredoc_body_is_not_a_command(self):
        touches = scope.bash_touches("cat > web/x <<EOF\nmake deploy api/y\nEOF", "/p", "/p")
        self.assertEqual(touches, [("write", ["web/x"], ["cat"])])


class Keywords(unittest.TestCase):
    def test_whole_word_case_insensitive(self):
        self.assertTrue(scope.keyword_in("deploy", "Please DEPLOY it"))
        self.assertFalse(scope.keyword_in("deploy", "the deployment"))
        self.assertTrue(scope.keyword_in("C++", "a c++ question"))


class ScopeCase(ProjectCase):
    """Handlers in-process through main.dispatch, with the same env a hook gets."""

    def setUp(self):
        super().setUp()
        self.write("api/app.py", "x = 1\n")
        self.write("web/index.html", "<title>x</title>\n")

    def rule(self, text="Every handler validates input with validate_payload", **scope_):
        fields = {"text": text, "why": "bad input crashed production", "said_by": "person",
                  "source": {"session_id": "unknown", "quote": ""},
                  "scope": {"paths": scope_.get("paths", []),
                            "commands": scope_.get("commands", []),
                            "keywords": scope_.get("keywords", [])}}
        return store.Store(self.proj).add(fields)["id"]

    def run_hook(self, event, payload, data=True):
        payload = dict(payload, session_id=UUID, cwd=payload.get("cwd", self.proj))
        env = {"CLAUDE_PROJECT_DIR": self.proj}
        if data:
            env["CLAUDE_PLUGIN_DATA"] = data if isinstance(data, str) else self.data
        with mock.patch.dict(os.environ, env):
            if not data:
                os.environ.pop("CLAUDE_PLUGIN_DATA", None)
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def data_text(self):
        chunks = []
        for dirpath, _, files in os.walk(self.data):
            for name in files:
                with open(os.path.join(dirpath, name), errors="replace") as f:
                    chunks.append(f.read())
        return "\n".join(chunks)

    def pre(self, tool, data=True, **tool_input):
        return self.run_hook("PreToolUse", {"tool_name": tool, "tool_input": tool_input}, data)


class Hooks(ScopeCase):
    def test_read_brings_rule_once(self):
        rid = self.rule(paths=["api/**"])
        out = self.pre("Read", file_path=os.path.join(self.proj, "api", "app.py"))
        self.assertIn("validate_payload", out.get("additionalContext", ""))
        self.assertIn("`api/**`", out["additionalContext"])
        self.assertIn(rid, out["additionalContext"])
        self.assertNotIn("permissionDecision", out)
        self.assertEqual(self.pre("Read", file_path=os.path.join(self.proj, "api", "app.py")), {})

    def test_read_elsewhere_brings_nothing(self):
        self.rule(paths=["api/**"])
        self.assertEqual(self.pre("Read", file_path=os.path.join(self.proj, "web", "index.html")),
                         {})
        self.assertEqual(self.pre("Grep", pattern="x"), {})
        self.assertEqual(self.pre("Glob", pattern="**/*.py"), {})
        self.assertEqual(self.pre("Bash", command="find . -name '*.py'"), {})

    def test_glob_and_grep_into_scope(self):
        self.rule(paths=["api/**"])
        self.assertIn("validate_payload",
                      self.pre("Glob", pattern="api/**/*.py").get("additionalContext", ""))
        self.rule("second rule", paths=["api/*.py"])
        out = self.pre("Grep", pattern="x", path=os.path.join(self.proj, "api"), glob="*.py")
        self.assertEqual(out, {})  # `api` is not in scope of `api/*.py`; the glob is a filter

    def test_first_write_refused_then_retry_allowed(self):
        rid = self.rule(paths=["api/**"])
        path = os.path.join(self.proj, "api", "new.py")
        out = self.pre("Write", file_path=path, content="y = 2\n")
        self.assertEqual(out["permissionDecision"], "deny")
        reason = out["permissionDecisionReason"]
        self.assertIn("say-once: before this, the rule for `api/**`: Every handler validates", reason)
        self.assertIn("why: bad input crashed production; the person, ", reason)
        self.assertIn("id %s). This is a reminder, not a block: if your call follows the rule, make it again and it goes through." % rid, reason)
        self.assertEqual(self.pre("Write", file_path=path, content="y = 2\n"), {})
        c = Ctx(self.proj, os.path.join(self.data, os.listdir(self.data)[0]), UUID, None)
        self.assertTrue(scope.was_shown(c, rid))
        self.assertTrue(state.has_item(c, "refused", rid))

    def test_rule_shown_by_a_read_never_refuses(self):
        self.rule(paths=["api/**"])
        self.pre("Read", file_path=os.path.join(self.proj, "api", "app.py"))
        self.assertEqual(self.pre("Edit", file_path=os.path.join(self.proj, "api", "app.py"),
                                  old_string="x", new_string="y"), {})

    def test_bash_cat_is_a_read_python_is_a_command(self):
        self.rule(paths=["api/**"])
        out = self.pre("Bash", command="cat api/app.py")
        self.assertIn("validate_payload", out.get("additionalContext", ""))
        self.assertNotIn("permissionDecision", out)
        self.rule("second rule", paths=["api/**"])
        out = self.pre("Bash", command="cd api && python3 app.py")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("second rule", out["permissionDecisionReason"])
        self.assertNotIn("validate_payload", out["permissionDecisionReason"])

    def test_cd_then_cat_is_a_read_redirect_is_a_write(self):
        self.rule(paths=["api/**"])
        out = self.pre("Bash", command="cd api && cat app.py")
        self.assertNotIn("permissionDecision", out)
        self.assertIn("validate_payload", out["additionalContext"])
        self.rule("second rule", paths=["api/**"])
        out = self.pre("Bash", command="cat > api/new.py <<EOF\nx = 1\nEOF")
        self.assertEqual(out["permissionDecision"], "deny")

    def test_command_prefix_refuses_once(self):
        self.rule("Deploy only from main", commands=["make deploy"])
        self.assertEqual(self.pre("Bash", command="make test"), {})
        out = self.pre("Bash", command="git pull && ENV=prod make deploy")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("the rule for `make deploy`: Deploy only from main",
                      out["permissionDecisionReason"])
        self.assertEqual(self.pre("Bash", command="make deploy"), {})

    def test_keyword_on_prompt(self):
        self.rule("Billing amounts are integer cents", keywords=["billing"])
        out = self.run_hook("UserPromptSubmit", {"prompt": "Fix the Billing page"})
        self.assertIn("the rule for `billing`: Billing amounts are integer cents",
                      out.get("additionalContext", ""))
        out = self.run_hook("UserPromptSubmit", {"prompt": "Fix the Billing page"})
        self.assertNotIn("integer cents", out.get("additionalContext", ""))
        out = self.run_hook("UserPromptSubmit", {"prompt": "Fix the billings page"})
        self.assertNotIn("integer cents", out.get("additionalContext", ""))

    def test_global_rule_never_here(self):
        self.rule("Use tabs")
        self.assertEqual(self.pre("Write", file_path=os.path.join(self.proj, "api", "a.py")), {})
        self.assertEqual(self.pre("Bash", command="make deploy"), {})
        out = self.run_hook("UserPromptSubmit", {"prompt": "use tabs"})
        self.assertNotIn("Use tabs", out.get("additionalContext", ""))

    def test_bundled_rules(self):
        self.rule("rule one", paths=["api/**"])
        self.rule("rule two", paths=["api/*.py"])
        out = self.pre("Write", file_path=os.path.join(self.proj, "api", "x.py"))
        lines = out["permissionDecisionReason"].splitlines()
        self.assertEqual(len(lines), 2)
        self.assertTrue(all(line.startswith("say-once: before this") for line in lines))

    def test_only_active_rules(self):
        rid = self.rule(paths=["api/**"])
        store.Store(self.proj).update(rid, {"status": "retired"})
        self.assertEqual(self.pre("Write", file_path=os.path.join(self.proj, "api", "a.py")), {})

    def test_expire_applies_hook(self):
        self.rule(paths=["api/**"])
        with mock.patch.object(scope.expire, "applies", lambda rule, ctx: False):
            self.assertEqual(self.pre("Read", file_path=os.path.join(self.proj, "api", "a.py")),
                             {})

        def boom(rule, ctx):
            raise RuntimeError("bug")
        with mock.patch.object(scope.expire, "applies", boom):
            with self.assertRaises(RuntimeError):
                scope.applies({}, None)
            out = self.pre("Read", file_path=os.path.join(self.proj, "api", "a.py"))
        # The handler's own catch-all takes it, as for any other error in it: no rule is shown.
        self.assertNotIn("validate_payload", out.get("additionalContext", ""))

    def test_no_data_dir_never_denies(self):
        self.rule(paths=["api/**"])
        for _ in range(2):
            out = self.pre("Write", data=False, file_path=os.path.join(self.proj, "api", "a.py"))
            self.assertNotIn("permissionDecision", out)
            self.assertIn("validate_payload", out["additionalContext"])

    def test_unwritable_data_dir_never_denies(self):
        self.rule(paths=["api/**"])
        blocker = os.path.join(self.tmp, "not-a-folder")
        with open(blocker, "w") as f:
            f.write("x")
        out = self.pre("Write", data=blocker, file_path=os.path.join(self.proj, "api", "a.py"))
        self.assertNotIn("permissionDecision", out)
        self.assertIn("validate_payload", out["additionalContext"])

    def test_full_shown_list_never_denies(self):
        self.rule(paths=["api/**"])
        self.pre("Read", file_path=os.path.join(self.proj, "web", "index.html"))  # makes the dir
        with mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": self.proj,
                                          "CLAUDE_PLUGIN_DATA": self.data}):
            c = main.build_ctx(True, {"session_id": UUID})
        state.set(c, "shown", ["r20260101-%06x" % i for i in range(500)])
        out = self.pre("Write", file_path=os.path.join(self.proj, "api", "a.py"))
        self.assertNotIn("permissionDecision", out)
        self.assertIn("validate_payload", out["additionalContext"])

    def test_path_outside_root(self):
        self.rule(paths=["**"])
        self.assertEqual(self.pre("Write", file_path=os.path.join(self.tmp, "elsewhere.py")), {})

    def test_realpath_root(self):
        link = os.path.join(self.tmp, "link")
        os.symlink(self.proj, link)
        self.rule(paths=["api/**"])
        out = self.pre("Read", file_path=os.path.join(link, "api", "app.py"))
        # The owner's answer of 2026-12-06 reverses the S2 limit: a file path that reaches the
        # project through a link counts as inside.
        self.assertIn("validate_payload", out.get("additionalContext", ""))
        # The first rule was shown by the link read; a second rule is shown by the real path.
        self.rule(text="Every handler logs with log_call", paths=["api/**"])
        out = self.pre("Read", file_path=os.path.join(os.path.realpath(self.proj), "api", "x"))
        self.assertIn("log_call", out.get("additionalContext", ""))

    def test_rules_for_call(self):
        rid = self.rule(paths=["api/**"])
        c = Ctx(self.proj, None, UUID, None)
        hits = scope.rules_for_call({"tool_name": "Bash", "tool_input": {
            "command": "cat api/app.py; touch api/new.py"}, "cwd": self.proj}, c)
        self.assertEqual([(r["id"], s, k) for r, s, k in hits], [(rid, "api/**", "write")])



class SayOnceExempt(ScopeCase):
    """fix1: a segment that runs say-once itself is not judged on its paths or prefixes."""

    def setUp(self):
        super().setUp()
        self.rule("Leave legacy alone", paths=["web/legacy/**"])

    def assertRefused(self, command):
        out = self.pre("Bash", command=command)
        self.assertEqual(out.get("permissionDecision"), "deny", command)
        self.assertIn("Leave legacy alone", out["permissionDecisionReason"])
        self.assertEqual(self.pre("Bash", command=command), {}, command)

    def test_say_once_path_argument_is_not_refused(self):
        for command in (
                "say-once add --text t --quote q --by person --path 'web/legacy/**'",
                "FOO=1 say-once add --text t --quote q --by person --path web/legacy/",
                '"${CLAUDE_PLUGIN_ROOT}/bin/say-once" add --text t --quote q --by person '
                "--path 'web/legacy/**'",
                "python3 /opt/plugin/lib/say_once_run.py add --path web/legacy/x",
                "python ./lib/say_once_run.py list web/legacy/x"):
            with self.subTest(command=command):
                hits = scope.rules_for_call({"tool_name": "Bash", "tool_input": {
                    "command": command}, "cwd": self.proj}, Ctx(self.proj, None, UUID, None))
                self.assertEqual(hits, [])
        self.assertEqual(self.pre("Bash", command="say-once add --text t --quote q --by person "
                                                  "--path 'web/legacy/**'"),
                         {"hookEventName": "PreToolUse", "permissionDecision": "allow",
                          "permissionDecisionReason":
                          "say-once own command that only reads or saves a rule"})

    def test_other_segments_are_still_judged(self):
        self.assertRefused("say-once list; echo x > web/legacy/y")

    def test_say_once_redirect_is_still_judged(self):
        self.assertRefused("say-once list > web/legacy/y")

    def test_name_elsewhere_in_a_segment_does_not_count(self):
        self.assertRefused("cp x/say_once_run.py web/legacy/y")

    def test_backtick_substitution_is_still_judged(self):
        self.assertRefused("say-once list `cp a web/legacy/y`")

    def test_process_substitution_is_still_judged(self):
        self.assertRefused("say-once list >(tee web/legacy/y)")

    def test_process_substitution_after_redirect_is_still_judged(self):
        self.assertRefused("say-once list > >(tee web/legacy/y)")

    def test_process_substitution_after_stderr_redirect_is_still_judged(self):
        self.assertRefused("say-once list 2> >(tee web/legacy/y)")

    def test_process_substitution_after_append_is_still_judged(self):
        self.assertRefused("say-once list >> >(tee web/legacy/y)")

    def test_process_substitution_after_input_redirect_is_still_judged(self):
        self.assertRefused("say-once list < <(cp a web/legacy/y)")

class Attack(ScopeCase):
    def test_tool_input_and_prompt_never_stored(self):
        token = gh_token()
        self.rule(paths=["api/**"])
        self.rule("kw rule", keywords=["deploy"])
        self.pre("Bash", command="TOKEN=%s python3 api/app.py %s" % (token, token))
        self.pre("Write", file_path=os.path.join(self.proj, "api", token + ".py"), content=token)
        self.run_hook("UserPromptSubmit", {"prompt": "deploy with %s" % token})
        self.assertTrue(os.listdir(self.data))
        self.assertNowhere(token)

    def test_hand_edited_rule_is_scrubbed_on_the_way_out(self):
        value = "Plum" + "Orchard" + "77x"
        self.write(".env", "DB_PASSWORD=%s\n" % value)
        rid = self.rule(paths=["api/**"])
        path = os.path.join(self.proj, ".say-once", "rules", rid + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["text"] = "connect with %s and %s" % (value, gh_token())
        with open(path, "w") as f:
            json.dump(rec, f)
        r = self.hook("PreToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "api", "a.py"), "content": "x"}})
        self.assertIn("connect with [secret] and [secret]", r.stdout)
        for needle in (value, gh_token()):
            self.assertNotIn(needle, r.stdout + r.stderr)
            self.assertNotIn(needle, self.data_text())


class Subprocess(ScopeCase):
    """The real hook path, kept to two runs for speed."""

    def test_read_then_write_through_the_binary(self):
        self.rule(paths=["api/**"])
        r = self.hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, "api", "app.py")}})
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)["hookSpecificOutput"]
        self.assertEqual(out["hookEventName"], "PreToolUse")
        self.assertIn("validate_payload", out["additionalContext"])
        r = self.hook("PreToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "api", "new.py"), "content": "x"}})
        self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
