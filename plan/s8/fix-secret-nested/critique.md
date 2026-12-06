# Critique: fix-secret-nested task

Critic: Opus 5.5 (claude-opus-5-5), a fresh context that did not write the task. Read the task, finding 8
of `plan/s8/fix-secret-tail/critique.md`, the PR #57 design and reviews in `plan/s8/fix-secret-tail/audit.md`,
and `solution/lib/say_once/secrets.py` at f8e4c37. Probes ran on a `git archive` copy of f8e4c37 in a scratch
folder, now deleted. One probe was a rough version of the re-scan (a search loop that, on a kept match,
starts again at the value) plus a prose tail mark. The full suite ran on it: 1046 tests, the same 2
errors as unpatched main in that copy (they come from files the archive left out), no failures.

## Verdict: accept with changes

The leak is real, and a re-scan of the kept value closes it without breaking any existing test. Before
the executor is briefed, the task needs these changes: half of the "failing on main" tests already pass
on main; the obvious way to build the re-scan is quadratic in time; the comparison rule would flag a
correct change; and some new over-scrubbing needs the author's acceptance.

## Findings

### 1. Several "tests first, each failing on main" cases already pass on main (blocker for the brief)

Evidence (default `scrub`, value `Zk81mq7Ttr`):
- `settings = API_KEY=<v>` gives `settings = API_KEY=[secret]`. The prose pass catches `API_KEY=`.
- `  db: password=<v>` gives `  db: password=[secret]` (prose pass).
- In a URL query, `api_key=`, `token=` and `password=` are scrubbed whether they come first or not
  (prose pass). Every key that is not first is scrubbed because `&` ends the outer value, so the next
  key is matched fresh.
- `https://host/path?client_secret=<v>&x=1` gives `?[secret]&x=1`. The entropy pass catches
  `client_secret=<v>` because it is 24 characters long. With `abc12345` it leaks.
- Value length also hides the leak: `config: DB_PASSWORD=Zk81mq7TtrXq9` (13 characters) gives `config: [secret]`
  by entropy. Only a short value leaks.

Why each case leaks on main:

