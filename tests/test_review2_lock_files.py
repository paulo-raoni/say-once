"""Second review: the CLAUDE.md lock files piled up in the system temp folder.

Each project root had its own `claude-md-<digest>.lock` in `say-once-<uid>/`, never removed, so
every project (and every test run) left one file behind. One lock file is now reused for every
project. Runs with the options as shipped.
"""

import os
import shutil
import subprocess
import tempfile
import unittest

from support import clean_env, wrapper_argv

from say_once import store as store_mod


class LockFiles(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-locks-")
        self.addCleanup(shutil.rmtree, self.tmp, True)

    def add_in(self, name):
        proj = os.path.join(self.tmp, name)
        os.makedirs(os.path.join(proj, ".git"))
        r = subprocess.run(wrapper_argv("add", "--text", "Use pnpm for installs", "--why", "w",
                                        "--quote", "q", "--by", "person"),
                           cwd=proj, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True,
                           env=clean_env(SAY_ONCE_PROJECT=proj, TMPDIR=os.path.join(self.tmp, "t")))
        self.assertEqual(r.returncode, 0, r.stderr)
        with open(os.path.join(proj, "CLAUDE.md"), encoding="utf-8") as f:
            self.assertIn("Use pnpm for installs", f.read())

    @unittest.skipIf(os.name == "nt", "the lock folder is the user's own on Windows")
    def test_projects_share_one_lock_file(self):
        os.makedirs(os.path.join(self.tmp, "t"), mode=0o700)
        for name in ("a", "b", "c"):
            self.add_in(name)
        folder = os.path.join(self.tmp, "t", "say-once-%d" % os.getuid())
        self.assertEqual(os.listdir(folder), ["claude-md.lock"])

    def test_the_lock_path_does_not_depend_on_the_project(self):
        self.assertEqual(store_mod.claude_md_lock("/a"), store_mod.claude_md_lock("/b"))


if __name__ == "__main__":
    unittest.main()
