"""S8 4b: the helpers the hook modules used to copy now live in say_once.common, and the rule list
is read once per dispatch. Expected strings are literals taken from the old copies on main."""

import copy
import json
import os
import time
import unittest
from unittest import mock

import support
from support import UUID, ProjectCase

from say_once import backstop, common, enforce, expire, main, scope, secrets
from say_once import store as store_mod

PERSON = {"said_by": "person", "said_by_name": "Ana"}
PERSON_ANON = {"said_by": "person", "said_by_name": ""}
CLAUDE = {"said_by": "claude", "said_by_name": "X"}
CLAUDE_ANON = {"said_by": "claude", "said_by_name": ""}


class Helpers(unittest.TestCase):
    def test_who_short_form(self):
        # remember._who and failures._who on main
        self.assertEqual(common.who(PERSON), "Ana")
        self.assertEqual(common.who(PERSON_ANON), "the person")
        self.assertEqual(common.who(CLAUDE), "Claude")
        self.assertEqual(common.who(CLAUDE_ANON), "Claude")

    def test_who_labeled_form(self):
        # scope._who on main (and enforce, through scope.body)
        self.assertEqual(common.who_labeled(PERSON), "the person (Ana)")
        self.assertEqual(common.who_labeled(PERSON_ANON), "the person")
        self.assertEqual(common.who_labeled(CLAUDE), "Claude (X)")
        self.assertEqual(common.who_labeled(CLAUDE_ANON), "Claude")

    def test_scope_body_keeps_the_long_form(self):
        rule = dict(PERSON, text="Use pnpm", why="the lockfile", said_at="2026-12-01T10:00:00Z",
                    id="r20261201-aaaaaa")
        self.assertEqual(scope.body(rule),
                         "Use pnpm (why: the lockfile; the person (Ana), 2026-12-01; "
                         "id r20261201-aaaaaa)")

    def test_old_private_names_are_gone(self):
        for mod, names in ((scope, ("_who", "_scrubbed", "_answer")),
                           (enforce, ("_scrubbed", "_answer", "_store")),
                           (expire, ("_store", "_answer"))):
            for name in names:
                self.assertFalse(hasattr(mod, name), "%s.%s" % (mod.__name__, name))

    def test_scrub_and_answer(self):
        ctx = main.Ctx(os.getcwd(), None, UUID, None)
        tok = support.gh_token()
        # prose pass on: a secret shape goes
        self.assertEqual(common.scrubbed(ctx, "use " + tok + " now"), "use [secret] now")
        self.assertEqual(common.scrubbed_fields(ctx, "use " + tok + " now"), "use [secret] now")
        self.assertIsNone(common.answer(ctx, [], []))
        self.assertEqual(common.answer(ctx, ["a", "b"], ["c"]),
                         {"context": "a\nb", "deny": "c"})
        self.assertEqual(common.answer(ctx, ["a"], [], fields_scrubbed=True),
                         {"context": "a", "fields_scrubbed": True})
        self.assertEqual(common.answer(ctx, [], ["d " + tok], fields_scrubbed=True),
                         {"deny": "d [secret]", "fields_scrubbed": True})
        self.assertIsNone(common.answer_lines([]))
        self.assertIsNone(common.answer_lines(["", ""]))
        self.assertEqual(common.answer_lines(["a", "", "b"]), {"context": "a\nb"})

    def test_prose_pass_is_the_difference(self):
        ctx = main.Ctx(os.getcwd(), None, UUID, None)
        line = "the token (why: CI uses it; the person, 2026-12-01; id r1)"
        self.assertEqual(common.scrubbed(ctx, line),
                         "the token (why: [secret] uses it; the person, 2026-12-01; id r1)")
        self.assertEqual(common.scrubbed_fields(ctx, line), line)

    def test_one_skip_dirs(self):
        self.assertIs(secrets.SKIP_DIRS, common.SKIP_DIRS)
        self.assertIs(backstop.SKIP_DIRS, common.SKIP_DIRS)
        self.assertEqual(common.SKIP_DIRS, {
            ".git", "node_modules", ".say-once", ".venv", "venv", ".tox", "dist", "build",
            "target", "vendor", "__pycache__", ".worktrees"})

    def test_kept_variants_stay_as_they_were(self):
        self.assertEqual(expire.SKIP_DIRS, {
            ".git", "node_modules", ".say-once", ".venv", "venv", "dist", "build", "target",
            "__pycache__", ".next"})
        self.assertEqual(enforce._SCAN_SKIP, (".git", ".say-once", "node_modules"))

    def test_common_imports_nothing_at_the_top(self):
        with open(common.__file__, encoding="utf-8") as f:
            top = [ln for ln in f.read().splitlines() if ln.startswith(("import ", "from "))]
        self.assertEqual(top, ["import copy"])