| Case | Leaks on main? | Cause |
|---|---|---|
| `config: DB_PASSWORD=`, `env:DB_PASSWORD=`, `cfg:a:b:DB_PASSWORD=` | yes | assign (outer name kept and consumed); prose misses `_PASSWORD` |
| `curl https://x.io/api?access_token=`, `url: https://…?access_token=`, `export URL=https://…?access_token=` | yes | assign (`https:` taken as the name); prose misses `_token` |
| `{"cmd": "DB_PASSWORD=<v> npm start"}`, `{"env": "DB_PASSWORD=<v>"}`, `env: {DB_PASSWORD: <v>}` | yes | assign (quoted or plain outer value kept) |
| `?client_secret=<short>`, `?auth_token=<v>` first in the query | yes | assign; prose misses; entropy only when 24 or more characters |
| `the password is monkey53\dragon93` | yes, the tail | prose: its value stops at `\` |
| `settings = API_KEY=`, `db: password=`, URL `api_key/token/password` | no by default | prose catches |

The cases the prose pass catches leak when the prose pass is off: `scrub(..., use_prose=False)`, which
`common.scrubbed_fields` and the deny line in `failures.py:661` use. With the prose pass off, all six
cases in the last row come out unchanged on main, and the re-scan scrubs them.

**Change wanted:**
- Split the tests in two. (a) Tests that fail on main: the "yes" rows, with values of 8 to 10 characters, so
  that `name=value` stays under 24 characters, or with `use_entropy=False`. (b) The prose-caught cases,
  run with `use_prose=False` and `use_entropy=False`. They fail on main that way.
- Keep the default-`scrub` versions as pins that pass on both main and the branch, and label them that way.
- Replace `settings = API_KEY=` with `settings = DB_PASSWORD=`, and `  db: password=` with
  `  db: db_password=`, in the failing group.
- Fix the value length used by the tests that generate their values at run time.

### 2. The obvious re-scan is quadratic in time (must change)

Evidence: in my prototype, a kept match makes the search start again at the start of its value. On a
chain of names, every nested match reads its value again to the same end. `scrub("a=" * 25000)` takes
1.10 s on the prototype and 0.006 s on main; `"x:x=" * 12500` takes 1.10 s against 0.006 s;
`"n=" + "abcdefgh=" * 5500` takes 0.245 s against 0.004 s. That is about 4n²/10⁹ s, so a 1 MB text
would take minutes. `scrub` runs in hooks (`scope`, `enforce`, `failures`, `backstop`), and twice
when `max_len` cuts the text. Chains of other shapes stay linear (`"a: " * 17000` 0.034 s; URL query
lists 0.025 s).

**Change wanted:** the task should require the re-scan to stay linear and add a timing gate. On 50 KB
`a=` and `x:x=` chains, a chain of `token=[secret]`, and the PR #57 review's adversarial strings,
the branch must stay within a small constant of main (for example under 0.05 s each). The mechanism
I recommend is in finding 3.

### 3. The mechanism (recommendation)

- Replace `_ASSIGN.sub(assign, text)` with a search loop over the **whole** string. Do not run a
  recursive `_ASSIGN.sub` on the value substring. `assign` reads `m.string` for `_tail_end`, for the
  `_BEARER_TAIL` lookahead and for the `_LOCATION` check. On a substring, the inner match cannot see
  the tail that comes after the outer value: `env:DB_PASSWORD=Zk81;tail` would keep `;tail`, and
  `Authorization: Bearer <tok>` nested in a value would be judged wrongly. In my loop prototype, which
  reads the whole string, `env:DB_PASSWORD=Zk81;tail` gives `env:DB_PASSWORD=[secret]`, and
  `config: DB_PASSWORD=Zk81mq|mysql -u r -phunter42` gives `…=[secret] -u r -p[secret]`. So the
  private tail mark and `_eat_tails` keep working unchanged.
- To stay linear: when a match is kept, scan the span of its value once, with a regex for the name
  part alone (group 1 of `_ASSIGN`: optional `export`, optional quote, name, `[:=]`). A name that is
  not secret only moves the scan past that name. For a secret name, run `_ASSIGN.match(text, start)`
  and `assign`. If it scrubs, emit the result and continue after it. Once the value span is done,
  continue after the outer match. Python's lookbehind can see characters before `pos`, so
  `(?<![A-Za-z0-9_])` still holds.
- Re-scan quoted values too (the JSON rows of finding 1). The task's "kept value" should say "quoted or
  plain".
- Recursion and double scrubbing are safe. The loop only moves forward, and a nested
  `[secret]` is kept by `bare.startswith(SECRET)`. Over 128 outputs, `scrub(scrub(x)) == scrub(x)` held
  for every one, and no private-use mark appeared under `max_len` 8, 15 or 25.
- There is no URL pass to reuse. The only URL rule is the `url credentials` token
  (`scheme://user:pass(at)`). The re-scan is the URL mechanism.
- Prose backslash: in `prose`, when the value is not quoted, compute `_tail_end(m.string, m.end())`
  and add `mark` after `SECRET`, as `assign` and `flag` already do. In my prototype, this closes
  `monkey53\dragon93` and adds no failure.

### 4. The comparison rule would reject a correct change (must change)

Evidence: on main, the entropy pass sometimes swallows a name together with its value. The re-scan now
scrubs the value as an assignment, so the name comes back. Each of these output pairs keeps the secret
removed:
- `?client_secret=<v>&x=1`: `?[secret]&x=1` becomes `?client_secret=[secret]&x=1`;
- `docker run -e=DB_PASSWORD=<v> img`: `docker run [secret] img` becomes `-e=DB_PASSWORD=[secret]`;
- `--env=DB_PASSWORD=<v>`: `[secret]` becomes `--env=DB_PASSWORD=[secret]`;
- `X-Amz-Signature=`, `refresh_token=`, `id_token_hint=`, and `JAVA_OPTS=-Djavax.net.ssl.keyStorePassword=`
  behave the same way.

Under "the only allowed difference is more scrubbing", each of these counts as less scrubbing.

**Change wanted:** define the check exactly. Every letter-and-digit word that main removed from a
value stays removed on the branch. A secret-named key that main swallowed together with its value may
reappear in front of `[secret]`. No private-use character may appear in any output. Any other word
that comes back is a finding.

### 5. New over-scrubbing the author has to accept or refuse (decision)

