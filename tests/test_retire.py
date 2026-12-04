"""S7d: the usage log and the SessionStart nudge for scoped rules that never come up."""

import datetime
import json
import os
import unittest

from support import ProjectCase

from say_once import failures, scope, tidy, usage
from say_once import store as store_mod
from say_once.main import Ctx

UTC = datetime.timezone.utc
T0 = datetime.datetime(2026, 12, 1, 10, 0, 0, tzinfo=UTC)
DAY = datetime.timedelta(days=1)
SECRET_TEXT = "Zebrafish quokka marker sentence for the scoped rule"


def sid(n):
    return "123e4567-e89b-42d3-a456-%012d" % n


class RetireCase(ProjectCase):
    def setUp(self):
        super().setUp()
        self.write("api/app.py", "x = 1\n")
        self.n = 0

    def ctx(self, now, data=True, session=None):
        self.n += 1
        return Ctx(self.proj, self.data if data else None,
                   session or sid(self.n), now)

    def rule(self, age_days=20, text="Every handler validates input", mode="remind", strikes=0,
             **fields):
        fields.setdefault("scope", {"paths": ["api/**"], "commands": [], "keywords": []})
        s = store_mod.Store(self.proj, now=T0 - age_days * DAY)
        rule = s.add(dict(text=text, why="bad input crashed production", mode=mode,
                          strikes=strikes, **fields))
        return rule["id"]

    def start(self, count, first=T0):
        """`count` SessionStarts, one hour apart; the outputs, in order."""
        outs = []
        for i in range(count):
            outs.append(tidy.on_SessionStart({}, self.ctx(first + datetime.timedelta(hours=i))))
        return outs

    def listed(self, outs, rule_id):
        return any(o and rule_id in o["context"] for o in outs)

    def read_use(self):
        with open(os.path.join(self.data, "usage.json")) as f:
            return json.load(f)

    def touch(self, now, rel="api/app.py"):
        return scope.on_PreToolUse(
            {"tool_name": "Read", "tool_input": {"file_path": os.path.join(self.proj, rel)}},
            self.ctx(now))


class Listing(RetireCase):
    def test_scoped_rule_never_acted_on_is_listed(self):
        rid = self.rule()
        outs = self.start(10)
        self.assertTrue(self.listed(outs, rid))
        self.assertFalse(self.listed(outs[:9], rid))  # the tenth session brings it
        text = outs[9]["context"]
        self.assertIn('say-once forget %s --why "never came up in 10 sessions"' % rid, text)
        self.assertIn("this machine only", text)
        self.assertIn("rarely touched", text)

    def test_rule_acted_on_is_not_listed(self):
        rid = self.rule()
        self.assertIsNotNone(self.touch(T0 - DAY))
        self.assertEqual(self.read_use()["rules"][rid]["n"], 1)
        self.assertFalse(self.listed(self.start(12), rid))

    def test_rule_acted_on_long_ago_is_listed_again(self):
        rid = self.rule(age_days=60)
        self.touch(T0 - 40 * DAY)
        self.assertTrue(self.listed(self.start(10), rid))

    def test_project_wide_rule_is_never_listed(self):
        rid = self.rule(scope={"paths": [], "commands": [], "keywords": []})
        self.assertFalse(self.listed(self.start(12), rid))

    def test_fails_only_lesson_is_never_listed(self):
        rid = self.rule(scope={"paths": [], "commands": [], "keywords": []},
                        fails=["npm test"])
        self.assertFalse(self.listed(self.start(12), rid))

    def test_scoped_lesson_that_refused_a_command_is_not_listed(self):
        rid = self.rule(scope={"paths": [], "commands": ["npm"], "keywords": []},
                        fails=["npm test"])
        out = failures.on_PreToolUse(
            {"tool_name": "Bash", "tool_input": {"command": "npm test"}}, self.ctx(T0 - DAY))
        self.assertIn("deny", out)
        self.assertEqual(self.read_use()["rules"][rid]["n"], 1)
        self.assertFalse(self.listed(self.start(12), rid))

    def test_young_rule_is_not_listed(self):
        young = self.rule(age_days=13)
        self.assertFalse(self.listed(self.start(12), young))

    def test_nine_sessions_are_too_few(self):
        rid = self.rule()
        self.assertFalse(self.listed(self.start(9), rid))

    def test_block_and_struck_rules_are_not_listed(self):
        blocked = self.rule(mode="block")
        struck = self.rule(strikes=1)
        outs = self.start(12)
        self.assertFalse(self.listed(outs, blocked))
        self.assertFalse(self.listed(outs, struck))

    def test_text_is_scrubbed_and_cut(self):
        rid = self.rule(text="Handlers validate input. " * 11)
        text = self.start(10)[9]["context"]
        line = [l for l in text.splitlines() if rid in l][0]
        self.assertIn("...", line)
        self.assertLess(len(line), 260)

    def test_at_most_five_are_named(self):
        ids = [self.rule(text="Rule number %d for the api" % i) for i in range(7)]
        text = self.start(10)[9]["context"]
        self.assertIn("7 rules never came up", text)
        self.assertEqual(sum(1 for i in ids if i in text), 5)
        self.assertIn("and 2 more", text)