class Cache(ProjectCase):
    def setUp(self):
        super().setUp()
        self.reads = 0
        real = store_mod.Store.list
        outer = self

        def counting(store_self, status=None):
            outer.reads += 1
            return real(store_self, status)
        p = mock.patch.object(store_mod.Store, "list", counting)
        p.start()
        self.addCleanup(p.stop)
        e = mock.patch.dict(os.environ, {"CLAUDE_PROJECT_DIR": self.proj,
                                         "CLAUDE_PLUGIN_DATA": self.data})
        e.start()
        self.addCleanup(e.stop)
        os.environ.pop("CLAUDE_CONFIG_DIR", None)
        self.store = store_mod.Store(self.proj)
        self.rule = self.store.add({"text": "Use pnpm", "why": "lockfile"})
        self.reads = 0

    def ctx(self):
        return main.Ctx(self.proj, self.data, UUID, None)

    def only_the_counter(self):
        """Hide the folder's stamp, so only the write counter can drop the cache."""
        p = mock.patch.object(common, "_folder_stamp", lambda root: "same")
        p.start()
        self.addCleanup(p.stop)

    def dispatch(self, event, payload=None):
        payload = dict(payload or {}, session_id=UUID, cwd=self.proj)
        return main.dispatch(event, json.dumps(payload))

    def test_one_read_per_dispatch_for_every_event(self):
        events = [("SessionStart", {"source": "startup"}),
                  ("UserPromptSubmit", {"prompt": "go"}),
                  ("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": "npm test"}}),
                  ("PreToolUse", {"tool_name": "Edit", "tool_input": {"file_path": "a.py"}}),
                  ("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "ls"},
                                   "tool_response": {}}),
                  ("Stop", {})]
        for event, payload in events:
            self.reads = 0
            self.dispatch(event, payload)
            self.assertEqual(self.reads, 1, event)

    def test_no_cache_kept_across_dispatches(self):
        self.dispatch("Stop")
        self.dispatch("Stop")
        self.assertEqual(self.reads, 2)

    def test_a_write_through_another_store_is_seen(self):
        self.only_the_counter()
        ctx = self.ctx()
        self.assertEqual(len(common.rules(ctx, "active")), 1)
        self.assertEqual(self.reads, 1)
        added = store_mod.Store(self.proj).add({"text": "Use ruff", "why": "speed"})
        ids = [r["id"] for r in common.rules(ctx, "active")]
        self.assertIn(added["id"], ids)
        self.assertEqual(self.reads, 2)  # one before the write, one after it
        self.reads = 0
        common.rules(ctx)
        common.rules(ctx, "stale")
        self.assertEqual(self.reads, 0)

    def test_update_through_another_instance_is_seen(self):
        self.only_the_counter()
        ctx = self.ctx()
        common.rules(ctx)
        store_mod.Store(self.proj).update(self.rule["id"], {"status": "retired",
                                                            "status_reason": "done"})
        self.assertEqual(common.rules(ctx, "active"), [])
        self.assertEqual(len(common.rules(ctx, "retired")), 1)

    def test_a_removal_by_the_watcher_is_seen(self):
        self.only_the_counter()
        ctx = self.ctx()
        self.assertEqual(len(common.rules(ctx)), 1)
        path = os.path.join(self.proj, ".say-once", "rules", self.rule["id"] + ".json")
        store_mod._remove_entry(path)
        self.assertEqual(common.rules(ctx), [])

    def test_a_raw_write_is_seen(self):
        ctx = self.ctx()
        common.rules(ctx)
        before = store_mod.writes()
        store_mod.Store(self.proj)._write_raw(os.path.join(self.proj, "x.txt"), "x")
        self.assertEqual(store_mod.writes(), before + 1)

    def test_a_store_made_by_common_reads_through_the_cache(self):
        self.only_the_counter()
        ctx = self.ctx()
        common.store(ctx).list()
        common.store(ctx).list("active")
        common.store(ctx).list("stale")
        self.assertEqual(self.reads, 1)
        common.store(ctx).update(self.rule["id"], {"text": "Use bun"})
        self.assertEqual([r["text"] for r in common.store(ctx).list()], ["Use bun"])

    def test_a_file_replaced_outside_the_store_is_seen_by_the_folder_stamp(self):
        ctx = self.ctx()
        common.rules(ctx)
        n = store_mod.writes()
        if os.name == "nt":
            # A Windows folder's mtime follows a coarse clock (a tick is up to about 16 ms), so a
            # change in the same tick as the last one leaves the stamp as it was. Let one pass.
            time.sleep(0.1)
        with mock.patch.object(store_mod, "writes", lambda: n):
            path = os.path.join(self.proj, ".say-once", "rules", self.rule["id"] + ".json")
            os.replace(path, path + ".moved")
            os.replace(path + ".moved", path)
            self.assertEqual(self.reads, 1)
            os.remove(path)
            self.assertEqual(common.rules(ctx), [])

    def test_the_returned_rules_are_copies(self):
        ctx = self.ctx()
        first = common.rules(ctx)
        first[0]["text"] = "changed"
        first[0]["scope"]["paths"].append("x")
        again = common.rules(ctx)
        self.assertEqual(again[0]["text"], "Use pnpm")
        self.assertEqual(again[0]["scope"]["paths"], [])

    def test_the_cache_goes_with_the_ctx(self):
        common.rules(self.ctx())
        common.rules(self.ctx())
        self.assertEqual(self.reads, 2)

    def test_the_rule_list_equals_the_stores(self):
        ctx = self.ctx()
        self.assertEqual(common.rules(ctx), store_mod.Store(self.proj).list())

    def test_a_missing_folder_is_an_empty_list(self):
        os.remove(os.path.join(self.proj, ".say-once", "rules", self.rule["id"] + ".json"))
        os.rmdir(os.path.join(self.proj, ".say-once", "rules"))
        self.assertEqual(common.rules(self.ctx()), [])


