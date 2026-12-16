"""Gap 8: the tool hooks run only for the tools a module acts on, not on every call.

PreToolUse keeps Read, Glob and Grep: scope shows a path rule before a file in its folder is read
(ADR 0013). PostToolUse and PostToolUseFailure leave every read-only tool out: no module does
anything after a read. MCP tools stay in the Post hooks, because one may write a file
(backstop treats an unknown tool as a possible writer)."""

import json
import os
import re
import unittest

from support import SOLUTION


def matcher(event):
    with open(os.path.join(SOLUTION, "hooks", "hooks.json")) as f:
        (entry,) = json.load(f)["hooks"][event]
    return entry["matcher"]


def runs(event, tool):
    return re.fullmatch(matcher(event), tool) is not None


class Matchers(unittest.TestCase):
    def test_pre_tool_use(self):
        for tool in ("Bash", "Write", "Edit", "MultiEdit", "NotebookEdit", "Read", "Glob", "Grep"):
            self.assertTrue(runs("PreToolUse", tool), tool)
        for tool in ("WebFetch", "WebSearch", "TodoWrite", "Task", "mcp__x__read"):
            self.assertFalse(runs("PreToolUse", tool), tool)

    def test_post_tool_use(self):
        for event in ("PostToolUse", "PostToolUseFailure"):
            for tool in ("Bash", "Write", "Edit", "MultiEdit", "NotebookEdit",
                         "mcp__fs__write_file"):
                self.assertTrue(runs(event, tool), (event, tool))
            for tool in ("Read", "Glob", "Grep", "WebFetch", "WebSearch", "TodoWrite"):
                self.assertFalse(runs(event, tool), (event, tool))


if __name__ == "__main__":
    unittest.main()
