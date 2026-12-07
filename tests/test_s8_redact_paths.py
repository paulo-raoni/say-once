"""S8 redact-middle: a path whose random-looking segment exists on disk is not redacted for
looking random. The .env values and the token shapes still are. Part (a) only: the check is made
whenever the text is scrubbed, so a stored path field is kept at every rescan while its folder
exists. What a rescan does with a path whose folder is gone is an open question for the owner."""

import json
import os
import shutil
import tempfile
import subprocess
import unittest
from unittest import mock

import support
from support import UUID, ProjectCase, gh_token, needs_git

from say_once import guard, secrets

KEY = "wJalrXUtnFEMI" + "K7MDENGbPxRfiCYEXAMPLEKEY"  # random-looking, built at run time
RND = "k8f3j2m9x7q4w1z6v5b0n3h8t2y7r4"  # 30 random-looking characters, built nowhere else


class Unit(unittest.TestCase):
    """secrets.scrub with a project root set, as every hook and command has."""

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="say-once-rp-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(secrets.set_project_root, None)
        self.addCleanup(secrets.clear_env_cache)
        os.makedirs(os.path.join(self.root, "cache", RND))
        os.makedirs(os.path.join(self.root, RND))
        secrets.set_project_root(self.root)

    def scrub(self, text, env=()):
        return secrets.scrub(text, list(env))[0]

    def test_an_existing_middle_segment_is_kept(self):
        for text in ("cache/%s/notes.txt" % RND, "cache/%s/**" % RND, "see cache/%s/ now" % RND,
                     "--path cache/%s/x" % RND, "./cache/%s/a" % RND):
            with self.subTest(text=text):
                self.assertEqual(self.scrub(text), text)

    def test_a_missing_middle_segment_is_redacted(self):
        self.assertEqual(self.scrub("cache/%s/notes.txt" % RND[::-1]), "cache/[secret]/notes.txt")

    def test_a_random_folder_at_the_root_is_kept(self):
        for text in (RND + "/**", RND + "/", "in " + RND + "/a.txt"):
            with self.subTest(text=text):
                self.assertEqual(self.scrub(text), text)
        self.assertEqual(self.scrub(RND[::-1] + "/**"), "[secret]**")

    def test_a_path_under_the_root_given_as_absolute_is_kept(self):
        # The temp folder above the root may itself look random (macOS) and is redacted then;
        # what must stay whole is the random folder inside the root.
        text = "%s/cache/%s/notes.txt" % (self.root, RND)
        want = support.scrubbed(self.root) + "/cache/%s/notes.txt" % RND
        self.assertEqual(self.scrub(text), want)

    def test_no_root_known_no_exception(self):
        secrets.set_project_root(None)
        self.assertEqual(self.scrub("cache/%s/notes.txt" % RND), "cache/[secret]/notes.txt")

    def test_other_absolute_paths_and_home_are_never_looked_at(self):
        outside = os.path.realpath(os.path.join(self.root, os.pardir))
        os.makedirs(os.path.join(outside, RND + "o"), exist_ok=True)
        self.addCleanup(os.rmdir, os.path.join(outside, RND + "o"))
        with mock.patch.object(secrets, "_lstat") as lstat:
            self.assertIn("[secret]", self.scrub("%s/%so/x" % (outside, RND)))
            self.assertIn("[secret]", self.scrub("~/%s/x" % RND))
            self.assertIn("[secret]", self.scrub("cache/../../%so/x" % RND))
            lstat.assert_not_called()

    def test_the_stat_calls_are_capped_and_cached(self):
        names = ["%s%02d" % (RND, i) for i in range(secrets._STAT_MAX + 6)]
        with mock.patch.object(secrets, "_lstat", side_effect=FileNotFoundError) as lstat:
            for n in names:
                self.scrub("cache/%s/x" % n)
            self.assertEqual(lstat.call_count, secrets._STAT_MAX)
            self.scrub("cache/%s/x" % names[0])  # cached, no new call
            self.assertEqual(lstat.call_count, secrets._STAT_MAX)

    def test_past_the_cap_an_existing_path_is_redacted(self):
        secrets._GIT["stats"] = secrets._STAT_MAX
        self.assertEqual(self.scrub("cache/%s/n" % RND), "cache/[secret]/n")

    def test_ordinary_text_stats_nothing(self):
        with mock.patch.object(secrets, "_lstat") as lstat:
            self.scrub("Run the tests in src/lib/foo.py before you push; see docs/guide.md")
            lstat.assert_not_called()

    def test_a_new_root_resets_the_cache(self):
        self.assertEqual(self.scrub("cache/%s/n" % RND), "cache/%s/n" % RND)
        secrets.set_project_root(os.path.join(self.root, "cache"))
        self.assertEqual(self.scrub("cache/%s/n" % RND), "cache/[secret]/n")

    # ---- must still redact
    def test_a_real_looking_token_as_a_missing_folder_is_redacted(self):
        self.assertEqual(self.scrub("cache/Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0/a"),
                         "cache/[secret]/a")

    def test_an_env_value_as_an_existing_folder_is_redacted(self):
        value = "Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0"
        os.makedirs(os.path.join(self.root, "cache", value))
        clean = self.scrub("cache/%s/a" % value, env=[value])
        self.assertNotIn(value, clean)
        self.assertEqual(clean, "cache/[secret]/a")

    def test_part_of_an_env_value_as_an_existing_folder_is_redacted(self):
        part = "Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0"
        os.makedirs(os.path.join(self.root, "cache", part))
        # The guard's entropy pass has no env values of its own: _env_collides reads the .env.
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write("DB_PW=pre-" + part + "-post\n")
        secrets.clear_env_cache()
        self.assertEqual(self.scrub("cache/%s/a" % part), "cache/[secret]/a")
        verdict = guard.judge_text("Read cache/%s/a first." % part)
        self.assertNotEqual(verdict, ([], []), "the guard must refuse it")

    def test_a_secret_joined_to_an_existing_folder_is_redacted(self):
        # Round 2, finding 1: only the part that was checked may be kept.
        os.makedirs(os.path.join(self.root, "src"))
        for joiner in ("=", ":", "@"):
            with self.subTest(joiner=joiner):
                clean = self.scrub(KEY + joiner + "src/x")
                self.assertNotIn(KEY[:12], clean)
        self.assertEqual(self.scrub("--path=src/x"), "--path=src/x")
        self.assertEqual(self.scrub("cache/%s/x" % RND), "cache/%s/x" % RND)

    def test_the_guard_refuses_a_secret_joined_to_an_existing_folder(self):
        os.makedirs(os.path.join(self.root, "src"))
        for joiner in ("=", ":", "@"):
            with self.subTest(joiner=joiner):
                verdict = guard.judge_text("Read %s%ssrc/x first." % (KEY, joiner))
                self.assertNotEqual(verdict, ([], []))

    def test_a_link_pointing_outside_the_root_is_not_followed(self):
        outside = os.path.realpath(tempfile.mkdtemp(prefix="say-once-out-"))
        self.addCleanup(shutil.rmtree, outside, True)
        os.makedirs(os.path.join(outside, RND))
        os.symlink(outside, os.path.join(self.root, "link"))
        os.symlink(os.path.join(self.root, "cache"), os.path.join(self.root, "inner"))
        self.assertEqual(self.scrub("link/%s/x" % RND), "link/[secret]/x")
        self.assertEqual(self.scrub("inner/%s/x" % RND), "inner/%s/x" % RND)

    def test_a_token_shape_as_an_existing_folder_is_redacted(self):
        tok = gh_token()
        os.makedirs(os.path.join(self.root, "cache", tok))
        clean = self.scrub("cache/%s/a" % tok)
        self.assertNotIn(tok, clean)

    def test_the_guard_lets_an_existing_random_folder_through(self):
        line = "Read cache/%s/notes.txt before the build."
        self.assertEqual(guard.judge_text(line % RND), ([], []))
        self.assertNotEqual(guard.judge_text(line % RND[::-1]), ([], []))


