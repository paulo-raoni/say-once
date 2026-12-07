"""The dispatcher in-process: the JSON shape per event, merging, caps and fail-open."""

import io
import json
import os
import re
import shutil
import sys
import tempfile
import types
import unittest
from unittest import mock

import support  # noqa: F401
from support import UUID, gh_token

from say_once import main


def fake(**handlers):
    mod = types.ModuleType("fake")
    for name, fn in handlers.items():
        setattr(mod, name, fn)
    return mod


class DispatchCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-disp-")
        if not support.NO_GIT:
            os.makedirs(os.path.join(self.tmp, ".git"))
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        env["CLAUDE_PROJECT_DIR"] = self.tmp
        self.env = mock.patch.dict(os.environ, env, clear=True)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def run_with(self, modules, event, payload):
        """Run the hook with only `modules` ({name: module}) loaded; return (code, out, err)."""
        def load(name):
            return modules.get(name)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(main, "_load", load), mock.patch.object(sys, "stdout", out), \
                mock.patch.object(sys, "stderr", err):
            code = main.run_hook(event, io.StringIO(json.dumps(payload)))
        return code, out.getvalue(), err.getvalue()


class EventShapes(DispatchCase):
    """One test per event, checked against the hooks reference."""

    def ctx_only(self, event):
        mod = fake(**{"on_" + event: lambda p, c: {"context": "hello"}})
        code, out, err = self.run_with({"remember": mod}, event, {"session_id": UUID})
        self.assertEqual((code, err), (0, ""))
        data = json.loads(out)
        self.assertEqual(data, {"hookSpecificOutput": {"hookEventName": event,
                                                       "additionalContext": "hello"}})

    def test_session_start(self):
        self.ctx_only("SessionStart")

    def test_user_prompt_submit(self):
        self.ctx_only("UserPromptSubmit")

    def test_post_tool_use(self):
        self.ctx_only("PostToolUse")

    def test_post_tool_use_failure(self):
        self.ctx_only("PostToolUseFailure")

    def test_pre_tool_use_deny(self):
        mods = {"guard": fake(on_PreToolUse=lambda p, c: {"deny": "no"}),
                "remember": fake(on_PreToolUse=lambda p, c: {"deny": "never", "context": "c"})}
        _, out, _ = self.run_with(mods, "PreToolUse", {})
        self.assertEqual(json.loads(out), {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "deny",
            "permissionDecisionReason": "no\nnever", "additionalContext": "c"}})

    def test_stop_block(self):
        mod = fake(on_Stop=lambda p, c: {"block": "save it", "context": "ignored"})
        _, out, _ = self.run_with({"remember": mod}, "Stop", {})
        self.assertEqual(json.loads(out), {"decision": "block", "reason": "save it"})

    def test_wrong_event_keys_ignored(self):
        mod = fake(on_UserPromptSubmit=lambda p, c: {"deny": "x", "block": "y"},
                   on_Stop=lambda p, c: {"context": "only context"})
        self.assertEqual(self.run_with({"remember": mod}, "UserPromptSubmit", {})[1], "")
        self.assertEqual(self.run_with({"remember": mod}, "Stop", {})[1], "")

    def test_no_answer_no_output(self):
        self.assertEqual(self.run_with({}, "SessionStart", {}), (0, "", ""))
        self.assertEqual(self.run_with({}, "NotAnEvent", {}), (0, "", ""))

    def test_context_capped(self):
        mods = {"guard": fake(on_SessionStart=lambda p, c: {"context": "a" * 6000}),
                "remember": fake(on_SessionStart=lambda p, c: {"context": "b" * 6000})}
        _, out, _ = self.run_with(mods, "SessionStart", {})
        ctx = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertLessEqual(len(ctx), main.CONTEXT_MAX)
        self.assertTrue(ctx.startswith("a"))

    def test_ctx_fields(self):
        seen = {}

        def grab(p, c):
            seen.update(root=c.root, data=c.data_dir, sid=c.session_id, now=c.now)
        self.run_with({"remember": fake(on_SessionStart=grab)}, "SessionStart",
                      {"session_id": UUID})
        self.assertEqual(seen["root"], self.tmp)
        self.assertIsNone(seen["data"])  # no CLAUDE_PLUGIN_DATA: state is a no-op
        self.assertEqual(seen["sid"], UUID)
        self.assertEqual(seen["now"].utcoffset().total_seconds(), 0)
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_DATA": "/x"}):
            self.run_with({"remember": fake(on_SessionStart=grab)}, "SessionStart",
                          {"session_id": "not-a-uuid"})
        self.assertRegex(seen["data"], "^%s[0-9a-f]{16}$" % re.escape(os.path.join("/x", "")))
        self.assertEqual(seen["sid"], "unknown")


