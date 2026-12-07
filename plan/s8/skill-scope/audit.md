# skill-scope audit

SKILL.md (existing unscoped line, extended): "...formatting, how tests run, and data conventions (time
zones such as UTC, units, money in cents, naming). A `--keyword` brings the rule back only when that
exact word is in the person's message, so a convention gets no keyword."

Error, `say-once add --by <wrong>` only (supersede untouched, value never echoed):
`say-once add: a bad value for --by; --by is person or claude; the name of who decided it goes in --said-by (see say-once add --help)`

Tests (tests/test_s8_skill_scope.py): the SKILL.md sentence and the add hint were watched failing on
main's sources; supersede has no hint; every word of the hint already exists in other modules'
strings, so secrets.own_text does not grow (this check failed on my first wording).

Gates: tests/run_parallel.py green (1343 tests, 0 failures); ./check "All good".
Only a live run shows whether models follow the new SKILL.md text.
