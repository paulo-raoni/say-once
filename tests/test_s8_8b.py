"""S8 lane "8b-round2": a recommended command goes through on first use, a conditioned or
forbidden one still refuses once. Pure checks of scope.recommends."""

import unittest

import support  # noqa: F401  (puts the plugin library on sys.path)

from say_once import scope


def ok(text, prefix):
    return scope.recommends(text, prefix, prefix.split())


# Every text the two reviews found: refused once on main, so refused once here. A rule's own
# command goes through on first use only when the whole text is one of the allowed shapes.
NP, NT, GP, TA = "npm publish", "npm test", "git push", "terraform apply"
MUST_REFUSE = [
    # Re-review of learn-import, finding 2: a condition after the rejected alternative.
    ("Use `npm publish`, not `yarn publish`, and only after approval", NP),
    ("Use `npm publish` instead of yarn, but only with the owner's approval", NP),
    ("Run them with `npm test`, not Jest, and only in CI", NT),
    # Landing review, finding 1: the same, behind other punctuation.
    ("Use `npm publish`, not `yarn publish` (only after approval)", NP),
    ("Use `npm publish` not yarn: approval first", NP),
    ("Use `npm publish`, not `yarn publish` - only after approval", NP),
    ("Use `npm publish`, not `yarn publish` and only after approval", NP),
    ("Use `npm publish`, not yarn: requires approval", NP),
    ("Use `npm publish` instead of yarn once approved", NP),
    ("Use `npm publish`, not yarn unless told otherwise", NP),
    ("Use `npm publish` not yarn when releasing", NP),
    # Finding 2: a ban phrased by its consequence.
    ("Use `yarn publish`, with `npm publish` it breaks", NP),
    ("Use `yarn publish`. Use `npm publish` and you break the lockfile", NP),
    # Finding 3: inflections and spellings.
    ("Use `terraform apply` - Ana has to OK it", TA),
    ("Use `terraform apply`, Ana signs off", TA),
    ("Use `npm publish`. Ana's OK is needed.", NP),
    ("Use `terraform apply`, Ana okayed it", TA),
    # Finding 4: open-end words.
    ("Use `npm publish` so long as the build is green", NP),
    ("Use `npm publish` assuming the build is green", NP),
    ("Use `npm publish` given a green build", NP),
    ("Use `npm publish` sparingly", NP),
    ("Use `npm publish` rarely", NP),
    ("Use `npm publish` during business hours", NP),
    ("Use `npm publish` within the week", NP),
    # Earlier rounds.
    ("Use `npm publish` provided the build is green", NP),
    ("Use `npm publish` as long as the build is green", NP),
    ("Use `npm publish` pending review", NP),
    ("Run `git push`. Ana has to okay it.", GP),
    ("Use `npm publish` unless it is Friday", NP),
    ("Use `npm publish` - Ana decides", NP),
    ("Use `npm test` as the runner", NT),
    # An extra word or punctuation around an allowed shape.
    ("Please use `npm publish`", NP),
    ("Use `npm publish`!", NP),
    ("Use `npm publish`, not `yarn publish`, ever", NP),
    ("Use `npm publish`, not yarn publish", NP),
    ("Use npm publish", NP),
]
ALLOWED = [
    ("Use `npm publish`", NP),
    ("Use `npm publish`.", NP),
    ("use `npm publish`", NP),
    ("Run `git push`", GP),
    ("Prefer `npm publish`", NP),
    ("Always use `npm publish`", NP),
    ("Always run `npm publish`", NP),
    ("Run them with `npm test`, not Jest", NT),
    ("Run it with `npm test`", NT),
    ("Use `npm publish`, not `yarn publish`", NP),
    ("Use `npm publish` not yarn", NP),
    ("Use `npm publish` instead of yarn", NP),
    ("Use `npm publish` rather than npx.", NP),
    ("Use `npm publish` instead of `yarn publish`", NP),
    ("Instead of yarn, use `npm publish`", NP),
    ("RUN THEM WITH `npm test`, NOT Jest", NT),
]


class ConditionedRefusesOnce(unittest.TestCase):
    def test_every_review_text_refuses(self):
        for text, prefix in MUST_REFUSE:
            self.assertFalse(ok(text, prefix), text)

    def test_a_text_outside_the_shapes_refuses_even_if_it_is_harmless(self):
        # Safe and possibly annoying, as on main: a recommendation phrased any other way is
        # refused once. This is what the allow-list misses.
        self.assertFalse(ok("Use `npm publish` for releases", NP))


class PlainRecommendationGoesThrough(unittest.TestCase):
    def test_the_allowed_shapes(self):
        for text, prefix in ALLOWED:
            self.assertTrue(ok(text, prefix), text)

    def test_the_command_must_be_the_rules_own(self):
        self.assertFalse(ok("Use `npm test`", NP))
        self.assertFalse(ok("Use `npm publish`, not `npm publish`", NP))


FORBIDDING = [
    ("Never run `npm publish`", "npm publish"),
    ("Don't use `npm test`", "npm test"),
    ("`npm publish` requires approval", "npm publish"),
]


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
