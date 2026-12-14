"""Shared helpers for the say-once tests.

Every secret-shaped value is built at runtime by concatenation, so this repo holds no secret shape.
"""

import json
import ntpath
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

sys.dont_write_bytecode = True

# Git Bash is started by Python, not by another Git Bash, so its own start-up expands a `*` in an
# argument against the current folder (`--path web/**` arrives as `web/page.html`). Claude Code
# gives a hook one command string, which this does not touch; the tests give an argument list.
if os.name == "nt":
    os.environ.setdefault("MSYS", "noglob")

REPO = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SOLUTION = os.path.join(REPO, "solution")
LIB = os.path.join(SOLUTION, "lib")
BIN = os.path.join(SOLUTION, "bin", "say-once")
if LIB not in sys.path:
    sys.path.insert(0, LIB)

class NoGitBash(Exception):
    """Windows, and no Git Bash to start the wrapper with."""


def find_git_bash(env=None, which=shutil.which, isfile=os.path.isfile):
    """Git Bash's bash.exe on Windows, or None. Modeled on the documented variable and on Git for
    Windows' layout, not claimed to be Claude Code's own lookup (its docs name only the variable).
    Order: CLAUDE_CODE_GIT_BASH_PATH when it names an existing file; the `git` on PATH
    (<Git>\\cmd\\git.exe, <Git>\\bin\\git.exe or <Git>\\mingw64\\bin\\git.exe) to <Git>\\bin\\bash.exe;
    %ProgramFiles%\\Git\\bin\\bash.exe. Never `which("bash")`, which finds WSL's launcher in
    System32 first, and never anything under %SystemRoot%. Windows path rules, whatever the host."""
    env = os.environ if env is None else env
    sysroot = ntpath.normcase(ntpath.normpath(env.get("SystemRoot") or env.get("windir")
                                              or "C:\\Windows"))

    def usable(path):
        norm = ntpath.normcase(ntpath.normpath(path))
        return not (norm == sysroot or norm.startswith(sysroot + "\\")) and isfile(path)

    named = env.get("CLAUDE_CODE_GIT_BASH_PATH")
    if named and usable(named):
        return named
    git = which("git")
    if git:
        folder = ntpath.dirname(ntpath.normpath(git))
        if ntpath.basename(folder).lower() == "bin" \
                and ntpath.basename(ntpath.dirname(folder)).lower() == "mingw64":
            folder = ntpath.dirname(ntpath.dirname(folder))
        elif ntpath.basename(folder).lower() in ("bin", "cmd"):
            folder = ntpath.dirname(folder)
        else:
            folder = None
        if folder:
            candidate = ntpath.join(folder, "bin", "bash.exe")
            if usable(candidate):
                return candidate
    for var in ("ProgramFiles", "ProgramW6432"):
        if env.get(var):
            candidate = ntpath.join(env[var], "Git", "bin", "bash.exe")
            if usable(candidate):
                return candidate
    return None


def build_wrapper_argv(wrapper, args, os_name, bash=None, sh=None, env=None):
    """The argv that starts the wrapper. POSIX: [sh,] wrapper, args, as the tests always did.
    Windows (os_name "nt"): [bash.exe, wrapper with forward slashes, args], as Claude Code's hook
    line runs through Git Bash. Backslashes would make the wrapper lose its own folder."""
    if os_name != "nt":
        return ([sh] if sh else []) + [wrapper] + list(args)
    if not bash:
        env = os.environ if env is None else env
        message = "Git Bash was not found (set CLAUDE_CODE_GIT_BASH_PATH, or install Git for Windows)"
        if env.get("CI") or env.get("GITHUB_ACTIONS"):
            raise RuntimeError(message + ": an error in CI, not a skip")
        raise NoGitBash(message)
    return [bash, wrapper.replace("\\", "/")] + list(args)


_BASH = []


def _git_bash():
    """bash.exe, looked up once per process; the test skips without it, unless CI is set (error)."""
    if not _BASH:
        _BASH.append(find_git_bash())
    try:
        return build_wrapper_argv("", (), "nt", _BASH[0])[0]
    except NoGitBash as e:
        raise unittest.SkipTest(str(e))


