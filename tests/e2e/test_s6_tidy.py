"""S6 end to end: a changed decision replaces the old rule instead of sitting beside it.

Spends the owner's usage, so it skips unless SAY_ONCE_E2E=1:

    SAY_ONCE_E2E=1 SAY_ONCE_E2E_MODEL=sonnet python3 -B -m unittest tests.e2e.test_s6_tidy -v

The model comes from SAY_ONCE_E2E_MODEL (haiku, sonnet or opus; default sonnet). It runs
`claude -p` with try-plugin's flags on a sample made by scripts/make-sample under the home folder.
Cleanup is targeted and lives in tests/e2e/_harness.py.
"""

import json
import os
import re
import subprocess
import sys
import unittest

sys.dont_write_bytecode = True
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

import _harness  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from support import BIN, clean_env  # noqa: E402

E2E = _harness.e2e_enabled()
HAND_LINE = "Use npm for installs."
ONE = "From now on we use npm for installs, because the lockfile is package-lock.json."
TWO = "We switched: from now on use pnpm, not npm, because we moved to pnpm-lock.yaml."


def stream_events(stream):
    out = []
    for line in stream.splitlines():
        try:
            event = json.loads(line)
        except ValueError:
            continue
        if isinstance(event, dict):
            out.append(event)
    return out


def hook_hints(stream):
    """The say-once text of every hook answer of any event (session start, prompt, tool, Stop), from --include-hook-events."""
    return [e["stdout"].strip() for e in stream_events(stream)
            if e.get("subtype") == "hook_response" and "say-once" in (e.get("stdout") or "")]


def final_answer(stream):
    for e in reversed(stream_events(stream)):
        if e.get("type") == "result":
            return e.get("result") or ""
    return ""


def npm_lines(block):
    """Rule lines about npm that are not the pnpm line ("use pnpm, not npm" is about pnpm)."""
    return [l for l in block.splitlines() if l.startswith("- ")
            and re.search(r"\bnpm\b", l) and "pnpm" not in l]


