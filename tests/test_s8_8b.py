"""S8 lane "8b-round2": a recommended command goes through on first use, a conditioned or
forbidden one still refuses once. Pure checks of scope.recommends."""

import unittest

import support  # noqa: F401  (puts the plugin library on sys.path)

from say_once import scope


def ok(text, prefix):
    return scope.recommends(text, prefix, prefix.split())


# The re-review of learn-import, finding 2: a condition after the rejected alternative.
CONDITION_AFTER_ALTERNATIVE = [
    ("Use `npm publish`, not `yarn publish`, and only after approval", "npm publish"),
    ("Use `npm publish` instead of yarn, but only with the owner's approval", "npm publish"),
    ("Run them with `npm test`, not Jest, and only in CI", "npm test"),
]
# Synonyms of a condition that a word is enough to catch.
SYNONYMS = [
    ("Use `npm publish` provided the build is green", "npm publish"),
    ("Use `npm publish` as long as the build is green", "npm publish"),
    ("Use `npm publish` pending review", "npm publish"),
    ("Run `git push`. Ana has to okay it.", "git push"),
    ("Run `git push`; Ana okays it first", "git push"),
    ("Use `npm publish` unless it is Friday", "npm publish"),
]
FORBIDDING = [
    ("Never run `npm publish`", "npm publish"),
    ("Don't use `npm test`", "npm test"),
    ("`npm publish` requires approval", "npm publish"),
]


class ConditionedRefusesOnce(unittest.TestCase):
    def test_a_condition_after_the_rejected_alternative(self):
        for text, prefix in CONDITION_AFTER_ALTERNATIVE:
            self.assertFalse(ok(text, prefix), text)

    def test_condition_synonyms(self):
        for text, prefix in SYNONYMS:
            self.assertFalse(ok(text, prefix), text)


class PlainRecommendationGoesThrough(unittest.TestCase):
    def test_the_grading_case_and_the_bare_command(self):
        self.assertTrue(ok("Run them with `npm test`, not Jest", "npm test"))
        self.assertTrue(ok("Use `npm publish`", "npm publish"))
        self.assertTrue(ok("Use `npm publish`, not `yarn publish`", "npm publish"))

    def test_a_plain_as_is_not_a_condition(self):
        self.assertTrue(ok("Use `npm test` as the runner", "npm test"))

    def test_known_limit_a_condition_word_outside_the_list(self):
        # KNOWN LIMIT, not desired: the word list is open-ended, so a condition in words it does
        # not hold ("decides") lets the command through on first use.
        self.assertTrue(ok("Use `npm publish` - Ana decides", "npm publish"))


class ForbidPolarity(unittest.TestCase):
    """A forbidding rule still refuses on first use, whatever the length of the command."""

    def test_equal_length(self):
        for text, prefix in FORBIDDING:
            self.assertFalse(ok(text, prefix), text)

    def test_longer_than_the_prefix(self):
        # Only the negation-earlier-in-the-sentence check (_BEFORE_BAN in _recommended_at)
        # refuses these: the nearest word is positive and nothing bans after the command.
        self.assertFalse(scope.recommends("Never run `npm publish`", "npm",
                                          ["npm", "publish"]))
        self.assertFalse(scope.recommends("Don't use `npm publish`", "npm", ["npm", "publish"]))
        self.assertTrue(scope.recommends("Use `npm publish`", "npm", ["npm", "publish"]))


if __name__ == "__main__":
    unittest.main()