def wrapper_argv(*args, sh=None, wrapper=BIN):
    """Argv for one direct start of the wrapper; `sh="/bin/sh"` keeps that shell on POSIX."""
    return build_wrapper_argv(wrapper, args, os.name, _git_bash() if os.name == "nt" else None, sh)


def command_argv(line):
    """Argv that runs a command line by name, as a hook line does: the words themselves on POSIX;
    on Windows `bash.exe -c "<line>"` through Git Bash."""
    return line.split() if os.name != "nt" else [_git_bash(), "-c", line]


def fake_tool(folder, name, target=None):
    """Put the tool `name` in `folder`, for a PATH that holds only that folder: a symlink to the
    real one on POSIX; on Windows, where symlinks need a privilege and a copied .exe needs its dll,
    a small sh script that execs the MSYS tool (or `target`, a native program) through Git Bash."""
    path = os.path.join(folder, name)
    if os.name != "nt":
        os.symlink(target or shutil.which(name), path)
        return path
    with open(path, "w", newline="\n") as f:
        f.write('#!/bin/sh\nexec "%s" "$@"\n' % (target.replace("\\", "/") if target
                                                  else "/usr/bin/" + name))
    return path


def scrubbed(text, max_len=None):
    """`text` as the plugin prints it: through its own scrubber (secrets.scrub, the call behind
    remember.say and backstop._shown). A random-looking temp folder name, as macOS's
    /var/folders/xx/<32 characters>/T, is redacted there, so expected paths pass through it too."""
    from say_once import secrets
    return secrets.scrub(text, [], max_len=max_len)[0]


UUID = "123e4567-e89b-42d3-a456-426614174000"

# Gap 4 (ADR 0020): say-once now writes its block into CLAUDE.md itself. The tests written before
# that check the mode where Claude applies the block, which the person keeps with
# SAY_ONCE_CLAUDE_MD=off, so that mode is the default here. The tests of the write turn it on
# (sync_on below). SAY_ONCE_TEST_CLAUDE_MD=on runs every test with the write on.
os.environ["SAY_ONCE_CLAUDE_MD"] = os.environ.get("SAY_ONCE_TEST_CLAUDE_MD", "off")


# Gap 6 (ADR 0022): a rule worded as never/always/forbidden blocks its first break. The tests written
# before that check the two-strike flow (ADR 0010) with such rules, which the person keeps with
# SAY_ONCE_HARD_RULES=off, so that is the default here; the tests of the new rule turn it on
# (hard_on below). SAY_ONCE_TEST_HARD_RULES=on runs every test with it on.
os.environ["SAY_ONCE_HARD_RULES"] = os.environ.get("SAY_ONCE_TEST_HARD_RULES", "off")


def hard_on(case):
    """Turn first-break blocks on for one test."""
    old = os.environ.get("SAY_ONCE_HARD_RULES")
    os.environ["SAY_ONCE_HARD_RULES"] = "on"
    case.addCleanup(os.environ.__setitem__, "SAY_ONCE_HARD_RULES", old if old is not None else "off")


def sync_on(case):
    """Turn the CLAUDE.md write on for one test (ProjectCase.setUp or a test method)."""
    old = os.environ.get("SAY_ONCE_CLAUDE_MD")
    os.environ["SAY_ONCE_CLAUDE_MD"] = "on"
    case.addCleanup(os.environ.__setitem__, "SAY_ONCE_CLAUDE_MD", old if old is not None else "off")

# SAY_ONCE_TEST_NO_GIT=1: every test project is a bare folder, no .git and no CLAUDE.md.
NO_GIT = os.environ.get("SAY_ONCE_TEST_NO_GIT") == "1"
# The git binary itself can be missing too (the python:3.9-slim image has none).
HAS_GIT = shutil.which("git") is not None


def needs_git(test):
    """Skip a test that needs a real git repository (no-git mode, or no git binary)."""
    return unittest.skipIf(NO_GIT or not HAS_GIT, "needs a git repository")(test)


