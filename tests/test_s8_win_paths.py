"""S8 W4: paths from Claude Code on Windows, and the scrubber's backslash rule.

`paths` takes a `flavour` (`os.path` unless a test passes `ntpath`), so the Windows rules run on
any system. The scrubber twins at the end need real Windows paths and run only there; the same
file also pins what must not change on macOS and Linux, where a backslash is a file-name
character.
"""

import ntpath
import os
import posixpath
import shutil
import tempfile
import unittest
from unittest import mock

import support  # noqa: F401
from support import gh_token

from say_once import expire, paths, scope, secrets

NT = ntpath
RND = "k8f3j2m9x7q4w1z6v5b0n3h8t2y7r4"  # 30 random-looking characters, as test_s8_redact_paths
KEY = "wJalrXUtnFEMI" + "K7MDENGbPxRfiCYEXAMPLEKEY"  # random-looking, built at run time


class NtRelpath(unittest.TestCase):
    """The Windows forms of one place, from literals: the expected value is never computed by
    the code under test."""

    ROOT = "C:\\proj"

    def rel(self, path, cwd=None, root=None):
        return paths.relpath_of(path, root or self.ROOT, cwd, flavour=NT)

    def test_backslashes_and_forward_slashes_give_the_same_relative_path(self):
        self.assertEqual(self.rel("C:\\proj\\src\\a.py"), "src/a.py")
        self.assertEqual(self.rel("c:/proj/src/a.py"), "src/a.py")
        self.assertEqual(self.rel("C:\\proj/src\\a.py"), "src/a.py")
        self.assertEqual(self.rel("C:\\\\proj\\\\src\\\\a.py"), "src/a.py")

    def test_the_root_itself_is_the_empty_path(self):
        self.assertEqual(self.rel("C:\\proj"), "")
        self.assertEqual(self.rel("c:/proj/"), "")

    def test_the_drive_letter_and_the_root_compare_without_case(self):
        self.assertEqual(self.rel("c:\\PROJ\\Src\\a.py"), "Src/a.py")
        self.assertEqual(self.rel("C:\\proj\\src\\a.py", root="c:\\Proj"), "src/a.py")

    def test_the_part_after_the_root_keeps_its_case(self):
        self.assertEqual(self.rel("C:\\proj\\Src\\A.PY"), "Src/A.PY")

    def test_outside_the_root_is_none(self):
        for path in ("C:\\other\\a.py", "D:\\proj\\a.py", "C:\\projx\\a.py", "C:\\proj\\..\\x",
                     "C:/proj/../x", "C:\\proj\\src\\..\\..\\x.py", "/etc/hosts", "\\\\srv\\sh\\a"):
            with self.subTest(path=path):
                self.assertIsNone(self.rel(path))

    def test_a_dot_dot_that_stays_inside_is_resolved(self):
        self.assertEqual(self.rel("C:\\proj\\src\\..\\lib\\b.py"), "lib/b.py")

    def test_a_relative_path_is_joined_to_the_cwd_or_the_root(self):
        self.assertEqual(self.rel("a.py", cwd="C:\\proj\\sub"), "sub/a.py")
        self.assertEqual(self.rel("sub\\a.py"), "sub/a.py")
        self.assertEqual(self.rel("a.py", cwd="D:\\elsewhere"), None)

    def test_a_non_string_or_empty_path_is_none(self):
        self.assertIsNone(self.rel(None))
        self.assertIsNone(self.rel(""))
        self.assertIsNone(self.rel(5))


