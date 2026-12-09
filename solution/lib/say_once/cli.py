# The command-line parser every say-once command uses. A comment, not a docstring: secrets.own_text
# reads the loaded modules' strings, so this file holds exactly the strings main.py held.

import argparse
import re
import sys

# A tuple of words, joined when printed: secrets.own_text collects string constants, not the
# words of a tuple, so this hint adds nothing to what the scrubber treats as the plugin's own text.
_ADD_BY_HINT = ("--by", "is", "person", "or", "claude;", "the", "name", "of", "who", "decided", "it",
                "goes", "in", "--said-by")

# The scope sentences of `add --help`, as words of a tuple for the same reason.
_ADD_SCOPE_HELP = (
    ("A", "project-wide", "convention", "is", "saved", "without", "scope,", "even", "when", "it",
     "names", "a", "command:", "the", "package", "manager", '("we', 'use', 'pnpm"),', "the",
     "language,", "formatting,", "how", "tests", "run,", "and", "data", "conventions", "(time",
     "zones", "such", "as", "UTC,", "units,", "money", "in", "cents,", "naming)."),
    ("A", "--keyword", "brings", "the", "rule", "back", "only", "when", "that", "exact", "word",
     "is", "in", "the", "person's", "message,", "so", "a", "convention", "gets", "no", "keyword."),
)


class Parser(argparse.ArgumentParser):
    """An ArgumentParser that never echoes a rejected value: it names the option only."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        if self.prog == "say-once add" and self.epilog is None:
            self.epilog = "\n\n".join(" ".join(w) for w in _ADD_SCOPE_HELP)

    def error(self, message):
        m = re.match(r"argument ([^:]+):", message)
        if m:
            what = "a bad value for %s" % m.group(1).split("/")[0]
        elif message.startswith("unrecognized arguments"):
            what = "an unknown option or extra argument"
        elif message.startswith("the following arguments are required"):
            # Only option names follow; argparse never puts a value here.
            names = [w.strip(",") for w in message.split(":", 1)[1].split()]
            what = "missing " + ", ".join(n for n in names if re.match(r"^-{0,2}[A-Za-z_-]+$", n))
        else:
            what = "invalid arguments"
        if self.prog == "say-once add" and m and m.group(1).split("/")[0] == "--by":
            what += "; " + " ".join(_ADD_BY_HINT)
        sys.stderr.write("%s: %s (see %s --help)\n" % (self.prog, what, self.prog))
        raise SystemExit(2)
