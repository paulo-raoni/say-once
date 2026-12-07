#!/usr/bin/env bash
# Re-record docs/video/say-once-demo.mp4 from real, interactive Claude Code sessions.
# Needs vhs, ttyd, ffmpeg and a signed-in `claude` (the normal config is used). Usage:
#   docs/video/tapes/record.sh record 1 2 3 4 5 6 7   # record scenes into $SAY_ONCE_WORK (raw mp4s)
#   docs/video/tapes/record.sh build                   # crop, caption, join into $HOME/say-once-demo/say-once-demo.mp4
# Scene 5 continues the project of scene 1: record 1 and 5 one after the other, 1 first.
# If vhs's Chromium cannot start for lack of libnss3 and libnspr4, unpack them into a folder and set
# LD_LIBRARY_PATH to it before running (never inside a tape). Model replies differ from take to take:
# look at each scene, and record it again if it did not show what its caption says.
set -euo pipefail
root=$(cd "$(dirname "$0")/../../.." && pwd)
export SAY_ONCE_PLUGIN="$root/solution" SAY_ONCE_TAPES="$root/docs/video/tapes"
work=${SAY_ONCE_WORK:?set SAY_ONCE_WORK to an empty scratch folder}
export SAY_ONCE_STATE="$work/state"
mkdir -p "$work"
cd "$work"
font=/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf

case "${1:?record or build}" in
record)
  shift
  for n in "$@"; do
    tape="$SAY_ONCE_TAPES/scene$n.tape"
    if [ "$n" = 6 ]; then
      # The tape types the rule id, so make the project now, read the id, fill it into the tape.
      bash -c 'source "$SAY_ONCE_TAPES/setup-demo.sh" s6 >/dev/null'
      rule=$(sed -n 3p "$SAY_ONCE_STATE")
      sed "s/__RULE__/$rule/g" "$tape" > "$work/scene6.tape"
      tape="$work/scene6.tape"
    fi
    vhs "$tape"
  done ;;
build)
  # The Claude Code start header (plan, folder) is the top 146 px: it is cropped away, never blurred.
  # 146 is the header height of Claude Code 2.1.337 plus the margin; look at the first frame again
  # if the version changes. The last frame is held for $pad seconds so the answer can be read. A 50 px band under the crop carries the caption.
  while IFS='|' read -r n pad caption; do
    ffmpeg -nostdin -y -loglevel error -i "scene$n-raw.mp4" -vf \
      "crop=iw:ih-146:0:146,tpad=stop_mode=clone:stop_duration=$pad,pad=iw:ih+50:0:0:color=0x141414,drawtext=fontfile=$font:text='$caption':fontsize=20:fontcolor=0xe8c170:x=30:y=h-36" \
      -c:v libx264 -crf 23 -pix_fmt yuv420p -r 25 "scene$n.mp4"
  done < "$SAY_ONCE_TAPES/captions.txt"
  # One drawtext per line: a text file with newlines draws a missing-glyph box at each line end.
  for card in title close; do
    vf=""; y=200
    while IFS= read -r line; do
      [ -n "$line" ] && vf="$vf${vf:+,}drawtext=fontfile=$font:text='$line':fontsize=22:fontcolor=white:x=60:y=$y"
      y=$((y + 34))
    done < "$SAY_ONCE_TAPES/$card.txt"
    ffmpeg -nostdin -y -loglevel error -f lavfi -i "color=c=0x141414:s=1000x804:d=7:r=25" -vf "$vf" \
      -c:v libx264 -crf 23 -pix_fmt yuv420p "$card.mp4"
  done
  : > list.txt
  for f in title scene1 scene2 scene3 scene4 scene5 scene6 scene7 close; do echo "file '$work/$f.mp4'" >> list.txt; done
  out=${SAY_ONCE_OUT:-$HOME/say-once-demo}   # outside the repo: the video is hosted elsewhere, never committed
  mkdir -p "$out"
  ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy -movflags +faststart "$out/say-once-demo.mp4" ;;
esac
