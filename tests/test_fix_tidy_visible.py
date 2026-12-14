"""Gap 3: tidy never advises removing a CLAUDE.md line unless the rule that replaces it will be
visible. A scoped rule is not written into CLAUDE.md and shows only in its scope, so removing the
line would hide the rule everywhere else."""

import contextlib
import datetime
import io
import unittest

from support import UUID, ProjectCase

from say_once import tidy
from say_once import store as store_mod
from say_once.main import Ctx

T0 = datetime.datetime(2026, 12, 10, 10, 0, 0, tzinfo=datetime.timezone.utc)


class Visible(ProjectCase):
    def setUp(self):
        super(Visible, self).setUp()
        self.ctx = Ctx(self.proj, self.data, UUID, T0)
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")

    def rule(self, text, **scope):
        store = store_mod.Store(self.proj, now=T0)
        return store.add({"text": text, "source": {"session_id": UUID, "quote": "q"},
                          "scope": {"paths": scope.get("paths", []),
                                    "commands": scope.get("commands", []),
                                    "keywords": scope.get("keywords", [])}})["id"]

    def outputs(self, rid):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            tidy.COMMANDS["tidy"]([], self.ctx)
        hint = (tidy.on_PostToolUse({"tool_name": "Bash",
                                     "tool_input": {"command": "say-once add --text x"},
                                     "tool_response": {"stdout": "saved %s\n" % rid}},
                                    self.ctx) or {}).get("context", "")
        return out.getvalue(), hint

    def test_scoped_rule_never_asks_to_remove_the_line(self):
        rid = self.rule("Use pnpm, not npm", commands=["npm"])
        for text in self.outputs(rid):
            self.assertIn(rid, text)
            self.assertNotIn("removing line", text)
            self.assertIn("is scoped", text)
            self.assertIn("do not remove line 3", text)

    def test_global_rule_still_replaces_the_line(self):
        rid = self.rule("Use pnpm, not npm, for installs")
        for text in self.outputs(rid):
            self.assertIn("propose removing line 3 of CLAUDE.md; rule %s replaces it" % rid, text)


if __name__ == "__main__":
    unittest.main()
