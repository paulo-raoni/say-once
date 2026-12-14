"""S6: tidy report, supersede, the nudge after a save, the Stop ask, and the cue tuning."""

import contextlib
import datetime
import io
import json
import os
import unittest

from support import UUID, ProjectCase, gh_token, walk_state

from say_once import paths, remember, state, tidy
from say_once import store as store_mod
from say_once.main import Ctx

# the command line spells each say-once command with the plugin's full path
SAY_ONCE = '"%s"' % os.path.join(paths.plugin_root(), "bin", "say-once")

E2E_ONE = "From now on we use npm for installs, because the lockfile is package-lock.json."
E2E_TWO = "We switched: from now on use pnpm, not npm, because we moved to pnpm-lock.yaml."
T0 = datetime.datetime(2026, 12, 1, 10, 0, 0, tzinfo=datetime.timezone.utc)


def pair(a, b):
    ta, tb = tidy.Text(a), tidy.Text(b)
    return tidy.same(ta, tb), tidy.contradicts(ta, tb)


class Analysis(unittest.TestCase):
    def test_duplicates(self):
        self.assertEqual(pair("Run the tests with make test", "run tests with make test!")[0],
                         "exact")
        self.assertEqual(pair("Never push to main", "Do not push to main")[0], "exact")
        self.assertEqual(pair("Run the tests with make test before pushing",
                              "Run the tests with make test")[0], "near")
        self.assertIsNone(pair("use make test", "use make lint")[0])

    def test_negation_must_agree_for_a_duplicate(self):
        self.assertIsNone(pair("push to main", "never push to main")[0])

    def test_contradictions(self):
        self.assertEqual(pair(E2E_ONE, E2E_TWO), (None, True))
        self.assertTrue(pair("Use npm for installs", "Use pnpm, not npm, for installs")[1])
        self.assertTrue(pair("Always run the linter before committing",
                             "Never run the linter before committing")[1])
        self.assertTrue(pair("Use jest for unit tests", "Use vitest for unit tests")[1])

    def test_no_contradiction(self):
        self.assertFalse(pair("never commit .env", "always commit the lockfile")[1])
        self.assertFalse(pair("Make sure the tests pass", "Use npm run build")[1])
        self.assertFalse(pair("Don't use npm", "Use pnpm")[1])


class Base(ProjectCase):
    def setUp(self):
        super(Base, self).setUp()
        self.ctx = Ctx(self.proj, self.data, UUID, T0)
        self.n = 0

    def rule(self, text, fails=(), **scope):
        self.n += 1
        store = store_mod.Store(self.proj, now=T0 + datetime.timedelta(minutes=self.n))
        return store.add({"text": text, "source": {"session_id": "unknown", "quote": "q"},
                          "scope": {"paths": scope.get("paths", []), "commands": [],
                                    "keywords": []},
                          "fails": list(fails)})["id"]

    def run_cmd(self, name, *argv):
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = tidy.COMMANDS[name](list(argv), self.ctx)
        return code, out.getvalue(), err.getvalue()

    def tidy_report(self):
        code, out, _ = self.run_cmd("tidy")
        self.assertEqual(code, 0)
        return out

    def saved(self, rule_id, command="say-once add --text x --quote q --by person"):
        return {"tool_name": "Bash", "tool_input": {"command": command},
                "tool_response": {"stdout": "saved %s\nmore\n" % rule_id, "stderr": ""}}


