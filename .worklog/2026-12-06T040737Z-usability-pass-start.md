# Hook speed fix started, usability pass recorded

**Their words:** [pasted: the owner's instructions, drafted by their planning session and agreed by them, about 40 lines. They cover the hook speed fix (measure before and after on a large cloned public repo, numbers in the audit and the README, a 200 ms target, watch WSL memory capped at 6 GB) and a four-item usability pass (a verified install line, a status command, the first-use approval note, a readable README top with a Troubleshooting section).]

**What I did:** I recorded the owner's instructions in plan/slices.md. I wrote the task file for the hook speed fix, plan/s8/perf/TASK.md. It measures on the microsoft/TypeScript clone, about 70,000 files, and samples memory during the runs. Then I started two Opus helper agents. One critiques that task before an executor is briefed. The other checks for real, in an isolated Claude config, which install commands work on 2.1.336, and whether a plugin can ship a permission for its own command.

**Files changed:** plan/slices.md, plan/s8/perf/TASK.md (both uncommitted on the main checkout so far).

**Where it stands:** not finished. I'm waiting for the critique and the install check.
