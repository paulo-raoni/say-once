"""Shared helpers for the end-to-end scenarios (S1-S6). Python 3.9 compatible.

Each scenario mixes in `E2EScenario`. It makes the sample, runs `claude -p` with try-plugin's
flags, reads transcripts, and cleans up. Other agents run `claude -p` at the same time, so the
cleanup deletes only three paths, each computed before anything is made:

- the scenario's own sample folder, `~/say-once-e2e-<slice>-<pid>`;
- its transcript folder, `<config>/projects/<sample path, every non-alphanumeric turned to ->`;
- its data folder, `<config>/plugins/data/say-once-inline/<first 16 hex of sha256 of the root>`,
  the root being found the way `say_once.main.project_root` finds it.

A path is deleted only if it equals the one computed in setUp, sits directly under the expected
parent, is not a symlink, and did not exist when setUp ran. The `say-once-inline` folder itself
is never deleted.
"""

import hashlib
import json
import os
import re
import shutil
import subprocess
import sys

sys.dont_write_bytecode = True

REPO = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SOLUTION = os.path.join(REPO, "solution")
MODELS = ("haiku", "sonnet", "opus")


def e2e_enabled():
    return os.environ.get("SAY_ONCE_E2E") == "1"


def model():
    """The model alias from SAY_ONCE_E2E_MODEL (default sonnet); anything else is refused."""
    alias = os.environ.get("SAY_ONCE_E2E_MODEL", "sonnet")
    if alias not in MODELS:
        raise ValueError("SAY_ONCE_E2E_MODEL must be one of %s, not %r" % (", ".join(MODELS), alias))
    return alias


def config_home():
    return os.environ.get("CLAUDE_CONFIG_DIR") or os.path.expanduser("~/.claude")


def project_root(start):
    """The root say_once.main.project_root finds: first folder holding .say-once/ or .git."""
    start = os.path.abspath(start)
    folder = start
    while True:
        if os.path.isdir(os.path.join(folder, ".say-once")):
            return folder
        if os.path.exists(os.path.join(folder, ".git")):
            return folder
        parent = os.path.dirname(folder)
        if parent == folder:
            return start
        folder = parent


def transcript_name(sample):
    return re.sub(r"[^A-Za-z0-9]", "-", sample)


def data_name(root):
    return hashlib.sha256(root.encode("utf-8", "surrogateescape")).hexdigest()[:16]


class Result(object):
    """One `claude -p` run: stdout, the parsed JSON (json format) and the resolved model ids."""

    def __init__(self, stdout, output_format):
        self.stdout = stdout
        self.json = None
        self.models = []
        if output_format == "json":
            self.json = json.loads(stdout)
            self.models = sorted((self.json.get("modelUsage") or {}).keys())
        else:
            for line in stdout.splitlines():
                try:
                    event = json.loads(line)
                except ValueError:
                    continue
                if isinstance(event, dict) and event.get("subtype") == "init" and event.get("model"):
                    self.models = [event["model"]]
                    break


class E2EScenario(object):
    """Mixin for a unittest.TestCase. Set SLICE, TOOLS, OUTPUT and TIMEOUT on the subclass."""

    SLICE = None
    TOOLS = "Bash Edit Write Read"
    OUTPUT = "json"
    TIMEOUT = 600

    def setUp(self):
        self.alias = model()
        self.home = config_home()
        base = os.path.realpath(os.path.expanduser("~"))
        self.sample = os.path.join(base, "say-once-e2e-%s-%d" % (self.SLICE, os.getpid()))
        self.transcripts = os.path.join(self.home, "projects", transcript_name(self.sample))
        self.data_root = os.path.join(self.home, "plugins", "data", "say-once-inline")
        self.data = os.path.join(self.data_root, data_name(project_root(self.sample)))
        self._owned = [(self.sample, base), (self.transcripts, os.path.join(self.home, "projects")),
                       (self.data, self.data_root)]
        for path, _ in self._owned:
            if os.path.lexists(path):
                self.fail("refusing to start, %s already exists" % path)
        self._models_logged = set()
        paths_log = os.environ.get("SAY_ONCE_E2E_PATHS_LOG")
        if paths_log:
            with open(paths_log, "a") as f:
                f.write("".join(path + "\n" for path, _ in self._owned))
        self.addCleanup(self._cleanup)
        subprocess.run([os.path.join(REPO, "scripts", "make-sample"), self.sample], check=True,
                       stdout=subprocess.DEVNULL)
        self.assertEqual(project_root(self.sample), self.sample)
        # The person's global CLAUDE.md must not reach the run (language, style): exclude it.
        os.makedirs(os.path.join(self.sample, ".claude"), exist_ok=True)
        with open(os.path.join(self.sample, ".claude", "settings.local.json"), "w") as f:
            json.dump({"claudeMdExcludes": [os.path.join(self.home, "CLAUDE.md")]}, f)
        with open(os.path.join(self.sample, ".git", "info", "exclude"), "a") as f:
            f.write(".claude/settings.local.json\n")

    def _cleanup(self):
        for path, parent in self._owned:
            if os.path.dirname(path) != parent or not os.path.basename(path) \
                    or os.path.basename(path) == "say-once-inline" or os.path.islink(path):
                continue
            if os.path.isdir(path):
                shutil.rmtree(path)
        for path, _ in self._owned:
            self.assertFalse(os.path.lexists(path), "left behind: %s" % path)

    def claude(self, prompt, tools=None):
        """Run `claude -p` in the sample with try-plugin's flags; returns a Result."""
        env = {k: v for k, v in os.environ.items()
               if k not in ("CLAUDECODE", "CLAUDE_CODE_SESSION_ID", "CLAUDE_CODE_PLUGIN_DIRS")}
        env.update(CLAUDE_CODE_DISABLE_AUTO_MEMORY="1", ENABLE_CLAUDEAI_MCP_SERVERS="false",
                   PYTHONDONTWRITEBYTECODE="1")
        cmd = ["claude", "-p", "--setting-sources", "project,local", "--plugin-dir", SOLUTION,
               "--model", self.alias, "--allowedTools", tools or self.TOOLS,
               "--output-format", self.OUTPUT]
        if self.OUTPUT == "stream-json":
            cmd += ["--verbose", "--include-hook-events"]
        cmd += ["--", prompt]
        r = subprocess.run(cmd, cwd=self.sample, env=env, stdin=subprocess.DEVNULL,
                           stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                           universal_newlines=True, timeout=self.TIMEOUT)
        self.assertEqual(r.returncode, 0, r.stderr[-500:])
        result = Result(r.stdout, self.OUTPUT)
        new = [m for m in result.models if m not in self._models_logged]
        if new or not self._models_logged:
            self._models_logged.update(new)
            sys.stderr.write("\n%s e2e: model=%s resolved=%s\n"
                             % (self.SLICE, self.alias, ",".join(result.models) or "unknown"))
        # A wrong name must fail loudly, not miss silently.
        self.assertTrue(os.path.isdir(self.transcripts), "no transcript folder at %s" % self.transcripts)
        self.assertTrue(os.path.isdir(self.data), "no data folder at %s" % self.data)
        return result

    def transcript(self, session_id):
        path = os.path.join(self.transcripts, session_id + ".jsonl")
        if not os.path.exists(path):
            return ""
        with open(path, errors="replace") as f:
            return f.read()
