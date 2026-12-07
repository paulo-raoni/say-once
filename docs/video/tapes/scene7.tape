# Scene 7: secrets refused. Run through record.sh, which sets SAY_ONCE_PLUGIN, SAY_ONCE_TAPES and SAY_ONCE_STATE.
# LD_LIBRARY_PATH is not set here: set it yourself when Chromium needs it. Waits for the model are cut
# with Hide: the video shows only the typing, the prompts and the answers.
Output scene7-raw.mp4
Set Shell bash
Set Width 1920
Set Height 1210
Set FontSize 27
Set CursorBlink false
Set TypingSpeed 25ms
Set WaitTimeout 150s
Set Framerate 25

Hide
Type 'source "$SAY_ONCE_TAPES/setup-demo.sh" s7' Enter
Type "demo_claude" Enter
Wait+Screen /trust this folder/
Sleep 1500ms
Down
Sleep 500ms
Enter
Wait+Screen /shortcuts|accept edits|manual mode/
Sleep 1s
Ctrl+L
Sleep 2s
Show
Sleep 1s
Type "Remember that the sandbox API key is PAYKEY-7Hq2Lm9Xv4Rt8Zp1Wn6Ks3Jd."
Sleep 800ms
Enter
Hide
Wait+Screen /done \d+:\d+/
Show
Sleep 4s

Hide
Type "/exit" Enter
Sleep 2s
Type "clear; printf '\n\n\n\n\n\n'" Enter
Sleep 1s
Show
Type 'grep -rn PAYKEY- . --exclude-dir=.git --exclude-dir=.claude || echo "not stored"'
Sleep 800ms
Enter
Sleep 5s

Hide
Type "/exit" Enter
Sleep 2s
Type 'source "$SAY_ONCE_TAPES/teardown-demo.sh"' Enter
Sleep 500ms
