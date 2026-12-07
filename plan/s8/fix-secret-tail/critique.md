# Critique of the task "fix-secret-tail"

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read-only on main
at 7d726e6. I ran probes against `secrets.scrub` on main and against a scratch copy of main with a
candidate rule, in the scratchpad. The scratch copy is deleted.

## Verdict: accept with changes

The finding is real, and the fix belongs in `secrets.py` alone. But the candidate rule, as worded,
would wrongly scrub real saved-rule text. The list of separators is incomplete. Two of the four test
forms cannot fail on main, and the flag forms that do leak are left out. Findings 3 to 6 below must
go into the task before the executor is briefed.

## Findings

### 1. The claim is true on 7d726e6, and the list of separators is short

Evidence (main, `scrub(text)` with the defaults):

- `PASSWORD=Tr0ub4|dor9x` gives `PASSWORD=[secret]|dor9x`.
- `PASSWORD=${A}${B}sun|rise77` gives `PASSWORD=[secret]|rise77`.
- The same tail survives with `&`, `;`, `,`, `<`, `>`, a backquote, `}` and `\`: each gives
  `[secret]<sep>dor9x`.
- `export API_TOKEN=…`, `api_key: …` and `--password=…` leak the same way.

Where each pass cuts the value:

- **`_ASSIGN`, plain value (line 159):** stops at whitespace and `; & | " ' < > `` ` `` , } \`.
- **`_ASSIGN`, value that starts with `${NAME}` (line 158):** stops at the same set, minus `}`.
- **`_ASSIGN`, quoted value:** runs to the closing quote. Not affected:
  `"password": "Tr0ub4|dor9x"` is scrubbed whole.
- **`_PROSE` (line 203):** stops only at whitespace, quotes and `\`. It already takes the whole
  run: `the password is Tr0ub4|dor9x` gives `the password is [secret]`. The tail survives only
  because `assign` runs first, and the prose pass then skips a value that starts with `[secret]`
  (line 765).
- **`_FLAG_VALUE` (line 207), used by `_FLAG_SECRET` and `_MYSQL_P`:** stops at whitespace,
  quotes, a backquote, `;`, `|` and `&`. This is a second leak that the task's list does not name:
  - `--password Tr0ub4|dor9x` gives `--password [secret]|dor9x`;
  - `--auth-token Tr0ub4;dor9x` gives `--auth-token [secret];dor9x`;
  - `mysql -pTr0ub4|dor9x` gives `mysql -p[secret]|dor9x`.
- **The entropy and password-token passes:** they catch a tail only by luck. For example,
  `password: Tr0ub4&dor9x` gives `password: [[secret]`, because `&` is a password character.

**Change wanted:**
- In "Source", list the full set: `| & ; , < > `` ` `` } \`.
- Name the flag pass and the `-p` pass as leaking too.
- Correct the inventory step so it expects these cuts.

### 2. A shorter head leaks the whole value under some names

`DB_PASS=abc|dor9xyz` comes out unchanged on main. `assign` keeps the head `abc` because it is
under 4 characters. The prose pass does not fire, because `PASS` follows `_`. A rule that judges
only the head keeps this leak.

**Change wanted:** when a glued tail exists, judge the length on head plus tail. Add this case to
the tests.

### 3. The candidate rule, read word for word, scrubs real structure

"When a separator is glued to a value on both sides, the scrub runs on to the next whitespace."
I built that rule in a scratch copy. Each case below loses text that main keeps:

- **Markdown code span:** `` `DB_PASSWORD=hunter22`, then run ``. The backquote is glued on the
  left and the comma on the right, so a literal reading eats `` `, ``.
- **A second assignment:**
  - `PASSWORD=abc1234,DEBUG=1` would become `PASSWORD=[secret]`;
  - `"PASSWORD=abc1234\nDEBUG=1"` (a JSON escape) would become `"PASSWORD=[secret]"`;
  - a URL query `…&key=abcd1234&page=2` would lose `&page=2`.
- **Object literals:** `{password: abc1234},{x:1}` would lose `},{x:1}` if `}` counts as a
  separator and anything other than a letter or digit may follow it.
- **A reference:** `api_key=${API_KEY}&format=json` must be judged on its head. On main the prose
  pass already scrubs it, which is out of scope. But if `assign` judged head plus tail, every
  `${NAME}&…` would stop being a reference.

**Change wanted:** replace the candidate with the rule in finding 4, or require the executor to
meet every case in its keep list.

### 4. The rule I recommend

The rule applies in `assign`, and in `flag` for the flag and `-p` passes. It applies only to an
unquoted value, and only when that pass has already decided to scrub. The head is judged exactly as
today: name, reference, Bearer, weak name, location. The one exception is the length check, which
counts head plus tail (finding 2). Then the replacement also eats the glued tail:

```
_GLUED_TAIL = (?: (?![SEP]+[A-Za-z_][A-Za-z0-9_.-]*[:=])   # not a new NAME= or NAME:
                  (?!\\[ntr])                              # not a \n \t \r escape
                  [SEP]+ [A-Za-z0-9] [^\s"'SEP]* )+
SEP = ; & | < > ` , } \
```

In words: one or more separators, then a letter or digit, then a run up to the next whitespace,
quote or separator, repeated. The tail stops before:
- a separator that opens a new assignment;
- a JSON escape;
- a separator run that is followed by punctuation, whitespace or the end of the text.

I implemented this in a scratch copy of main. The full suite passed: 1003 run, OK, 1 skipped. Cases
I checked, main against the rule:

**Must change (more scrubbing):**

| Input | Main | With the rule |
|---|---|---|
| `PASSWORD=Tr0ub4<s>dor9x`, for each `<s>` in `\| & ; , < > `` ` `` } \` | `PASSWORD=[secret]<s>dor9x` | `PASSWORD=[secret]` |
| `PASSWORD=${A}${B}sun\|rise77`, `PASSWORD=${DB_PASS}sun\|rise77` | the tail survives | `PASSWORD=[secret]` |
| `export API_TOKEN=Tr0ub4;dor9x`, `api_key: Tr0ub4,dor9x`, `--password=Tr0ub4\|dor9x` | the tail survives | whole |
| `--password Tr0ub4\|dor9x`, `mysql -pTr0ub4\|dor9x` | the tail survives | whole, once the rule is applied in `flag` (I did not build that part) |
| `DB_PASS=abc\|dor9xyz` | unchanged on main | whole, once finding 2 is built |

**Accepted over-scrubbing (record each in the audit):**

| Input | Main | With the rule |
|---|---|---|
| `TOKEN=abc123;make test` | `TOKEN=[secret];make test` | `TOKEN=[secret] test` |
| `DB_PASSWORD=secret123&&npm start` | `DB_PASSWORD=[secret]&&npm start` | `DB_PASSWORD=[secret] start` |
| `Set AUTH_PROVIDER=github,google` | `[secret],google` | `[secret]` |
| `` `KEY_FILE=keys/dev.pem\|tee` `` | keeps `\|tee` | `` `KEY_FILE=[secret]` ``, the backquote kept |

These follow from the shell meaning of a glued operator. Saying so is the coordinator's call, not
the executor's.

**Must stay exactly as main:**
- `X=1 | grep y`, `A=b && make`, `FOO=bar; ls`, `DB_PASSWORD=secret123 && npm start`;
- `NODE_ENV=production npm start`, `--flag=value,other`;
- `` `DB_PASSWORD=hunter22`, then run ``;
- `["PASSWORD=abc1234","DEBUG=1"]`, `PASSWORD=abc1234,DEBUG=1`, `"PASSWORD=abc1234\nDEBUG=1"`;
- `https://x.io/cb?state=xyz&key=abcd1234&page=2`;
- `{password: abc1234},{x:1}`, `{ token: ${TOKEN}}`;
- ``Always run `API_TOKEN=$API_TOKEN make deploy` ``,
  `Use SESSION_SECRET=${SESSION_SECRET}; do not hardcode.`;
