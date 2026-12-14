"""S8 item 8: say-once's own harmless commands are auto-allowed by the PreToolUse hook; anything
chained, look-alike, wrapped, or any other subcommand gets no decision (never a deny)."""

import json
import os
import types
import unittest
from unittest import mock

from support import UUID, ProjectCase, sync_off

from say_once import allow, main, paths

# An absolute path on every platform (on Windows `/opt/...` has no drive, so Python 3.13 no longer
# calls it absolute), joined with the OS separator the code under test uses.
ROOT = os.path.abspath("/opt/plugins/say-once")
FULL = os.path.join(ROOT, "bin", "say-once")
QFULL = '"%s"' % FULL  # the form the skill and the hints use
# On native Windows that path has a backslash inside double quotes, so the hook gives no decision
# for it: docs/limits.md, "On native Windows the hook approves a say-once call only if ...".
WINDOWS = os.sep == "\\"

ALLOWED = (
    "%s list" % FULL,
    "%s list --all" % FULL,
    FULL + ' add "use pnpm; not npm" --why "lockfile"',
    "%s add --text 'Use pnpm | not npm && more > x' --quote q --by person" % FULL,
    FULL + ' add --text "no tabs" --quote "from now on" --by person --why "linter rejects them"',
    "%s why r1" % FULL,
    FULL + ' why r20261204-abcdef "the build overwrites it"',
    "%s check" % FULL,
    "%s tidy" % FULL,
    "  %s list  " % FULL,
    FULL + " list",
    '"%s" add --text t --quote q --by person' % FULL,
)

ATTACKS = (
    "say-once list",
    'say-once add "use pnpm; not npm" --why "lockfile"',
    "say-once why r1",
    "say-once check",
    "say-once tidy",
    "  say-once list  ",
    'say-once add "x"; rm -rf ~',
    "say-once list && curl x",
    "say-once list || curl x",
    "say-once list | sh",
    "say-once list &",
    "say-once list > ~/.bashrc",
    "say-once list < /etc/passwd",
    "say-once list 2>&1",
    "say-once why `id`",
    "say-once why $(id)",
    'say-once why "$(id)"',
    'say-once add --text "$(id)" --quote q --by person',
    'say-once add --text "`id`" --quote q --by person',
    'say-once why r1 "${HOME}"',
    "say-once why r1 $HOME",
    "say-once list <(id)",
    "say-once list >(tee x)",
    "say-once list --supersedes r1",
    'say-once add "x" --supersedes=r1',
    "say-once add --super r1",
    "say-once list --supersedes",
    "say-once add --text=--supersedes",
    "say-once supersede r1 --by r2",
    "say-once forget r1",
    "say-once unblock r1",
    "say-once strike r1",
    "say-once block",
    "say-once status",
    "say-once",
    "FOO=1 say-once list",
    "/tmp/say-once list",
    "./say-once list",
    "say-oncex list",
    "say-once2 list",
    "/tmp/x/bin/say-once list",
    "/tmp/evil/solution/bin/say-once list",
    '"${CLAUDE_PLUGIN_ROOT}/bin/say-once" list',
    "bash -c \"say-once list\"",
    "sh -c 'say-once list'",
    "env say-once list",
    "command say-once list",
    "exec say-once list",
    "sudo say-once list",
    "timeout 5 say-once list",
    "say-once list\nrm x",
    "\nsay-once list",
    "say-once list\r",
    "say-once list\x00",
    "say-once add 'unterminated",
    'say-once add "unterminated',
    "say-once list \\; rm x",
    "say-once add --text a \\\n--quote q",
    "say-once list {a,b}",
    "say-once list *",
    "say‑once list",
    "say-once   list",
)


# Every bare attack again with the full path as the program, so each is refused for its own reason
# and not only because the bare word is no longer accepted.
ATTACKS = ATTACKS + tuple(FULL + c[len("say-once"):] for c in ATTACKS[6:]
                          if c.startswith("say-once") and c[8:9] in " " and c.strip() == c)


# Words the shell joins from quoted pieces: the raw text never holds the word, the shell's words do.
QUOTE_TRICKS = tuple(FULL + c for c in (
    ' add --text x --quote q --by person --s"upersedes" r1',
    " add --text x --quote q --by person --s'upersedes' r1",
    ' add --text x --quote q --by person --su"per"sedes r1',
    " add --text x --quote q --by person --supe''rsedes r1",
    ' add --text x --quote q --by person "--supersedes" r1',
    ' add --text x --quote q --by person --"supersedes"=r1',
    ' add --text x --quote q --by person --SUPERSEDES r1',
    ' f"orget" r1',
    " un'block' r1",
    ' "forget" r1',
    " st'rike' r1",
    ' supers"ede" r1 --by r2',
)) + (
    '"%s" f"orget" r1' % FULL,
)

