# said-by landed; the owner said yes to the secret ordering; learn-import fix round

**Their words:** [pasted: the owner's answer, drafted by the planning session and agreed by the owner, about 7 lines. Yes, accept that the new check runs last after all of main's checks. Keep the guarantee as a permanent fast-suite test: a fixed-seed comparison against main's redaction, and the 200 KB timing case with a generous limit. No new review round; then land it.]

**What I did:**
- The said-by re-review said land. I pushed it, opened PR #64, merged it with a merge commit, and removed its worktree and branches. ./check passes on main.
- The suite on main first failed once, in test_no_bytecode_written, because of a stray `solution/lib/say_once/__pycache__` (a cpython-314 .pyc). The folder dates from 05:48 local; the .pyc inside was written at 19:22 local, so it was made by an earlier run, not by me. It is ignored bytecode, so I removed it, and the suite passed (1055 OK).
- Recorded the owner's yes and wrote Revision 4 for the secret lane. It asks for a frozen reference copy of the old secrets.py in tests/fixtures, so the guarantee runs without git history (CI and py39), a fixed-seed test of 3 s or less, and a 200 KB timing case with a 2 s limit. I resumed the executor.
- The learn-import review said fix for part B. At equal length, conditional rules ("Use `npm publish`, but ask the owner first", "...once CI is green") are now allowed on first use, where main refused them. Part A is fine, and the s3 live failure is confirmed pre-existing on main. I wrote Revision 2: at equal length, allow only a plain recommendation with no condition words, and add all 11 texts as must-refuse tests. Part B is cut if it is not safe within 40 minutes. I resumed that executor too.

**Files changed:** plan/waiting-for-paulo.md, plan/s8/fix-secret-nested/TASK.md, plan/s8/learn-import/TASK.md (uncommitted). PR #64 landed the said-by code.

**Where it stands:** not finished. Running: the secret owner's addition, the learn-import fix round and the git-tag build. CI is next.