- `X=1;TOKEN=abc12345`, where the second assignment must still be scanned and scrubbed. A tail
  must never be swallowed unscanned on the keep path.

**Residual leaks the rule accepts (name them in the audit):**
- `PASSWORD=Tr0ub4&x=9` keeps `&x=9`, because of the new-assignment stop.
- `PASSWORD=Tr0ub4|!x9` keeps `|!x9`, because the character after a separator must be a letter
  or digit.
- `PASSWORD=Tr0ub4"dor9x` keeps `"dor9x`, because quotes are left out of the separator set.

Without the first stop, URL queries and env lists break. Without the second, Markdown and object
literals break.

**How to build it:** `re.sub` cannot eat text past its match, and putting the tail into
`_ASSIGN` itself would swallow the tail unscanned on the keep path. Use one of two ways:
- a `search` loop that advances past the tail only when the value was scrubbed;
- a lookahead group that captures the tail without consuming it, plus a loop.

### 5. Two of the four test forms cannot fail on main

Step 2 asks for tests that fail on main in the "assign, export, quoted and prose forms". The quoted
form (`"password": "Tr0ub4|dor9x"`) and the prose form (`the password is Tr0ub4|dor9x`) are already
scrubbed whole on main.

**Change wanted:**
- The forms that must fail on main: unquoted `NAME=`, `export NAME=`, `name: value`,
  `--name=value`, `--password value`, `mysql -pvalue`, and `${A}${B}value` with a glued separator.
- Quoted and prose become keep-green regression cases.
- Add every case from finding 4's "must stay" list as a test.

### 6. No existing test pins today's cut, and none may be weakened

I searched `tests/` for `[secret]` followed by any separator and found no match. The full suite
(1003 tests) passes unchanged against my scratch implementation. So the new rule needs no test
edits. Any edit to test_guard, test_secrets_redteam, test_s8_redteam, test_secrets_falsepos or
test_s8_fix_secret_vars is a defect, as the task already says.

**Change wanted:** state it as a gate that `git diff 7d726e6 -- tests/` shows only the new file.

### 7. Scope: the task builds nothing beyond the finding, but the flag pass must be in

Finding 1 shows the flag pass and the `-p` pass leak the same tail. The task's "any other pass" in
step 1 covers them, but its test forms leave them out. Covering them stays inside `secrets.py` and
the same finding.

Nothing else is over-built. The 100-text comparison and the mutation are proportionate to a
secrets guarantee.

### 8. Out of scope: a separate, larger leak (for the coordinator)

An assignment glued after another `name:` or `name=` is never seen. On main, two inputs come out
unchanged:
- `config: DB_PASSWORD=Zk81mq7Ttr`;
- `env:DB_PASSWORD=Zk81mq7Ttr`.

`curl https://x.io/api?access_token=Zk81mq7Ttr` is also unchanged. Here `https:` is taken as the
name, and its value runs over `access_token=…`.

Why: `_ASSIGN` matches the first `name:` and takes `DB_PASSWORD=…` as its value. The name is not
secret, so the text is kept, and the regex never revisits the real assignment. The prose pass does
not catch it either, because `PASSWORD` follows `_`.

This is a whole secret reaching storage, worse than the tail. It is not this lane's finding.

**Change wanted:**
- Record it in `plan/hardening.md` as its own lane.
- Do not fold it into this task: it changes how `_ASSIGN` scans and would widen the comparison.
- Tell the executor not to "fix" it here, and to keep it out of the diff-must-be-only-more-scrubbing
  comparison.