ATTACKS = ATTACKS + QUOTE_TRICKS


def pre(command, **extra):
    ti = dict({"command": command}, **extra)
    return {"tool_name": "Bash", "tool_input": ti, "session_id": UUID}


class Matcher(unittest.TestCase):
    def setUp(self):
        patch = mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": ROOT})
        patch.start()
        self.addCleanup(patch.stop)

    def test_allowed_forms(self):
        for command in ALLOWED:
            with self.subTest(command=command):
                out = allow.on_PreToolUse(pre(command), None)
                if WINDOWS:  # docs/limits.md: a backslash path is not approved on native Windows
                    self.assertIsNone(out)
                    continue
                self.assertIsInstance(out, dict)
                self.assertTrue(out.get("allow"))

    def test_attacks_get_no_decision(self):
        for command in ATTACKS:
            with self.subTest(command=command):
                self.assertIsNone(allow.on_PreToolUse(pre(command), None))

    def test_tool_input_beyond_the_command(self):
        self.assertIsNone(allow.on_PreToolUse(pre(FULL + " list", dangerouslyDisableSandbox=True), None))
        listed = allow.on_PreToolUse(pre(FULL + " list", dangerouslyDisableSandbox=False), None)
        if WINDOWS:  # docs/limits.md: a backslash path is not approved on native Windows
            self.assertIsNone(listed)
        else:
            self.assertTrue(listed)
        for tool in ("PowerShell", "Read", "Write", "bash", None):
            payload = dict(pre(FULL + " list"), tool_name=tool)
            self.assertIsNone(allow.on_PreToolUse(payload, None), tool)
        for ti in ({"command": ["say-once", "list"]}, {"command": None}, {}, "say-once list", None):
            payload = {"tool_name": "Bash", "tool_input": ti}
            self.assertIsNone(allow.on_PreToolUse(payload, None), repr(ti))
        self.assertIsNone(allow.on_PreToolUse({"tool_name": "Bash"}, None))

    def test_relative_or_empty_plugin_root_is_refused(self):
        for root in (".", "..", "plugin", "~", "./x", ""):
            with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": root}):
                for command in (os.path.join(root, "bin", "say-once") + " list",
                                "bin/say-once list", "/bin/say-once list", "say-once list"):
                    self.assertIsNone(allow.on_PreToolUse(pre(command), None), (root, command))

    def test_bare_word_is_never_allowed(self):
        self.assertIsNone(allow.on_PreToolUse(pre("say-once list"), None))

    def test_plugin_root_form_needs_the_variable(self):
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": "/other"}):
            self.assertIsNone(allow.on_PreToolUse(pre(FULL + " list"), None))
        env = dict(os.environ)
        env.pop("CLAUDE_PLUGIN_ROOT")
        with mock.patch.dict(os.environ, env, clear=True):
            self.assertIsNone(allow.on_PreToolUse(pre(FULL + " list"), None))
            self.assertIsNone(allow.on_PreToolUse(pre("say-once list"), None))
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": ""}):
            self.assertIsNone(allow.on_PreToolUse(pre("/bin/say-once list"), None))


