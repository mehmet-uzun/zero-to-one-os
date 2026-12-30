#!/usr/bin/env bash
# Render a p5.js sketch to MP4 (and optionally GIF): headless frames -> ffmpeg.
#
# Usage:
#   bash scripts/render.sh sketch.html out.mp4 [options]
# Options:
#   --width N        canvas/viewport width (default 1920)
#   --height N       canvas/viewport height (default 1080)
#   --fps N          frames per second (default 30)
#   --duration N     seconds, integer (default 10)
#   --quality N      x264 CRF 0-51, lower is better (default 18)
#   --query STR      page query string, e.g. "capture=1&seed=42"
#   --gif FILE       also write a GIF (palettegen, max 640 px wide)
#   --keep-frames DIR  copy the PNG frames to DIR
#   --frames-only    capture frames to --keep-frames DIR, skip encoding
#   --gl swiftshader software WebGL for headless (blank WEBGL canvas)
# The sketch must call noLoop() in setup() and set window._p5Ready = true for
# frame-exact capture (templates do this when opened with ?capture=1).
# Requires: node + puppeteer (see export-frames.js), ffmpeg.

set -euo pipefail

usage() { sed -n '2,20p' "$0"; exit 1; }
[[ $# -ge 2 ]] || usage
INPUT="$1"; OUTPUT="$2"; shift 2

WIDTH=1920; HEIGHT=1080; FPS=30; DURATION=10; CRF=18; QUERY=""; GIF=""; KEEP=""; FRAMES_ONLY=false; GL=""
while [[ $# -gt 0 ]]; do
  case "$1" in
    --width) WIDTH="$2"; shift 2 ;;
    --height) HEIGHT="$2"; shift 2 ;;
    --fps) FPS="$2"; shift 2 ;;
    --duration) DURATION="$2"; shift 2 ;;
    --quality) CRF="$2"; shift 2 ;;
    --query) QUERY="$2"; shift 2 ;;
    --gif) GIF="$2"; shift 2 ;;
    --keep-frames) KEEP="$2"; shift 2 ;;
    --frames-only) FRAMES_ONLY=true; shift ;;
    --gl) GL="$2"; shift 2 ;;
    *) echo "Unknown option: $1" >&2; usage ;;
  esac
done

for n in "$WIDTH" "$HEIGHT" "$FPS" "$DURATION" "$CRF"; do
  [[ "$n" =~ ^[0-9]+$ ]] || { echo "Numeric options must be integers, got: $n" >&2; exit 1; }
done
[[ -f "$INPUT" ]] || { echo "Input not found: $INPUT" >&2; exit 1; }
command -v node >/dev/null 2>&1 || { echo "Error: Node.js required" >&2; exit 1; }
if [[ "$FRAMES_ONLY" == false ]]; then
  command -v ffmpeg >/dev/null 2>&1 || { echo "Error: ffmpeg required" >&2; exit 1; }
fi
if [[ "$FRAMES_ONLY" == true && -z "$KEEP" ]]; then
  echo "--frames-only needs --keep-frames DIR" >&2; exit 1
fi

TOTAL=$((FPS * DURATION))
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
FRAME_DIR="$(mktemp -d "${TMPDIR:-/tmp}/p5frames.XXXXXX")"
trap 'rm -rf -- "$FRAME_DIR"' EXIT

echo "Render: $INPUT -> $OUTPUT  ${WIDTH}x${HEIGHT}  ${FPS}fps  ${DURATION}s (${TOTAL} frames)  CRF $CRF"

EXTRA=()
[[ -n "$QUERY" ]] && EXTRA+=(--query "$QUERY")
[[ -n "$GL" ]] && EXTRA+=(--gl "$GL")
node "$SCRIPT_DIR/export-frames.js" "$INPUT" --output "$FRAME_DIR" \
  --width "$WIDTH" --height "$HEIGHT" --frames "$TOTAL" --fps "$FPS" ${EXTRA[@]+"${EXTRA[@]}"}

if [[ -n "$KEEP" ]]; then
  mkdir -p "$KEEP"
  cp "$FRAME_DIR"/frame-*.png "$KEEP"/
  echo "Frames copied to $KEEP"
fi
if [[ "$FRAMES_ONLY" == true ]]; then
  echo "Encode later: ffmpeg -framerate $FPS -i $KEEP/frame-%04d.png -c:v libx264 -crf $CRF -pix_fmt yuv420p out.mp4"
  exit 0
fi

# yuv420p needs even dimensions; pad rather than scale.
ffmpeg -y -loglevel error -framerate "$FPS" -i "$FRAME_DIR/frame-%04d.png" \
  -vf "pad=ceil(iw/2)*2:ceil(ih/2)*2" -c:v libx264 -preset slow -crf "$CRF" \
  -pix_fmt yuv420p -movflags +faststart "$OUTPUT"

if [[ -n "$GIF" ]]; then
  ffmpeg -y -loglevel error -framerate "$FPS" -i "$FRAME_DIR/frame-%04d.png" \
    -vf "fps=$(( FPS < 15 ? FPS : 15 )),scale='min(640,iw)':-1:flags=lanczos,split[a][b];[a]palettegen=max_colors=256[p];[b][p]paletteuse=dither=bayer:bayer_scale=3" \
    -loop 0 "$GIF"
  echo "GIF: $GIF"
fi

echo "Done: $OUTPUT ($(du -h "$OUTPUT" | cut -f1)), ${DURATION}s at ${FPS}fps"
