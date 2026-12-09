# fix-secret-nested: review found a regression and a quadratic case; fix round sent

**Their words:** none since the last entry.

**What I did:** The fresh Opus reviewer of fix-secret-nested said fix. It found four problems:
- **A regression:** a nested `token=` value now stops at the next `&`, `;`, `,` or `|`, so the next value, such as `&sig=...` in a signed URL, is kept. Main's prose pass scrubbed it.
- **Hidden text:** the nested pass hides text from the later flag and quoted passes.
- **Quadratic time:** a `"x:" + "token:in:" * N` shape takes 4.5 s at 200 KB.
- **A red check:** the audit holds a URL-credential example that makes ./check fail.

I appended Revision 2:
- scrub nested values to the end of the outer value, with a character-by-character property test against main;
- let the later passes see the original text;
- bound the work so it stays linear, with timing tests;
- write `(at)` in the audit;
- accept the extra over-scrubbing on the same ground as before.

I resumed the executor for the one fix round.

**Files changed:** plan/s8/fix-secret-nested/TASK.md (uncommitted on the main checkout).

**Where it stands:** not finished. The nested-secret fix round is running. Waiting for the owner on 8b, the features, 4d and the status command.