class Report(Base):
    def test_nothing_to_tidy(self):
        self.assertEqual(self.tidy_report(), "nothing to tidy\n")
        self.rule("Run the tests with make test")
        self.rule("Use make lint before committing")
        self.assertEqual(self.tidy_report(), "nothing to tidy\n")

    def test_duplicate_pair(self):
        old = self.rule("Run the tests with make test")
        new = self.rule("run tests with make test")
        out = self.tidy_report()
        self.assertIn("Duplicate rules", out)
        self.assertIn("%s supersede %s --by %s" % (SAY_ONCE, old, new), out)

    def test_near_duplicate_suggests_merge(self):
        a = self.rule("Run the tests with make test before pushing")
        b = self.rule("Run the tests with make test")
        out = self.tidy_report()
        self.assertIn("Near-duplicate", out)
        self.assertIn("--supersedes %s --supersedes %s" % (a, b), out)
        self.assertNotIn("supersede %s --by" % a, out)

    def test_other_scope_is_not_compared(self):
        self.rule("Run the tests with make test", paths=["api/**"])
        self.rule("Run the tests with make test")
        self.assertEqual(self.tidy_report(), "nothing to tidy\n")

    def test_contradiction(self):
        old = self.rule("Use npm for installs")
        new = self.rule("Use pnpm, not npm, for installs")
        out = self.tidy_report()
        self.assertIn("Possible contradictions", out)
        self.assertIn("if the newer one replaces the older, run `%s supersede %s --by %s`"
                      % (SAY_ONCE, old, new), out)

    def test_fails_only_rule_takes_part(self):
        new = self.rule("Use make test", fails=["npm test"])
        old = self.rule("use npm")
        out = self.tidy_report()
        self.assertIn("Possible contradictions", out)
        self.assertIn(new, out)
        self.assertIn(old, out)

    def test_claude_md_lines(self):
        rule_id = self.rule("Run the tests with make test")
        pnpm = self.rule("Use pnpm for installs")
        self.write("CLAUDE.md", "# Project\n\n```\nrun tests with make test\n```\n"
                   "- Run the tests with make test.\n"
                   "Use npm for installs.\nShort line here\n"
                   "<!-- say-once:start -->\n- run tests with make test\n"
                   "<!-- say-once:end -->\n")
        out = self.tidy_report()
        self.assertIn("line 6 \"Run the tests with make test.\" repeats rule %s" % rule_id, out)
        self.assertIn("propose removing this line or merging it into the rule", out)
        self.assertIn("propose removing line 7 of CLAUDE.md; rule %s replaces it" % pnpm, out)
        self.assertNotIn("line 4", out)
        self.assertNotIn("line 10", out)

    def test_hand_lines_capped_and_report_short(self):
        self.rule("Run the tests with make test")
        self.write("CLAUDE.md", "".join("- Run the tests with make test %d\n" % i
                                        for i in range(9)))
        for i in range(12):
            self.rule("Keep module number %d small and tidy" % i)
            self.rule("keep module number %d small, tidy" % i)
        out = self.tidy_report().splitlines()
        self.assertLessEqual(len(out), tidy.REPORT_MAX)
        self.assertIn("run `%s tidy` again" % SAY_ONCE, out[-1])
        lines = [l for l in tidy.report(self.proj, store_mod.Store(self.proj).list())
                 if l.startswith("- line ")]
        self.assertLessEqual(len(lines), tidy.HAND_MAX)


class Supersede(Base):
    def test_supersede(self):
        old = self.rule("Use npm for installs")
        new = self.rule("Use pnpm for installs")
        code, out, _ = self.run_cmd("supersede", old, "--by", new)
        self.assertEqual(code, 0)
        self.assertIn("superseded %s by %s" % (old, new), out)
        self.assertIn("- Use pnpm for installs", out)
        self.assertNotIn("Use npm", out)
        store = store_mod.Store(self.proj)
        self.assertEqual(store.get(old)["status"], "superseded")
        self.assertEqual(store.get(old)["superseded_by"], new)
        self.assertEqual(store.get(new)["supersedes"], [old])
        self.assertEqual(self.tidy_report(), "nothing to tidy\n")

    def test_refusals(self):
        a = self.rule("Use npm for installs")
        b = self.rule("Use pnpm for installs")
        for argv in ((a, "--by", a), (a, "--by", "r20261204-abcdef"), ("bad", "--by", b)):
            with self.subTest(argv=argv):
                self.assertEqual(self.run_cmd("supersede", *argv)[0], 1)
        self.assertEqual(self.run_cmd("supersede", a, "--by", b)[0], 0)
        self.assertEqual(self.run_cmd("supersede", a, "--by", b)[0], 1)  # a is no longer active
        self.assertEqual(store_mod.Store(self.proj).get(b)["supersedes"], [a])

    def test_add_supersedes_through_the_cli(self):
        old = self.add("use npm")
        r = self.cli("add", "--text", "use pnpm", "--quote", "we switched", "--by", "person",
                     "--supersedes", old)
        self.assertEqual(r.returncode, 0, r.stderr)
        block = self.cli("block").stdout
        rule_lines = [l for l in block.splitlines() if l.startswith("- ")]
        self.assertEqual(len(rule_lines), 1)
        self.assertIn("pnpm", rule_lines[0])
        self.assertNotIn(" npm", block)
        self.assertEqual(self.cli("tidy").stdout, "nothing to tidy\n")


