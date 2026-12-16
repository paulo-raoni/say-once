"""Review finding 9: the CLAUDE.md write is locked. Runs with the options as shipped.

The CLAUDE.md block is changed under a file lock (flock on POSIX, msvcrt on Windows), so two hooks or
commands at once cannot lose a block line. The capture lock and the `dismiss` tests that stood here
went with auto-capture (ADR 0026).
"""

import os
import subprocess
import time
import unittest

from support import ProjectCase, clean_env, hard_on, sync_on, wrapper_argv

from say_once import state, store as store_mod


class Locks(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def held_while(self, lock_path, argv, stdin=None, env=None):
        """Run argv while the lock is held: (finished before release, finished after)."""
        with state.lock_file(lock_path):
            proc = subprocess.Popen(argv, cwd=self.proj, stdin=subprocess.PIPE,
                                    stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                    universal_newlines=True, env=env)
            if stdin is not None:
                proc.stdin.write(stdin)
            proc.stdin.close()
            time.sleep(1.5)
            early = proc.poll() is not None
        proc.wait(timeout=60)
        proc.stdout.close()
        proc.stderr.close()
        return early, proc.returncode

    def test_claude_md_write_waits_for_the_lock(self):
        early, code = self.held_while(
            store_mod.claude_md_lock(self.proj),
            wrapper_argv("add", "--text", "Use pnpm for installs", "--quote", "q", "--by",
                         "person"),
            env=clean_env(SAY_ONCE_PROJECT=self.proj))
        self.assertFalse(early, "the CLAUDE.md write did not wait for the lock")
        self.assertEqual(code, 0)
        with open(os.path.join(self.proj, "CLAUDE.md"), encoding="utf-8") as f:
            self.assertIn("Use pnpm for installs", f.read())


if __name__ == "__main__":
    unittest.main()
