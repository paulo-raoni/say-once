"""Review finding 9: captures and the CLAUDE.md write are locked, only a new rule or a dismiss settles
a capture, and `dismiss` says what it silenced. Runs with the options as shipped.

- `captured.json` and the CLAUDE.md block are each changed under a file lock (flock on POSIX,
  msvcrt on Windows), so two hooks or commands at once cannot lose a capture or a block line.
- `why`, `forget` or `strike` on another rule says nothing about what the person just stated, so the
  session's capture stays; `add` (a rule was saved) and `dismiss` settle it.
- `dismiss` lists the words it silenced, so Claude can tell the person.
"""

import json
import os
import subprocess
import time
import unittest

from support import UUID, ProjectCase, clean_env, hard_on, sync_on, wrapper_argv

from say_once import remember, state, store as store_mod

B = "223e4567-e89b-42d3-a456-426614174001"
PROMPT = "From now on use pnpm, not npm."


class Settle(ProjectCase):
    def setUp(self):
        super().setUp()
        sync_on(self)
        hard_on(self)

    def rules(self):
        return [self.read_rule(os.path.basename(p)[:-5]) for p in self.rule_files()]

    def ran(self, command, stdout=""):
        self.hook("PostToolUse", {"tool_name": "Bash", "tool_input": {"command": command},
                                  "tool_response": {"stdout": stdout}})

    def test_why_forget_strike_on_another_rule_keep_the_capture(self):
        r = self.cli("add", "--text", "Run the tests with make test", "--quote", "q", "--by",
                     "person")
        other = r.stdout.split()[1]
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        for command in ('say-once why %s "the CI uses it"' % other,
                        "say-once strike %s --command make" % other,
                        "say-once forget %s" % other):
            self.ran(command)
        self.hook("SessionEnd", {"reason": "prompt_input_exit"})
        self.hook("SessionStart", {"source": "startup", "session_id": B})
        self.assertIn(PROMPT, [r["text"] for r in self.rules()])

    def test_add_and_dismiss_settle_it(self):
        for command in ('say-once add --text "Use pnpm" --quote q --by person', "say-once dismiss"):
            with self.subTest(command=command):
                self.hook("UserPromptSubmit", {"prompt": PROMPT})
                self.ran(command)
                self.assertEqual(remember._captured(self.ctx()), [])

    def ctx(self):
        from say_once import main
        old = os.environ.get("CLAUDE_PLUGIN_DATA")
        os.environ["CLAUDE_PLUGIN_DATA"] = self.data
        os.environ["CLAUDE_PROJECT_DIR"] = self.proj
        try:
            return main.build_ctx(True, {"session_id": UUID})
        finally:
            os.environ.pop("CLAUDE_PROJECT_DIR")
            if old is None:
                os.environ.pop("CLAUDE_PLUGIN_DATA")
            else:
                os.environ["CLAUDE_PLUGIN_DATA"] = old

    @unittest.skipIf(os.name == "nt", "the command reads the hook's data folder only on POSIX")
    def test_dismiss_names_what_it_silenced(self):
        self.hook("UserPromptSubmit", {"prompt": PROMPT})
        (digest,) = [n for n in os.listdir(self.data) if n != "pycache"]
        r = self.cli("dismiss", SAY_ONCE_DATA=os.path.join(self.data, digest),
                     CLAUDE_CODE_SESSION_ID=UUID)
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(PROMPT, r.stdout)
        self.assertIn("tell the person", r.stdout.lower())

    def test_dismiss_without_the_data_folder_still_says_what_it_does(self):
        r = self.cli("dismiss")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("not saved as a rule", r.stdout)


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

    def test_capture_waits_for_the_lock(self):
        self.hook("UserPromptSubmit", {"prompt": "From now on use tabs."})
        (digest,) = [n for n in os.listdir(self.data) if n != "pycache"]
        lock = os.path.join(self.data, digest, remember.CAPTURE_LOCK)
        payload = json.dumps({"session_id": B, "hook_event_name": "UserPromptSubmit",
                              "cwd": self.proj, "prompt": PROMPT})
        early, code = self.held_while(lock, wrapper_argv("hook", "UserPromptSubmit"), payload,
                                      clean_env(CLAUDE_PROJECT_DIR=self.proj,
                                                CLAUDE_PLUGIN_DATA=self.data))
        self.assertFalse(early, "the capture did not wait for the lock")
        with open(os.path.join(self.data, digest, remember.CAPTURE_FILE)) as f:
            texts = [i["text"] for i in json.load(f)["items"]]
        self.assertEqual(sorted(texts), sorted(["From now on use tabs.", PROMPT]))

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
