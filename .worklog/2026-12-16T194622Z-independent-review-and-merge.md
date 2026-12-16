**Their words:**

- "revisão independente? o que sugere?"
- "abre em ultracode"
- "abre em ultracode"
- "faz o merge na main e limpa tudo"

**What I did:**

- I recommended an independent review of `fix/capture-scope-tidy` before merging, because the branch had only been checked by the session that wrote it.
- I started a review session that had not written the code. It reported, in `REVIEW-capture-scope-tidy.md` (left untracked), a verdict of "merge after fixes": two high findings in `enforce.py` (H1: words after a command leaked into the derived check; H2: "with" was not read as a qualifier) and two medium ones (M1: a question lifted a block; M2: a CLAUDE.md with a BOM was read as broken). It said it ran the full suite on Windows (1779 tests, 6 failures that also fail on main) and a mutation check that matched its prediction.
- I started a second session to fix those four. It said it fixed each test-first in its own commit (`3696b73`, `a3ba9f9`, `d60086d`, `bae712b`), had other agents review each fix with a mutation check, and ran the suite at 1800 tests with only the 6 known failures. It listed limits it did not fix: H1 wording without backticks and commands written in capitals, an indirect M1 phrasing, a file with two BOMs, and the 10 low findings.
- I checked that the four commits are on `origin/fix/capture-scope-tidy`, then added this entry and merged the branch into main through a pull request.

**Files changed:** `.worklog/2026-12-16T194622Z-independent-review-and-merge.md` (this entry). The fixes themselves are in the four commits named above.

**Where it stands:** done once the pull request is merged. The limits above stay open.
