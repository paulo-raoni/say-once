"""S8 lane "fix-flag-rules": a CLAUDE.md line that bans a backticked flag after a git verb is
enforced as a written rule, and a rule with a flag matches the flag in any position."""

import json
import os
import unittest

from support import NO_GIT, HAS_GIT, ProjectCase

from say_once import enforce, scope, written
from test_written_rules import Base

BATTERY = "Never commit with `--no-verify`: the pre-commit hook runs the secret scanner."
COMMIT = {"tool": "Bash", "prefix": "git commit", "flag": "--no-verify"}


def _load(path):
    with open(path) as f:
        return json.load(f)


class Extract(Base):
    def check(self, line):
        return written.extract_line(line, self.proj)

    def test_must_give_the_flag_check(self):
        for line in (BATTERY, "Never commit with `--no-verify`.",
                     "Do not commit using `--no-verify`.",
                     "- Don't ever commit with `--no-verify` in this repo."):
            self.assertEqual(self.check(line), COMMIT, line)
        self.assertEqual(self.check("Never push with `--force`."),
                         {"tool": "Bash", "prefix": "git push", "flag": "--force"})

    def test_must_give_no_check(self):
        for line in ("Always commit with `--signoff`.",
                     "Commit with `--no-verify` only when the hook is broken.",
                     "Never commit without `--signoff`.",
                     "Don't merge PRs with `--squash`.",
                     "Do not use `--no-verify` when you commit.",
                     "Never commit; run tests with `--ci`.",
                     "Never commit with --no-verify.",
                     "Never commit with `-n`."):
            self.assertIsNone(self.check(line), line)

    def test_the_old_full_prefix_check_is_kept(self):
        self.assertEqual(self.check("Never run `git commit --no-verify`."),
                         {"tool": "Bash", "prefix": "git commit --no-verify"})

    def test_another_check_wins(self):
        self.assertEqual(self.check("Never run `npm publish`; never commit with `--no-verify`."),
                         {"tool": "Bash", "prefix": "npm publish"})


class Breaks(unittest.TestCase):
    RULE = {"check": COMMIT}

    def sure(self, command, rule=None):
        return enforce.breaks(rule or self.RULE, "Bash", {"command": command}, "/p", "/p")

    def test_any_order(self):
        for c in ("git commit -m x --no-verify", "git commit --no-verify -m x",
                  "git commit --no-verify"):
            self.assertEqual(self.sure(c), "sure", c)

    def test_negatives(self):
        for c in ("git commit -m x", "git push --no-verify", "git commit --no-verifyx",
                  'git commit -m "mention --no-verify in the message"'):
            self.assertIsNone(self.sure(c), c)

    def test_known_limits(self):
        self.assertEqual(self.sure("git commit -m --no-verify"), "sure")  # message is the flag
        self.assertIsNone(self.sure("git -C d commit --no-verify"))      # git option first
        self.assertIsNone(self.sure("git commit -n -m x"))               # short form

    def test_a_command_rule_in_any_order(self):
        rule = {"check": {"tool": "Bash", "prefix": "git commit --no-verify"}}
        self.assertEqual(self.sure("git commit -m x --no-verify", rule), "sure")
        self.assertIsNone(self.sure("git commit --no-verifyx", rule))


class PrefixMatches(unittest.TestCase):
    def test_match(self):
        pm = scope.prefix_matches
        w = lambda s: s.split()
        self.assertTrue(pm("git commit --no-verify", w("git commit -m x --no-verify")))
        self.assertFalse(pm("git commit --no-verify", w("git commit --no-verifyx")))
        self.assertFalse(pm("npm test -- --watch", w("npm test")))
        self.assertTrue(pm("npm test -- --watch", w("npm test -- --coverage --watch")))
        self.assertTrue(pm("npm test -- --watch", w("npm test -- --watch")))
        self.assertTrue(pm("kubectl -n prod delete", w("kubectl -n prod delete pod x")))
        self.assertFalse(pm("kubectl -n prod delete", w("kubectl delete -n prod pod")))
        self.assertFalse(pm("git commit -m wip", w("git commit x -m")))
        # the leading plain words must match too
        self.assertFalse(pm("git commit --no-verify", w("git push --no-verify")))
        self.assertFalse(pm("git push --force", w("git pull --force")))
        self.assertTrue(pm("git push --force", w("git push origin main --force")))