class Nudge(RetireCase):
    def test_fires_once_in_seven_days(self):
        rid = self.rule()
        outs = self.start(14)
        self.assertEqual([i for i, o in enumerate(outs) if o], [9])
        # Seven days later the set is the same: no second nudge.
        later = self.start(3, T0 + 8 * DAY)
        self.assertFalse(any(later))
        self.assertTrue(rid in outs[9]["context"])

    def test_a_changed_set_waits_for_the_seven_days(self):
        self.rule()
        self.start(10)
        second = self.rule(age_days=25, text="Another scoped rule")
        self.assertFalse(any(self.start(2, T0 + 3 * DAY)))
        outs = self.start(2, T0 + 8 * DAY)
        self.assertTrue(self.listed(outs, second))

    def test_no_data_folder_means_nothing_happens(self):
        self.rule()
        for i in range(12):
            ctx = self.ctx(T0 + datetime.timedelta(hours=i), data=False)
            self.assertIsNone(tidy.on_SessionStart({}, ctx))
        scope.on_PreToolUse(
            {"tool_name": "Read", "tool_input": {"file_path": os.path.join(self.proj,
                                                                           "api/app.py")}},
            self.ctx(T0, data=False))
        self.assertFalse(os.path.exists(self.data))

    def test_unknown_session_is_not_counted_and_a_session_counts_once(self):
        self.rule()
        for _ in range(12):
            tidy.on_SessionStart({}, self.ctx(T0, session="unknown"))
        self.assertFalse(os.path.exists(os.path.join(self.data, "usage.json")))
        for _ in range(3):
            tidy.on_SessionStart({}, self.ctx(T0, session=sid(99)))
        self.assertEqual(len(self.read_use()["sessions"]), 1)


class Log(RetireCase):
    def test_log_holds_no_rule_text(self):
        rid = self.rule(text=SECRET_TEXT)
        self.touch(T0 - DAY)
        self.start(10)
        with open(os.path.join(self.data, "usage.json")) as f:
            raw = f.read()
        self.assertIn(rid, raw)
        for word in [w for w in SECRET_TEXT.split() if w != "rule"] + ["api/", "validates"]:
            self.assertNotIn(word, raw)
        data = json.loads(raw)
        self.assertEqual(sorted(data), ["nudged", "nudged_ids", "rules", "sessions", "v"])

    def test_file_stays_under_the_cap_and_keeps_live_rules(self):
        live = self.rule()
        ctx = self.ctx(T0)
        usage.record(ctx, live)
        with open(os.path.join(self.data, "usage.json")) as f:
            data = json.load(f)
        for i in range(2500):
            data["rules"]["r20260101-%06x" % i] = {"last": "2026-01-01T00:00:00Z", "n": 1}
        with open(os.path.join(self.data, "usage.json"), "w") as f:
            json.dump(data, f)
        self.assertGreater(os.path.getsize(os.path.join(self.data, "usage.json")), usage.MAX_BYTES)
        usage.record(ctx, live)
        self.assertLessEqual(os.path.getsize(os.path.join(self.data, "usage.json")), usage.MAX_BYTES)
        self.assertEqual(self.read_use()["rules"][live]["n"], 2)

    def test_a_broken_log_does_not_break_the_hook(self):
        rid = self.rule()
        os.makedirs(self.data)
        with open(os.path.join(self.data, "usage.json"), "w") as f:
            f.write("{not json")
        self.assertTrue(self.listed(self.start(10), rid))


if __name__ == "__main__":
    unittest.main()
