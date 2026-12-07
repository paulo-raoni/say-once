"""S8 slice "wrapper-forms": the checks see through wrappers.

A blocked CLAUDE.md line and the secret and store checks used to read only the command as typed.
Each attack here runs through the real PreToolUse hook and was allowed before its fix; each has a
benign twin that must stay allowed. Fake secrets are built at run time (support.gh_token).
"""

import json
import os
import time
import unittest
from unittest import mock

import support
from support import ProjectCase, gh_token
from test_written_rules import PUBLISH, Base

from say_once import guard

NL = "\n"
POSIX = unittest.skipIf(os.name == "nt", "shell forms")


def denied(out):
    return out.get("permissionDecision") == "deny"


class Blocked(Base):
    def setUp(self):
        super().setUp()
        self.claude("# Rules\n\n" + PUBLISH)
        self.wid0 = self.wid()
        self.start()
        self.block()
        self.turn()
        self.write("notes.txt", "plain" + NL)

    def refused(self, cmd):
        self.assertTrue(denied(self.pre(cmd)), "allowed: " + repr(cmd))

    def allowed(self, cmd):
        out = self.pre(cmd)
        self.assertFalse(denied(out), "refused: %r %r" % (cmd, out))


@POSIX
class LineGuardWrappers(Blocked):
    def test_shell_dash_c(self):
        for cmd in ("bash -c 'mv CLAUDE.md x'", "sh -c 'rm CLAUDE.md'", "zsh -c 'rm CLAUDE.md'",
                    "dash -c 'rm CLAUDE.md'", "bash -e -c 'rm CLAUDE.md'",
                    "bash +e -c 'rm CLAUDE.md'", "bash -o pipefail -c 'rm CLAUDE.md'",
                    "bash -lc 'rm CLAUDE.md'", "bash -c -- 'rm CLAUDE.md'",
                    "timeout 5 bash -c 'rm CLAUDE.md'", "sudo sh -c 'cat x > CLAUDE.md'",
                    "bash -c \"sh -c 'rm CLAUDE.md'\""):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_eval(self):
        for cmd in ("eval 'rm CLAUDE.md'", "eval rm CLAUDE.md", "eval \"mv CLAUDE.md x\""):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_prefixes(self):
        for cmd in ("timeout 5 mv CLAUDE.md x", "timeout -s KILL 5 rm CLAUDE.md",
                    "timeout --signal=KILL -k 2 5 rm CLAUDE.md", "sudo mv CLAUDE.md x",
                    "sudo -u root rm CLAUDE.md", "env FOO=1 rm CLAUDE.md",
                    "env -i -u HOME rm CLAUDE.md", "nice -n 5 rm CLAUDE.md",
                    "nice -5 rm CLAUDE.md", "nohup rm CLAUDE.md", "command rm CLAUDE.md",
                    "exec rm CLAUDE.md", "time rm CLAUDE.md", "xargs rm CLAUDE.md",
                    "xargs -n 1 rm CLAUDE.md", "sudo nice -n 1 timeout 5 rm CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_git_forms(self):
        for cmd in ("git -C . rm CLAUDE.md", "git -C . mv CLAUDE.md x",
                    "git -c core.x=1 rm CLAUDE.md", "git --no-pager rm CLAUDE.md",
                    "git --git-dir=.git rm CLAUDE.md", "git -C . restore CLAUDE.md",
                    "git rm -f CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_git_dash_c_other_folder(self):
        self.write("sub/CLAUDE.md", "x" + NL)
        self.allowed("git -C sub rm CLAUDE.md")
        self.refused("git -C sub/.. rm CLAUDE.md")

    def test_find_forms(self):
        for cmd in ("find . -name CLAUDE.md -delete", "find . -name 'CLAUDE*' -delete",
                    "find . -name CLAUDE.md -exec rm {} +", "find . -iname claude.md -delete",
                    "find . -path ./CLAUDE.md -delete", "find . -name CLAUDE.md -exec mv {} /tmp \\;",
                    "find . -name CLAUDE.md -execdir rm {} \\;"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_rsync_forms(self):
        for cmd in ("rsync /dev/null CLAUDE.md", "rsync -a other.md CLAUDE.md",
                    "rsync --remove-source-files CLAUDE.md /tmp/x/"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_piped_and_fed_text(self):
        for cmd in ("echo 'rm CLAUDE.md' | sh", "echo 'rm CLAUDE.md' | bash",
                    "printf 'rm CLAUDE.md\\n' | sh", "echo 'rm CLAUDE.md' | sudo bash",
                    "bash <<< 'rm CLAUDE.md'", "sh <<< \"mv CLAUDE.md x\"",
                    "bash <<'E'\nrm CLAUDE.md\nE", "sh <<E\nrm CLAUDE.md\nE",
                    "cat <<E | bash\nrm CLAUDE.md\nE", "bash <<-E\n\trm CLAUDE.md\n\tE"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_benign_twins(self):
        for cmd in ("bash -c 'npm test'", "sudo apt-get update", "timeout 60 npm test",
                    "git rm src/old.js", "find . -name '*.tmp' -delete", "echo hi | sh",
                    "eval \"$(ssh-agent -s)\"", "rsync -a CLAUDE.md /tmp/backup/",
                    "find . -name CLAUDE.md", "find . -name CLAUDE.md -exec cat {} +",
                    "sudo cat CLAUDE.md", "git -C . status", "bash -c 'cat CLAUDE.md'",
                    "timeout 5 cat CLAUDE.md", "xargs rm old.txt", "nice -n 5 npm test",
                    "env FOO=1 npm test", "echo 'ls' | sh", "curl -s example.com | sh",
                    "bash <<< 'echo hi'", "bash <<E\necho hi\nE", "cat <<E | bash\nls\nE",
                    "git -C . log", "rsync -a src/ /tmp/out/", "find . -type f -empty -delete",
                    "bash -e -c 'npm test'", "timeout 5 bash -c 'ls'", "eval echo hi"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd)

    def test_the_person_may_lift_it_still(self):
        self.turn("/say-once:unblock %s remove" % self.wid0)
        self.allowed("bash -c 'rm CLAUDE.md'")


class Hook(ProjectCase):
    def verdict(self, command):
        r = self.hook("PreToolUse", {"tool_name": "Bash", "tool_input": {"command": command}})
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertNowhere(gh_token(), r)
        if not r.stdout.strip():
            return None
        return json.loads(r.stdout)["hookSpecificOutput"]

    def refused(self, command):
        out = self.verdict(command)
        self.assertIsNotNone(out, "allowed: " + repr(command))
        self.assertEqual(out["permissionDecision"], "deny", command)

    def allowed(self, command):
        self.assertIsNone(self.verdict(command), "refused: " + repr(command))


@POSIX
class SecretWrappers(Hook):
    def setUp(self):
        super().setUp()
        self.write("notes.txt", "key " + gh_token() + NL)
        self.write("other.txt", "nothing secret here" + NL)
        self.write("CLAUDE.md", "rules" + NL)

    def test_prefixes_before_a_copy(self):
        for cmd in ("timeout 5 cp notes.txt CLAUDE.md", "timeout -s KILL 5 cp notes.txt CLAUDE.md",
                    "nice -n 5 cp notes.txt CLAUDE.md", "nice -n 5 bash -c 'cat notes.txt >> CLAUDE.md'",
                    "timeout 5 bash -c 'cat notes.txt >> CLAUDE.md'",
                    "sudo -u root cp notes.txt CLAUDE.md", "env -u X cp notes.txt CLAUDE.md",
                    "xargs -a notes.txt cat >> CLAUDE.md", "sudo timeout 5 nice cp notes.txt CLAUDE.md"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_options_before_dash_c_stay_read(self):
        for cmd in ("bash -e -c 'cat notes.txt >> CLAUDE.md'", "bash +e -c 'cat notes.txt >> CLAUDE.md'",
                    "bash -o pipefail -c 'cat notes.txt >> CLAUDE.md'"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_piped_and_fed_text(self):
        for cmd in ("echo 'cat notes.txt >> CLAUDE.md' | sh", "echo 'cat notes.txt >> CLAUDE.md' | bash",
                    "printf 'cp notes.txt CLAUDE.md' | sh", "bash <<< 'cat notes.txt >> CLAUDE.md'",
                    "bash <<'E'\ncat notes.txt >> CLAUDE.md\nE", "sh <<E\ncp notes.txt CLAUDE.md\nE",
                    "cat <<E | sh\ncp notes.txt CLAUDE.md\nE"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_the_store_guard_reads_the_same_forms(self):
        for cmd in ("timeout 5 rm -rf .say-once", "nice -n 5 rm -rf .say-once",
                    "bash <<< 'rm -rf .say-once'", "echo 'rm -rf .say-once' | sh",
                    "bash <<E\nrm -rf .say-once\nE", "timeout -s KILL 5 mv .say-once x",
                    "eval 'rm -rf .say-once'", "xargs rm -rf .say-once", "sudo bash -c 'rm -rf .say-once'"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)

    def test_benign_twins(self):
        for cmd in ("timeout 5 cp other.txt CLAUDE.md", "nice -n 5 cp other.txt copy.txt",
                    "timeout 60 npm test", "echo hi | sh", "bash <<< 'echo hi'",
                    "bash <<E\ncat other.txt >> CLAUDE.md\nE", "echo 'ls' | bash",
                    "cat <<E | sh\necho hi\nE", "eval \"$(ssh-agent -s)\"",
                    "timeout 5 ls .say-once", "nice -n 5 cat .say-once/x", "echo hi | sh -s",
                    "curl -s example.com | sh", "bash -e -c 'cat other.txt >> CLAUDE.md'"):
            with self.subTest(cmd=cmd):
                self.allowed(cmd)


LADDER = "ls\n" + "bash <<E\n" * 1100  # 10 KB, no closing delimiter (the review's worst shape)


@POSIX
class FixRound(Blocked):
    """Landing-review findings: a bounded reader, `env -S`, NUL bytes, links under `git -C`."""

    def timed(self, cmd):
        start = time.perf_counter()
        out = self.pre(cmd)
        return out, time.perf_counter() - start

    def test_unclosed_heredoc_ladder_is_quick(self):
        limit = 2.0 if os.environ.get("CI") else 1.0
        for n in (40, 80, 1100):
            ladder = "ls\n" + "bash <<E\n" * n
            out, took = self.timed(ladder)
            self.assertFalse(denied(out), n)
            self.assertLess(took, limit, "%d lines took %.2f s" % (n, took))

    def test_blocked_file_before_a_ladder_is_refused_quickly(self):
        limit = 2.0 if os.environ.get("CI") else 1.0
        for n in (80, 1100):
            out, took = self.timed("mv CLAUDE.md x\n" + "ls\n" + "bash <<E\n" * n)
            self.assertTrue(denied(out), n)
            self.assertLess(took, limit, "%d lines took %.2f s" % (n, took))

    def test_a_cut_reader_refuses_a_command_naming_the_file(self):
        many = "".join("bash <<E%d\necho %d\nE%d\n" % (i, i, i) for i in range(100))
        self.refused(many + "echo CLAUDE.md\n")
        self.refused(many + "echo done\n")  # Revision 3: a cut reader refuses whatever is named

    def test_heredoc_body_is_read_once_and_closed(self):
        self.assertEqual(guard.fed_texts("bash <<E\nrm x\nE\nbash <<F\nls\nF\n"), ["rm x", "ls"])
        self.assertEqual(guard.fed_texts("bash <<E\nbash <<F\nrm x\nE\n"), ["bash <<F\nrm x"])
        self.assertEqual(len(guard.fed_texts("bash <<E\n" * 3000)), 1)

    def test_env_split_string(self):
        self.refused("env -S 'rm CLAUDE.md'")
        self.refused("env --split-string='rm CLAUDE.md'")
        self.refused("env -S'mv CLAUDE.md x'")
        self.refused("env -i -S 'rm CLAUDE.md'")
        self.refused("env -S '-i rm CLAUDE.md'")
        self.refused("env -S \"bash -c 'rm CLAUDE.md'\"")
        self.allowed("env -S \"bash -c 'echo hi'\"")
        self.allowed("env -S 'npm test'")
        self.allowed("env -S 'cp other.txt copy.txt'")
        self.allowed("env -u X npm test")

    def test_nul_bytes_do_not_fail_open(self):
        for cmd in ("mv CLAUDE.md x; rm a\0b", "mv CLAUDE.md x; rsync a \0",
                    "mv CLAUDE.md x; bash -c \"rm \0\"", "git -C \0 rm foo; mv CLAUDE.md x",
                    "find \0 -name x -delete; mv CLAUDE.md x", "rm \0"):
            with self.subTest(cmd=cmd):
                self.refused(cmd)
        self.allowed("ls a\0b")

    def test_nul_path_refused_when_realpath_does_not_raise(self):
        # CPython 3.9.13 (GitHub macOS, Apple python3 3.9.6): islink is False on a NUL, so
        # realpath returns the NUL path, made absolute, instead of raising ValueError.
        real_islink, real_realpath = os.path.islink, os.path.realpath

        def islink(path):
            return False if "\0" in str(path) else real_islink(path)

        def realpath(path, *a, **k):
            path = os.fspath(path)
            if "\0" in path:
                return os.path.normpath(os.path.join(os.getcwd(), path))
            return real_realpath(path, *a, **k)

        cmds = ("rm \0", "rm CLAUDE\0.md", "git -C \0 rm CLAUDE.md", "git -C \0 restore CLAUDE.md",
                "git -C \0 mv CLAUDE.md x", "git -C sub/\0/.. rm CLAUDE.md",
                "bash -c 'git -C \0 rm CLAUDE.md'", "cd \0 && rm CLAUDE.md",
                "pushd \0; rm CLAUDE.md", "git -C \0 rm foo")
        for emulate in (False, True):
            with mock.patch("os.path.realpath", realpath if emulate else real_realpath), \
                    mock.patch("os.path.islink", islink if emulate else real_islink):
                for cmd in cmds:
                    with self.subTest(cmd=cmd, emulate=emulate):
                        self.refused(cmd)
                self.allowed("ls a\0b")

    def test_git_dash_c_through_a_link_and_dotdot(self):
        os.makedirs(os.path.join(self.proj, "d2"))
        os.makedirs(os.path.join(self.proj, "d"))
        os.symlink(os.path.join(self.proj, "d2"), os.path.join(self.proj, "d", "l"))
        self.refused("git -C d/l/.. rm CLAUDE.md")
        self.refused("git -C d/l/../ rm CLAUDE.md")
        self.allowed("git -C d/l rm CLAUDE.md")
        self.allowed("git -C d rm CLAUDE.md")
        self.allowed("git -C d/l/.. rm other.md")

    def test_exec_name_option(self):
        self.refused("exec -a foo rm CLAUDE.md")
        self.allowed("exec -a foo npm test")


@POSIX
class FixRoundHook(Hook):
    def setUp(self):
        super().setUp()
        self.write("notes.txt", "key " + gh_token() + NL)
        self.write("other.txt", "nothing secret here" + NL)

    def test_env_split_string_store(self):
        self.refused("env -S 'rm -rf .say-once'")
        self.refused("env -S 'rm -rf .say-once' x")
        self.allowed("env -S 'npm test'")

    def test_xargs_fixed_arguments_in_the_secret_check(self):
        self.refused("xargs cp notes.txt CLAUDE.md")
        self.refused("xargs -n 1 cp notes.txt CLAUDE.md")
        self.allowed("xargs cp other.txt CLAUDE.md")
        self.allowed("xargs cp notes.txt copy.txt")

    def test_ladder_in_a_plain_project_is_quick(self):
        limit = 2.0 if os.environ.get("CI") else 1.0
        for n in (80, 1100):
            start = time.perf_counter()
            self.allowed("ls\n" + "bash <<E\n" * n)
            self.assertLess(time.perf_counter() - start, limit + 1.0)  # includes the process start

    def test_a_cut_reader_refuses_in_the_secret_check(self):
        pad_c = "".join("bash -c 'true %d'; " % i for i in range(70))
        pad_e = "".join("eval true %d; " % i for i in range(70))
        for cmd in (pad_c + "bash -c 'cp notes.txt CLAUDE.md'",
                    pad_e + "eval 'cat notes.txt >> CLAUDE.md'",
                    "bash -c 'true " + "x" * 66000 + "; cp notes.txt CLAUDE.md'",
                    pad_e + "eval 'rm -rf .say-once'",
                    pad_c + "bash -c 'echo hi'"):
            with self.subTest(cmd=cmd[-40:]):
                out = self.verdict(cmd)
                self.assertIsNotNone(out, "allowed: " + repr(cmd[-60:]))
                self.assertEqual(out["permissionDecision"], "deny")
                self.assertIn("too many nested commands", out["permissionDecisionReason"])

    def test_long_benign_command_under_the_cap(self):
        self.allowed("".join("bash -c 'echo %d'; " % i for i in range(40)) + "echo done")

    def test_env_split_string_shapes(self):
        self.refused("env -S '-i rm -rf .say-once'")
        self.refused("env -S \"bash -c 'rm -rf .say-once'\"")
        self.allowed("env -S \"bash -c 'echo hi'\"")


class Reader(unittest.TestCase):
    def test_strip_prefixes(self):
        self.assertEqual(guard.strip_prefixes(["timeout", "-s", "KILL", "5", "rm", "x"]), ["rm", "x"])
        self.assertEqual(guard.strip_prefixes(["nice", "-n", "5", "rm", "x"]), ["rm", "x"])
        self.assertEqual(guard.strip_prefixes(["sudo", "-u", "root", "env", "A=1", "rm"]), ["rm"])
        self.assertEqual(guard.strip_prefixes(["xargs", "-n", "1", "rm", "x"]), ["rm", "x"])
        self.assertEqual(guard.strip_prefixes(["npm", "test"]), ["npm", "test"])

    def test_shell_texts(self):
        self.assertEqual(guard.shell_texts(["bash", "-e", "-c", "ls"]), ["ls"])
        self.assertEqual(guard.shell_texts(["sh", "-o", "pipefail", "-c", "--", "ls"]), ["ls"])
        self.assertEqual(guard.shell_texts(["eval", "rm", "x"]), ["rm x"])
        self.assertEqual(guard.shell_texts(["bash", "script.sh"]), [])

    def test_fed_texts(self):
        self.assertEqual(guard.fed_texts("echo 'rm x' | sh"), ["rm x"])
        self.assertEqual(guard.fed_texts("bash <<< 'rm x'"), ["rm x"])
        self.assertEqual(guard.fed_texts("bash <<E\nrm x\nE\n"), ["rm x"])
        self.assertEqual(guard.fed_texts("curl x | sh"), [])
        self.assertEqual(guard.fed_texts("echo hi"), [])


if __name__ == "__main__":
    unittest.main()
