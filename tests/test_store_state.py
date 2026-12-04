"""The store's schema and system fields, and the session-state API."""

import datetime
import json
import os
import shutil
import tempfile
import unittest

import support  # noqa: F401
from support import UUID

from say_once import state, store
from say_once.main import Ctx

SHA = "0123456789abcdef0123456789abcdef01234567"


class StoreCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-store-")
        self.now = datetime.datetime(2026, 12, 4, 12, 0, 0, tzinfo=datetime.timezone.utc)
        self.store = store.Store(self.root, now=self.now, env_values=[])

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def base(self, **extra):
        fields = {"text": "use make test", "said_by": "person",
                  "source": {"session_id": UUID, "quote": "q"}}
        fields.update(extra)
        return fields

    def test_attack13_system_fields_survive(self):
        rule = self.store.add(self.base(until={"branch": {"name": "feat/x", "tip": SHA}}))
        self.assertEqual(rule["source"]["session_id"], UUID)
        self.assertEqual(rule["until"]["branch"]["tip"], SHA)
        self.assertEqual(self.store.get(rule["id"]), rule)
        kinds, skipped, unknown = self.store.rescan()
        self.assertEqual((kinds, skipped, unknown), ([], [], 0))
        self.assertEqual(self.store.get(rule["id"])["source"]["session_id"], UUID)

    def test_phrasings_never_stored(self):
        for name, text, needle in support.phrasing_cases() + support.verb_cases():
            with self.subTest(case=name):
                rule = self.store.add(self.base(text="rule " + str(len(name)), why=text,
                                                source={"session_id": UUID, "quote": text}))
                with open(os.path.join(self.store.dir, rule["id"] + ".json")) as f:
                    self.assertNotIn(needle, f.read())

    def test_rescan_writes_back_skipped_files(self):
        """Review finding 3: a skipped file still loses its secret."""
        token = support.gh_token()
        rule = self.store.add(self.base())
        os.makedirs(self.store.dir, exist_ok=True)
        with open(os.path.join(self.store.dir, rule["id"] + ".json")) as f:
            raw = f.read()
        cases = {
            "bogus status": (rule["id"] + ".json",
                             raw.replace('"active"', '"bogus"').replace(
                                 '"use make test"', '"key ' + token + '"')),
            "name not id": ("notes.json", raw.replace('"use make test"', '"key ' + token + '"')),
            "not json": ("r20260101-abcdef.json", "{broken " + token),
        }
        for label, (name, text) in cases.items():
            with open(os.path.join(self.store.dir, name), "w") as f:
                f.write(text)
        kinds, skipped, _ = self.store.rescan()
        self.assertEqual(sorted(skipped), sorted(n for n, _ in cases.values()))
        self.assertIn("github token", kinds)
        for label, (name, _) in cases.items():
            with self.subTest(case=label):
                with open(os.path.join(self.store.dir, name)) as f:
                    self.assertNotIn(token, f.read())

    def test_rescan_uses_entropy_on_skipped_files(self):
        """Revision 5 item 2: a key only the entropy step catches leaves a skipped file too."""
        key = "aB3dE5gH7jK9mN1pQ2rS4tU6vW8xY0zC4f7Hq"
        rule = self.store.add(self.base())
        with open(os.path.join(self.store.dir, rule["id"] + ".json")) as f:
            raw = f.read()
        bogus = raw.replace('"active"', '"bogus"').replace('"use make test"', '"use ' + key + '"')
        named = raw.replace('"use make test"', '"use ' + key + '"')
        for name, text in ((rule["id"] + ".json", bogus), ("notes.json", named)):
            with open(os.path.join(self.store.dir, name), "w") as f:
                f.write(text)
        kinds, skipped, _ = self.store.rescan()
        self.assertEqual(sorted(skipped), sorted([rule["id"] + ".json", "notes.json"]))
        self.assertIn("high-entropy string", kinds)
        for name in skipped:
            with self.subTest(name=name):
                with open(os.path.join(self.store.dir, name)) as f:
                    on_disk = f.read()
                self.assertNotIn(key, on_disk)
                self.assertIn(UUID, on_disk)  # the session id is a system field, set aside

    def test_rescan_keeps_rule_with_private_key_in_unknown_field(self):
        """Revision 5 item 3: a PEM header in an unknown field must not cost the rule."""
        rule = self.store.add(self.base())
        path = os.path.join(self.store.dir, rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["zz_note"] = "-----BEGIN " + "RSA PRIVATE KEY-----\nMIIEowBodyBody\n"
        with open(path, "w") as f:
            json.dump(rec, f)
        self.store.rescan()
        with open(path) as f:
            on_disk = f.read()
        self.assertNotIn("MIIEowBodyBody", on_disk)
        kept = json.loads(on_disk)
        self.assertEqual((kept["id"], kept["said_at"], kept["text"], kept["status"]),
                         (rule["id"], rule["said_at"], "use make test", "active"))

    def test_rescan_placeholder_for_unreadable_file(self):
        rid = "r20260101-abcdef"
        path = os.path.join(self.store.dir, rid + ".json")
        os.makedirs(self.store.dir, exist_ok=True)
        with open(path, "w") as f:
            f.write('{"text": "x", -----BEGIN ' + 'RSA PRIVATE KEY-----\nMIIEowBodyBody "id": ')
        _, skipped, _ = self.store.rescan()
        with open(path) as f:
            on_disk = json.load(f)
        self.assertNotIn("MIIEowBodyBody", json.dumps(on_disk))
        self.assertEqual((on_disk["id"], on_disk["status"], on_disk["status_reason"]),
                         (rid, "retired", "redacted by say-once: unreadable"))
        self.assertEqual(self.store.get(rid)["status"], "retired")
        self.assertEqual(skipped, [rid + ".json"])  # still named, so the person is told

    def test_state_sentences_saved_as_written(self):
        """Revision 6 item 2: saved without [secret]."""
        for text in support.STATE_SENTENCES:
            with self.subTest(text=text):
                rule = self.store.add(self.base(text=text, why=text))
                self.assertEqual((rule["text"], rule["why"]), (text, text))

    def test_free_text_sha_is_redacted_by_entropy(self):
        rule = self.store.add(self.base(text="see " + SHA[:32].replace("0", "Z")))
        self.assertIn("[secret]", rule["text"])

    def test_unknown_keys_refused(self):
        with self.assertRaises(store.RuleError):
            self.store.add(self.base(notes="x"))
        with self.assertRaises(store.RuleError):
            self.store.add(self.base(scope={"paths": [], "commands": [], "keywords": [], "x": []}))
        with self.assertRaises(store.RuleError):
            self.store.add(self.base(id="r20261204-abcdef"))

    def test_formats_validated(self):
        bad = [
            {"source": {"session_id": "not a uuid", "quote": ""}},
            {"until": {"branch": {"name": "x", "tip": "abc"}}},
            {"until": {"date": "next week"}},
            {"until": {"date": "2026-01-01", "text": "x"}},
            {"supersedes": ["r1"]},
            {"mode": "shout"},
            {"strikes": -1},
            {"said_by": "someone"},
            {"check": {"tool": "Bash", "prefix": "a", "glob": "b"}},
            {"text": "x" * 301},
        ]
        for extra in bad:
            with self.subTest(extra=list(extra)):
                with self.assertRaises(store.RuleError) as cm:
                    self.store.add(self.base(**extra))
                self.assertNotIn("not a uuid", str(cm.exception))
        self.assertEqual(self.store.files(), [])

    def test_full_schema_round_trip(self):
        rule = self.store.add(self.base(
            why="it is broken", said_by_name="Ada",
            scope={"paths": ["api/**"], "commands": ["npm test"], "keywords": ["tests"]},
            fails=["npm test"], until={"text": "the npm script is fixed"}, anchors=["Makefile"],
            check={"tool": "Bash", "prefix": "npm test"}, mode="block", strikes=2))
        self.assertEqual(sorted(rule), sorted(store.FIELDS))
        self.assertEqual(rule["id"][:10], "r20261204-")
        self.assertEqual(rule["said_at"], "2026-12-04T12:00:00Z")
        self.assertEqual(rule["check"], {"tool": "Bash", "prefix": "npm test"})
        updated = self.store.update(rule["id"], {"status": "expired",
                                                 "status_reason": "date passed"})
        self.assertEqual(updated["status"], "expired")
        self.assertEqual(self.store.list("active"), [])
        self.assertEqual(len(self.store.list()), 1)

    def test_atomic_write_leaves_no_temp(self):
        self.store.add(self.base())
        names = os.listdir(os.path.join(self.root, ".say-once", "rules"))
        self.assertEqual(len(names), 1)
        self.assertFalse(names[0].startswith(".tmp"))


class State(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-state-")
        self.ctx = Ctx("/p", os.path.join(self.tmp, "d"), UUID, None)

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def test_get_set_reset(self):
        self.assertIsNone(state.get(self.ctx, "pending"))
        state.set(self.ctx, "pending", 3)
        state.set(self.ctx, "shown", "r20261204-abcdef")
        self.assertEqual(state.get(self.ctx, "pending"), 3)
        state.reset(self.ctx, "pending")
        self.assertIsNone(state.get(self.ctx, "pending"))
        self.assertEqual(state.get(self.ctx, "shown"), "r20261204-abcdef")
        self.assertEqual(sorted(os.listdir(os.path.join(self.tmp, "d"))),
                         ["session-%s.json" % UUID, "session-%s.lock" % UUID])

    def test_values_are_small(self):
        with self.assertRaises(ValueError):
            state.set(self.ctx, "x", "a" * 65)
        with self.assertRaises(ValueError):
            state.set(self.ctx, "x", {"a": 1})
        state.set(self.ctx, "x", "a" * 64)

    def test_lists(self):
        state.add_item(self.ctx, "shown", "r20261204-abcdef")
        state.add_item(self.ctx, "shown", "r20261204-abcdef")
        state.add_item(self.ctx, "shown", "r20261204-123456")
        self.assertEqual(state.get(self.ctx, "shown"), ["r20261204-abcdef", "r20261204-123456"])
        self.assertTrue(state.has_item(self.ctx, "shown", "r20261204-123456"))
        self.assertFalse(state.has_item(self.ctx, "shown", "r20990101-000000"))
        self.assertFalse(state.has_item(self.ctx, "refused", "x"))
        state.set(self.ctx, "refused", ["a", "b"])
        self.assertEqual(state.get(self.ctx, "refused"), ["a", "b"])
        state.reset(self.ctx, "shown")
        self.assertIsNone(state.get(self.ctx, "shown"))

    def test_concurrent_add_item_keeps_every_item(self):
        """Parallel hooks: 20 processes adding at once lose nothing."""
        import subprocess
        import sys
        code = ("import sys; sys.path.insert(0, %r)\n"
                "from say_once import state\nfrom say_once.main import Ctx\n"
                "ctx = Ctx('/p', %r, %r, None)\n"
                "state.add_item(ctx, 'shown', sys.argv[1])\n"
                % (support.LIB, self.ctx.data_dir, UUID))
        procs = [subprocess.Popen([sys.executable, "-B", "-c", code, "item-%02d" % i])
                 for i in range(20)]
        for p in procs:
            self.assertEqual(p.wait(timeout=30), 0)
        self.assertEqual(sorted(state.get(self.ctx, "shown")),
                         ["item-%02d" % i for i in range(20)])

    def test_list_limits(self):
        for bad in (["a" * 65], [1], ["a"] * 501, [["nested"]]):
            with self.assertRaises(ValueError):
                state.set(self.ctx, "x", bad)
        with self.assertRaises(ValueError):
            state.add_item(self.ctx, "x", "a" * 65)
        state.set(self.ctx, "x", ["a"] * 500)
        with self.assertRaises(ValueError):
            state.add_item(self.ctx, "x", "b")
        state.set(self.ctx, "y", 3)
        with self.assertRaises(ValueError):
            state.add_item(self.ctx, "y", "b")

    def test_no_data_dir_is_noop(self):
        ctx = Ctx("/p", None, UUID, None)
        state.add_item(ctx, "shown", "x")
        self.assertFalse(state.has_item(ctx, "shown", "x"))
        ctx = Ctx("/p", None, UUID, None)
        state.set(ctx, "pending", 1)
        self.assertIsNone(state.get(ctx, "pending"))
        state.reset(ctx, "pending")


if __name__ == "__main__":
    unittest.main()