class PosixRelpath(unittest.TestCase):
    """macOS and Linux behave as before: the same answers the function gave."""

    def rel(self, path, cwd=None):
        return paths.relpath_of(path, "/p", cwd, flavour=posixpath)

    def test_the_same_answers(self):
        self.assertEqual(self.rel("/p/src/a.py"), "src/a.py")
        self.assertEqual(self.rel("/p"), "")
        self.assertEqual(self.rel("a.py", cwd="/p/sub"), "sub/a.py")
        self.assertIsNone(self.rel("/q/a.py"))
        self.assertIsNone(self.rel("/p/../x"))

    def test_a_drive_letter_is_not_a_drive_letter_here(self):
        # On Linux "C:/p/a.py" is a relative name: it is joined to the cwd, as it always was.
        self.assertEqual(self.rel("C:/p/a.py", cwd="/p"), "C:/p/a.py")
        self.assertIsNone(self.rel("C:/p/a.py", cwd="/q"))

    def test_the_default_flavour_is_the_running_systems(self):
        tmp = os.path.realpath(tempfile.mkdtemp(prefix="say-once-wp-"))
        self.addCleanup(shutil.rmtree, tmp, True)
        self.assertEqual(paths.relpath_of(os.path.join(tmp, "src", "a.py"), tmp), "src/a.py")
        self.assertEqual(paths.relpath_of(os.path.join(tmp, "src", "a.py"), tmp, None, None),
                         "src/a.py")

    def test_scope_relpath_of_is_the_same_function(self):
        self.assertEqual(scope.relpath_of("/p/src/a.py", "/p", None, posixpath), "src/a.py")


class RuleForm(unittest.TestCase):
    def test_on_windows_a_backslash_becomes_a_slash(self):
        self.assertEqual(paths.to_rule_form("src\\lib\\a.py", NT), "src/lib/a.py")
        self.assertEqual(paths.to_rule_form("src/lib/a.py", NT), "src/lib/a.py")

    def test_on_posix_the_text_is_returned_as_it_came(self):
        text = "src\\lib\\a.py"
        self.assertIs(paths.to_rule_form(text, posixpath), text)
        self.assertEqual(paths.to_rule_form("a\\b/c", posixpath), "a\\b/c")

    def test_is_absolute(self):
        for path in ("C:\\x", "c:/x", "C:\\", "\\\\srv\\sh", "/x", "\\x"):
            with self.subTest(path=path):
                self.assertTrue(paths.is_absolute(path, NT))
        for path in ("x\\y", "C:x", "./x", "", None):
            with self.subTest(path=path):
                self.assertFalse(paths.is_absolute(path, NT))
        self.assertTrue(paths.is_absolute("/x", posixpath))
        self.assertFalse(paths.is_absolute("C:/x", posixpath))
        self.assertFalse(paths.is_absolute("C:\\x", posixpath))


class Ctx(object):
    root = "/nowhere-for-this-test"


class ClaudeMdTokens(unittest.TestCase):
    def test_a_drive_path_outside_the_project_is_not_a_token(self):
        for raw in ("C:\\x\\y.py", "C:/x/y.py", "D:\\proj\\api\\gone.py"):
            with self.subTest(raw=raw):
                self.assertIsNone(expire.path_token(Ctx(), raw, True, flavour=NT))

    def test_on_posix_a_drive_path_is_still_no_token(self):
        self.assertIsNone(expire.path_token(Ctx(), "C:\\x\\y.py", True, flavour=posixpath))


