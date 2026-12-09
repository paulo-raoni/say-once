"""The hooks.json commands fail open: one line that sh, bash and PowerShell all read.

sh runs the wrapper and passes its stdout and exit code through; PowerShell (what Claude Code uses
on Windows without Git Bash) skips the wrapper and exits 0 with no output, so a missing Git Bash
cannot block a tool call. Why: docs/adr/0018-hooks-polyglot-line.md.
"""

import json
import os
import shutil
import subprocess
import tempfile
import unittest

from support import SOLUTION, UUID, ProjectCase, clean_env, find_git_bash, gh_token

EVENTS = ("SessionStart", "UserPromptSubmit", "PreToolUse", "PostToolUse",
          "PostToolUseFailure", "Stop")
PLACEHOLDER = "${CLAUDE_PLUGIN_ROOT}"
HEAD = "set x `# <#` ; "
TAIL = " #> ; exit 0"
# What Claude Code 2.1.337 appends to a PowerShell command (read from its binary).
PS_SUFFIX = "; if (-not $?) { if ($LASTEXITCODE -eq 2) { exit 2 } }; if (-not $?) { exit 1 }"

# On Windows the hook line runs through Git Bash, as Claude Code starts it.
SH = shutil.which("sh") if os.name != "nt" else find_git_bash()
POWERSHELL = next((p for p in map(shutil.which, ("pwsh", "powershell", "powershell.exe")) if p), None)


def commands():
    with open(os.path.join(SOLUTION, "hooks", "hooks.json")) as f:
        hooks = json.load(f)["hooks"]
    return {event: hooks[event][0]["hooks"][0]["command"] for event in EVENTS}


def sh_part(command):
    """The text sh runs: between the PowerShell block-comment opener and closer."""
    assert command.startswith(HEAD) and command.endswith(TAIL), command
    return command[len(HEAD):-len(TAIL)]


class Guard(unittest.TestCase):
    def test_sh_part_cannot_close_the_block_comment(self):
        for event, command in commands().items():
            with self.subTest(event=event):
                inner = sh_part(command)
                self.assertTrue(inner.endswith(" hook " + event), inner)
                for bad in ("#>", "<#", "`"):
                    self.assertNotIn(bad, inner)


@unittest.skipIf(SH is None, "needs sh on PATH, or Git Bash on Windows")
class ThroughSh(ProjectCase):
    def setUp(self):
        super().setUp()
        self.plain = os.path.join(self.tmp, "plain")
        self.spaced = os.path.join(self.tmp, "plug root")
        os.symlink(SOLUTION, self.plain)
        os.symlink(SOLUTION, self.spaced)
        self.stubs = []
        for name in ("stub", "stub root"):
            root = os.path.join(self.tmp, name)
            os.makedirs(os.path.join(root, "bin"))
            path = os.path.join(root, "bin", "say-once")
            with open(path, "w") as f:
                f.write('#!/bin/sh\nprintf \'{"stub":"%s"}\' "$*"\nexit "${STUB_EXIT:-0}"\n')
            os.chmod(path, 0o755)
            self.stubs.append(root)

    def run_sh(self, argv, root, payload, **env):
        child = clean_env(CLAUDE_PROJECT_DIR=self.proj, CLAUDE_PLUGIN_DATA=self.data,
                          CLAUDE_PLUGIN_ROOT=root, **env)
        if os.name == "nt":
            # support.py sets MSYS=noglob; with it Git Bash splits the -c line without honouring
            # a backslash-quote, which Claude Code's own spawn (MSYS as it comes) does.
            child.pop("MSYS", None)
        return subprocess.run(argv, cwd=self.proj, input=json.dumps(payload),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True, timeout=30, env=child)

    def same_as_plain(self, event, root, payload, **env):
        got = self.run_sh([SH, "-c", commands()[event]], root, payload, **env)
        plain = os.path.join(root, "bin", "say-once")
        want = self.run_sh(([SH, plain.replace("\\", "/")] if os.name == "nt" else [plain]) + ["hook", event],
                           root, payload, **env)
        self.assertEqual((got.stdout, got.returncode), (want.stdout, want.returncode), got.stderr)
        return got

    def test_real_wrapper_session_start_and_deny(self):
        token = gh_token()
        self.write("CLAUDE.md", "x\n")
        deny = {"tool_name": "Write", "tool_input": {"file_path": os.path.join(self.proj, "CLAUDE.md"),
                                                      "content": "key " + token}}
        base = {"session_id": UUID, "cwd": self.proj}
        for root in (self.plain, self.spaced):
            with self.subTest(root=root, event="SessionStart"):
                got = self.same_as_plain("SessionStart", root, dict(base, source="startup"))
                self.assertEqual(got.returncode, 0)
                # a hook spells the command with the plugin's full path (CLAUDE_PLUGIN_ROOT)
                # the JSON text of the path: its separator, its backslashes and the closing quote escaped
                self.assertIn(json.dumps(os.sep + os.path.join("bin", "say-once") + '" add')[1:-1], got.stdout)
            with self.subTest(root=root, event="PreToolUse"):
                got = self.same_as_plain("PreToolUse", root, dict(base, **deny))
                self.assertEqual(got.returncode, 0)
                out = json.loads(got.stdout)["hookSpecificOutput"]
                self.assertEqual(out["permissionDecision"], "deny")
                self.assertNotIn(token, got.stdout)

    def test_exit_codes_and_output_pass_through(self):
        for root in self.stubs:
            for event in EVENTS:
                for code in ("0", "1", "2"):
                    with self.subTest(root=root, event=event, code=code):
                        got = self.same_as_plain(event, root, {"hook_event_name": event}, STUB_EXIT=code)
                        self.assertEqual(got.returncode, int(code))
                        self.assertEqual(got.stdout, '{"stub":"hook %s"}' % event)


@unittest.skipIf(POWERSHELL is None, "needs pwsh, powershell or powershell.exe on PATH")
class ThroughPowerShell(unittest.TestCase):
    """PowerShell as Claude Code 2.1.337 spawns it, with the placeholder as ${env:...}."""

    def test_exits_zero_with_no_output(self):
        root = tempfile.mkdtemp(prefix="say-once ps ")
        self.addCleanup(shutil.rmtree, root, True)
        for event, command in commands().items():
            script = command.replace(PLACEHOLDER, "${env:CLAUDE_PLUGIN_ROOT}") + " " + PS_SUFFIX
            with self.subTest(event=event):
                r = subprocess.run(
                    [POWERSHELL, "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                     "-Command", script],
                    stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                    universal_newlines=True, timeout=60, cwd=root,
                    env=dict(os.environ, CLAUDE_PLUGIN_ROOT=root))
                self.assertEqual((r.returncode, r.stdout, r.stderr), (0, "", ""))


if __name__ == "__main__":
    unittest.main()