class Nudge(Base):
    def test_repeat_after_add(self):
        old = self.rule("Run the tests with make test")
        new = self.rule("run tests with make test")
        ans = tidy.on_PostToolUse(self.saved(new), self.ctx)
        self.assertIn("rule %s repeats %s" % (new, old), ans["context"])
        self.assertIn("`say-once supersede %s --by %s`" % (old, new), ans["context"])
        self.assertIsNone(state.get(self.ctx, tidy.PENDING))  # a repeat is not a contradiction

    def test_contradiction_then_stop_once(self):
        old = self.rule("Use npm for installs")
        new = self.rule("Use pnpm, not npm, for installs")
        ans = tidy.on_PostToolUse(self.saved(new), self.ctx)
        self.assertIn("may replace %s" % old, ans["context"])
        self.assertEqual(state.get(self.ctx, tidy.PENDING), new)
        block = tidy.on_Stop({"stop_hook_active": False}, self.ctx)["block"]
        self.assertIn("say-once supersede %s --by %s" % (old, new), block)
        self.assertIsNone(tidy.on_Stop({"stop_hook_active": False}, self.ctx))

    def test_no_stop_when_active_or_already_settled(self):
        old = self.rule("Use npm for installs")
        new = self.rule("Use pnpm, not npm, for installs")
        tidy.on_PostToolUse(self.saved(new), self.ctx)
        self.assertIsNone(tidy.on_Stop({"stop_hook_active": True}, self.ctx))
        self.assertIsNone(state.get(self.ctx, tidy.PENDING))
        tidy.on_PostToolUse(self.saved(new), self.ctx)
        self.run_cmd("supersede", old, "--by", new)
        self.assertIsNone(tidy.on_Stop({"stop_hook_active": False}, self.ctx))

    def test_contradicts_hand_written_line(self):
        new = self.rule("Use pnpm for installs")
        self.write("CLAUDE.md", "# P\n\nUse npm for installs.\n")
        ans = tidy.on_PostToolUse(self.saved(new), self.ctx)
        self.assertIn("propose removing line 3 of CLAUDE.md; rule %s replaces it" % new,
                      ans["context"])
        self.assertEqual(state.get(self.ctx, tidy.PENDING), new)

    def test_no_store_io_unless_a_saved_add(self):
        rule_id = self.rule("Use npm for installs")
        made = []
        real = tidy.store_mod.Store

        def spy(*a, **k):
            made.append(1)
            return real(*a, **k)
        tidy.store_mod.Store = spy
        try:
            for payload in (
                    {"tool_name": "Read", "tool_input": {"file_path": "x"},
                     "tool_response": {"stdout": "saved %s" % rule_id}},
                    {"tool_name": "Bash", "tool_input": {"command": "say-once list"},
                     "tool_response": {"stdout": "saved %s" % rule_id}},
                    {"tool_name": "Bash", "tool_input": {"command": "say-once add --text x"},
                     "tool_response": {"stdout": "say-once: text is over 300 characters"}}):
                self.assertIsNone(tidy.on_PostToolUse(payload, self.ctx))
            self.assertEqual(made, [])
            tidy.on_PostToolUse(self.saved(rule_id), self.ctx)
            self.assertEqual(made, [1])
        finally:
            tidy.store_mod.Store = real

    def test_one_stop_block_per_turn(self):
        """Mechanism: a new prompt clears tidy_pending, so only remember can block that turn."""
        self.add("use npm for installs")
        r = self.cli("add", "--text", "use pnpm, not npm, for installs", "--quote", "q", "--by",
                     "person")
        new = r.stdout.split()[1]
        out = self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {
            "command": "say-once add --text y --quote q --by person"},
            "tool_response": {"stdout": r.stdout, "stderr": ""}})
        self.assertIn("may replace", out.stdout)
        self.hook("UserPromptSubmit", {"prompt": "From now on use make test"})
        stop = self.hook("Stop", {"stop_hook_active": False})
        reason = json.loads(stop.stdout)["reason"]
        self.assertEqual(reason, remember.STOP_BLOCK)
        self.assertNotIn(new, reason)


