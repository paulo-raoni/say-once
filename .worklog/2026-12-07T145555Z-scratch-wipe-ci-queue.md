**Their words:**
(none since the last entry; only helper-agent reports and CI results arrived)

**What I did:**
- W7: the Sonnet executor fixed the one Windows value the Opus re-review found. I checked the diff (macOS/Linux unchanged), pushed feat/win-native, cancelled the older Windows run and started a new one.
- The shared scratch folder was wiped mid-run. The blind grader noticed, moved to a private folder (/tmp/sayonce-g3) and restarted its battery.
  - I checked the tests: they don't delete the temp root.
  - The likely cause is my prompt wording ("scratch ... removed at the end"). Agents now get their own subfolder; I saved that as a memory.
- README pass:
  - The Opus landing review asked for six small fixes and confirmed D3: a blocked CLAUDE.md line can still be moved through `bash -c`, `sudo`, `timeout` and others.
  - The Sonnet fix round is done; an Opus re-review is running.
- CI queue: the worklog PR started a full matrix on every push and blocked the macOS runners.
  - I cancelled the queued worklog run.
  - A Sonnet executor added `paths-ignore: ['.worklog/**']`; I reviewed the one-line diff and opened PR #101.
- Wrote the wrapper-forms task (a blocked line and the secret check see through `bash -c`, `sudo`, `timeout` and others). An Opus critique is running.

**Files changed:** plan/s8/wrapper-forms/TASK.md (new, main checkout); the agent memory folder; commits on feat/win-native, docs/s8-readme-final and ci/s8-worklog-skip, made by the agents.

**Where it stands:** Not finished. PRs #99, #100 and #101 wait for CI. Windows CI, the README re-review, the wrapper critique and the grading are running.
