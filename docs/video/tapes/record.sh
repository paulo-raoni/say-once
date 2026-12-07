#!/usr/bin/env bash
# Record the demo scenes from real, interactive Claude Code sessions and build the 1080p raw material.
# Needs vhs, ttyd, ffmpeg and a signed-in `claude` (the normal config is used). Usage:
#   docs/video/tapes/record.sh record 1 2 3 4 5 6 7   # record scenes into $SAY_ONCE_WORK (raw mp4s)
#   docs/video/tapes/record.sh build                   # crop, caption, join into $SAY_ONCE_OUT/raw/
# build writes only into $SAY_ONCE_OUT/raw/ (default $HOME/say-once-demo/raw/): say-once-demo-1080p.mp4
# (the whole video, captions on), clips/<n>-<name>.mp4 (one per scene, no caption band, calm first and
# last second) and stills/*.png (no caption band; the frames are listed in stills.txt).
# The 1000x804 placeholder (2:47) came from the tapes of commit 884a2fc; this script never writes it.
# Scene 5 continues the project of scene 1: record 1 and 5 one after the other, 1 first.
# If vhs's Chromium cannot start for lack of libnss3 and libnspr4, unpack them into a folder and set
# LD_LIBRARY_PATH to it before running (never inside a tape). Model replies differ from take to take:
# look at each scene, and record it again if it did not show what its caption says.
# Size math: the picture is 1920 wide. Height = 1080 - band + crop = 1080 - 70 + 200 = 1210 (tapes:
# Set Width 1920, Set Height 1210, FontSize 27). The crop is even, and the 1010 px left plus the
# 70 px caption band is exactly 1920x1080.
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
  # The Claude Code start header (plan, folder) is the top 200 px at FontSize 27: it is cropped away,
  # never blurred. Measured on the first frame of a Claude Code 2.1.337 session (header text ends at
  # about y=185, plus a margin); look at the first frame again if the version or the font size changes.
  # The last frame is held for $pad seconds so the answer can be read. A 70 px band under the crop
  # carries the caption (28 px text).
  crop=200; band=70; bg=0x141414
  out=${SAY_ONCE_OUT:-$HOME/say-once-demo}/raw   # outside the repo: the video is hosted elsewhere, never committed
  mkdir -p "$out/clips" "$out/stills"
  names=(x remember bring-back end learn-from-failures keep-short block secrets)
  while IFS='|' read -r n pad caption; do
    base="crop=iw:ih-$crop:0:$crop"
    ffmpeg -nostdin -y -loglevel error -i "scene$n-raw.mp4" -vf \
      "$base,tpad=stop_mode=clone:stop_duration=$pad,pad=iw:ih+$band:0:0:color=$bg,drawtext=fontfile=$font:text='$caption':fontsize=28:fontcolor=0xe8c170:x=40:y=h-52" \
      -c:v libx264 -crf 20 -pix_fmt yuv420p -r 25 "scene$n.mp4"
    # The clip: no caption, the band area filled with the background, a calm frame held 1 s at each end.
    ffmpeg -nostdin -y -loglevel error -i "scene$n-raw.mp4" -vf \
      "$base,tpad=start_mode=clone:start_duration=1:stop_mode=clone:stop_duration=1,pad=iw:ih+$band:0:0:color=$bg" \
      -c:v libx264 -crf 20 -pix_fmt yuv420p -r 25 -movflags +faststart "$out/clips/$n-${names[$n]}.mp4"
  done < "$SAY_ONCE_TAPES/captions.txt"
  # Stills: scene|seconds into the raw scene|name (stills.txt). No caption band.
  while IFS='|' read -r n t name; do
    ffmpeg -nostdin -y -loglevel error -ss "$t" -i "scene$n-raw.mp4" -frames:v 1 -vf \
      "crop=iw:ih-$crop:0:$crop,pad=iw:ih+$band:0:0:color=$bg" "$out/stills/$name.png"
  done < "$SAY_ONCE_TAPES/stills.txt"
  # One drawtext per line: a text file with newlines draws a missing-glyph box at each line end.
  for card in title close; do
    vf=""; y=300
    while IFS= read -r line; do
      [ -n "$line" ] && vf="$vf${vf:+,}drawtext=fontfile=$font:text='$line':fontsize=42:fontcolor=white:x=120:y=$y"
      y=$((y + 64))
    done < "$SAY_ONCE_TAPES/$card.txt"
    ffmpeg -nostdin -y -loglevel error -f lavfi -i "color=c=$bg:s=1920x1080:d=7:r=25" -vf "$vf" \
      -c:v libx264 -crf 20 -pix_fmt yuv420p "$card.mp4"
  done
  : > list.txt
  for f in title scene1 scene2 scene3 scene4 scene5 scene6 scene7 close; do echo "file '$work/$f.mp4'" >> list.txt; done
  ffmpeg -y -loglevel error -f concat -safe 0 -i list.txt -c copy -movflags +faststart "$out/say-once-demo-1080p.mp4" ;;
esac