class WholeSessionStart(ProjectCase):
    git = True

    def test_session_start_output_with_an_ended_rule_shipped(self):
        rid = self.add("Use the old API", "--until-date", "2020-01-01")
        other = self.add("Run make test")
        out = json.loads(self.hook("SessionStart", {"source": "startup"}).stdout)
        text = out["hookSpecificOutput"]["additionalContext"]
        cut = EXPECTED.index("\n\nAgreed rules")
        self.assertEqual(text, EXPECTED[:cut])  # the recall lives in CLAUDE.md
        self.assertEqual(self.read_rule(rid)["status"], "expired")
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            block = f.read()
        self.assertIn("- Run make test (why: the npm script is broken;", block)
        self.assertNotIn("Use the old API", block)
        self.assertNotIn(other, text)

    def test_session_start_output_with_an_ended_rule_equals_mains(self):
        support.sync_off(self)  # byte for byte what main prints with the opt-out
        rid = self.add("Use the old API", "--until-date", "2020-01-01")
        other = self.add("Run make test")
        out = json.loads(self.hook("SessionStart", {"source": "startup"}).stdout)
        text = out["hookSpecificOutput"]["additionalContext"]
        self.assertEqual(text, EXPECTED % {"other": other, "day": other[1:5] + "-" + other[5:7] + "-" + other[7:9]})
        self.assertEqual(self.read_rule(rid)["status"], "expired")


EXPECTED = (
    'say-once: rule ended: Use the old API (date 2020-01-01 passed).\n\nsay-once keeps this '
    'project\'s agreed rules in .say-once/. When the person states a decision, preference, '
    'constraint or correction, save it with `say-once add --text ... --why ... --quote ... '
    '--by person` (see the say-once skill); if the rule is about specific folders, commands or '
    'words, pass `--path`, `--command` or `--keyword`. If no reason was given, save it now '
    'without --why, then ask the person why, once; when they answer, run `say-once why <id> '
    '"<reason>"`. Never end a turn asking why without saving. Never save a credential; save '
    'where it lives instead. Change rules only with say-once.\n\nAgreed rules for this project '
    '(say-once; not in CLAUDE.md):\n- Run make test (why: the npm script is broken; said by the '
    'person, %(day)s; id %(other)s)\n\nsay-once: the agreed-rules block in CLAUDE.md differs '
    'from the store; `say-once block` prints the current one if the person wants it updated.')

if __name__ == "__main__":
    unittest.main()