@unittest.skipIf(os.name == "nt", "Windows reads a backslash as a separator: see ScrubberOnWindows")
class ScrubberOnPosix(unittest.TestCase):
    """Finding 2 of the W4 critique: on macOS and Linux a backslash is not a separator, so
    `cache\\<random>` is not asked about as the folder `cache/<random>`."""

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="say-once-wp-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(secrets.set_project_root, None)
        self.addCleanup(secrets.clear_env_cache)
        os.makedirs(os.path.join(self.root, "cache", RND))
        secrets.set_project_root(self.root)

    def scrub(self, text):
        return secrets.scrub(text, [])[0]

    def test_a_backslash_path_is_redacted_where_the_slash_path_is_kept(self):
        self.assertEqual(self.scrub("cache/%s/n" % RND), "cache/%s/n" % RND)
        self.assertEqual(self.scrub("cache\\%s\\n" % RND), "cache\\[secret]\\n")
        self.assertEqual(self.scrub(RND + "\\n"), "[secret]\\n")

    def test_a_windows_system_that_asks_about_the_path_as_written_still_fails_closed(self):
        # The nt rule on a POSIX folder tree: the path as written has no such file name.
        with mock.patch.object(secrets, "_is_nt", return_value=True):
            self.assertEqual(self.scrub("cache\\%s\\n" % RND), "cache\\[secret]\\n")
            self.assertEqual(self.scrub("cache/%s/n" % RND), "cache/%s/n" % RND)

    def test_a_windows_run_holding_an_equals_sign_fails_closed_like_the_slash_path(self):
        # Fix round: `cache/v=<RND>` is redacted when only `<root>/<RND>` exists; what `/` redacts,
        # `\\` redacts, so the nt keep must not ask about the part after the `=` alone.
        os.makedirs(os.path.join(self.root, RND), exist_ok=True)
        for text in ("cache\\v=%s" % RND, "cache\\v=%s\\x" % RND):
            with self.subTest(text=text):
                with mock.patch.object(secrets, "_is_nt", return_value=True):
                    got = self.scrub(text)
                self.assertNotIn(RND, got)

    def test_a_windows_token_holding_backslash_and_equals_is_never_kept(self):
        # Revision 3: any mix of separators, `=` anywhere in the token.
        os.makedirs(os.path.join(self.root, RND), exist_ok=True)
        for text in ("cache\\v=%s/x" % RND, "cache\\v=%s" % RND, "cache\\v=%s\\x" % RND,
                     "a/b\\v=%s" % RND, "cache\\v=%s/" % RND, "cache\\sub\\v=%s/x" % RND):
            with self.subTest(text=text):
                with mock.patch.object(secrets, "_is_nt", return_value=True):
                    got = self.scrub(text)
                self.assertNotIn(RND, got)

    def test_no_stat_is_made_for_a_backslash_run_off_windows(self):
        with mock.patch.object(secrets, "_lstat") as lstat:
            self.scrub("cache\\%s\\n" % RND)
        lstat.assert_not_called()