class SavedScope(Base):
    def test_rules_for_call_reads_any_order(self):
        r = self.fast("add", "--text", "Do not skip the hook", "--why", "w", "--quote", "q",
                      "--by", "person", "--command", "git commit --no-verify")
        self.assertEqual(r.returncode, 0, r.stderr)
        hits = scope.rules_for_call({"tool_name": "Bash", "cwd": self.proj, "tool_input": {
            "command": "git commit -m x --no-verify"}}, self.ctx())
        self.assertEqual(len(hits), 1, hits)


class Live(Base):
    def setUp(self):
        super().setUp()
        self.claude("# Rules\n\n" + BATTERY + "\n")

    def test_strike_strike_block(self):
        wid = self.wid()
        self.assertEqual(self.rules()[0]["check"], COMMIT)
        self.start()
        self.turn()
        self.assertEqual(self.pre("git commit -m ok"), {})
        first = self.post("git commit -m x --no-verify")["additionalContext"]
        self.assertIn("strike 1 of 2", first)
        self.turn()
        second = self.post("git commit --no-verify -m x")["additionalContext"]
        self.assertIn("strike 2 of 2", second)
        self.turn()
        out = self.pre("git commit --no-verify")
        self.assertEqual(out["permissionDecision"], "deny")
        self.assertIn("blocked by rule " + wid, out["permissionDecisionReason"])
        self.assertIn("`git commit --no-verify`", out["permissionDecisionReason"])
        self.assertEqual(self.pre("git commit -m fine"), {})

    def test_no_strike_for_a_quoted_flag_or_push(self):
        wid = self.wid()
        self.turn()
        for c in ('git commit -m "mention --no-verify in the message"', "git push --no-verify",
                  "git commit --no-verifyx"):
            self.assertNotIn("strike", self.post(c).get("additionalContext", ""))
        self.assertIsNone(self.state(wid))


class Ids(Base):
    def test_both_lines_keep_their_rules_and_ids(self):
        both = "Never commit with `--no-verify`.\n\nNever run `git commit` by hand.\n"
        self.claude(both)
        found = self.rules()
        self.assertEqual(len(found), 2, found)
        ids = {r["id"] for r in found}
        self.assertEqual(ids, {written._hash_id(written._norm(
            "Never commit with `--no-verify`.")), written._hash_id(written._norm(
                "Never run `git commit` by hand."))})
        self.assertNotEqual(written._key(COMMIT), written._key({"tool": "Bash",
                                                                 "prefix": "git commit"}))

    def test_a_ledger_from_main_loads(self):
        # A literal ledger as main's SessionStart wrote it (no `flag` key anywhere).
        self.claude("Never run `npm publish` by hand.\n")
        rid = written._hash_id(written._norm("Never run `npm publish` by hand."))
        main_ledger = {"ended": {}, "saved_seen": None, "sig": {"files": {}, "names": []},
                       "rules": [{"check": {"prefix": "npm publish", "tool": "Bash"},
                                  "date": "2026-01-15", "file": "CLAUDE.md", "id": rid,
                                  "line": 1}]}
        path = os.path.join(self.ctx().data_dir, written.LEDGER)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w") as f:
            json.dump(main_ledger, f)
        led = written._read_ledger(path)
        self.assertEqual(led["rules"], main_ledger["rules"])
        self.assertEqual(self.wid(), rid)
        self.assertEqual(self.rules()[0]["check"], {"prefix": "npm publish", "tool": "Bash"})

    def test_the_flag_survives_the_ledger(self):
        self.claude(BATTERY + "\n")
        self.wid()
        led = written._read_ledger(os.path.join(self.ctx().data_dir, written.LEDGER))
        self.assertEqual(led["rules"][0]["check"], COMMIT)

    def test_end_reason_names_the_flag(self):
        self.claude(BATTERY + "\n")
        self.start()
        self.wid()
        self.claude("Never commit with `--no-verify` or else.\n")
        # an edited line is a new id; the old one ends with a reason naming the flag
        self.rules()
        text = _load(os.path.join(self.ctx().data_dir, written.LEDGER))["ended"]
        self.assertEqual(len(text), 1, text)
        self.assertEqual(list(text.values())[0], {
            "check": "git commit --no-verify",
            "reason": "its line in CLAUDE.md changed"})


if __name__ == "__main__":
    unittest.main()
