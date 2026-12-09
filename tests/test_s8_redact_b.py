"""S8 redact-b: a path field that say-once wrote itself is not re-scrubbed for looking random.

The owner's answer of 2026-12-07: a path field skips the random-name check on a rescan only if it
is byte-identical to what say-once itself last wrote, checked against a digest kept in the
per-person data folder, not in the rule file. A field edited by hand is scrubbed as today, and
.env values and known token patterns are always redacted.

Covers a folder that existed when say-once wrote the rule and was moved or deleted later, on the
same machine and data folder. Not covered: a path that did not exist when the rule was added (it
was redacted at the write), and a teammate's machine (it has no digest)."""

import hashlib
import json
import os
import shlex
import shutil
import stat
import sys
import tempfile
import unittest

import support
from support import ProjectCase, gh_token

from say_once import secrets, store

RND = "k8f3j2m9x7q4w1z6v5b0n3h8t2y7r4"   # random-looking, built nowhere else
RND2 = "q7z1m4x8c2v6b9n3l5k0j8h2g4f6d1"  # another one
PATHS_FILE = "rulepaths.json"
# The say-once command keeps no data folder on native Windows, which cannot check the folder's
# owner and mode, so it writes no digest and redaction (b) is off for the paths it wrote: they are
# scrubbed again on a rescan. (The hooks still keep a digest for a check they derive.)
NEEDS_DIGEST = unittest.skipIf(
    sys.platform == "win32", "docs/limits.md, Native Windows: redaction (b) is off for the say-once command, no digest is kept")


def data_folder(data, root):
    """The hook's data folder for a project root, as main.build_ctx names it."""
    return os.path.join(data, hashlib.sha256(root.encode("utf-8")).hexdigest()[:16])


class Base(ProjectCase):
    """Through the real `say-once add` and the real hooks, as a person's session does."""

    def setUp(self):
        super().setUp()
        self.dir = "cache/" + RND
        self.write(self.dir + "/notes.txt", "x\n")
        self.write("cache/other/a.txt", "x\n")
        self.dd = data_folder(self.data, self.proj)
        # The hook's folder exists (0700) before the command runs; the command never creates it.
        os.makedirs(self.dd, mode=0o700, exist_ok=True)
        os.chmod(self.dd, 0o700)

    def save(self, *extra, paired=True, **env):
        """say-once add, with SAY_ONCE_PROJECT and SAY_ONCE_DATA as the SessionStart hook sets them
        through CLAUDE_ENV_FILE (the command already gets SAY_ONCE_PROJECT from support.cli)."""
        if paired:
            env.setdefault("SAY_ONCE_DATA", self.dd)
        r = self.cli("add", "--text", "Cache folder rule", "--why", "w", "--quote", "q",
                     "--by", "person", *extra, **env)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn("secrets removed", r.stdout + r.stderr)
        return r.stdout.split()[1]

    def start(self):
        r = self.hook("SessionStart", {"source": "startup"})
        self.assertEqual(r.returncode, 0, r.stderr)
        return json.loads(r.stdout)["hookSpecificOutput"].get("additionalContext", "") \
            if r.stdout.strip() else ""

    def post(self):
        r = self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": "true"}})
        self.assertEqual(r.returncode, 0, r.stderr)

    def rule_path(self, rid):
        return os.path.join(self.proj, ".say-once", "rules", rid + ".json")

    def edit(self, rid, fn):
        """A hand edit of the rule file."""
        with open(self.rule_path(rid), encoding="utf-8") as f:
            rec = json.load(f)
        fn(rec)
        with open(self.rule_path(rid), "w", encoding="utf-8") as f:
            json.dump(rec, f, indent=2, sort_keys=True)
            f.write("\n")

    def move_away(self, folder=None):
        os.rename(os.path.join(self.proj, folder or self.dir),
                  os.path.join(self.proj, "cache", "moved-" + RND2[:4]))

    def move_back(self):
        """Undo move_away; harmless when the folder is already back."""
        moved = os.path.join(self.proj, "cache", "moved-" + RND2[:4])
        if os.path.isdir(moved) and not os.path.exists(os.path.join(self.proj, self.dir)):
            os.rename(moved, os.path.join(self.proj, self.dir))

    def digest_file(self):
        return os.path.join(self.dd, PATHS_FILE)

    def cli_env(self, *args, **env):
        """The command with a SAY_ONCE_PROJECT of the test's choosing."""
        import subprocess
        return subprocess.run(support.wrapper_argv(*args), cwd=self.proj, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=support.clean_env(**env), timeout=30)


