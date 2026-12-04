"""Entry point run by bin/say-once. Run as a script, so only lib/ is on sys.path, never the cwd."""

import sys

from say_once.main import run

if __name__ == "__main__":
    sys.exit(run(sys.argv[1:]))
