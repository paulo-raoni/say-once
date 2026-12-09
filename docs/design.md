# Design, uninstall and how it is built

Back to the [README](../README.md).

## Design decisions

Nineteen records of the decisions behind say-once, each with its context, the alternatives and
where it was decided, are in [`docs/adr/`](adr/README.md).

## Uninstall

`claude plugin uninstall say-once` (or `/plugin uninstall`) removes the plugin and its data folder;
`--keep-data` keeps the folder. In each project, delete `.say-once/` and the lines between the
say-once markers in `CLAUDE.md`.

## How it is built

The engineering decisions behind it are indexed in [`docs/engineering.md`](engineering.md); the ADRs are in [`docs/adr/`](adr/README.md).

`solution/hooks/hooks.json` sends each of the six events to one dispatcher, `bin/say-once`. It runs
`lib/say_once/main.py`, which calls the modules in `main.MODULES` order: `guard`, `expire`,
`remember`, `scope`, `failures`, `enforce`, `allow`, `tidy`, `store`, `backstop`. A module that crashes is
skipped; a crash never blocks a tool call or the session (refusals and Stop blocks are on
purpose). It is plain Python standard library, with no installs. Run the unit tests with
`python3 -B tests/run_parallel.py` (one process per test module, about 35 to 65 s on a 14-core machine depending on load; the serial
`python3 -B -m unittest discover -s tests` still works and takes about 60 s). In CI, the same tests run on Ubuntu, macOS and Windows (Windows may fail without failing the run) with Python 3.9 to 3.13, and a lint job runs ruff on `solution` and `tests` and mypy on the ten modules listed in `pyproject.toml`. To try the plugin without installing it, clone the repo and run `./try-plugin <folder>`: Claude starts in that folder with only this plugin loaded. The live end-to-end tests spend Claude usage, so they
skip unless you set `SAY_ONCE_E2E=1`. The `plan/` folder holds the design, the
critiques and the audits, and `.worklog/` holds the work log.