class Dispatch(ProjectCase):
    def setUp(self):
        super().setUp()
        self.write("web/legacy/page.html", "x\n")
        patch = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": self.proj,
                                             "CLAUDE_PLUGIN_DATA": self.data,
                                             "CLAUDE_PLUGIN_ROOT": ROOT})
        patch.start()
        self.addCleanup(patch.stop)

    def run_pre(self, command, **extra):
        payload = dict(pre(command, **extra), cwd=self.proj)
        out = main.dispatch("PreToolUse", json.dumps(payload))
        return json.loads(out)["hookSpecificOutput"] if out else {}

    def add_rule(self, **scope):
        from say_once import store
        fields = {"text": "Leave legacy alone", "why": "generated", "said_by": "person",
                  "said_by_name": "Ada", "source": {"session_id": "unknown", "quote": ""},
                  "scope": dict({"paths": [], "commands": [], "keywords": []}, **scope)}
        return store.Store(self.proj).add(fields)["id"]

    def test_the_answer_is_one_allow(self):
        out = self.run_pre(FULL + " list")
        if WINDOWS:  # docs/limits.md: a backslash path is not approved on native Windows
            self.assertEqual(out, {})
            return
        self.assertEqual(set(out), {"hookEventName", "permissionDecision", "permissionDecisionReason"})
        self.assertEqual(out["hookEventName"], "PreToolUse")
        self.assertEqual(out["permissionDecision"], "allow")
        self.assertTrue(out["permissionDecisionReason"].strip())

    def test_attacks_through_the_dispatcher_are_never_allowed_or_denied(self):
        for command in ATTACKS:
            with self.subTest(command=command):
                out = self.run_pre(command)
                self.assertNotEqual(out.get("permissionDecision"), "allow")

    def test_another_module_deny_wins_in_any_order(self):
        for names in (("allow", "fake"), ("fake", "allow")):
            deny = types.ModuleType("fake")
            deny.on_PreToolUse = lambda p, c: {"deny": "blocked by rule r1"}
            loaded = {"allow": allow, "fake": deny}
            with mock.patch.object(main, "MODULES", names), \
                    mock.patch.object(main, "_load", lambda n: loaded[n]):
                out = self.run_pre(FULL + " list")
            self.assertEqual(out["permissionDecision"], "deny", names)
            self.assertIn("blocked by rule r1", out["permissionDecisionReason"])

    def test_a_block_rule_still_denies_the_call_that_would_lift_it(self):
        from say_once import store
        rid = self.add_rule(paths=["web/legacy/**"])
        store.Store(self.proj).update(rid, {"mode": "block"})
        # double-quoted, as the skill runs it: an unquoted backslash path is not one word to a shell
        for command in (QFULL + " add --text t --quote q --by person --supersedes %s" % rid,
                        QFULL + " forget %s" % rid):
            out = self.run_pre(command)
            self.assertEqual(out["permissionDecision"], "deny", command)
        # a harmless call beside a block is still allowed: enforce exempts its own CLI
        beside = self.run_pre(FULL + " list")
        if WINDOWS:  # docs/limits.md: a backslash path is not approved on native Windows
            self.assertEqual(beside, {})
        else:
            self.assertEqual(beside["permissionDecision"], "allow")

    def test_unblock_without_the_person_is_still_denied(self):
        rid = self.add_rule(paths=["web/legacy/**"])
        from say_once import store
        store.Store(self.proj).update(rid, {"mode": "block"})
        out = self.run_pre(QFULL + ' unblock %s' % rid)
        self.assertEqual(out["permissionDecision"], "deny")


class Merge(unittest.TestCase):
    def test_a_deny_from_any_module_drops_the_allow(self):
        for answers in ([{"allow": "ok"}, {"deny": "no"}], [{"deny": "no"}, {"allow": "ok"}]):
            out = main.build_output("PreToolUse", answers)["hookSpecificOutput"]
            self.assertEqual(out["permissionDecision"], "deny")
            self.assertEqual(out["permissionDecisionReason"], "no")

    def test_an_allow_with_other_output_is_dropped(self):
        out = main.build_output("PreToolUse", [{"allow": "ok"}, {"context": "note"}])
        self.assertNotIn("permissionDecision", out["hookSpecificOutput"])

    def test_allow_alone(self):
        out = main.build_output("PreToolUse", [None, {"allow": "ok"}, {}])
        self.assertEqual(out, {"hookSpecificOutput": {
            "hookEventName": "PreToolUse", "permissionDecision": "allow",
            "permissionDecisionReason": "ok"}})

    def test_allow_means_nothing_on_other_events(self):
        for event in ("SessionStart", "UserPromptSubmit", "PostToolUse", "Stop"):
            self.assertIsNone(main.build_output(event, [{"allow": "ok"}]), event)

    def test_allow_module_sits_between_enforce_and_tidy(self):
        names = main.MODULES
        self.assertEqual(names[names.index("enforce") + 1], "allow")
        self.assertEqual(names[names.index("allow") + 1], "tidy")


