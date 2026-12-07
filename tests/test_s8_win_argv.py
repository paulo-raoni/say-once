"""The argv the tests use to start bin/say-once (S8 W3): [BIN, ...] on POSIX, Git Bash on Windows.

Pure functions with the platform injected, so Linux and macOS check what Windows will build."""

import ntpath
import unittest

import support
from support import NoGitBash, build_wrapper_argv, find_git_bash

WRAP = "C:\\Users\\First Last\\repo\\solution\\bin\\say-once"
BASH = "C:\\Program Files\\Git\\bin\\bash.exe"
ENV = {"SystemRoot": "C:\\Windows", "ProgramFiles": "C:\\Program Files"}


def files(*present):
    return lambda p: ntpath.normcase(p) in {ntpath.normcase(x) for x in present}


class Argv(unittest.TestCase):
    def test_posix_is_the_wrapper_and_its_arguments(self):
        self.assertEqual(build_wrapper_argv("/r/bin/say-once", ("hook", "Stop"), "posix"),
                         ["/r/bin/say-once", "hook", "Stop"])

    def test_posix_keeps_the_shell_when_asked(self):
        self.assertEqual(build_wrapper_argv("/r/bin/say-once", ("status",), "posix", sh="/bin/sh"),
                         ["/bin/sh", "/r/bin/say-once", "status"])

    def test_posix_ignores_a_bash_it_is_given(self):
        self.assertEqual(build_wrapper_argv("/r/say-once", (), "posix", bash=BASH), ["/r/say-once"])

    def test_windows_goes_through_git_bash_with_forward_slashes(self):
        self.assertEqual(build_wrapper_argv(WRAP, ("hook", "Stop"), "nt", BASH),
                         [BASH, "C:/Users/First Last/repo/solution/bin/say-once", "hook", "Stop"])

    def test_windows_keeps_the_shell_out_of_it(self):
        # sh="/bin/sh" is a POSIX shell path; on Windows Git Bash is the shell.
        argv = build_wrapper_argv(WRAP, ("x",), "nt", BASH, sh="/bin/sh")
        self.assertEqual(argv[0], BASH)
        self.assertNotIn("/bin/sh", argv)

    def test_windows_without_git_bash_is_a_skip_outside_ci(self):
        with self.assertRaises(NoGitBash):
            build_wrapper_argv(WRAP, (), "nt", None, env={})

    def test_windows_without_git_bash_is_an_error_in_ci(self):
        for var in ("CI", "GITHUB_ACTIONS"):
            with self.assertRaises(RuntimeError) as c:
                build_wrapper_argv(WRAP, (), "nt", None, env={var: "true"})
            self.assertNotIsInstance(c.exception, NoGitBash)

    def test_the_helper_here_matches_the_host(self):
        argv = support.wrapper_argv("status")
        self.assertEqual(argv[-1], "status")
        self.assertEqual(argv[-2].replace("\\", "/"), support.BIN.replace("\\", "/"))


class FindGitBash(unittest.TestCase):
    def test_the_variable_wins_when_it_names_a_file(self):
        env = dict(ENV, CLAUDE_CODE_GIT_BASH_PATH="D:\\Tools\\bash.exe")
        got = find_git_bash(env, which=lambda n: "C:\\Program Files\\Git\\cmd\\git.exe",
                            isfile=files("D:\\Tools\\bash.exe", BASH))
        self.assertEqual(got, "D:\\Tools\\bash.exe")

    def test_a_variable_that_names_nothing_is_ignored(self):
        env = dict(ENV, CLAUDE_CODE_GIT_BASH_PATH="D:\\gone\\bash.exe")
        self.assertEqual(find_git_bash(env, which=lambda n: None, isfile=files(BASH)), BASH)

    def test_git_on_path_leads_to_its_bash(self):
        for git in ("C:\\Apps\\Git\\cmd\\git.exe", "C:\\Apps\\Git\\bin\\git.exe",
                    "C:\\Apps\\Git\\mingw64\\bin\\git.exe"):
            got = find_git_bash(ENV, which=lambda n, g=git: g,
                                isfile=files("C:\\Apps\\Git\\bin\\bash.exe", BASH))
            self.assertEqual(got, "C:\\Apps\\Git\\bin\\bash.exe", git)

    def test_the_program_files_install_is_the_last_stop(self):
        self.assertEqual(find_git_bash(ENV, which=lambda n: None, isfile=files(BASH)), BASH)

    def test_wsl_launcher_is_never_chosen(self):
        wsl = "C:\\Windows\\System32\\bash.exe"
        env = dict(ENV, CLAUDE_CODE_GIT_BASH_PATH=wsl)
        self.assertIsNone(find_git_bash(env, which=lambda n: None, isfile=files(wsl)))
        self.assertIsNone(find_git_bash(ENV, which=lambda n: "C:\\Windows\\System32\\git.exe",
                                        isfile=files(wsl)))

    def test_a_git_or_program_files_under_the_system_folder_is_never_chosen(self):
        under = "C:\\Windows\\Git\\bin\\bash.exe"
        # git on PATH, with its bash.exe inside %SystemRoot%
        self.assertIsNone(find_git_bash(ENV, which=lambda n: "C:\\Windows\\Git\\cmd\\git.exe",
                                        isfile=files(under)))
        # %ProgramFiles% pointing inside %SystemRoot%
        env = dict(ENV, ProgramFiles="C:\\Windows\\Program Files")
        self.assertIsNone(find_git_bash(env, which=lambda n: None,
                                        isfile=files("C:\\Windows\\Program Files\\Git\\bin\\bash.exe")))

    def test_nothing_found_gives_none(self):
        self.assertIsNone(find_git_bash(ENV, which=lambda n: None, isfile=files()))


if __name__ == "__main__":
    unittest.main()
