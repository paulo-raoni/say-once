# Keyword help: say what a keyword scope does, in `add --help` (branch `fix/s8-keyword-help`)

From `plan/s8/grading-4-triage.md` (main checkout, read-only), finding 3 and slice C. The SKILL line
from #104 could not reach the models in the battery (the Skill tool was not allowed), and `add
--help` says almost nothing about `--keyword`.

- In `solution/lib/say_once/cli.py`, the help for `add` (and `--keyword` in particular) says: a
  keyword brings the rule back only when that exact word appears in the person's message; a
  project-wide convention (a time zone, money, ids) gets no scope. Match the wording of SKILL.md's
  data-conventions line. Help text only; no behaviour change.
- The plugin's own wording must not grow `secrets.own_text` (it must never grow); check the help text
  does not need it.
- Exit: `say-once add --help` shows both sentences. A new test asserts them.
- Files: `cli.py`, a new test file only.
- Gates: the suite, `./check`. Commit `docs: say in add --help what a keyword scope does`. Audit at
  `plan/s8/keyword-help/audit.md` in the worktree, committed. Clean tree; no push.

---

## Revision 1 (author, after `/home/raoni/projects/say-once/plan/s8/grading-4-critique.md`: rework; this section wins over the task above)

`add`'s help lives in `remember.cmd_add`, which the seen-and-dupes lane edits. Stay in `cli.py`:
set the text as the `add` epilog in `Parser` from a tuple of words joined at run time, the way the
`--by` hint (`_ADD_BY_HINT`) is done, so `secrets.own_text` does not grow. Use SKILL.md's exact
data-conventions wording (no "ids", it is not in SKILL.md). Files: `cli.py` and a new test only.