class Hooks(ProjectCase):
    """The four broken cases of the investigation, through the real CLI and hooks."""
    git = True

    def setUp(self):
        super().setUp()
        self.dir = "cache/" + RND
        self.write(self.dir + "/notes.txt", "x\n")
        self.write("cache/other/a.txt", "x\n")

    def save(self, *extra, text="Cache folder rule"):
        r = self.cli("add", "--text", text, "--why", "w", "--quote", "q", "--by", "person",
                     *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("secrets removed", r.stdout + r.stderr)
        return r.stdout.split()[1]

    def out(self, r):
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"] if r.stdout.strip() else {}

    def sh(self, *args):
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost"]
                           + list(args), cwd=self.proj, env=support.clean_env(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def session_start(self):
        return self.out(self.hook("SessionStart", {"source": "startup"})).get(
            "additionalContext", "")

    def test_a_scoped_rule_is_stored_whole_and_shown_on_a_read(self):
        rid = self.save("--path", self.dir + "/**")
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], [self.dir + "/**"])
        r = self.hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, self.dir, "notes.txt")}})
        self.assertIn(rid, self.out(r).get("additionalContext", ""))
        # the session start still reads it whole: a rescan found nothing to change
        self.session_start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], [self.dir + "/**"])

    def test_a_scoped_rule_in_a_random_folder_at_the_root(self):
        self.write(RND + "/a.txt", "x\n")
        rid = self.save("--path", RND + "/**")
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], [RND + "/**"])
        r = self.hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, RND, "a.txt")}})
        self.assertIn(rid, self.out(r).get("additionalContext", ""))

    @needs_git
    def test_a_forbid_check_fires_in_the_random_folder(self):
        rid = self.save("--path", self.dir + "/**", "--forbid", "TODO")
        self.assertEqual(self.read_rule(rid)["check"]["glob"], self.dir + "/**")
        self.write(self.dir + "/notes.txt", "TODO later\n")
        self.session_start()  # a rescan: the glob must survive it
        r = self.cli("check")
        self.assertEqual(r.returncode, 1, r.stdout + r.stderr)
        self.assertIn(self.dir + "/notes.txt:1", r.stdout)

    def test_an_until_path_absent_rule_does_not_end_while_the_file_exists(self):
        rid = self.save("--path", self.dir + "/**", "--until-path-absent", self.dir + "/notes.txt")
        self.assertEqual(self.read_rule(rid)["until"], {"path_absent": self.dir + "/notes.txt"})
        self.assertNotIn("rule ended", self.session_start())
        self.assertEqual(self.read_rule(rid)["status"], "active")

    def test_an_until_path_exists_rule_ends_when_the_file_appears(self):
        rid = self.save("--path", "web/**", "--until-path-exists", self.dir + "/done.txt")
        self.assertNotIn("rule ended", self.session_start())
        self.write(self.dir + "/done.txt", "x\n")
        self.assertIn("rule ended", self.session_start())
        self.assertEqual(self.read_rule(rid)["status"], "expired")

    @needs_git
    def test_an_anchor_is_kept_and_goes_stale_when_the_file_is_renamed_in_git(self):
        rid = self.save("--anchor", self.dir + "/notes.txt")
        self.assertEqual(self.read_rule(rid)["anchors"], [self.dir + "/notes.txt"])
        self.assertNotIn("no longer exists", self.session_start())
        self.assertEqual(self.read_rule(rid)["status"], "active")
        self.sh("add", "-A")
        self.sh("commit", "-q", "-m", "init")
        self.sh("mv", self.dir + "/notes.txt", self.dir + "/moved.txt")
        self.sh("commit", "-q", "-m", "rename")
        text = self.session_start()
        self.assertIn("no longer exists", text)
        self.assertEqual(self.read_rule(rid)["status"], "stale")

    def test_a_folder_gone_at_a_rescan_is_still_redacted_OPEN_OWNER_QUESTION(self):
        # Pins today's behaviour, not desired behaviour: the owner has not said whether a rescan
        # may keep a stored path field whose folder is gone (then the rule could come back when
        # the folder does). Until the owner answers, the exception needs the path to exist.
        rid = self.save("--path", self.dir + "/**", "--anchor", self.dir + "/notes.txt")
        os.rename(os.path.join(self.proj, self.dir), os.path.join(self.proj, "cache", "moved"))
        self.session_start()
        rule = self.read_rule(rid)
        self.assertEqual(rule["scope"]["paths"], ["cache/[secret]/**"])
        self.assertEqual(rule["anchors"], ["cache/[secret]/notes.txt"])

    # ---- must still redact, through the CLI
    def test_forty_rules_in_their_own_random_folders_survive_a_session_start(self):
        # Round 2, finding 2: a rescan writes back, so a stat budget must not run out on it.
        from say_once import store
        rids = []
        for i in range(40):
            folder = "cache/%s%02d" % (RND, i)
            self.write(folder + "/a.txt", "x\n")
            secrets.set_project_root(self.proj)
            try:
                rids.append(store.Store(self.proj).add({
                    "text": "rule %d" % i, "why": "w", "said_by": "person",
                    "source": {"session_id": "unknown", "quote": ""},
                    "scope": {"paths": [folder + "/**"], "commands": [], "keywords": []},
                    "anchors": [folder + "/a.txt"]})["id"])
            finally:
                secrets.set_project_root(None)
        self.session_start()
        for i, rid in enumerate(rids):
            rule = self.read_rule(rid)
            self.assertEqual(rule["scope"]["paths"], ["cache/%s%02d/**" % (RND, i)])
            self.assertEqual(rule["anchors"], ["cache/%s%02d/a.txt" % (RND, i)])

    def test_a_secret_joined_to_a_folder_is_refused_by_the_real_hook(self):
        self.write("src/x", "x\n")
        r = self.hook("PreToolUse", {"tool_name": "Write", "tool_input": {
            "file_path": os.path.join(self.proj, "CLAUDE.md"),
            "content": "- Read %s=src/x first.\n" % KEY}})
        out = self.out(r)
        self.assertEqual(out.get("permissionDecision"), "deny", r.stdout)
        self.assertNotIn(KEY, r.stdout)

    def test_a_token_looking_folder_that_does_not_exist_is_redacted_at_add(self):
        fake = "Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0"
        r = self.cli("add", "--text", "t", "--why", "w", "--quote", "q", "--by", "person",
                     "--path", "cache/%s/**" % fake)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("secrets removed", r.stdout + r.stderr)
        self.assertNowhere(fake, r)

    def test_an_env_value_as_an_existing_folder_is_redacted_at_add(self):
        value = "Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0"
        self.write(".env", "CACHE_ID=%s\n" % value)
        self.write("cache/%s/a.txt" % value, "x\n")
        r = self.cli("add", "--text", "t", "--why", "w", "--quote", "q", "--by", "person",
                     "--path", "cache/%s/**" % value)
        self.assertNowhere(value, r)

    def test_a_token_shape_as_an_existing_folder_is_redacted_at_add(self):
        tok = gh_token()
        self.write("cache/%s/a.txt" % tok, "x\n")
        r = self.cli("add", "--text", "t", "--why", "w", "--quote", "q", "--by", "person",
                     "--path", "cache/%s/**" % tok)
        self.assertNowhere(tok, r)


if __name__ == "__main__":
    unittest.main()