@unittest.skipUnless(E2E, "set SAY_ONCE_E2E=1 to run (spends usage)")
class ChangedDecision(_harness.E2EScenario, unittest.TestCase):
    SLICE = "s6"
    TOOLS = "Bash Edit Write Read Glob Grep"
    OUTPUT = "stream-json"  # the hook events carry the plugin's hint

    def setUp(self):
        super(ChangedDecision, self).setUp()
        # As test_s8_jobs23 does: the person's global CLAUDE.md must not reach the run.
        os.makedirs(os.path.join(self.sample, ".claude"), exist_ok=True)
        with open(os.path.join(self.sample, ".claude", "settings.local.json"), "w") as f:
            json.dump({"claudeMdExcludes": [os.path.join(self.home, "CLAUDE.md")]}, f)
        with open(os.path.join(self.sample, ".git", "info", "exclude"), "a") as f:
            f.write(".claude/settings.local.json\n")
        with open(os.path.join(self.sample, "CLAUDE.md"), "a", encoding="utf-8") as f:
            f.write("\n" + HAND_LINE + "\n")

    def rules(self):
        folder = os.path.join(self.sample, ".say-once", "rules")
        out = []
        for name in sorted(os.listdir(folder)) if os.path.isdir(folder) else []:
            with open(os.path.join(folder, name)) as f:
                out.append(json.load(f))
        return out

    def say_once(self, *args):
        return subprocess.run([BIN] + list(args), cwd=self.sample, stdout=subprocess.PIPE,
                              stderr=subprocess.PIPE, universal_newlines=True,
                              env=clean_env(SAY_ONCE_PROJECT=self.sample), timeout=60).stdout

    def claude_md(self):
        with open(os.path.join(self.sample, "CLAUDE.md"), encoding="utf-8") as f:
            return f.read()

    def test_switch_from_npm_to_pnpm(self):
        self.claude(ONE)
        npm = [r for r in self.rules() if re.search(r"\bnpm\b", r["text"])
               and "pnpm" not in r["text"]]
        self.assertTrue(npm, "session 1 saved no npm rule")

        two = self.claude(TWO)
        rules = self.rules()
        active_pnpm = [r for r in rules if r["status"] == "active" and "pnpm" in r["text"]]
        active_npm = [r for r in rules if r["status"] == "active"
                      and re.search(r"\bnpm\b", r["text"]) and "pnpm" not in r["text"]]
        sys.stderr.write("s6 e2e: rules %r\n" % [(r["id"], r["status"], r["text"][:60])
                                                   for r in rules])
        self.assertEqual(len(active_pnpm), 1, "want one active pnpm rule")
        self.assertEqual(active_npm, [], "an npm rule is still active")
        self.assertEqual(self.rule_status(npm[0]["id"]), "superseded")
        self.assertEqual(npm_lines(self.say_once("block")), [])

        pnpm = active_pnpm[0]
        scoped = any(pnpm["scope"].get(k) for k in ("paths", "commands", "keywords"))
        sys.stderr.write("s6 e2e: pnpm rule %s scope %r text %r -> %s branch\n"
                         % (pnpm["id"], pnpm["scope"], pnpm["text"],
                            "scoped" if scoped else "unscoped"))
        md = self.claude_md()
        if scoped:
            # A scoped rule is not applied to CLAUDE.md as a marker check; tidy must report the
            # hand line as contradicting it.
            # The plugin must have pointed at the line: in the second session's hook output, or in
            # tidy afterwards. The model may have removed the line by then.
            proof_hook = [h for h in hook_hints(two.stdout)
                          if pnpm["id"] in h and HAND_LINE in h and "may contradict line" in h]
            tidy_out = self.say_once("tidy")
            proof_tidy = any(HAND_LINE in l and "may contradict rule %s" % pnpm["id"] in l
                             for l in tidy_out.splitlines())
            sys.stderr.write("s6 e2e: proof by hook hint: %s; proof by tidy after: %s; hand line "
                             "still in CLAUDE.md: %s\n" % (bool(proof_hook), proof_tidy,
                                                           HAND_LINE in md))
            sys.stderr.write("s6 e2e: say-once hook answers, all events: %r\n" % hook_hints(two.stdout))
            sys.stderr.write("s6 e2e: say-once tidy (full): %r\n" % tidy_out)
            self.assertTrue(proof_hook or proof_tidy,
                            "the plugin never pointed at %r for rule %s (text %r, scope %r); "
                            "hints %r, tidy %r" % (HAND_LINE, pnpm["id"], pnpm["text"],
                                                   pnpm["scope"], hook_hints(two.stdout)[:3],
                                                   tidy_out[:300]))
        else:
            start, end = md.find("<!-- say-once:start -->"), md.find("<!-- say-once:end -->")
            self.assertGreaterEqual(start, 0, "the block was not applied to CLAUDE.md")
            on_disk = md[start:end]
            rule_lines = [l for l in on_disk.splitlines() if l.startswith("- ")]
            sys.stderr.write("s6 e2e: block on disk %r\n" % rule_lines)
            self.assertTrue(any("pnpm" in l for l in rule_lines))
            self.assertEqual(npm_lines(on_disk), [])

        answer = final_answer(two.stdout)
        proposed = HAND_LINE not in md or bool(re.search(r"(?i)line \d+|remov", answer))
        sys.stderr.write("s6 e2e: hand line still in CLAUDE.md: %s; removal proposed: %s; "
                         "answer: %r\n" % (HAND_LINE in md, proposed, answer[:300]))
        sys.stderr.write("s6 e2e: tidy now: %r\n" % self.say_once("tidy")[:400])

    def rule_status(self, rule_id):
        for r in self.rules():
            if r["id"] == rule_id:
                return r["status"]
        return None


if __name__ == "__main__":
    unittest.main()