@unittest.skipUnless(os.name == "nt", "needs real Windows paths")
class ScrubberOnWindows(unittest.TestCase):
    """The `\\` twins of the #88 and #92 tests: the same existence check and the same root
    containment as the `/` paths, kept as written, never case-folded."""

    def setUp(self):
        self.root = os.path.realpath(tempfile.mkdtemp(prefix="say-once-wp-"))
        self.addCleanup(shutil.rmtree, self.root, True)
        self.addCleanup(secrets.set_project_root, None)
        self.addCleanup(secrets.clear_env_cache)
        os.makedirs(os.path.join(self.root, "cache", RND))
        os.makedirs(os.path.join(self.root, RND))
        secrets.set_project_root(self.root)

    def scrub(self, text, env=()):
        return secrets.scrub(text, list(env))[0]

    # ---- kept
    def test_an_existing_middle_segment_is_kept(self):
        for text in ("cache\\%s\\notes.txt" % RND, "see cache\\%s\\ now" % RND,
                     "--path cache\\%s\\x" % RND, ".\\cache\\%s\\a" % RND,
                     "cache\\%s/a" % RND):
            with self.subTest(text=text):
                self.assertEqual(self.scrub(text), text)

    def test_a_random_folder_at_the_root_is_kept(self):
        for text in (RND + "\\a.txt", "in " + RND + "\\"):
            with self.subTest(text=text):
                self.assertEqual(self.scrub(text), text)

    def test_a_path_under_the_root_given_as_absolute_is_kept(self):
        text = "%s\\cache\\%s\\notes.txt" % (self.root, RND)
        want = support.scrubbed(self.root) + "\\cache\\%s\\notes.txt" % RND
        self.assertEqual(self.scrub(text), want)

    # ---- still redacted
    def test_a_missing_segment_is_redacted(self):
        self.assertEqual(self.scrub("cache\\%s\\notes.txt" % RND[::-1]), "cache\\[secret]\\notes.txt")
        self.assertEqual(self.scrub(RND[::-1] + "\\a"), "[secret]\\a")

    def test_a_token_shape_as_an_existing_folder_is_redacted(self):
        tok = gh_token()
        os.makedirs(os.path.join(self.root, "cache", tok))
        self.assertNotIn(tok, self.scrub("cache\\%s\\a" % tok))

    def test_an_env_value_as_an_existing_folder_is_redacted(self):
        value = "Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0"
        os.makedirs(os.path.join(self.root, "cache", value))
        clean = self.scrub("cache\\%s\\a" % value, env=[value])
        self.assertNotIn(value, clean)
        self.assertEqual(clean, "cache\\[secret]\\a")

    def test_part_of_an_env_value_as_an_existing_folder_is_redacted(self):
        part = "Zx9Kp2Lm8Qr4Vt7Yw1Nb6Cd3Fg5Hj0"
        os.makedirs(os.path.join(self.root, "cache", part))
        with open(os.path.join(self.root, ".env"), "w") as f:
            f.write("DB_PW=pre-" + part + "-post\n")
        secrets.clear_env_cache()
        self.assertEqual(self.scrub("cache\\%s\\a" % part), "cache\\[secret]\\a")

    def test_a_secret_joined_to_an_existing_folder_is_redacted(self):
        os.makedirs(os.path.join(self.root, "src"))
        for joiner in ("=", ":", "@"):
            with self.subTest(joiner=joiner):
                self.assertNotIn(KEY[:12], self.scrub(KEY + joiner + "src\\x"))

    def test_another_absolute_path_and_home_are_never_looked_at(self):
        outside = os.path.realpath(tempfile.mkdtemp(prefix="say-once-out-"))
        self.addCleanup(shutil.rmtree, outside, True)
        os.makedirs(os.path.join(outside, RND + "o"))
        with mock.patch.object(secrets, "_lstat") as lstat:
            self.assertIn("[secret]", self.scrub("%s\\%so\\x" % (outside, RND)))
            self.assertIn("[secret]", self.scrub("~\\%s\\x" % RND))
            self.assertIn("[secret]", self.scrub("cache\\..\\..\\%so\\x" % RND))
        lstat.assert_not_called()

    def test_the_stat_calls_are_capped(self):
        names = ["%s%02d" % (RND, i) for i in range(secrets._STAT_MAX + 6)]
        with mock.patch.object(secrets, "_lstat", side_effect=FileNotFoundError) as lstat:
            self.scrub(" ".join("cache\\" + n + "\\x" for n in names))
        self.assertEqual(lstat.call_count, secrets._STAT_MAX)

    def test_another_drive_letter_case_is_redacted_not_folded(self):
        drive, rest = os.path.splitdrive(self.root)
        flipped = (drive.lower() if drive[:1].isupper() else drive.upper()) + rest
        self.assertNotEqual(flipped, self.root)
        clean = self.scrub("%s\\cache\\%s\\n" % (flipped, RND))
        self.assertNotIn(RND, clean)

    def test_a_link_pointing_outside_the_root_is_not_followed(self):
        outside = os.path.realpath(tempfile.mkdtemp(prefix="say-once-out-"))
        self.addCleanup(shutil.rmtree, outside, True)
        os.makedirs(os.path.join(outside, RND))
        try:
            os.symlink(outside, os.path.join(self.root, "link"), target_is_directory=True)
        except OSError as e:  # no privilege to make a link: W5 lists it
            self.fail("could not make a symlink: %s" % e)
        self.assertEqual(self.scrub("link\\%s\\x" % RND), "link\\[secret]\\x")


if __name__ == "__main__":
    unittest.main()