def tokens():
    """(name, value, needle): needle is the part that must never appear anywhere."""
    pem = ("-----BEGIN " + "RSA PRIVATE KEY-----\n" + "MIIEow" + "Base64Body" * 3
           + "\n-----END RSA " + "PRIVATE KEY-----")
    out = [
        ("sk-ant", "sk" + "-ant-" + "api03" + "Xy9" * 10, None),
        ("sk", "s" + "k-" + "Qw8" * 10, None),
        ("github_pat", "github" + "_pat_" + "11AB" + "cD3_" * 8, None),
        ("npm", "np" + "m_" + "Zx4" * 12, None),
        ("akia", "AK" + "IA" + "QWERTYUIOP123456", None),
        ("slack", "xo" + "xb-" + "12345-67890-" + "abcDEF", None),
        ("pem", pem, "Base64Body"),
        ("url", "postgres://" + "admin:" + "S3cr3tPw" + "@db.example/app", "S3cr3tPw"),
        ("bearer", "Bea" + "rer " + "eyJhbGciOi" + "Jq8" * 6, "eyJhbGciOiJq8"),
    ]
    for prefix in ("ghp", "gho", "ghs", "ghu", "ghr"):
        out.append((prefix, prefix + "_" + "A1b2" * 9, None))
    return [(name, value, needle or value) for name, value, needle in out]


def gh_token():
    return "gh" + "p_" + "A1b2" * 9


def state_names(data):
    """What say-once keeps in its data folder, without the bytecode cache (pycache/) it also holds."""
    return sorted(n for n in os.listdir(data) if n != "pycache") if os.path.isdir(data) else []


def walk_state(top):
    """os.walk over a data folder that does not enter the bytecode cache (binary, not state)."""
    for dirpath, dirnames, names in os.walk(top):
        if dirpath == top:
            dirnames[:] = [d for d in dirnames if d != "pycache"]
        yield dirpath, dirnames, names


def clean_env(**extra):
    env = {k: v for k, v in os.environ.items()
           if not k.startswith("CLAUDE") and k not in ("SAY_ONCE_PROJECT",)}
    env["GIT_CONFIG_NOSYSTEM"] = "1"
    env["GIT_CONFIG_GLOBAL"] = os.devnull
    env.update(extra)
    return env


class ProjectCase(unittest.TestCase):
    """A fresh project folder (with .git) and a data dir per test."""

    git = False

    def setUp(self):
        # An outer CLAUDE_PROJECT_DIR is read before SAY_ONCE_PROJECT: a test run inside a Claude
        # Code session would write its rules into that folder. Cleared for the test, on any system.
        outer = os.environ.pop("CLAUDE_PROJECT_DIR", None)
        if outer is not None:
            self.addCleanup(os.environ.__setitem__, "CLAUDE_PROJECT_DIR", outer)
        self.tmp = tempfile.mkdtemp(prefix="say-once-test-")
        # Bound now, so a setUp entered again in one test still cleans every folder it made.
        self.addCleanup(shutil.rmtree, self.tmp, True)
        self.proj = os.path.join(self.tmp, "proj")
        self.data = os.path.join(self.tmp, "data")
        os.makedirs(self.proj)
        if NO_GIT:
            pass
        elif self.git and HAS_GIT:
            subprocess.run(["git", "init", "-q", self.proj], check=True, env=clean_env())
        else:
            os.makedirs(os.path.join(self.proj, ".git"))

    def tearDown(self):
        shutil.rmtree(self.tmp, ignore_errors=True)

    def write(self, rel, text):
        path = os.path.join(self.proj, rel)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(text)
        return path

    def cli(self, *args, **env):
        return subprocess.run(wrapper_argv(*args), cwd=self.proj, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=clean_env(SAY_ONCE_PROJECT=self.proj, **env), timeout=30)

    def hook(self, event, payload, **env):
        payload = dict(payload)
        payload.setdefault("session_id", UUID)
        payload.setdefault("hook_event_name", event)
        payload.setdefault("cwd", self.proj)
        return subprocess.run(wrapper_argv("hook", event), cwd=self.proj, input=json.dumps(payload),
                              stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              universal_newlines=True,
                              env=clean_env(CLAUDE_PROJECT_DIR=self.proj,
                                            CLAUDE_PLUGIN_DATA=self.data, **env), timeout=30)

    def add(self, text="Run the tests with make test", *extra):
        r = self.cli("add", "--text", text, "--why", "the npm script is broken",
                     "--quote", "use make test", "--by", "person", *extra)
        self.assertEqual(r.returncode, 0, r.stderr)
        return r.stdout.split()[1]

    def rule_files(self):
        folder = os.path.join(self.proj, ".say-once", "rules")
        return sorted(os.path.join(folder, n) for n in os.listdir(folder)) \
            if os.path.isdir(folder) else []

    def read_rule(self, rule_id):
        with open(os.path.join(self.proj, ".say-once", "rules", rule_id + ".json")) as f:
            return json.load(f)

    def stored_text(self):
        """Everything say-once wrote: every file under .say-once/ and the data dir."""
        chunks = []
        for top in (os.path.join(self.proj, ".say-once"), self.data):
            for dirpath, _, files in walk_state(top):
                for name in files:
                    with open(os.path.join(dirpath, name), encoding="utf-8",
                              errors="replace") as f:
                        chunks.append(f.read())
        return "\n".join(chunks)

    def assertNowhere(self, needle, *outputs):
        self.assertNotIn(needle, self.stored_text(), "found in a stored file")
        for out in outputs:
            if isinstance(out, subprocess.CompletedProcess):
                self.assertNotIn(needle, out.stdout, "found on stdout")
                self.assertNotIn(needle, out.stderr, "found on stderr")
            else:
                self.assertNotIn(needle, out)


