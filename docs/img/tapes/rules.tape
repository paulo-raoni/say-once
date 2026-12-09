# Rules PNG: three rules saved in the sample project, then /say-once:rules. Run through record.sh.
Output rules-raw.gif
Set Shell bash
Set Width 1000
Set Height 760
Set FontSize 15
Set WaitTimeout 150s
Set Framerate 10

Hide
Type 'source "$SAY_ONCE_TAPES/setup-demo.sh"' Enter
Type "demo_claude" Enter
Wait+Screen /trust this folder/
Sleep 1500ms
Down
Sleep 500ms
Enter
Wait+Screen /mode/
Sleep 1s
Type "Save three rules: never edit anything in generated/ because npm run gen builds it (that folder only, --path 'generated/**'); we use pnpm because the lockfile is shared; Marta decided we freeze releases on Fridays. Leave CLAUDE.md alone."
Sleep 800ms
Enter
# Accept the first Bash prompt with "don't ask again" so the other two saves run without a stop.
Wait+Screen /Do you want to proceed/
Sleep 1s
Down
Sleep 500ms
Enter
Wait+Screen /done \d+:\d+/
Sleep 1s
Type "/say-once:rules"
Sleep 800ms
Enter
Sleep 45s
Show
Sleep 1s
Screenshot rules-raw.png
Sleep 1s
Hide
Type "/exit" Enter
Sleep 2s
Type 'source "$SAY_ONCE_TAPES/teardown-demo.sh"' Enter
Sleep 500ms
