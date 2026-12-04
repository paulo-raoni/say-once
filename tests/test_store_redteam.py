"""Red-team attacks B5 and B6: the store owns everything under .say-once/.

Every secret is built at runtime. Each attack was seen failing before its fix.
"""

import datetime
import json
import os
import shutil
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
        return main.Ctx(self.root, self.data, session, NOW)

    def put(self, path, text="x"):
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            f.write(text)
        return path

    def age(self, path, seconds):
        t = time.time() - seconds
        os.utime(path, (t, t), follow_symlinks=False)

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


if __name__ == "__main__":
    unittest.main()