class Attack(Base):
    def test_secret_on_a_repeated_claude_md_line(self):
        token = gh_token()
        self.rule("Use npm for installs on the build server")
        self.write("CLAUDE.md", "# P\n\nUse npm for installs on the build server " + token
                   + "\nUse pnpm for installs on the build server " + token + "\n")
        out = self.tidy_report()
        self.assertIn("line 3", out)
        self.assertIn("line 4", out)
        new = self.rule("Use pnpm, not npm, for installs on the build server")
        r = self.hook("PostToolUse", self.saved(new))
        self.assertIn("line 3 of CLAUDE.md", r.stdout)
        self.assertEqual(r.returncode, 0)
        self.assertNowhere(token, out, r)
        stop = self.hook("Stop", {"stop_hook_active": False})
        self.assertIn("line 3 of CLAUDE.md", stop.stdout)
        self.assertNowhere(token, stop)


class Cues(unittest.TestCase):
    def test_questions_and_keep_going_are_weak(self):
        for prompt in ("what's the test command in this project?", "let's keep going",
                       "Should we leave web/ alone?", "let's keep looking at it"):
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.cue_strength(prompt), "weak")

    def test_still_strong(self):
        for prompt in ("In this project we use pnpm", "leave web/ alone until the redesign lands",
                       "What a mess. From now on use make test."):
            with self.subTest(prompt=prompt):
                self.assertEqual(remember.cue_strength(prompt), "strong")


class CuesThroughTheHook(ProjectCase):
    def test_no_pending_for_questions(self):
        for prompt in ("what's the test command in this project?", "let's keep going"):
            self.hook("UserPromptSubmit", {"prompt": prompt})
        self.hook("UserPromptSubmit", {"prompt": "In this project we use pnpm"})
        # Review finding 10: the session file holds counters only, never prompt text. The prompt
        # that states a rule is kept in one place of its own, captured.json (ADR 0021, 0023), and
        # no other file in the data folder holds any prompt's words.
        files = [os.path.join(dp, f) for dp, _, fs in walk_state(self.data) for f in fs
                 if f.endswith(".json")]
        sessions = [p for p in files if os.path.basename(p).startswith("session-")]
        self.assertEqual(len(sessions), 1)
        with open(sessions[0]) as f:
            data = json.load(f)
        self.assertEqual(data.get("pending_count"), 1)
        for key, value in data.items():
            self.assertIsInstance(value, (int, bool, type(None)), key)
        others = [p for p in files if p not in sessions]
        self.assertEqual([os.path.basename(p) for p in others], ["captured.json"])
        with open(others[0]) as f:
            self.assertEqual([i["text"] for i in json.load(f)["items"]],
                             ["In this project we use pnpm"])
        for dp, _, fs in walk_state(self.data):
            for name in fs:
                with open(os.path.join(dp, name), "rb") as f:
                    raw = f.read()
                for words in (b"test command", b"keep going"):
                    self.assertNotIn(words, raw, name)
                if name != "captured.json":
                    self.assertNotIn(b"pnpm", raw, name)


if __name__ == "__main__":
    unittest.main()