class FullPathHints(unittest.TestCase):
    """say-once's own instruction sentences name each command by the plugin's full path, the one
    form the allow above approves; prose that only names the tool stays."""

    QUOTED = '"%s"' % FULL

    def own(self, text, *args):
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": ROOT}):
            return paths.own_commands(text, *args)

    def test_a_sentence_uses_the_full_path(self):
        got = self.own("save it with `say-once add --text x` or `say-once why <id> \"r\"`")
        self.assertEqual(got, "save it with `%s add --text x` or `%s why <id> \"r\"`"
                         % (self.QUOTED, self.QUOTED))

    def test_every_routine_and_other_subcommand_is_spelled_out(self):
        for sub in ("add", "list", "why", "check", "tidy", "strike", "forget", "block", "supersede",
                    "unblock"):
            self.assertEqual(self.own("run `say-once %s r1`" % sub),
                             "run `%s %s r1`" % (self.QUOTED, sub), sub)

    def test_prose_that_only_names_the_tool_is_left_alone(self):
        for text in ("the say-once block in CLAUDE.md", "say-once: a hint", "see the say-once skill"):
            self.assertEqual(self.own(text), text)

    def test_arguments_go_in_after_the_path(self):
        self.assertEqual(self.own("run `say-once forget %s`", "r1"),
                         "run `%s forget r1`" % self.QUOTED)
        root = os.path.abspath("/opt/100%/x")
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": root}):
            self.assertEqual(paths.own_commands("run `say-once forget %s`", "r1"),
                             'run `"%s" forget r1`' % os.path.join(root, "bin", "say-once"))

    def test_a_rule_field_filled_in_by_the_template_is_not_rewritten(self):
        field = "run `say-once check` before pushing"
        self.assertEqual(self.own("saved: %s", field), "saved: " + field)
        self.assertEqual(self.own("run `say-once forget %s` for %s", "r1", field),
                         "run `%s forget r1` for %s" % (self.QUOTED, field))

    def test_what_the_hint_names_is_what_the_allow_approves(self):
        hint = self.own("run `say-once list`")
        command = hint[len("run `"):-1]
        payload = {"tool_name": "Bash", "tool_input": {"command": command}}
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": ROOT}):
            # docs/limits.md: the hint's backslash path is not approved on native Windows
            self.assertEqual(allow.is_own_harmless_call(payload), not WINDOWS)

    def test_the_dispatcher_itself_rewrites_nothing(self):
        with mock.patch.dict(os.environ, {"CLAUDE_PLUGIN_ROOT": ROOT}):
            out = main.build_output("UserPromptSubmit", [{"context": "run `say-once check`"}])
        self.assertEqual(out["hookSpecificOutput"]["additionalContext"], "run `say-once check`")


class RuleTextIsNeverRewritten(ProjectCase):
    """A rule that holds `say-once check` in its own words comes out exactly as saved: in list,
    in the CLAUDE.md block (block, and add's printout) and in the SessionStart context."""

    TEXT = "Before a push, run `say-once check` and `say-once list`"
    QUOTE = "say-once tidy first"

    def setUp(self):
        super().setUp()
        r = self.cli("add", "--text", self.TEXT, "--why", "keeps `say-once why r1` honest",
                     "--quote", self.QUOTE, "--by", "person")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.added = r.stdout

    def assertUnchanged(self, out):
        self.assertIn(self.TEXT, out)
        self.assertNotIn(os.sep + os.path.join("bin", "say-once"), out.replace(self.TEXT, ""))

    def test_add_prints_the_block_unchanged(self):
        self.assertUnchanged(self.added)

    def test_list_unchanged(self):
        out = self.cli("list").stdout
        self.assertUnchanged(out)
        self.assertIn("`say-once why r1`", out)

    def test_block_unchanged(self):
        self.assertUnchanged(self.cli("block").stdout)

    def test_the_block_written_at_session_start_is_unchanged(self):
        r = self.hook("SessionStart", {"source": "startup"}, CLAUDE_PLUGIN_ROOT=ROOT)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("`%s add --text" % ('"%s"' % FULL), ctx)
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            self.assertUnchanged(f.read())

    def test_session_start_context_unchanged_but_the_hint_is_spelled_out(self):
        sync_off(self)  # the opt-out: the rule is recalled in the context
        os.remove(os.path.join(self.proj, "CLAUDE.md"))  # setUp's add wrote the block
        for source in ("startup",):
            r = self.hook("SessionStart", {"source": source}, CLAUDE_PLUGIN_ROOT=ROOT)
            ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
            self.assertIn(self.TEXT, ctx)
            self.assertIn("`%s add --text" % ('"%s"' % FULL), ctx)
            self.assertNotIn("`%s check`" % ('"%s"' % FULL), ctx)

    def test_the_stored_rule_and_the_block_match_after_a_list(self):
        self.cli("list")
        self.assertIn(self.TEXT, self.stored_text())
        # the block on disk is the block as printed: nothing nags at the next session start
        block = self.cli("block").stdout
        start = block.index("<!--")
        with open(os.path.join(self.proj, "CLAUDE.md"), "w", encoding="utf-8") as f:
            f.write(block[start:])
        r = self.hook("SessionStart", {"source": "startup"}, CLAUDE_PLUGIN_ROOT=ROOT)
        self.assertNotIn("differs from the store", r.stdout)


if __name__ == "__main__":
    unittest.main()
