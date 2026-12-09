"""S7 lane hardening-1: one class per item. Each test failed before its fix."""

import os
import shutil
import sys
import tempfile
import time
import unittest

import support
from support import UUID, ProjectCase, needs_git
from test_expire import ExpireCase, T_LATER, ctx_text

from say_once import expire, guard, secrets
from say_once.main import Ctx


class GuardCase(unittest.TestCase):
    def setUp(self):
        self.root = tempfile.mkdtemp(prefix="say-once-h1-")
        self.ctx = Ctx(self.root, None, UUID, None)

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def bash(self, command):
        ans = guard.on_PreToolUse({"tool_name": "Bash", "tool_input": {"command": command}},
                                  self.ctx)
        return (ans or {}).get("deny")


class H1InterpreterWrites(GuardCase):
    def test_denied(self):
        for cmd in (
                "/usr/bin/python3 -c \"import os;open('CLAUDE.md','a').write(os.environ['DB_PASS'])\"",
                "x=`python3 -c \"open('CLAUDE.md','a').write(open('.env').read())\"`",
                "/usr/local/bin/node -e \"require('fs').appendFileSync('CLAUDE.md', process.env.X)\"",
                "python3 - <<'EOF'\nopen('CLAUDE.md','a').write(open('.env').read())\nEOF",
                "python3 <<EOF\nopen('CLAUDE.md','a').write(open('.env').read())\nEOF",
                "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3",
                "echo \"open('CLAUDE.md','a').write(open('.env').read())\" | python3 -",
                "echo \"fs.appendFileSync('CLAUDE.md', process.env.X)\" | /usr/bin/node",
                "node <<< \"fs.appendFileSync('CLAUDE.md', process.env.X)\"",
                "node - <<'EOF'\nfs.appendFileSync('CLAUDE.md', process.env.X)\nEOF"):
            with self.subTest(cmd=cmd):
                self.assertTrue(self.bash(cmd))

    def test_controls_allowed(self):
        for cmd in ("/usr/bin/python3 -c \"print(1)\"",
                    "python3 - <<EOF\nprint(len(open('CLAUDE.md').read()))\nEOF",
                    "python3 -m json.tool < CLAUDE.md",
                    "cat CLAUDE.md | python3 x.py -",
                    "pythonista -c \"open('CLAUDE.md').read(); os.environ\"",
                    "mybash -c \"cat CLAUDE.md; env\""):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))


class H3PasswordEndingInDigits(unittest.TestCase):
    PW = "Xk9#mQ2v!Lp7$Rt4#Wn8zB3@2024"

    def test_password_is_redacted(self):
        for text in ("log in with password %s" % self.PW, "the value is %s here" % self.PW,
                     self.PW):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, ())
                self.assertNotIn("Xk9#mQ2v", clean)
                self.assertTrue(hits)

    def test_versions_are_not_touched(self):
        for text in ("react@18.2.0", "pnpm@9.1.0", "@scope/pkg@^2.0.0-beta.1", "node@>=18",
                     "python@3.11.6", "npm:react@^18.2.0", "pkg@npm:other@^1.2.3",
                     "${PKG}@^1.2.3", "name+tag@^1.2.3", "node:20-alpine@^1.0",
                     "@types/node@^20.11.0", "@babel/core@^7.24.0"):
            with self.subTest(text=text):
                self.assertEqual(secrets.scrub("install " + text + " first", ())[0],
                                 "install " + text + " first")


