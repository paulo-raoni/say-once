"""S8 lane perf: a hook walks the project only when it needs to.

Every count test runs the way Claude Code runs a hook: through main.dispatch, with
CLAUDE_PLUGIN_DATA set, in a project with no instruction file and a prompt that fires no cue.
The walks are counted by wrapping secrets._read_env_values (the .env walk) and
backstop._walk_project (the instruction-file walk), not timed.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest
from unittest import mock

import support
from support import BIN, UUID, clean_env

from say_once import backstop, main, scope, secrets

# A value with no secret shape of its own: only the .env file makes it a secret.
VALUE = "plain-" + "words-" + "from-env-file"


class PerfCase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp(prefix="say-once-perf-")
        self.proj = os.path.join(self.tmp, "proj")
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(os.path.join(self.proj, "src"))
        os.makedirs(self.data)
        if not support.NO_GIT:
            os.makedirs(os.path.join(self.proj, ".git"))
        self.write("src/a.ts", "x\n")
        env = {k: v for k, v in os.environ.items() if not k.startswith("CLAUDE")}
        env.update(CLAUDE_PROJECT_DIR=self.proj, CLAUDE_PLUGIN_DATA=self.data,
                   CLAUDE_CONFIG_DIR=os.path.join(self.tmp, "cfg"), HOME=self.tmp)
        self.env = mock.patch.dict(os.environ, env, clear=True)
        self.env.start()

    def tearDown(self):
        self.env.stop()
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        path = os.path.join(self.proj, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def walks(self, event, payload):
        """(output text, .env walks, project walks) of one dispatch."""
        payload = dict(payload, session_id=UUID, hook_event_name=event, cwd=self.proj)
        with mock.patch.object(secrets, "_read_env_values",
                               wraps=secrets._read_env_values) as env, \
                mock.patch.object(backstop, "_walk_project",
                                  wraps=backstop._walk_project) as tree:
            out = main.dispatch(event, json.dumps(payload))
        return out, env.call_count, tree.call_count

    def pre(self, tool, tool_input):
        return self.walks("PreToolUse", {"tool_name": tool, "tool_input": tool_input})

    def post(self, event, command):
        return self.walks(event, {"tool_name": "Bash", "tool_input": {"command": command},
                                  "tool_response": {"stdout": "", "stderr": "",
                                                    "interrupted": False},
                                  "error": "Exit code 1\nx"})

    def add_rule(self, text, *extra):
        r = subprocess.run(support.wrapper_argv("add", "--text", text, "--why", "it breaks the build",
                                            "--quote", "keep to it", "--by", "person", *extra),
                           cwd=self.proj, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, env=clean_env(SAY_ONCE_PROJECT=self.proj))
        self.assertEqual(r.returncode, 0, r.stderr)

    def baseline(self):
        self.walks("SessionStart", {"source": "startup"})


class NoEnvWalk(PerfCase):
    """With no rule to show and no store to read, no hook reads the .env files."""

    def setUp(self):
        super().setUp()
        self.write(".env", "API_TOKEN=%s\n" % VALUE)
        self.target = os.path.join(self.proj, "src", "a.ts")

    def test_pre_tool_use_read_edit_bash_with_no_rules(self):
        for tool, tool_input in (
                ("Read", {"file_path": self.target}),
                ("Edit", {"file_path": self.target, "old_string": "a", "new_string": "b"}),
                ("Bash", {"command": "npm run build"})):
            _, env, _ = self.pre(tool, tool_input)
            self.assertEqual(env, 0, tool)

    def test_user_prompt_submit_with_no_store(self):
        _, env, _ = self.walks("UserPromptSubmit", {"prompt": "Fix the parser bug"})
        self.assertEqual(env, 0)

    def test_pre_tool_use_with_a_rule_that_does_not_match(self):
        self.add_rule("Keep docs tidy", "--path", "docs/**")
        _, env, _ = self.pre("Read", {"file_path": self.target})
        self.assertEqual(env, 0)


class ScrubStillHappens(PerfCase):
    def test_a_rule_text_holding_an_env_value_is_scrubbed(self):
        # The rule is saved first; the .env file gets the value after, so the save did not scrub it.
        self.add_rule("Do not edit src while %s is the key" % VALUE, "--path", "src/**")
        self.write(".env", "API_TOKEN=%s\n" % VALUE)
        out, env, _ = self.pre("Read", {"file_path": os.path.join(self.proj, "src", "a.ts")})
        self.assertEqual(env, 1)
        self.assertIn("[secret]", out)
        self.assertNotIn(VALUE, out)

    def test_the_field_scrubber_reads_the_values_on_first_use_only(self):
        self.write(".env", "API_TOKEN=%s\n" % VALUE)
        with mock.patch.object(secrets, "_read_env_values",
                               wraps=secrets._read_env_values) as env:
            scrub = scope.field_scrubber(main.build_ctx(True, {"session_id": UUID}))
            self.assertEqual(env.call_count, 0)
            self.assertNotIn(VALUE, scrub("the key is %s" % VALUE))
            scrub("again")
            self.assertEqual(env.call_count, 1)

    def test_a_non_rule_answer_is_scrubbed_with_zero_rules(self):
        # The guard refuses a command that writes the value into CLAUDE.md: no rule is involved.
        self.write(".env", "API_TOKEN=%s\n" % VALUE)
        self.write("CLAUDE.md", "# P\n")
        out, _, _ = self.pre("Bash", {"command": "echo 'the key is %s' >> CLAUDE.md" % VALUE})
        self.assertIn("deny", out)
        self.assertNotIn(VALUE, out)


class NoBuildEnv(PerfCase):
    def test_an_env_file_under_build_is_not_read(self):
        self.write("build/.env", "API_TOKEN=%s\n" % VALUE)
        self.assertEqual(secrets._read_env_values(self.proj), [])
        self.write("config/.env", "API_TOKEN=%s\n" % VALUE)
        self.assertEqual(secrets._read_env_values(self.proj), [VALUE])

    def test_an_env_file_under_build_is_not_stamped(self):
        self.write("build/.env", "API_TOKEN=x\n")
        found = backstop.Found()
        backstop._walk_project(self.proj, found)
        self.assertEqual(found.env, [])

    def test_both_walks_share_one_set_and_one_cap(self):
        self.assertIs(backstop.SKIP_DIRS, secrets.SKIP_DIRS)
        self.assertEqual(backstop.MAX_FOLDERS, secrets.MAX_FOLDERS)
        for name in ("build", "dist", "target"):
            self.assertIn(name, secrets.SKIP_DIRS)

    def test_an_env_file_past_the_folder_cap_is_not_read(self):
        for i in range(4):
            os.makedirs(os.path.join(self.proj, "d%d" % i))
        self.write("d3/.env", "API_TOKEN=%s\n" % VALUE)
        with mock.patch.object(secrets, "MAX_FOLDERS", 3):
            self.assertEqual(secrets._read_env_values(self.proj), [])
        self.assertEqual(secrets._read_env_values(self.proj), [VALUE])


READ_ONLY = ["ls -la", "ls src", "cat a | wc -l", "ls 2>/dev/null", "find . -name x", "echo hi",
             "echo 'a*b $x'", "stat --printf=%s f", "wc -l a b", "pwd", "head -n 3 a", "tail -n 3 a"]
WRITES = ["npm test", "make", "./run.sh", "git checkout -- CLAUDE.md",
          "sed -i s/a/b/ CLAUDE.md", "rm x", "echo $(touch CLAUDE.md)", "echo x > CLAUDE.md",
          "cp a CLAUDE.md", "ln -s a b", "mv a b", "python3 -c 'print(1)'", "bash -c 'ls'",
          "tee x", "git diff --output=CLAUDE.md", "find . -fprint CLAUDE.md",
          "sort -o CLAUDE.md x"]
ATTACKS = ["grep x f > out", "ls >> out", "git status; echo k > f", "git status && cp a b",
           "cat f | tee out", "ls $(touch f)", "cat <<EOF > f\nbody\nEOF", "find . -delete",
           "find . -exec rm {} +", "ls >& f", "sed -n 'w f' x", "git branch -D x",
           "git -c alias.status=!x status", "cat a | xargs rm", "FOO=1 ls", "ls `touch f`",
           "git status\ntouch f", "rg --pre sh x", "echo x >| f",
           "sort --o=CLAUDE.md x", "sort --outp=CLAUDE.md x", "sort --comp=PROG x",
           "sed s/a/b/ CLAUDE.md --in-pl", "sed s/a/b/ CLAUDE.md --i", "ls >&1/../CLAUDE.md",
           "file --comp x", "file -C x",
           # rg, git and grep are off the list: each can run a program through a option, the
           # repository's own config, or (grep may be ugrep) --filter, --pager or --index
           "rg --pre ./x pattern", "rg --pre=./x pattern", "rg --pre-glob '*' --pre ./x p",
           "rg --pr=./x p", "rg pattern", "git status", "git diff", "git log -p", "git branch",
           "git log --oneline -5", "git show", "grep -rn x src", "grep --filter='*:./x' p f",
           "grep --index -r p .", "grep --pager=./x p f",
           "printf -v x 'a[\\x24\\x28touch CLAUDE.md\\x29]'; printf -v 'y[x]' %s 1",
           "printf -v PATH %s ./bin; ls", "printf -vPATH %s ./bin", "printf '%s' a",
           "find . -name CLAUDE.md -rm",
           # an argument the shell rewrites can become any option
           "find . -fpr*", "ls $X", "find . $X", "ls ~", "ls \"$X\"", "ls a?", "ls [a]*"]


class BackstopWalk(PerfCase):
    def test_read_only_commands_do_not_walk(self):
        for event in ("PostToolUse", "PostToolUseFailure"):
            for command in READ_ONLY:
                _, _, tree = self.post(event, command)
                self.assertEqual(tree, 0, "%s: %s" % (event, command))

    def test_commands_that_can_write_walk_once(self):
        for event in ("PostToolUse", "PostToolUseFailure"):
            for command in WRITES + ATTACKS:
                _, _, tree = self.post(event, command)
                self.assertEqual(tree, 1, "%s: %s" % (event, command))

    def test_other_tools_keep_walking(self):
        for tool in ("Agent", "Skill", "mcp__x__y"):
            _, _, tree = self.walks("PostToolUse", {"tool_name": tool, "tool_input": {},
                                                    "tool_response": {}})
            self.assertEqual(tree, 1, tool)


class StopCatchesIt(PerfCase):
    def test_a_strong_hit_written_by_a_skipped_command_is_blocked_at_stop(self):
        self.write(".env", "API_TOKEN=%s\n" % VALUE)
        self.baseline()
        # The command is on the read-only list, so the walk is skipped; the file is written anyway
        # (as if the list misjudged), and Stop is the backstop of record.
        self.write("CLAUDE.md", "# P\n\nthe key is %s\n" % VALUE)
        out, _, tree = self.post("PostToolUse", "ls -la")
        self.assertEqual((out, tree), ("", 0))
        out, _, tree = self.walks("Stop", {"stop_hook_active": False})
        self.assertEqual(tree, 1)
        self.assertEqual(json.loads(out)["decision"], "block")


if __name__ == "__main__":
    unittest.main()
