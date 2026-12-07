# Audit: keyword help

- `cli.py`: `Parser` sets the `add` epilog from a tuple of words (`_ADD_SCOPE_HELP`), joined at run time, so `secrets.own_text` does not grow (a test asserts the sentence is absent from it). Wording is SKILL.md's data-conventions lines, no "ids". `remember.py` untouched.
- New test: `tests/test_s8_keyword_help.py`.
- Gates: unittest discover, 1397 tests OK (2 skipped); `./check` all good.
- Seen: `say-once add --help` ends with both sentences.
- Blocked: nothing.