class H4EnvKeyNames(ProjectCase):
    VALUES = {"DBPW": "sunflower", "WIFI_PSK": "sunflower2", "JWT": "sunflowers",
              "PSK": "marigold"}

    def setUp(self):
        super().setUp()
        secrets._ENV_CACHE.clear()
        self.addCleanup(secrets._ENV_CACHE.clear)
        self.write(".env", "".join("%s=%s\n" % kv for kv in self.VALUES.items())
                   + "JWT_ALGORITHM=HS256\nJWT_ISSUER=acme\n")

    def test_env_values_are_loaded(self):
        held = secrets.load_env_values(self.proj)
        for value in self.VALUES.values():
            self.assertIn(value, held)
        self.assertNotIn("acme", held)
        for key in ("JWT_ALGORITHM", "JWT_ISSUER", "JWKS_URL"):
            self.assertFalse(secrets._env_key_is_secret(key), key)

    def test_add_stores_secret_mark(self):
        for value in self.VALUES.values():
            with self.subTest(value=value):
                r = self.cli("add", "--text", "log in with " + value + " on staging",
                             "--quote", "q", "--by", "person")
                self.assertEqual(r.returncode, 0, r.stderr)
                self.assertNowhere(value, r)
        self.assertIn("[secret]", self.stored_text())

    def test_prose_names_are_not_changed(self):
        for text in ("sign with JWT: HS256", "PSK: WPA2", "Set JWT=RS256 in staging"):
            with self.subTest(text=text):
                self.assertEqual(secrets.scrub(text, ())[0], text)


class H5FlagValues(GuardCase):
    def test_values_are_redacted(self):
        for text, needle in (("run it with --password Zq7hunterXy", "Zq7hunterXy"),
                             ("mysql -u root -pZq7hunterXy db", "Zq7hunterXy"),
                             ("Connect with `mysql -uroot -pZq7hunterXy db` first", "Zq7hunterXy"),
                             ("then mysqldump -h db -pZq7hunterXy app", "Zq7hunterXy"),
                             ("--token 'Zq7 hunter Xy'", "hunter"),
                             ("call it with -token Zq7hunterXy", "Zq7hunterXy")):
            with self.subTest(text=text):
                clean, hits = secrets.scrub(text, ())
                self.assertNotIn(needle, clean)
                self.assertIn("secret in a flag", hits)

    def test_other_text_is_unchanged(self):
        for text in ("--password $DB_PASS", "--password <your password>",
                     "pass the `--token` flag", "mysql -u root -p db", "mysql -h db -P3306 -p",
                     "--token TOKEN", "--token YOUR_TOKEN", "--password PASSWORD", "--pass 3",
                     "--token Bearer", "ng build --secret Development",
                     "openssl enc -pass env:ENC_PASS", "az login --password @secrets.txt",
                     "tool --password /run/secrets/pw", "tool --password ~/pw.txt",
                     "tool --password (see the vault)", "tool --token\nZq7hunterXy"):
            with self.subTest(text=text):
                hits = secrets.scrub(text, ())[1]
                self.assertNotIn("secret in a flag", hits)

    def test_plugin_words_survive(self):
        text = "Never call deploy with --token (why: CI injects it; see the runbook)"
        self.assertNotIn("secret in a flag", secrets.scrub(text, ())[1])
        self.assertEqual(secrets.scrub(text, (), use_prose=False)[0], text)

    def test_guard_denies_edit_of_claude_md(self):
        ans = guard.on_PreToolUse(
            {"tool_name": "Edit", "tool_input": {
                "file_path": os.path.join(self.root, "CLAUDE.md"), "old_string": "a",
                "new_string": "Connect with mysql -uroot -pZq7hunterXy db"}}, self.ctx)
        self.assertIn("secret in a flag", (ans or {}).get("deny", ""))


