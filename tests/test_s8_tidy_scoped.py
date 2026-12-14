"""S8 tidy-scoped: a CLAUDE.md line that contradicts a scoped rule is reported when the line names
one of the rule's own commands or keywords, and only then."""

import contextlib
import datetime
import io
import unittest

from support import UUID, ProjectCase

from say_once import state, tidy
from say_once import store as store_mod
from say_once.main import Ctx

T0 = datetime.datetime(2026, 12, 6, 10, 0, 0, tzinfo=datetime.timezone.utc)
NPM_LINE = "Use npm for installs."


class Base(ProjectCase):
    def setUp(self):
        super(Base, self).setUp()
        self.ctx = Ctx(self.proj, self.data, UUID, T0)
        self.n = 0

    def rule(self, text, paths=(), commands=(), keywords=()):
        self.n += 1
        store = store_mod.Store(self.proj, now=T0 + datetime.timedelta(minutes=self.n))
        return store.add({"text": text, "source": {"session_id": "unknown", "quote": "q"},
                          "scope": {"paths": list(paths), "commands": list(commands),
                                    "keywords": list(keywords)},
                          "fails": []})["id"]

    def report(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(io.StringIO()):
            self.assertEqual(tidy.COMMANDS["tidy"]([], self.ctx), 0)
        return out.getvalue()

    def saved(self, rule_id):
        return {"tool_name": "Bash",
                "tool_input": {"command": "say-once add --text x --quote q --by person"},
                "tool_response": {"stdout": "saved %s\nmore\n" % rule_id, "stderr": ""}}

    def hint(self, rule_id):
        ans = tidy.on_PostToolUse(self.saved(rule_id), self.ctx)
        return (ans or {}).get("context", "")

    def claude_md(self, line):
        self.write("CLAUDE.md", "# P\n\n%s\n" % line)


class Reported(Base):
    def test_command_rule_names_the_line(self):
        new = self.rule("Use pnpm, not npm", commands=["npm"])
        self.claude_md(NPM_LINE)
        out = self.report()
        self.assertIn('line 3 "Use npm for installs." may contradict rule %s' % new, out)
        # Gap 3: a scoped rule is not in CLAUDE.md, so the line is not to be removed.
        self.assertNotIn("propose removing line 3", out)
        self.assertIn("do not remove line 3. Propose changing line 3 to agree with the rule", out)
        ctx = self.hint(new)
        self.assertIn("rule %s may contradict line 3 of CLAUDE.md" % new, ctx)
        self.assertIn('"Use npm for installs."', ctx)

    def test_stop_blocks_once_for_a_scoped_contradiction(self):
        new = self.rule("Use pnpm, not npm", commands=["npm"])
        self.claude_md(NPM_LINE)
        self.hint(new)
        self.assertEqual(state.get(self.ctx, tidy.PENDING), new)
        self.assertIn("may replace", tidy.on_Stop({"stop_hook_active": False}, self.ctx)["block"])
        self.assertIsNone(tidy.on_Stop({"stop_hook_active": False}, self.ctx))

    def test_keyword_install_with_command_pnpm_takes_the_plural(self):
        new = self.rule("Use pnpm for all installs", commands=["pnpm"], keywords=["install"])
        self.claude_md(NPM_LINE)
        self.assertIn("may contradict rule %s" % new, self.report())
        self.assertIn("may contradict line 3", self.hint(new))

    def test_keyword_exact_word(self):
        new = self.rule("Use pnpm for installs, not npm", keywords=["installs"])
        self.claude_md(NPM_LINE)
        self.assertIn("may contradict rule %s" % new, self.report())

    def test_case_and_any_order_for_a_multi_word_command(self):
        new = self.rule("Use pnpm, not npm", commands=["npm install"])
        self.claude_md("USE NPM FOR INSTALLS.")
        self.assertIn("may contradict rule %s" % new, self.report())

    def test_named_line_wins_for_the_newest_rule(self):
        self.rule("Use pnpm for installs")
        scoped = self.rule("Use pnpm, not npm", commands=["npm"])
        self.claude_md(NPM_LINE)
        self.assertIn("may contradict rule %s" % scoped, self.report())


class SharedCommandName(Base):
    """A scoped rule whose text names two tools of one group flags a line that names only one."""

    def test_instead_of_is_a_contradiction_not_a_repeat(self):
        new = self.rule("Use pnpm instead of npm for installs.", commands=["pnpm"])
        self.claude_md(NPM_LINE)
        out = self.report()
        self.assertIn('line 3 "Use npm for installs." may contradict rule %s' % new, out)
        self.assertNotIn("repeats", out)
        self.assertIn("may contradict line 3 of CLAUDE.md", self.hint(new))

    def test_rule_naming_pnpm_only_flags_no_npm_line(self):
        self.rule("Use pnpm for the docs site.", commands=["pnpm"])
        self.claude_md(NPM_LINE)
        self.assertEqual(self.report(), "nothing to tidy\n")

    def test_rule_naming_npm_only_flags_no_npm_line(self):
        self.rule("Use npm ci in CI.", commands=["npm"])
        self.claude_md(NPM_LINE)
        self.assertEqual(self.report(), "nothing to tidy\n")

    def test_unrelated_line_is_not_flagged(self):
        self.rule("Use pnpm instead of npm for installs.", commands=["pnpm"])
        self.claude_md("Run the linter before commits.")
        self.assertEqual(self.report(), "nothing to tidy\n")

    def test_a_line_that_agrees_with_the_rule_is_not_flagged(self):
        self.rule("Use pnpm, not npm", commands=["pnpm"])
        self.claude_md("Run pnpm -r build in CI.")
        self.assertEqual(self.report(), "nothing to tidy\n")

    def test_a_line_that_rejects_the_same_tool_is_not_flagged(self):
        new = self.rule("Use pnpm, not npm", commands=["pnpm"])
        self.claude_md("Never use npm for installs.")
        self.assertEqual(self.report(), "nothing to tidy\n")
        self.assertEqual(self.hint(new), "")
        self.assertIsNone(state.get(self.ctx, tidy.PENDING))

    def test_the_tool_an_instead_of_rule_chooses_is_not_flagged(self):
        new = self.rule("Use pnpm instead of npm", commands=["pnpm"])
        self.claude_md("Use pnpm for installs.")
        self.assertEqual(self.report(), "nothing to tidy\n")
        self.assertEqual(self.hint(new), "")
        self.claude_md(NPM_LINE)
        self.assertIn("may contradict rule %s" % new, self.report())

    def test_make_sure_is_not_the_make_tool(self):
        self.rule("Make sure to npm run lint before pushing.", commands=["npm run"])
        self.claude_md("Run npm run build in CI.")
        self.assertEqual(self.report(), "nothing to tidy\n")

    def test_pnpm_line_is_not_an_npm_line(self):
        self.rule("Use yarn instead of npm for installs.", commands=["yarn"])
        self.claude_md("Use pnpm for installs.")
        self.assertNotIn("contradict", self.report().replace("pnpm", "p"))

    def test_a_line_naming_both_tools_is_a_repeat(self):
        new = self.rule("Use pnpm instead of npm for installs.", commands=["pnpm"])
        self.claude_md("Use pnpm instead of npm for installs.")
        self.assertIn("repeats rule %s" % new, self.report())

    def test_path_only_rule_still_never_checked(self):
        self.rule("Use pnpm instead of npm for installs.", paths=["web/**"])
        self.claude_md(NPM_LINE)
        self.assertNotIn("may contradict", self.report())

    def test_unscoped_order_is_kept(self):
        new = self.rule("Use pnpm instead of npm for installs.")
        self.claude_md(NPM_LINE)
        self.assertIn("repeats rule %s" % new, self.report())


class NotReported(Base):
    def test_unrelated_tool_line_for_a_command_rule(self):
        self.rule("Use pnpm, not npm", commands=["npm"])
        self.claude_md("Use yarn for the docs site.")
        self.assertEqual(self.report(), "nothing to tidy\n")

    def test_command_with_other_words_does_not_name_the_installs_line(self):
        new = self.rule("Use make build, not npm run build", commands=["npm run build"])
        self.claude_md(NPM_LINE)
        self.assertEqual(self.report(), "nothing to tidy\n")
        self.assertEqual(self.hint(new), "")
        self.claude_md("Run npm run build before pushing.")
        self.assertIn("may contradict rule %s" % new, self.report())

    def test_path_only_rule_is_never_checked(self):
        new = self.rule("Use pnpm, not npm", paths=["web/**"])
        self.claude_md("Use npm for installs in web/.")
        self.assertEqual(self.report(), "nothing to tidy\n")
        self.assertEqual(self.hint(new), "")
        self.assertIsNone(state.get(self.ctx, tidy.PENDING))

    def test_only_a_trailing_s_is_accepted(self):
        self.rule("Use pnpm for installs.", keywords=["install"])
        self.claude_md("Use npm for installation.")
        self.assertEqual(self.report(), "nothing to tidy\n")


class Unscoped(Base):
    """No scoped rule in the store: today's output."""

    def test_unscoped_contradiction_and_repeat(self):
        new = self.rule("Use pnpm, not npm")
        self.claude_md(NPM_LINE)
        out = self.report()
        self.assertEqual(out.splitlines()[0],
                         "The project's own CLAUDE.md, lines outside the say-once block:")
        self.assertIn('line 3 "Use npm for installs." may contradict rule %s "Use pnpm, not npm":'
                      % new, out)
        self.assertIn("rule %s may contradict line 3 of CLAUDE.md" % new, self.hint(new))
        self.claude_md("Use pnpm, not npm")
        self.assertIn("repeats rule %s" % new, self.report())

    def test_scoped_repeat_is_unchanged(self):
        new = self.rule("Use pnpm, not npm", paths=["web/**"])
        self.claude_md("Use pnpm, not npm")
        self.assertIn("repeats rule %s" % new, self.report())


if __name__ == "__main__":
    unittest.main()