class Flow(Base):
    # ---- the owner's answer: a folder gone, the path says-once wrote is kept
    # The owner's answer of 2026-12-07 replaces the pin
    # `test_a_folder_gone_at_a_rescan_is_still_redacted_OPEN_OWNER_QUESTION` of tests/
    # test_s8_redact_paths.py (moved here, not loosened): the behaviour changed by that answer.
    @NEEDS_DIGEST
    def test_a_folder_gone_at_a_rescan_is_kept_when_say_once_wrote_the_path(self):
        rid = self.save("--path", self.dir + "/**", "--anchor", self.dir + "/notes.txt")
        self.move_away()
        self.start()
        rule = self.read_rule(rid)
        self.assertEqual(rule["scope"]["paths"], [self.dir + "/**"])
        self.assertEqual(rule["anchors"], [self.dir + "/notes.txt"])

    def test_the_twin_a_folder_gone_and_the_digest_does_not_match_is_redacted(self):
        rid = self.save("--path", self.dir + "/**", "--anchor", self.dir + "/notes.txt")
        self.edit(rid, lambda r: r["scope"].update(paths=["cache/%s/**" % RND2]))
        self.move_away()
        self.start()
        rule = self.read_rule(rid)
        self.assertEqual(rule["scope"]["paths"], ["cache/[secret]/**"])
        if sys.platform != "win32":  # with no digest on native Windows the anchor is scrubbed too
            self.assertEqual(rule["anchors"], [self.dir + "/notes.txt"])  # this one still matches

    @NEEDS_DIGEST
    def test_a_rule_that_matches_a_read_after_the_folder_moved_back_and_forth(self):
        rid = self.save("--path", self.dir + "/**")
        self.move_away()
        self.start()
        self.post()
        r = self.hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, self.dir, "notes.txt")}})
        self.assertIn(rid, r.stdout)
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], [self.dir + "/**"])

    @NEEDS_DIGEST
    def test_every_path_field_is_kept(self):
        rid = self.save("--path", self.dir + "/**", "--forbid", "TODO",
                        "--until-path-absent", self.dir + "/notes.txt", "--anchor",
                        self.dir + "/notes.txt")
        self.move_away()
        self.start()
        rule = self.read_rule(rid)
        self.assertEqual(rule["scope"]["paths"], [self.dir + "/**"])
        self.assertEqual(rule["check"]["glob"], self.dir + "/**")
        self.assertEqual(rule["until"], {"path_absent": self.dir + "/notes.txt"})
        self.assertEqual(rule["anchors"], [self.dir + "/notes.txt"])

    # ---- the owner's test: a hand-pasted token in a path field is still redacted
    def test_a_hand_pasted_token_in_a_path_field_is_redacted_on_rescan(self):
        pasted = {"random-looking": "cache/%s/**" % RND2,
                  "known shape": "cache/%s/**" % gh_token()}
        for name, value in pasted.items():
            with self.subTest(name):
                rid = self.save("--path", self.dir + "/**")
                self.edit(rid, lambda r: r["scope"].update(paths=[value]))
                self.move_away()
                self.addCleanup(self.move_back)
                self.start()
                self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])
                self.assertNotIn(RND2, self.stored_text())
                self.assertNotIn(gh_token(), self.stored_text())
                self.move_back()

    def test_a_hand_pasted_token_in_every_path_field_is_redacted(self):
        rid = self.save("--path", self.dir + "/**", "--forbid", "TODO",
                        "--until-path-absent", self.dir + "/notes.txt", "--anchor",
                        self.dir + "/notes.txt")
        tok = "cache/%s/x" % RND2

        def paste(r):
            r["scope"]["paths"] = [tok]
            r["anchors"] = [tok]
            r["until"] = {"path_absent": tok}
            r["check"]["glob"] = tok
        self.edit(rid, paste)
        self.move_away()
        self.start()
        rule = self.read_rule(rid)
        want = "cache/[secret]/x"
        self.assertEqual((rule["scope"]["paths"], rule["anchors"], rule["until"],
                          rule["check"]["glob"]), ([want], [want], {"path_absent": want}, want))

    def test_a_token_pasted_beside_a_trusted_path_in_the_same_field_is_redacted(self):
        rid = self.save("--path", self.dir + "/**")
        self.edit(rid, lambda r: r["scope"].update(
            paths=[self.dir + "/**", "cache/%s/**" % gh_token()]))
        self.move_away()
        self.start()
        # with no digest on native Windows the trusted path is scrubbed as well, and the
        # duplicate is dropped (store._str_list)
        want = (["cache/[secret]/**"] if sys.platform == "win32"
                else [self.dir + "/**", "cache/[secret]/**"])
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], want)

    def test_laundering_a_rescan_rewrite_records_no_digest(self):
        # Finding 2: a path edited by hand while its folder exists survives the scrub, and a token
        # in `text` makes the rescan rewrite the file; that rewrite must not vouch for the path.
        self.write("cache/%s/a.txt" % RND2, "x\n")
        rid = self.save("--path", self.dir + "/**")
        self.edit(rid, lambda r: (r["scope"].update(paths=["cache/%s/**" % RND2]),
                                  r.update(text="Cache rule " + gh_token())))
        self.start()  # a rewrite: the token goes, the existing folder keeps the path
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/%s/**" % RND2])
        self.assertNotIn(gh_token(), self.stored_text())
        shutil.rmtree(os.path.join(self.proj, "cache", RND2))
        self.start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])

    def test_laundering_an_update_that_carries_a_hand_edited_path_records_no_digest(self):
        self.write("cache/%s/a.txt" % RND2, "x\n")
        rid = self.save("--path", self.dir + "/**")
        self.edit(rid, lambda r: r["scope"].update(paths=["cache/%s/**" % RND2]))
        r = self.cli("why", rid, "a better reason", SAY_ONCE_DATA=self.dd)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/%s/**" % RND2])
        shutil.rmtree(os.path.join(self.proj, "cache", RND2))
        self.start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])

    def test_store_update_with_a_changed_top_key_does_not_launder_a_carried_over_path(self):
        # The same laundering through the Store, with a top key (scope) changed by the call while
        # the hand-edited path inside it is carried over unchanged from the file.
        self.write("cache/%s/a.txt" % RND2, "x\n")
        rid = self.save("--path", self.dir + "/**")
        hand = "cache/%s/**" % RND2
        self.edit(rid, lambda r: r["scope"].update(paths=[hand]))
        self.addCleanup(secrets.set_project_root, None)
        self.addCleanup(secrets.clear_env_cache)
        secrets.set_project_root(self.proj)
        st = store.Store(self.proj, data_dir=self.dd)
        scope = dict(st.get(rid)["scope"], keywords=["changed"])
        st.update(rid, {"scope": scope})
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], [hand])
        shutil.rmtree(os.path.join(self.proj, "cache", RND2))
        self.start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])

    # ---- .env values are always redacted
    def test_an_env_value_set_after_the_write_is_redacted_in_a_trusted_path(self):
        rid = self.save("--path", self.dir + "/**")
        self.write(".env", "DEPLOY_DIR_TOKEN=%s\n" % RND)  # the value, set after say-once wrote
        self.move_away()
        self.start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])
        self.assertNotIn(RND, self.stored_text())

    # ---- no digest, or a digest from somewhere else: scrubbed as today
    def test_no_digest_file_everything_is_scrubbed_as_today(self):
        rid = self.save("--path", self.dir + "/**")
        if sys.platform != "win32" or os.path.exists(self.digest_file()):  # none is kept on native Windows
            os.unlink(self.digest_file())
        self.move_away()
        self.start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])

    def test_a_corrupt_digest_file_everything_is_scrubbed_as_today(self):
        for junk in ("{not json", "[]", '{"rules": 3}', '{"rules": {"x": "y"}}', "\x00\xff", ""):
            with self.subTest(junk=junk[:10]):
                rid = self.save("--path", self.dir + "/**")
                with open(self.digest_file(), "w", encoding="utf-8", errors="replace") as f:
                    f.write(junk)
                self.move_away()
                self.start()
                self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])
                os.rename(os.path.join(self.proj, "cache", "moved-" + RND2[:4]),
                          os.path.join(self.proj, self.dir))
                os.unlink(self.rule_path(rid))

    @NEEDS_DIGEST
    def test_a_digest_file_from_another_project_trusts_nothing(self):
        rid = self.save("--path", self.dir + "/**")
        with open(self.rule_path(rid), encoding="utf-8") as f:
            rule_text = f.read()
        other = os.path.join(self.tmp, "clone")
        os.makedirs(os.path.join(other, ".git"))
        os.makedirs(os.path.join(other, ".say-once", "rules"))
        with open(os.path.join(other, ".say-once", "rules", rid + ".json"), "w") as f:
            f.write(rule_text)
        other_dd = data_folder(self.data, other)
        os.makedirs(other_dd)
        shutil.copy(self.digest_file(), os.path.join(other_dd, PATHS_FILE))
        r = self.hook_in(other)
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(other, ".say-once", "rules", rid + ".json")) as f:
            self.assertEqual(json.load(f)["scope"]["paths"], ["cache/[secret]/**"])
        # and the original, whose own digest is intact, is untouched
        self.move_away()
        self.start()
        self.assertEqual(self.read_rule(rid)["scope"]["paths"], [self.dir + "/**"])

    def hook_in(self, proj):
        import subprocess
        payload = {"session_id": support.UUID, "hook_event_name": "SessionStart",
                   "source": "startup", "cwd": proj}
        return subprocess.run(support.wrapper_argv("hook", "SessionStart"), cwd=proj,
                              input=json.dumps(payload), stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=support.clean_env(CLAUDE_PROJECT_DIR=proj,
                                                    CLAUDE_PLUGIN_DATA=self.data), timeout=30)

    # ---- how the command finds the data folder (finding 1)
    def test_a_wrong_pair_records_nothing(self):
        wrong = {
            "no data variable": {"paired": False},
            "another project's folder": {"SAY_ONCE_DATA": data_folder(self.data, "/elsewhere")},
            "a folder not named by the digest": {"SAY_ONCE_DATA": os.path.join(self.data, "x")},
            "a relative folder": {"SAY_ONCE_DATA": "data/" + os.path.basename(self.dd)},
        }
        for name, env in wrong.items():
            with self.subTest(name):
                rid = self.save("--path", self.dir + "/**", **env)
                self.assertFalse(os.path.exists(self.digest_file()))
                self.move_away()
                self.start()
                self.assertEqual(self.read_rule(rid)["scope"]["paths"], ["cache/[secret]/**"])
                os.unlink(self.rule_path(rid))
                os.rename(os.path.join(self.proj, "cache", "moved-" + RND2[:4]),
                          os.path.join(self.proj, self.dir))

    def test_a_data_variable_for_another_project_root_is_not_used(self):
        r = self.cli_env("add", "--text", "t", "--why", "w", "--quote", "q", "--by", "person",
                         "--path", self.dir + "/**", SAY_ONCE_DATA=self.dd,
                         SAY_ONCE_PROJECT=os.path.join(self.proj, "cache"))
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertFalse(os.path.exists(self.digest_file()))

    def _forged_data_cannot_trust(self, prepare):
        """A hand edit to a random anchor, a digest planted for it in a lookalike folder, and the
        command run with SAY_ONCE_DATA pointing there: the command itself redacts the anchor."""
        rid = self._rid = self.save("--path", self.dir + "/**")
        forged = os.path.join(self.tmp, "forged", os.path.basename(self.dd))
        value = "cache/%s/x" % RND2
        self.edit(rid, lambda r: r.update(anchors=[value]))
        digest = hashlib.sha256(("\0".join([self.proj, rid, "anchors", value])).encode("utf-8")
                                ).hexdigest()
        prepare(forged, digest)
        r = self.cli("why", rid, "a reason", SAY_ONCE_DATA=forged)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNotIn(RND2, self.stored_text())

    def test_a_forged_data_folder_with_the_wrong_mode_gives_no_trust(self):
        def prepare(folder, digest):
            os.makedirs(folder)
            os.chmod(folder, 0o755)
            self._write_digest(folder, digest)
        self._forged_data_cannot_trust(prepare)

    def test_a_forged_data_folder_whose_digest_file_has_the_wrong_mode_gives_no_trust(self):
        def prepare(folder, digest):
            os.makedirs(folder, mode=0o700)
            self._write_digest(folder, digest)
            os.chmod(os.path.join(folder, PATHS_FILE), 0o644)
        self._forged_data_cannot_trust(prepare)

    def test_a_forged_data_folder_that_is_a_symlink_gives_no_trust(self):
        def prepare(folder, digest):
            real = folder + "-real"
            os.makedirs(real, mode=0o700)
            self._write_digest(real, digest)
            os.symlink(real, folder)
        self._forged_data_cannot_trust(prepare)

    def test_a_missing_data_folder_gives_no_trust_and_is_not_created(self):
        missing = os.path.join(self.tmp, "nowhere", os.path.basename(self.dd))
        self._forged_data_cannot_trust(lambda folder, digest: None)
        shutil.rmtree(self.dd)
        rid = self.save("--path", self.dir + "/**")
        self.assertFalse(os.path.exists(self.dd))
        self.assertFalse(os.path.exists(missing))
        self.assertTrue(rid)

    def _write_digest(self, folder, digest):
        with open(os.path.join(folder, PATHS_FILE), "w") as f:
            json.dump({"rules": {self._rid: [digest]}}, f)
        os.chmod(os.path.join(folder, PATHS_FILE), 0o600)

    def test_the_session_start_hook_names_the_data_folder_in_the_env_file(self):
        env_file = os.path.join(self.tmp, "env.sh")
        self.hook("SessionStart", {}, CLAUDE_ENV_FILE=env_file)
        with open(env_file) as f:
            text = f.read()
        self.assertIn("export SAY_ONCE_DATA=%s\n" % shlex.quote(self.dd), text)

    # ---- what is on disk
    @NEEDS_DIGEST
    def test_no_digest_and_no_path_bytes_in_the_rule_file_and_hashes_only_in_the_digest_file(self):
        rid = self.save("--path", self.dir + "/**", "--anchor", self.dir + "/notes.txt")
        self.start()
        with open(self.digest_file(), encoding="utf-8") as f:
            raw = f.read()
        data = json.loads(raw)
        self.assertEqual(list(data), ["rules"])
        self.assertEqual(list(data["rules"]), [rid])
        self.assertTrue(data["rules"][rid])
        for d in data["rules"][rid]:
            self.assertRegex(d, r"^[0-9a-f]{64}$")
            with open(self.rule_path(rid), encoding="utf-8") as f:
                self.assertNotIn(d, f.read())
        for needle in (RND, "cache", "notes.txt", self.proj, rid[:8] + "x"):
            self.assertNotIn(needle, raw)
        self.assertNotIn(os.path.basename(self.proj), raw)
        mode = stat.S_IMODE(os.stat(self.digest_file()).st_mode)
        self.assertEqual(mode, 0o600)
        self.assertEqual(stat.S_IMODE(os.stat(self.dd).st_mode), 0o700)
        with open(self.rule_path(rid), encoding="utf-8") as f:
            self.assertNotIn(PATHS_FILE, f.read())

    @NEEDS_DIGEST
    def test_entries_of_rules_that_no_longer_exist_are_dropped_when_it_is_written(self):
        gone = self.save("--path", self.dir + "/**")
        kept = self.save("--path", "cache/other/**")
        os.unlink(self.rule_path(gone))
        self.save("--path", "cache/other/a.txt")
        with open(self.digest_file(), encoding="utf-8") as f:
            ids = set(json.load(f)["rules"])
        self.assertNotIn(gone, ids)
        self.assertIn(kept, ids)

    @NEEDS_DIGEST
    def test_the_digest_file_is_never_pruned_by_session_start(self):
        self.save("--path", self.dir + "/**")
        old = 1_000_000_000
        os.utime(self.digest_file(), (old, old))
        self.start()
        self.assertTrue(os.path.exists(self.digest_file()))


class GitFlow(Base):
    """The stale update at SessionStart goes through the store too (finding 3). A rule goes stale
    only when git knows the file left the default branch, so this one needs a repository."""
    git = True

    def sh(self, *args):
        import subprocess
        r = subprocess.run(["git", "-c", "user.name=t", "-c", "user.email=t@localhost"]
                           + list(args), cwd=self.proj, env=support.clean_env(),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    @support.needs_git
    @NEEDS_DIGEST
    def test_the_rule_goes_stale_then_comes_back_with_its_anchor_intact(self):
        # Finding 3: the stale update at SessionStart, the watcher's rescan after a write, a second
        # SessionStart, then the folder comes back and the rule is active again.
        rid = self.save("--path", self.dir + "/**", "--anchor", self.dir + "/notes.txt")
        self.sh("add", "-A")
        self.sh("commit", "-q", "-m", "init")
        self.sh("mv", self.dir, "cache/moved-" + RND2[:4])
        self.sh("commit", "-q", "-m", "move")
        self.assertIn("no longer exists", self.start())
        self.assertEqual(self.read_rule(rid)["status"], "stale")
        self.assertEqual(self.read_rule(rid)["anchors"], [self.dir + "/notes.txt"])
        self.post()
        self.start()
        self.assertEqual(self.read_rule(rid)["anchors"], [self.dir + "/notes.txt"])
        self.sh("mv", "cache/moved-" + RND2[:4], self.dir)
        self.sh("commit", "-q", "-m", "back")
        self.start()
        rule = self.read_rule(rid)
        self.assertEqual(rule["status"], "active")
        self.assertEqual(rule["anchors"], [self.dir + "/notes.txt"])
        self.assertEqual(rule["scope"]["paths"], [self.dir + "/**"])
        r = self.hook("PreToolUse", {"tool_name": "Read", "tool_input": {
            "file_path": os.path.join(self.proj, self.dir, "notes.txt")}})
        self.assertIn(rid, r.stdout)



class Unit(unittest.TestCase):
    """The Store alone, with a digest planted as when a pattern is added after the write."""

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="say-once-rb-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(secrets.set_project_root, None)
        self.addCleanup(secrets.clear_env_cache)
        self.data = os.path.join(self.root, "data")
        os.makedirs(os.path.join(self.root, ".say-once", "rules"))
        secrets.set_project_root(self.root)

    def store(self, env=()):
        return store.Store(self.root, env_values=list(env), data_dir=self.data)

    def plant(self, rid, field, value, **rec):
        """A rule file holding `value` in a path field, and its digest as if say-once wrote it."""
        st = self.store()
        base = {
            "id": rid, "text": "t", "why": "w", "said_by": "person", "said_by_name": "",
            "said_at": "2026-12-07T00:00:00Z", "source": {"session_id": "unknown", "quote": ""},
            "scope": {"paths": [], "commands": [], "keywords": []}, "fails": [], "until": None,
            "anchors": [], "check": None, "mode": "remind", "strikes": 0, "status": "active",
            "status_reason": "", "supersedes": [], "superseded_by": None}
        base["anchors"] = [value]
        with open(os.path.join(self.root, ".say-once", "rules", rid + ".json"), "w") as f:
            json.dump(base, f)
        os.makedirs(self.data, exist_ok=True)
        with open(os.path.join(self.data, PATHS_FILE), "w") as f:
            json.dump({"rules": {rid: [st._digest(rid, "anchors", value)]}}, f)

    def anchors(self, rid):
        with open(os.path.join(self.root, ".say-once", "rules", rid + ".json")) as f:
            return json.load(f)["anchors"]

    RID = "r20261207-abcdef"

    def test_a_matching_digest_keeps_a_random_folder_that_is_not_on_disk(self):
        self.plant(self.RID, "anchors", "cache/%s/a.txt" % RND)
        self.store().rescan()
        self.assertEqual(self.anchors(self.RID), ["cache/%s/a.txt" % RND])

    def test_a_matching_digest_does_not_keep_a_known_token_shape(self):
        # As when a token pattern is added after the write: the digest still matches the bytes.
        value = "cache/%s/a.txt" % gh_token()
        self.plant(self.RID, "anchors", value)
        self.store().rescan()
        self.assertEqual(self.anchors(self.RID), ["cache/[secret]/a.txt"])

    def test_a_matching_digest_does_not_keep_an_env_value(self):
        self.plant(self.RID, "anchors", "cache/%s/a.txt" % RND)
        self.store(env=[RND]).rescan()
        self.assertEqual(self.anchors(self.RID), ["cache/[secret]/a.txt"])

    def test_a_matching_digest_does_not_keep_a_bare_random_token_without_a_slash(self):
        # Only a path-shaped run is a path: a lone random word is a random word.
        self.plant(self.RID, "anchors", RND)
        self.store().rescan()
        self.assertEqual(self.anchors(self.RID), ["[secret]"])

    def test_trusting_skips_only_the_random_name_step(self):
        # At the scrubber itself, where the later whole-record pass cannot cover for it.
        text = "cache/%s/a.txt" % RND
        self.assertEqual(secrets.scrub(text)[0], "cache/[secret]/a.txt")
        with secrets.trusting():
            self.assertEqual(secrets.scrub(text)[0], text)
            for secret in (gh_token(), "AKIA" + "ABCDEFGHIJKLMNOP"):
                self.assertEqual(secrets.scrub("cache/%s/a.txt" % secret)[0],
                                 "cache/[secret]/a.txt")
            self.assertEqual(secrets.scrub(text, [RND])[0], "cache/[secret]/a.txt")
            self.assertEqual(secrets.scrub("password: Sunflower42x")[0], "password: [secret]")
        self.assertEqual(secrets.scrub(text)[0], "cache/[secret]/a.txt")  # off again

    def test_a_digest_of_another_field_or_rule_or_value_does_not_match(self):
        st = self.store()
        value = "cache/%s/a.txt" % RND
        digest = st._digest(self.RID, "anchors", value)
        for args in ((self.RID, "scope.paths", value), ("r20261207-abcde0", "anchors", value),
                     (self.RID, "anchors", value + "x")):
            self.assertNotEqual(st._digest(*args), digest)

    def test_no_root_set_nothing_is_trusted(self):
        self.plant(self.RID, "anchors", "cache/%s/a.txt" % RND)
        secrets.set_project_root(None)
        self.store().rescan()
        self.assertEqual(self.anchors(self.RID), ["cache/[secret]/a.txt"])


if __name__ == "__main__":
    unittest.main()