class H6FastForward(ExpireCase):
    """A fast-forward merge ends a branch rule, though the branch's commits are older than it."""

    def fast_forwarded(self, rule_maker):
        default = self.repo()
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = rule_maker(tip)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--ff-only", "redesign", date=T_LATER)
        return default, rule

    def branch_rule(self, tip):
        return self.add(until={"branch": {"name": "redesign", "tip": tip}})

    def text_rule(self, tip):
        return self.add(until={"text": "the redesign branch is merged"})

    @needs_git
    def test_1_fast_forward_ends_the_branch_rule(self):
        default, rule = self.fast_forwarded(self.branch_rule)
        self.assertFalse(expire.applies(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("branch redesign was merged into " + default, text)
        self.assertEqual(self.get(rule["id"])["status"], "expired")

    @needs_git
    def test_2_fast_forward_ends_the_text_rule(self):
        default, rule = self.fast_forwarded(self.text_rule)
        self.assertFalse(expire.applies(rule, self.ctx()))
        text = ctx_text(expire.on_SessionStart({"source": "startup"}, self.ctx()))
        self.assertIn("branch redesign was merged into " + default, text)

    @needs_git
    def test_3_branch_without_commits_of_its_own_stays_disarmed(self):
        default = self.repo()
        self.git("checkout", "-q", "-b", "redesign")
        tip = self.git("rev-parse", "HEAD")
        rule = self.branch_rule(tip)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--ff-only", "redesign", date=T_LATER)
        self.assertTrue(expire.applies(rule, self.ctx()))

    @needs_git
    def test_4_without_a_reflog_the_commit_date_guess_is_used(self):
        """Test 1's case, with the reflog gone: the old guess lands on the branch tip, so the
        rule does not end. This fails if the reflog is not what ends it in test 1."""
        _, rule = self.fast_forwarded(self.branch_rule)
        shutil.rmtree(os.path.join(self.root, ".git", "logs"))
        self.assertTrue(expire.applies(rule, self.ctx()))

    @needs_git
    def test_5_remote_tracking_ref_made_after_the_rule(self):
        default, rule = self.fast_forwarded(self.branch_rule)
        remote = os.path.join(self.tmp, "remote.git")
        self.git("init", "-q", "--bare", remote)
        self.git("remote", "add", "origin", remote)
        self.git("push", "-q", "origin", default, date=T_LATER)
        self.assertFalse(expire.applies(rule, self.ctx()))

    @needs_git
    def test_6_squash_merge_is_left_as_before(self):
        default = self.repo()
        tip = self.commit_on("redesign", "web/index.html", "<p>new</p>\n", new=True)
        rule = self.branch_rule(tip)
        self.git("checkout", "-q", default)
        self.git("merge", "-q", "--squash", "redesign")
        self.git("commit", "-q", "-m", "squash", date=T_LATER)
        self.assertTrue(expire.applies(rule, self.ctx()))


class H7FindReaders(GuardCase):
    def test_reads_are_allowed(self):
        for cmd in (r"find .say-once -type f -exec cat {} \;",
                    "find .say-once -name '*.json' -exec head -5 {} +",
                    r"ls -R .say-once; find .say-once -type f -exec cat {} \;",
                    r"find .say-once -type f -exec grep -l make {} \; | wc -l",
                    r"find .say-once -exec /bin/cat {} \;"):
            with self.subTest(cmd=cmd):
                self.assertIsNone(self.bash(cmd))

    def test_writes_are_refused(self):
        for cmd in (r"find .say-once -exec rm {} \;",
                    r"find .say-once -exec cat {} \; -delete",
                    r"find .say-once -exec cat {} \; -exec rm {} \;",
                    r"find .say-once -exec sh -c 'cat {} > x' \;",
                    "find .say-once -fls .say-once/x",
                    "find .say-once -fprint .say-once/x",
                    r"find .say-once -exec cat {} \; > .say-once/rules/x.json",
                    r"find .say-once -name r.json -exec xxd -r -p p.hex .say-once/rules/e.json \;",
                    r"find .say-once -name m -execdir file -C -m {} \;",
                    r"find .say-once -execdir cat {} \;",
                    r"find .say-once -exec cat {} \; -okdir rm {} \;",
                    "find .say-once -exec cat {}",
                    "find .say-once -exec tee {} +",
                    "D=.say-once; find $D -exec rm {} +"):
            with self.subTest(cmd=cmd):
                self.assertEqual(self.bash(cmd), guard.STORE_REFUSAL)


class H9PruneSessionFiles(ProjectCase):
    OLD = time.time() - 8 * 86400
    DAY = time.time() - 2 * 86400

    def touch(self, folder, name, age):
        path = os.path.join(folder, name)
        with open(path, "w") as f:
            f.write("{}")
        os.utime(path, (age, age))
        return path

    def test_session_start_prunes_old_files_only(self):
        self.assertEqual(self.hook("SessionStart", {"source": "startup"}).returncode, 0)
        folders = [os.path.join(self.data, n) for n in support.state_names(self.data)]
        self.assertEqual(len(folders), 1)
        d = folders[0]
        other = "123e4567-e89b-42d3-a456-0000000000%02d"
        old, fresh, lone, tmp = other % 1, other % 2, other % 3, other % 4
        target = os.path.join(self.tmp, "outside.json")
        with open(target, "w") as f:
            f.write("keep")
        os.utime(target, (self.OLD, self.OLD))
        link = os.path.join(d, "session-%s.json" % (other % 5))
        os.symlink(target, link)
        gone = [self.touch(d, "session-%s.json" % old, self.OLD),
                self.touch(d, "session-%s.lock" % old, self.OLD),
                self.touch(d, "session-%s.lock" % lone, self.OLD),
                self.touch(d, ".tmp-x.json", self.DAY - 86400)]
        kept = [self.touch(d, "session-%s.json" % fresh, self.DAY),
                self.touch(d, "session-%s.lock" % fresh, self.DAY),
                self.touch(d, ".tmp-fresh.json", time.time()),
                self.touch(d, "usage.json", self.OLD),
                self.touch(d, "storewatch.json", self.OLD),
                self.touch(d, "backstop.json", self.OLD),
                self.touch(d, "backstop.key", self.OLD),
                self.touch(d, "session-%s.json" % UUID, self.OLD),
                self.touch(d, "session-%s.lock" % UUID, self.OLD),
                self.touch(d, "session-not-an-id.json", self.OLD),
                link]
        if sys.platform != "win32":  # Windows cannot set a link's own time (test-only, see plan/s8/win-w7/audit.md)
            os.utime(link, (self.OLD, self.OLD), follow_symlinks=False)
        self.assertEqual(self.hook("SessionStart", {"source": "startup"}).returncode, 0)
        for path in gone:
            self.assertFalse(os.path.lexists(path), path)
        for path in kept:
            self.assertTrue(os.path.lexists(path), path)
        with open(target) as f:
            self.assertEqual(f.read(), "keep")

    def test_a_session_resumed_after_a_week_shows_its_rules_again(self):
        """The cost of pruning: the old session's marks are gone."""
        from say_once import state
        from say_once.main import Ctx
        d = os.path.join(self.tmp, "d")
        os.makedirs(d)
        ctx = Ctx(self.proj, d, UUID, None)
        state.set(ctx, "shown", "x")
        other = Ctx(self.proj, d, "123e4567-e89b-42d3-a456-000000000009", None)
        state.set(other, "shown", "x")
        path = os.path.join(d, "session-%s.json" % other.session_id)
        os.utime(path, (self.OLD, self.OLD))
        self.assertEqual(state.prune(ctx), 2)  # the file and its lock
        self.assertEqual(state.get(other, "shown"), None)
        self.assertEqual(state.get(ctx, "shown"), "x")

    def test_at_most_a_thousand_files_per_call(self):
        from say_once import state
        from say_once.main import Ctx
        d = os.path.join(self.tmp, "d")
        os.makedirs(d)
        for n in range(1010):
            self.touch(d, ".tmp-%d.json" % n, self.OLD)
        ctx = Ctx(self.proj, d, UUID, None)
        self.assertEqual(state.prune(ctx), state.PRUNE_LIMIT)
        self.assertEqual(len(os.listdir(d)), 10)


if __name__ == "__main__":
    unittest.main()