class ModuleOrder(DispatchCase):
    def test_expire_runs_before_remember_recalls(self):
        """Revision 5 item 9: a rule that has ended is marked before it is recalled."""
        from say_once import guard, remember, store
        st = store.Store(self.tmp, env_values=[])
        ended = st.add({"text": "freeze the API until the launch", "said_by": "person",
                        "until": {"date": "2020-01-01"}})
        st.add({"text": "use make test", "said_by": "person"})

        def on_SessionStart(payload, ctx):  # a stub of S5's expire module
            st.update(ended["id"], {"status": "expired", "status_reason": "date passed"})
        mods = {"guard": guard, "remember": remember,
                "expire": fake(on_SessionStart=on_SessionStart)}
        self.assertEqual(main.MODULES[:3], ("guard", "expire", "remember"))
        _, out, _ = self.run_with(mods, "SessionStart", {"source": "startup"})
        context = json.loads(out)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("use make test", context)
        self.assertNotIn("freeze the API", context)


class FailOpen(DispatchCase):
    def test_attack11_dispatcher_exception(self):
        token = gh_token()

        def boom(*a, **k):
            raise RuntimeError("boom " + token)
        with mock.patch.object(main, "build_ctx", boom):
            code, out, err = self.run_with({}, "UserPromptSubmit", {"prompt": token})
        self.assertEqual((code, out), (0, ""))
        self.assertEqual(err, "say-once: dispatcher: RuntimeError\n")
        self.assertNotIn(token, err)

    def test_attack11_bad_stdin(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            code = main.run_hook("Stop", io.StringIO("{not json " + gh_token()))
        self.assertEqual((code, out.getvalue()), (0, ""))
        self.assertNotIn(gh_token(), err.getvalue())
        self.assertEqual(len(err.getvalue().splitlines()), 1)

    def test_attack11_module_raising_beside_guard(self):
        from say_once import guard
        token = gh_token()

        def boom(p, c):
            raise ValueError(token)
        mods = {"guard": guard, "remember": fake(on_PreToolUse=boom)}
        payload = {"tool_name": "Edit", "tool_input": {"file_path": ".say-once/rules/x.json",
                                                       "new_string": "x"}}
        code, out, err = self.run_with(mods, "PreToolUse", payload)
        self.assertEqual(code, 0)
        self.assertEqual(json.loads(out)["hookSpecificOutput"]["permissionDecision"], "deny")
        self.assertEqual(err, "say-once: remember: ValueError\n")

    def test_module_failing_to_import(self):
        def load(name):
            if name == "scope":
                raise SyntaxError("bad " + gh_token())
            return {"remember": fake(on_SessionStart=lambda p, c: {"context": "ok"})}.get(name)
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(main, "_load", load), mock.patch.object(sys, "stdout", out), \
                mock.patch.object(sys, "stderr", err):
            main.run_hook("SessionStart", io.StringIO("{}"))
        self.assertIn("ok", out.getvalue())
        self.assertEqual(err.getvalue(), "say-once: scope: SyntaxError\n")

    def test_missing_modules_are_an_error(self):
        with self.assertRaises(ModuleNotFoundError):
            main._load("no_such_module")
        self.assertIsNotNone(main._load("guard"))

    def test_a_missing_module_is_named_on_stderr_and_the_others_still_run(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(main, "MODULES", ("no_such_module", "guard")), \
                mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            code = main.run_hook("SessionStart", io.StringIO("{}"))
        self.assertEqual(code, 0)
        self.assertEqual(err.getvalue(), "say-once: no_such_module: ModuleNotFoundError\n")

    def test_a_missing_module_is_named_on_stderr_by_the_cli(self):
        out, err = io.StringIO(), io.StringIO()
        with mock.patch.object(main, "MODULES", ("no_such_module", "guard")), \
                mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            main.run_cli(["--help"])
        self.assertIn("usage: say-once", out.getvalue())
        self.assertEqual(err.getvalue(), "say-once: no_such_module: ModuleNotFoundError\n")


class Cli(DispatchCase):
    def test_registry_first_module_wins(self):
        calls = []
        mods = {"guard": None,
                "remember": fake(COMMANDS={"x": lambda a, c: calls.append("remember") or 0}),
                "scope": fake(COMMANDS={"x": lambda a, c: calls.append("scope") or 0,
                                        "y": lambda a, c: calls.append("scope-y") or 3})}
        with mock.patch.object(main, "_load", lambda n: mods.get(n)):
            self.assertEqual(main.run_cli(["x"]), 0)
            self.assertEqual(main.run_cli(["y", "--flag"]), 3)
        self.assertEqual(calls, ["remember", "scope-y"])

    def test_command_that_raises(self):
        """Review finding 11: exit 1 and one stderr line, without the input."""
        token = gh_token()

        def boom(argv, ctx):
            raise RuntimeError("bad " + " ".join(argv))
        out, err = io.StringIO(), io.StringIO()
        mods = {"remember": fake(COMMANDS={"x": boom})}
        with mock.patch.object(main, "_load", lambda n: mods.get(n)), \
                mock.patch.object(sys, "stdout", out), mock.patch.object(sys, "stderr", err):
            self.assertEqual(main.run_cli(["x", token]), 1)
        self.assertEqual(err.getvalue(), "say-once: remember: RuntimeError\n")
        self.assertEqual(out.getvalue(), "")

    def test_unknown_command_not_echoed(self):
        err = io.StringIO()
        with mock.patch.object(sys, "stderr", err):
            self.assertEqual(main.run_cli([gh_token()]), 2)
        self.assertNotIn(gh_token(), err.getvalue())


if __name__ == "__main__":
    unittest.main()
