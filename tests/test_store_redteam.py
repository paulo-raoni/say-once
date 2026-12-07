"""Red-team attacks B5 and B6: the store owns everything under .say-once/.

Every secret is built at runtime. Each attack was seen failing before its fix.
"""

import datetime
import json
import os
import shutil
import sys
import tempfile
import time
import unittest
import uuid

import support  # noqa: F401
from support import UUID

from say_once import main, store

NOW = datetime.datetime(2026, 12, 4, 12, 0, 0, tzinfo=datetime.timezone.utc)


def fake_secret():
    return "Zq" + "7Kd" * 8 + "Xw"


def sha_secret():
    return "".join("%x" % ((i * 7 + 3) % 16) for i in range(40))


class Base(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-rt-")
        self.outside = tempfile.mkdtemp(prefix="say-once-out-")
        self.top = os.path.join(self.root, ".say-once")
        self.rules = os.path.join(self.top, "rules")
        self.data = os.path.join(self.root, "..", os.path.basename(self.root) + "-data")
        self.data = os.path.abspath(self.data)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)
        shutil.rmtree(self.outside, ignore_errors=True)
        shutil.rmtree(self.data, ignore_errors=True)

    def store(self, env=()):
        return store.Store(self.root, now=NOW, env_values=list(env))

    def ctx(self, session=UUID):
        return main.Ctx(self.root, self.data, session,
                        datetime.datetime.now(datetime.timezone.utc))

    def put(self, path, text="x"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def read(self, path):
        with open(path) as f:
            return f.read()

    def age(self, path, seconds):
        t = time.time() - seconds
        # A link's own times cannot be set on Windows; a regular file has no such need.
        os.utime(path, (t, t), follow_symlinks=not os.path.islink(path))

    def add_rule(self, **extra):
        fields = {"text": "use make test", "said_by": "person",
                  "source": {"session_id": UUID, "quote": "q"}}
        fields.update(extra)
        return self.store().add(fields)

    def post(self, tool="Bash", ctx=None):
        return store.on_PostToolUse({"tool_name": tool}, ctx or self.ctx())


class SessionIdAndTip(Base):
    """B6: a session id or a branch tip equal to a .env value is never stored."""

    def test_add_with_env_uuid_session_stores_unknown(self):
        env_uuid = str(uuid.uuid4())
        rule = self.store([env_uuid]).add({"text": "r", "said_by": "person",
                                           "source": {"session_id": env_uuid, "quote": "q"}})
        self.assertEqual(rule["source"]["session_id"], "unknown")
        with open(os.path.join(self.rules, rule["id"] + ".json")) as f:
            self.assertNotIn(env_uuid, f.read())

    def test_add_with_env_uuid_uppercase_form(self):
        env_uuid = str(uuid.uuid4())
        rule = self.store([env_uuid.upper()]).add(
            {"text": "r", "said_by": "person",
             "source": {"session_id": env_uuid, "quote": "q"}})
        self.assertEqual(rule["source"]["session_id"], "unknown")

    def test_add_keeps_a_real_session_id(self):
        rule = self.store(["unrelated-value"]).add(
            {"text": "r", "said_by": "person", "source": {"session_id": UUID, "quote": "q"}})
        self.assertEqual(rule["source"]["session_id"], UUID)

    def test_add_with_env_tip_stores_null(self):
        tip = sha_secret()
        rule = self.store([tip]).add({"text": "r", "said_by": "person",
                                      "until": {"branch": {"name": "feat/x", "tip": tip}}})
        self.assertIsNone(rule["until"]["branch"]["tip"])
        with open(os.path.join(self.rules, rule["id"] + ".json")) as f:
            self.assertNotIn(tip, f.read())

    def test_rescan_cleans_a_session_id_written_past_the_store(self):
        env_uuid = str(uuid.uuid4())
        rule = self.add_rule()
        path = os.path.join(self.rules, rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["source"]["session_id"] = env_uuid
        with open(path, "w") as f:
            json.dump(rec, f)
        kinds, skipped, _ = self.store([env_uuid]).rescan()
        self.assertIn(".env value", kinds)
        self.assertEqual(skipped, [])
        with open(path) as f:
            text = f.read()
        self.assertNotIn(env_uuid, text)
        self.assertEqual(json.loads(text)["source"]["session_id"], "unknown")

    def test_rescan_cleans_a_tip_written_past_the_store(self):
        tip = sha_secret()
        rule = self.add_rule(until={"branch": {"name": "feat/x", "tip": None}})
        path = os.path.join(self.rules, rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["until"]["branch"]["tip"] = tip
        with open(path, "w") as f:
            json.dump(rec, f)
        kinds, skipped, _ = self.store([tip]).rescan()
        self.assertIn(".env value", kinds)
        with open(path) as f:
            text = f.read()
        self.assertNotIn(tip, text)
        self.assertIsNone(json.loads(text)["until"]["branch"]["tip"])


class Walker(Base):
    """B5: nothing but scrubbed rule files stays under .say-once/."""

    def test_non_rule_file_removed_by_any_tool(self):
        for tool in ("Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Task"):
            with self.subTest(tool=tool):
                path = self.put(os.path.join(self.top, "notes.txt"), fake_secret())
                out = self.post(tool)
                self.assertFalse(os.path.lexists(path))
                self.assertIn("removed or cleaned 1 files in .say-once/ that were not written "
                              "by say-once", out["context"])

    def test_report_names_paths_never_content(self):
        secret = fake_secret()
        self.put(os.path.join(self.top, "notes.txt"), secret)
        out = self.post()
        self.assertIn(".say-once/notes.txt", out["context"])
        self.assertNotIn(secret, out["context"])

    def test_a_secret_in_a_file_name_is_not_echoed(self):
        env_secret = "hunter2-" + fake_secret()
        self.put(os.path.join(self.root, ".env"), "DEPLOY_TOKEN=%s\n" % env_secret)
        self.put(os.path.join(self.top, env_secret + ".txt"), "x")
        out = self.post()
        self.assertNotIn(env_secret, out["context"])
        self.assertFalse(os.listdir(self.top))

    def test_hidden_rule_file_removed(self):
        path = self.put(os.path.join(self.rules, ".h.json"), fake_secret())
        self.post()
        self.assertFalse(os.path.lexists(path))

    def test_files_that_are_not_rules_in_rules_removed(self):
        paths = [self.put(os.path.join(self.rules, n), "x")
                 for n in ("notes.json", "R20261204-abcdef.JSON", "r20261204-abcdef.txt",
                           "r20261204-abcdef.json.bak")]
        self.post()
        for path in paths:
            self.assertFalse(os.path.lexists(path), path)

    def test_works_when_rules_folder_is_missing(self):
        path = self.put(os.path.join(self.top, "notes.txt"), "x")
        self.assertFalse(os.path.exists(self.rules))
        self.post()
        self.assertFalse(os.path.lexists(path))

    def test_users_own_file_and_nested_folders_removed(self):
        a = self.put(os.path.join(self.top, "README.md"), "hello")
        b = self.put(os.path.join(self.top, "sub", "deep", "x.txt"), fake_secret())
        out = self.post()
        self.assertFalse(os.path.lexists(a))
        self.assertFalse(os.path.lexists(os.path.join(self.top, "sub")))
        self.assertIn("2 files", out["context"])
        self.assertTrue(os.path.isdir(self.top))
        self.assertFalse(os.path.exists(b))

    def test_write_through_a_symlink_to_the_store_is_removed(self):
        os.makedirs(self.top)
        os.symlink(self.top, os.path.join(self.root, "st"))
        self.put(os.path.join(self.root, "st", "notes.txt"), fake_secret())
        self.assertTrue(os.path.exists(os.path.join(self.top, "notes.txt")))
        self.post()
        self.assertFalse(os.path.exists(os.path.join(self.top, "notes.txt")))

    def test_symlink_inside_is_unlinked_and_the_target_survives(self):
        target_file = self.put(os.path.join(self.outside, "keep.txt"), "keep")
        target_dir = os.path.join(self.outside, "dir")
        self.put(os.path.join(target_dir, "inner.txt"), "inner")
        os.makedirs(self.rules)
        os.symlink(target_file, os.path.join(self.top, "f"))
        os.symlink(target_dir, os.path.join(self.top, "d"))
        os.symlink(target_file, os.path.join(self.rules, "r20261204-abcdef.json"))
        self.post()
        self.assertEqual(os.listdir(self.top), ["rules"])
        self.assertEqual(os.listdir(self.rules), [])
        self.assertEqual(self.read(target_file), "keep")
        self.assertEqual(self.read(os.path.join(target_dir, "inner.txt")), "inner")

    def test_symlink_inside_a_nested_folder_never_followed(self):
        target_dir = os.path.join(self.outside, "dir")
        keep = self.put(os.path.join(target_dir, "inner.txt"), "inner")
        os.makedirs(os.path.join(self.top, "sub"))
        os.symlink(target_dir, os.path.join(self.top, "sub", "link"))
        self.post()
        self.assertFalse(os.path.lexists(os.path.join(self.top, "sub")))
        self.assertEqual(self.read(keep), "inner")

    def test_symlinked_store_is_unlinked_not_walked(self):
        keep = self.put(os.path.join(self.outside, "notes.txt"), "keep")
        rules = os.path.join(self.outside, "rules")
        os.makedirs(rules)
        os.symlink(self.outside, self.top)
        out = self.post()
        self.assertFalse(os.path.lexists(self.top))
        self.assertEqual(self.read(keep), "keep")
        self.assertTrue(os.path.isdir(rules))
        self.assertIn(".say-once was a link", out["context"])

    def test_symlinked_rules_is_unlinked_not_walked(self):
        keep = self.put(os.path.join(self.outside, "r20261204-abcdef.json"), fake_secret())
        os.makedirs(self.top)
        os.symlink(self.outside, self.rules)
        out = self.post()
        self.assertFalse(os.path.lexists(self.rules))
        self.assertEqual(self.read(keep), fake_secret())
        self.assertIn("removed or cleaned 1 files", out["context"])

    def test_hard_link_to_an_outside_file_is_removed_not_rewritten(self):
        outside = self.put(os.path.join(self.outside, "x"), "keep")
        os.makedirs(self.top)
        os.link(outside, os.path.join(self.top, "x"))
        self.post()
        self.assertFalse(os.path.lexists(os.path.join(self.top, "x")))
        self.assertEqual(self.read(outside), "keep")

    def test_hard_linked_rule_is_replaced_not_changed_in_place(self):
        token = support.gh_token()
        rule = self.add_rule()
        path = os.path.join(self.rules, rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["why"] = "deploy with " + token
        with open(path, "w") as f:
            json.dump(rec, f)
        outside = os.path.join(self.outside, "copy.json")
        os.link(path, outside)
        self.post()
        self.assertNotIn(token, self.read(path))
        self.assertIn(token, self.read(outside))

    def test_young_temp_file_stays_old_one_goes(self):
        young = self.put(os.path.join(self.rules, ".tmp-abc123.json"), "{}")
        old = self.put(os.path.join(self.rules, ".tmp-def456.json"), "{}")
        self.age(old, 120)
        self.post()
        self.assertTrue(os.path.exists(young))
        self.assertFalse(os.path.exists(old))
        self.age(young, 61)
        self.post()
        self.assertFalse(os.path.exists(young))

    def test_the_stores_own_temp_names_match_the_pattern(self):
        os.makedirs(self.rules)
        import tempfile as tf
        fd, tmp = tf.mkstemp(dir=self.rules, prefix=".tmp-", suffix=".json")
        os.close(fd)
        self.assertTrue(store.TMP_RE.match(os.path.basename(tmp)))

    def test_clean_rule_is_never_rewritten(self):
        rule = self.add_rule()
        path = os.path.join(self.rules, rule["id"] + ".json")
        before = os.stat(path)
        out = self.post()
        after = os.stat(path)
        self.assertIsNone(out)
        self.assertEqual((before.st_ino, before.st_mtime_ns), (after.st_ino, after.st_mtime_ns))

    def test_a_rule_with_a_secret_is_cleaned_and_counted(self):
        token = support.gh_token()
        rule = self.add_rule()
        path = os.path.join(self.rules, rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["why"] = "deploy with " + token
        with open(path, "w") as f:
            json.dump(rec, f)
        out = self.post()
        self.assertNotIn(token, self.read(path))
        self.assertIn("removed or cleaned 1 files", out["context"])
        self.assertNotIn(token, out["context"])
        self.assertIsNone(self.post())

    def test_fingerprint_skips_unchanged_rules_and_rechecks_changed_ones(self):
        rule = self.add_rule()
        path = os.path.join(self.rules, rule["id"] + ".json")
        calls = []
        real = store.Store._rescan_file

        def spy(self_, name):
            calls.append(name)
            return real(self_, name)
        store.Store._rescan_file = spy
        try:
            self.post()
            self.assertEqual(len(calls), 1)
            self.post()
            self.assertEqual(len(calls), 1)
            with open(path) as f:
                rec = json.load(f)
            rec["why"] = "changed by hand, and longer"
            with open(path, "w") as f:
                json.dump(rec, f)
            self.post()
            self.assertEqual(len(calls), 2)
        finally:
            store.Store._rescan_file = real

    def test_without_a_data_dir_every_pass_is_full(self):
        self.add_rule()
        calls = []
        real = store.Store._rescan_file
        store.Store._rescan_file = lambda s_, n: (calls.append(n), real(s_, n))[1]
        try:
            ctx = main.Ctx(self.root, None, UUID, NOW)
            self.post(ctx=ctx)
            self.post(ctx=ctx)
        finally:
            store.Store._rescan_file = real
        self.assertEqual(len(calls), 2)

    def test_removal_is_never_capped_but_the_rescan_is(self):
        for i in range(600):
            self.put(os.path.join(self.top, "junk%d.txt" % i), "x")
        for i in range(store.WATCH_MAX_ENTRIES + 5):
            self.put(os.path.join(self.rules, "r20261204-%06x.json" % i), "{}")
        out = self.post()
        self.assertEqual(len([n for n in os.listdir(self.top) if n != "rules"]), 0)
        self.assertIn("check limit", out["context"])

    def test_byte_limit_stops_the_rescan(self):
        for i in range(3):
            self.put(os.path.join(self.rules, "r20261204-%06x.json" % i),
                     "x" * (1024 * 1024))
        res = store.watch(self.root, datetime.datetime.now(datetime.timezone.utc), self.data)
        self.assertTrue(res.capped)

    def test_session_start_removes_junk_and_leaves_rules_to_remember(self):
        token = support.gh_token()
        rule = self.add_rule()
        path = os.path.join(self.rules, rule["id"] + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["why"] = "deploy with " + token
        with open(path, "w") as f:
            json.dump(rec, f)
        junk = self.put(os.path.join(self.top, "notes.txt"), "x")
        out = store.on_SessionStart({"source": "startup"}, self.ctx())
        self.assertFalse(os.path.lexists(junk))
        self.assertIn(token, self.read(path))
        self.assertIn("removed or cleaned 1 files", out["context"])

    def test_stop_runs_the_walk(self):
        path = self.put(os.path.join(self.top, "notes.txt"), "x")
        store.on_Stop({}, self.ctx())
        self.assertFalse(os.path.lexists(path))

    def test_folder_link_fallback_for_windows(self):
        folder = os.path.join(self.outside, "plain")
        os.makedirs(folder)
        real = os.unlink

        def refuse(p, *a, **k):
            if p == folder:
                raise PermissionError("a folder link needs rmdir")
            return real(p, *a, **k)
        os.unlink = refuse
        try:
            store._remove_link(folder)
        finally:
            os.unlink = real
        self.assertFalse(os.path.exists(folder))

    def test_a_reparse_point_counts_as_a_link(self):
        class St(object):
            st_mode = 0o040000
            st_file_attributes = 0x400
        real = os.lstat
        os.lstat = lambda p: St()
        try:
            self.assertTrue(store._is_link(self.outside))
        finally:
            os.lstat = real

    def test_the_store_module_is_last_in_the_dispatch_order(self):
        self.assertEqual(main.MODULES[:3], ("guard", "expire", "remember"))
        self.assertEqual(main.MODULES[-3:], ("tidy", "store", "backstop"))


class FixRound(Base):
    """Landing review: the findings of the first review, each seen failing first."""

    def leak(self, rule_id, why):
        path = os.path.join(self.rules, rule_id + ".json")
        with open(path) as f:
            rec = json.load(f)
        rec["why"] = why
        with open(path, "w") as f:
            json.dump(rec, f)
        return path

    def test_oversized_rule_is_deleted_and_later_files_still_checked(self):
        token = support.gh_token()
        big = self.put(os.path.join(self.rules, "r20261204-000000.json"),
                       "x" * (store.WATCH_MAX_BYTES + 1))
        rule = self.add_rule()
        later = self.leak(rule["id"], "deploy with " + token)
        self.assertGreater(os.path.basename(later), os.path.basename(big))
        out = self.post()
        self.assertFalse(os.path.exists(big))
        self.assertNotIn(token, self.read(later))
        self.assertNotIn("check limit", out["context"])
        self.assertIn("removed or cleaned 2 files", out["context"])
        self.assertIsNone(self.post())

    def test_every_pass_reads_at_least_one_file(self):
        for i in range(3):
            self.put(os.path.join(self.rules, "r20261204-%06x.json" % i),
                     "x" * (store.WATCH_MAX_BYTES - 10))
        seen = []
        real = store.Store._rescan_file
        store.Store._rescan_file = lambda s_, n: (seen.append(n), real(s_, n))[1]
        try:
            res = store.watch(self.root, datetime.datetime.now(datetime.timezone.utc), self.data)
            self.assertTrue(res.capped)
            self.assertEqual(len(seen), 1)
            store.watch(self.root, datetime.datetime.now(datetime.timezone.utc), self.data)
            self.assertEqual(len(seen), 2)
        finally:
            store.Store._rescan_file = real

    @unittest.skipIf(sys.platform == "win32",
                     "docs/limits.md, Native Windows: Windows reports another time as the change time, a same-size edit with its mtime put back is not noticed")
    def test_same_size_edit_with_mtime_put_back_is_rescanned(self):
        token = support.gh_token()
        rule = self.add_rule(why="aaaa " + "b" * len(token))
        self.post()
        path = os.path.join(self.rules, rule["id"] + ".json")
        before = os.stat(path)
        text = self.read(path).replace("aaaa " + "b" * len(token), "aaaa " + token)
        with open(path, "w") as f:
            f.write(text)
        os.utime(path, ns=(before.st_atime_ns, before.st_mtime_ns))
        self.assertEqual(os.stat(path).st_size, before.st_size)
        self.post()
        self.assertNotIn(token, self.read(path))

    def test_a_regular_file_named_say_once_is_removed(self):
        self.put(self.top, fake_secret())
        out = self.post()
        self.assertFalse(os.path.lexists(self.top))
        self.assertIn(".say-once", out["context"])

    def test_rescan_never_reads_or_writes_through_a_linked_rules(self):
        token = support.gh_token()
        keep = self.put(os.path.join(self.outside, "r20261204-abcdef.json"),
                        json.dumps({"id": "r20261204-abcdef", "said_at": "x", "why": token}))
        before = self.read(keep)
        os.makedirs(self.top)
        os.symlink(self.outside, self.rules)
        self.assertEqual(self.store().rescan(), ([], [], 0))
        self.assertEqual(self.read(keep), before)

    def test_rescan_never_goes_through_a_linked_store(self):
        keep = self.put(os.path.join(self.outside, "rules", "r20261204-abcdef.json"),
                        json.dumps({"id": "r20261204-abcdef", "said_at": "x",
                                    "why": support.gh_token()}))
        before = self.read(keep)
        os.symlink(self.outside, self.top)
        self.assertEqual(self.store().rescan(), ([], [], 0))
        self.assertEqual(self.read(keep), before)

    def test_young_temp_with_a_secret_goes_at_once(self):
        bad = self.put(os.path.join(self.rules, ".tmp-aaa111.json"),
                       '{"why": "deploy with %s"}' % support.gh_token())
        good = self.put(os.path.join(self.rules, ".tmp-bbb222.json"), '{"why": "fine"}')
        self.post()
        self.assertFalse(os.path.exists(bad))
        self.assertTrue(os.path.exists(good))


class ThroughTheHook(support.ProjectCase):
    """The real hook process: the line reaches the model, the junk is gone."""

    def test_post_tool_use_after_a_python_write(self):
        secret = fake_secret()
        junk = self.write(".say-once/notes.txt", secret)
        r = self.hook("PostToolUse", {"tool_name": "Bash",
                                      "tool_input": {"command": "python3 w.py"}})
        self.assertEqual(r.returncode, 0, r.stderr)
        ctx = json.loads(r.stdout)["hookSpecificOutput"]["additionalContext"]
        self.assertIn("removed or cleaned 1 files in .say-once/", ctx)
        self.assertNotIn(secret, r.stdout + r.stderr)
        self.assertFalse(os.path.exists(junk))

    def test_session_start_after_a_python_write(self):
        junk = self.write(".say-once/rules/.h.json", fake_secret())
        r = self.hook("SessionStart", {"source": "startup"})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("removed or cleaned 1 files in .say-once/", r.stdout)
        self.assertFalse(os.path.exists(junk))


if __name__ == "__main__":
    unittest.main()
