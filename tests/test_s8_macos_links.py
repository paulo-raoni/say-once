"""S8 macOS: a file path that reaches the project through a symlinked folder counts as inside.

On macOS the hook's root is the resolved `/private/var/...` while a tool may name the same file as
`/var/...`. These tests build that split on any platform: the root is the real folder and the tool
path goes through a symlink to its parent.
"""

import json
import os
import shlex
import unittest
from unittest import mock

import support  # noqa: F401
from support import UUID, ProjectCase

from say_once import backstop, main, scope, store
from say_once.main import Ctx


class LinkCase(ProjectCase):
    def setUp(self):
        super().setUp()
        self.proj = os.path.join(os.path.realpath(self.tmp), "proj")  # the resolved root
        self.link = self.tmp + "-via"  # a symlinked parent folder, as /var is on macOS
        os.symlink(os.path.realpath(self.tmp), self.link)
        self.addCleanup(os.unlink, self.link)
        self.via = os.path.join(self.link, "proj")  # the same project through the link
        self.page = self.write("web/legacy/page.html", "<title>x</title>\n")
        self.write("api/app.py", "x = 1\n")

    def rule(self, paths=("api/**",), glob=None, **extra):
        fields = {"text": "Every handler validates input with validate_payload",
                  "why": "bad input crashed production", "said_by": "person",
                  "said_by_name": "Ada", "source": {"session_id": "unknown", "quote": ""},
                  "scope": {"paths": list(paths), "commands": [], "keywords": []}}
        if glob:
            fields["check"] = {"tool": "Write", "glob": glob}
        fields.update(extra)
        return store.Store(self.proj).add(fields)["id"]

    def run_hook(self, event, payload, root=None, cwd=None):
        payload = dict(payload, session_id=UUID, cwd=cwd or self.proj)
        env = {"CLAUDE_PROJECT_DIR": root or self.proj, "CLAUDE_PLUGIN_DATA": self.data}
        with mock.patch.dict(os.environ, env):
            out = main.dispatch(event, json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def pre(self, tool, root=None, cwd=None, **ti):
        return self.run_hook("PreToolUse", {"tool_name": tool, "tool_input": ti}, root, cwd)


class RelpathOf(LinkCase):
    def mkdir(self, name):
        path = os.path.join(os.path.realpath(self.tmp), name)
        os.makedirs(path)
        return path

    def test_link_path_with_resolved_root_is_inside(self):
        self.assertEqual(scope.relpath_of(self.via + "/api/app.py", self.proj), "api/app.py")
        self.assertEqual(scope.relpath_of(self.via, self.proj), "")

    def test_a_file_that_does_not_exist_yet(self):
        self.assertEqual(scope.relpath_of(self.via + "/api/new.py", self.proj), "api/new.py")

    def test_relative_path_with_cwd_in_link_form(self):
        self.assertEqual(scope.relpath_of("api/app.py", self.proj, cwd=self.via), "api/app.py")

    def test_relative_path_is_not_resolved_against_the_process_folder(self):
        # The process runs inside the project, but the hook's cwd is elsewhere: outside.
        elsewhere = self.mkdir("elsewhere")
        old = os.getcwd()
        os.chdir(self.proj)
        try:
            self.assertIsNone(scope.relpath_of("api/app.py", self.proj, cwd=elsewhere))
        finally:
            os.chdir(old)

    def test_link_path_to_a_folder_outside_stays_outside(self):
        self.mkdir("other")
        self.assertIsNone(scope.relpath_of(os.path.join(self.link, "other", "x"), self.proj))

    def test_a_link_inside_the_project_keeps_its_own_name(self):
        os.symlink(self.mkdir("other"), os.path.join(self.proj, "vendor"))
        self.assertEqual(scope.relpath_of(self.proj + "/vendor/x.py", self.proj), "vendor/x.py")

    def test_a_link_into_the_project_from_outside_counts_as_inside(self):
        os.symlink(self.proj, os.path.join(self.mkdir("elsewhere"), "p"))
        elsewhere = os.path.join(os.path.realpath(self.tmp), "elsewhere")
        self.assertEqual(scope.relpath_of(elsewhere + "/p/api/app.py", self.proj), "api/app.py")

    def test_resolved_path_with_root_in_link_form_still_works(self):
        self.assertEqual(scope.relpath_of(self.proj + "/api/app.py", self.via), "api/app.py")


class Hooks(LinkCase):
    def test_read_through_the_link_brings_the_scoped_rule(self):
        self.rule()
        out = self.pre("Read", file_path=self.via + "/api/app.py")
        self.assertIn("validate_payload", out.get("additionalContext", ""))

    def test_write_of_a_new_file_through_the_link_brings_the_rule(self):
        self.rule()
        out = self.pre("Write", file_path=self.via + "/api/new.py")  # the first write is refused once
        self.assertEqual(out.get("permissionDecision"), "deny")
        self.assertIn("validate_payload", out.get("permissionDecisionReason", ""))

    def test_bash_through_the_link_brings_the_rule(self):
        self.rule()
        out = self.pre("Bash", command="cat %s" % shlex.quote(self.via + "/api/app.py"))
        self.assertIn("validate_payload", out.get("additionalContext", ""))

    def test_reverse_root_in_link_form_and_real_path(self):
        self.rule()
        out = self.pre("Read", root=self.via, file_path=self.proj + "/api/app.py")
        self.assertIn("validate_payload", out.get("additionalContext", ""))

    def test_a_relative_path_with_cwd_in_link_form(self):
        self.rule()
        out = self.pre("Read", cwd=self.via, file_path="api/app.py")
        self.assertIn("validate_payload", out.get("additionalContext", ""))


class Enforce(LinkCase):
    def edit(self, hook, path):
        ti = {"file_path": path, "old_string": "x", "new_string": "y"}
        return self.run_hook("PreToolUse" if hook == "pre" else "PostToolUse",
                             {"tool_name": "Edit", "tool_input": ti})

    def test_strikes_through_the_link_become_a_block_that_denies(self):
        rid = self.rule(paths=("web/legacy/**",), glob="web/legacy/**")
        via_page = self.via + "/web/legacy/page.html"
        self.pre("Read", file_path=via_page)  # brings the rule up: it counts as shown
        self.edit("post", via_page)
        self.run_hook("UserPromptSubmit", {"prompt": "go on"})
        out = self.edit("post", via_page)
        self.assertIn("strike 2 of 2", out.get("additionalContext", ""))
        self.assertEqual(self.read_rule(rid)["mode"], "block")
        out = self.edit("pre", via_page)
        self.assertEqual(out.get("permissionDecision"), "deny")
        # The real path is refused the same way.
        self.assertEqual(self.edit("pre", self.page).get("permissionDecision"), "deny")


class Shown(LinkCase):
    def test_home_behind_a_link_is_still_shortened(self):
        home = os.path.join(os.path.realpath(self.tmp), "home")
        os.makedirs(home)
        ctx = Ctx(self.proj, None, UUID, None)
        with mock.patch.dict(os.environ, {"HOME": os.path.join(self.link, "home"),
                                          "USERPROFILE": os.path.join(self.link, "home")}):
            self.assertEqual(backstop._shown(home + "/CLAUDE.md", ctx, []), "~/CLAUDE.md")
            self.assertEqual(backstop._shown(self.link + "/home/CLAUDE.md", ctx, []),
                             "~/CLAUDE.md")


if __name__ == "__main__":
    unittest.main()
