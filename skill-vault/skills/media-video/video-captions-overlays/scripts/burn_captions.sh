#!/usr/bin/env bash
# Burn an ASS or SRT caption file into a video with ffmpeg. The source file is never modified.
#
# Usage:
#   burn_captions.sh <video> <captions.ass|captions.srt> <out.mp4>
#   PREVIEW_AT=5.0 burn_captions.sh <video> <captions> <out.jpg>    # one preview frame instead of a render
#
# Env: CRF (default 18), FONTSDIR (optional directory with .ttf/.otf files).
# Requires: ffmpeg built with libass (filters "ass" and "subtitles").
# Exit codes: 0 ok, 2 bad usage, 3 ffmpeg lacks libass.
set -euo pipefail

if [ "$#" -ne 3 ]; then
  sed -n '2,10p' "$0" | sed 's/^# \{0,1\}//'
  exit 2
fi
video=$1; subs=$2; out=$3
[ -f "$video" ] || { echo "missing video: $video" >&2; exit 2; }
[ -f "$subs" ] || { echo "missing captions: $subs" >&2; exit 2; }
[ "$(cd "$(dirname "$video")" && pwd)/$(basename "$video")" != "$(cd "$(dirname "$out")" && pwd)/$(basename "$out")" ] \
  || { echo "output must differ from the source video" >&2; exit 2; }

if ! ffmpeg -hide_banner -filters 2>/dev/null | grep -qE ' (ass|subtitles) '; then
  echo "ffmpeg has no libass (filters 'ass'/'subtitles' missing)." >&2
  echo "Install an ffmpeg build with libass, or rasterize each caption to a transparent PNG and use the overlay filter (see SKILL.md, plain path)." >&2
  exit 3
fi

# Run from the captions directory so the filter path needs no escaping.
subdir=$(cd "$(dirname "$subs")" && pwd)
subname=$(basename "$subs")
case "$subname" in
  *[\'\\:,\[\]]*) echo "caption file name must not contain quotes, colons, commas, brackets or backslashes: $subname" >&2; exit 2 ;;
esac
case "$subname" in
  *.ass) filter="ass=${subname}" ;;
  *) filter="subtitles=${subname}" ;;
esac
[ -n "${FONTSDIR:-}" ] && filter="${filter}:fontsdir=$(cd "$FONTSDIR" && pwd)"

abs_video=$(cd "$(dirname "$video")" && pwd)/$(basename "$video")
mkdir -p "$(dirname "$out")"
abs_out=$(cd "$(dirname "$out")" && pwd)/$(basename "$out")

cd "$subdir"
if [ -n "${PREVIEW_AT:-}" ]; then
  ffmpeg -hide_banner -loglevel error -y -ss "$PREVIEW_AT" -i "$abs_video" -vf "$filter" -frames:v 1 -q:v 2 "$abs_out"
else
  ffmpeg -hide_banner -loglevel error -y -i "$abs_video" -vf "$filter" \
    -c:v libx264 -preset medium -crf "${CRF:-18}" -pix_fmt yuv420p -c:a copy -movflags +faststart "$abs_out"
fi
echo "wrote $abs_out"
