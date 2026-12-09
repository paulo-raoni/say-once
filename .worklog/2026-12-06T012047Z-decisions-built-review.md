# decisions built, review started

**Their words:** none since the last entry.

**What I did:**
- The Sonnet executor reported the decisions lane built: 791 fast tests in 33.5 s, the no-git run, Python 3.9, validate and ./check green; each of its mutations failed only its predicted case. It said a recommended command such as `npm run lint -- --fix=false` now runs with the rule shown while plain `npm run lint` is still refused, and a real commit hash stays readable while a made-up 40-hex string is `[secret]`, live on Sonnet and Opus. It named four judgements for me in its audit.
- I started a fresh Opus landing reviewer to attack the hash exemption and judge the four judgements.

**Files changed:** none by me

**Where it stands:** not finished: decisions, written-rules and jobs-2-3 in review.