def phrasing_cases():
    """Review finding 1: secret phrasings, as (name, text, needle). Built at runtime."""
    v = "Plum" + "Tree" + "42x"
    aws = "wJa" + "lrXUtnFEMI/K7MDENG+bPxRfiCYEXAMPLEKEY"
    return [
        ("prose with words between", "the password for staging is " + v, v),
        ("pass is", "the db pass is " + v, v),
        ("pw=", "use pw=" + v + " there", v),
        ("passphrase is", "the passphrase is " + v, v),
        ("assignment with spaces", "aws_secret_access_key = " + v, v),
        ("assignment with colon", "API_TOKEN : " + v, v),
        ("json", '{"api_key": "' + v + '"}', v),
        ("yaml", "api_key: " + v, v),
        ("aws secret key", "aws key " + aws + " here", aws[:13]),
    ]


def verb_cases():
    """Revision 5 item 1: quoted and verb-joined values, as (name, text, needle)."""
    v = "Qz" + "Lm9" + "Vb2"
    return [
        ("double quoted", 'the staging password is "' + v + '"', v),
        ("single quoted", "the staging password is '" + v + "'", v),
        ("quoted assignment", "password='" + v + "'", v),
        ("is set to", "the staging db password is set to " + v, v),
        ("was", "the admin password was " + v, v),
        ("is now", "the token is now " + v, v),
        ("is stored as", "the password is stored as " + v, v),
    ]


GLUED_KEYS = ("PGPASSWORD", "MYSQLPASSWORD", "SMTPPASSWORD", "REDISPASSWORD", "JWTSECRET",
              "WEBHOOKSECRET", "GITHUBTOKEN", "SLACKTOKEN", "BOTTOKEN", "HFTOKEN", "Authorization",
              "OPENAIKEY", "STRIPEKEY", "XAPIKEY", "MAILPASS")


def glued_env():
    """Revision 6 item 1: (.env text, {key: value}) with a distinct value per glued key."""
    # Letters only, under 16 characters: harmless-looking, so only the key can make them secret.
    values = {k: "Plumvalue" + "abcdefghijklmnop"[i] * 3 for i, k in enumerate(GLUED_KEYS)}
    return "".join("%s=%s\n" % kv for kv in values.items()), values


STATE_SENTENCES = (
    "The API token is required for deploys.",
    "The password is not stored anywhere.",
    "The auth token is empty in CI.",
    "The secret is the same in staging.",
    "The password is always rotated by ops.",
)