Evidence: the re-scan applies main's top-level rule at nested positions. On main, each of these is
already scrubbed when it stands alone (`token_ttl=3600` gives `token_ttl=[secret]`, for example). Inside
a URL or behind another name, main kept them; the prototype now scrubs them:
- OAuth and plain URLs: `?token_type=bearer`, `?token_type_hint=access_token`, `?auth_type=rerequest`,
  `?session_id=abc123def`, `?key=<api key>`;
- configs: `config: password_policy=strict`, `config: token_ttl=3600`, `config: secret_name=prod-db`,
  `settings: api_key_header=X-Api-Key`, `k8s: secretKeyRef: name=db`;
- prose with a keyword before a Windows path: `the secret is C:\Users\x\key.pem` becomes
  `the secret is [secret]`.

The task's must-stay list holds in the prototype: `?page=2&sort=asc`, `?state=xyz`,
`?redirect_uri=…`, `--flag=value`, `NODE_ENV=production`, `config: debug=true`, `C:\Users\x`,
`the password is in C:\Users\x`, `time: 12:30:45`, `image: nginx:1.25`, `labels: app=web,tier=db`,
`env:DB_PASSWORD=$DB_PASSWORD`, `config: DB_PASSWORD=${DB_PASSWORD}`, and every test in
`test_secrets_falsepos`.

**Change wanted:** the author either accepts these as "the same rule as at top level" or refuses
them. If they are accepted, add them to the task as accepted over-scrubbing, pinned in tests with
the date, as PR #57 did. If any is refused, that is a change to `is_secret_name` and belongs in
another lane.

### 6. Further leaks of the same family: add them as must-change tests

Each comes out unchanged on main (default scrub, short value) and is scrubbed by the prototype:
`cfg:a:b:DB_PASSWORD=<v>`, `url: https://x.io/?access_token=<v>`, `export URL=https://…?access_token=<v>`,
`{"url": "https://x.io/?access_token=<v>"}`, `{"cmd": "DB_PASSWORD=<v> npm start"}`,
`{"env": "DB_PASSWORD=<v>"}`, `env: {DB_PASSWORD: <v>}`, `https://a.io/?auth_token=<v>`,
`https://a.io/?client_secret=abc12345`, `env:DB_PASSWORD=<v>;tail` (the tail is eaten too).

Already scrubbed on main, so they are pins that must stay green:
- connection strings: `postgres://u:p(at)h`, `mongodb+srv://u:p(at)h`, `DATABASE_URL=postgres://…`,
  `Server=h;…;Password=<v>;`, `Driver={ODBC};Server=h;Pwd=<v>;`, `conn: "Server=h;Password=<v>"`, and
  `jdbc:postgresql://h/d?user=u&password=<v>`;
- headers: `X-Token: a=<v>`, `Authorization: token=<v>`, `Cookie: a=1; session_token=<v>`;
- key=value lists in prose: `Set A=1 B=2 DB_PASSWORD=<v> in CI`.

Out of this family, and leaking on both main and the prototype: `redis://:<v>@h:6379` (an empty user,
which the `url credentials` pattern needs to be non-empty) and `https://a.io/?sig=<v>`. Record them as
another lane. Do not build them here.

### 7. The prose tail inherits PR #57's escape stop (known limit to pin)

Evidence: `_TAIL_UNIT` stops before `\n`, `\t` and `\r`. With the same rule, `token is ab12\tiger99` and
`the password is monkey53\nightowl` keep `\tiger99` and `\nightowl`. **Change wanted:** name this a
known limit and pin it in a test, as PR #57 did for `PASSWORD=abc\ndef`.

### 8. Existing tests that pin today's output: none breaks, one comment goes stale (info)

Evidence: the full suite passes on the prototype. No test pins the nested leak, the URL leak or
`[secret]\dragon93`. `tests/test_s8_fix_secret_tail.py:142` skips the prose case for `\`, with the
comment "the prose pass stops at a backslash on main too". After the fix the comment is out of date,
but the test does not get weaker. The file is protected, so leave it unchanged, and mention the
comment in the audit.

### 9. Scope (info)

The task builds nothing beyond finding 8 and the hardening row it cites. The prose backslash tail
has a different cause (the prose pass) and comes from the second hardening row, not from finding 8.
It is small and touches the same file, so it can stay in this lane. The task should say that it is a
second cause, so the mutation in step 5 still points at the re-scan alone. Neutering the prose tail
should fail only the backslash tests.
