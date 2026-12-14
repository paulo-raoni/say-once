"""Review finding 8: the tool hooks are narrow where that is safe, and fast where they must run.

PreToolUse keeps Read, Glob and Grep, because ADR 0013 brings a path rule in before a file in its
folder is read; with no active path rule the entry returns before say-once's modules load.
PostToolUse and PostToolUseFailure run for every tool except the read-only ones the backstop already
skips, so an unknown tool that is not an MCP tool (Task, a plugin's own tool) is still followed by
the backstop's "tree" scan, as on main. Claude Code accepts the negative lookahead used for that
(checked live, 2026-12-14: a PostToolUse hook with this kind of matcher ran after Bash and not
after Read).
"""

import json
import os
import re
import subprocess
import sys
import unittest

from support import LIB, SOLUTION, UUID, ProjectCase, wrapper_argv, clean_env

from say_once import backstop, fastpath


def matcher(event):
    with open(os.path.join(SOLUTION, "hooks", "hooks.json")) as f:
        (entry,) = json.load(f)["hooks"][event]
    return entry["matcher"]


def runs(event, tool):
    # Both readings Claude Code might use: a whole-name match and a search.
    m = matcher(event)
    full, part = re.fullmatch(m, tool) is not None, re.search(m, tool) is not None
    assert full == part, (m, tool)
    return full


class Matchers(unittest.TestCase):
    def test_pre_tool_use_keeps_the_reads_adr_0013_needs(self):
        for tool in ("Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Glob", "Grep"):
            self.assertTrue(runs("PreToolUse", tool), tool)

    def test_post_tool_use_runs_for_unknown_tools(self):
        for event in ("PostToolUse", "PostToolUseFailure"):
            for tool in ("Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Task", "Agent",
                         "SomePluginTool", "mcp__fs__write_file", "ReadWrite", "Reader"):
                self.assertTrue(runs(event, tool), (event, tool))
            for tool in sorted(backstop.READ_ONLY_TOOLS):
                self.assertFalse(runs(event, tool), (event, tool))


class FastExit(ProjectCase):
    def payload(self, tool="Read", rel="src/a.py"):
        key = {"Read": "file_path", "Glob": "pattern", "Grep": "pattern"}[tool]
        return {"session_id": UUID, "hook_event_name": "PreToolUse", "cwd": self.proj,
                "tool_name": tool, "tool_input": {key: os.path.join(self.proj, rel)}}

    def test_no_path_rule_skips(self):
        self.write("src/a.py", "x\n")
        for tool in ("Read", "Glob", "Grep"):
            self.assertTrue(fastpath.skip_hook("PreToolUse", self.payload(tool), self.proj), tool)
        self.cli("add", "--text", "Run the tests with make test", "--quote", "q", "--by", "person")
        self.assertTrue(fastpath.skip_hook("PreToolUse", self.payload(), self.proj))

    def test_a_path_rule_or_doubt_runs_the_hook(self):
        self.cli("add", "--text", "API uses snake_case", "--quote", "q", "--by", "person",
                 "--path", "src/**")
        self.assertFalse(fastpath.skip_hook("PreToolUse", self.payload(), self.proj))
        self.write(".say-once/rules/r20261214-zzzzzz.json", "{not json")
        self.assertFalse(fastpath.skip_hook("PreToolUse", self.payload(), self.proj))

    def test_other_tools_and_events_never_skip(self):
        for event, tool in (("PreToolUse", "Bash"), ("PreToolUse", "Write"),
                            ("PostToolUse", "Read"), ("SessionStart", None)):
            payload = dict(self.payload(), tool_name=tool)
            self.assertFalse(fastpath.skip_hook(event, payload, self.proj), (event, tool))

    def test_main_is_never_imported_on_a_skipped_read(self):
        self.write("src/a.py", "x\n")
        probe = ("import runpy, sys, io, json\n"
                 "sys.path.insert(0, %r)\n" % LIB +
                 "sys.argv = ['say_once_run.py', 'hook', 'PreToolUse']\n"
                 "sys.stdin = io.StringIO(%r)\n"
                 "try:\n"
                 "    runpy.run_path(%r, run_name='__main__')\n"
                 "except SystemExit:\n"
                 "    pass\n"
                 "sys.stderr.write('MAIN=%%s' %% ('say_once.main' in sys.modules))\n"
                 % (json.dumps(self.payload()), os.path.join(LIB, "say_once_run.py")))
        env = clean_env(CLAUDE_PROJECT_DIR=self.proj, CLAUDE_PLUGIN_DATA=self.data)
        r = subprocess.run([sys.executable, "-I", "-B", "-c", probe], stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, universal_newlines=True, env=env,
                           cwd=self.proj, timeout=30)
        self.assertEqual(r.stdout, "")
        self.assertIn("MAIN=False", r.stderr)

    def test_a_path_rule_is_still_shown_through_the_wrapper(self):
        self.write("src/a.py", "x\n")
        self.cli("add", "--text", "API uses snake_case", "--quote", "q", "--by", "person",
                 "--path", "src/**")
        r = subprocess.run(wrapper_argv("hook", "PreToolUse"), input=json.dumps(self.payload()),
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE, universal_newlines=True,
                           env=clean_env(CLAUDE_PROJECT_DIR=self.proj, CLAUDE_PLUGIN_DATA=self.data),
                           cwd=self.proj, timeout=30)
        self.assertIn("API uses snake_case", r.stdout)


if __name__ == "__main__":
    unittest.main()
