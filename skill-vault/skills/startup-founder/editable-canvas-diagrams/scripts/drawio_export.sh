#!/usr/bin/env bash
# Export .drawio files with the draw.io desktop CLI and verify every output.
#
# Usage:
#   bash drawio_export.sh [-f png|svg|pdf|jpg] [-s SCALE] [-o OUTPUT] [--no-transparent] FILE.drawio [...]
#
# Defaults: PNG at scale 2 with a transparent background, written next to the
# input as <name>.drawio.<format>. -o is allowed only with a single input.
# The script never stages, commits or deletes project files.
#
# Exit code: 0 when every export succeeded, 1 when any failed, 2 on usage error,
# 3 when no draw.io CLI was found.

set -u

fmt="png"
scale="2"
out=""
transparent=1
files=()

usage() { sed -n '2,13p' "$0" | sed 's/^# \{0,1\}//'; }

while [ $# -gt 0 ]; do
  case "$1" in
    -f) fmt="${2:-}"; shift 2 ;;
    -s) scale="${2:-}"; shift 2 ;;
    -o) out="${2:-}"; shift 2 ;;
    --no-transparent) transparent=0; shift ;;
    -h|--help) usage; exit 0 ;;
    -*) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) files+=("$1"); shift ;;
  esac
done

case "$fmt" in png|svg|pdf|jpg) ;; *) echo "unsupported format: $fmt" >&2; exit 2 ;; esac
case "$scale" in ''|*[!0-9.]*) echo "scale must be a number" >&2; exit 2 ;; esac
if [ ${#files[@]} -eq 0 ]; then usage >&2; exit 2; fi
if [ -n "$out" ] && [ ${#files[@]} -ne 1 ]; then echo "-o works with exactly one input" >&2; exit 2; fi

cli=""
for c in drawio draw.io "/Applications/draw.io.app/Contents/MacOS/draw.io"; do
  if command -v "$c" >/dev/null 2>&1; then cli="$(command -v "$c")"; break; fi
  if [ -x "$c" ]; then cli="$c"; break; fi
done
if [ -z "$cli" ]; then
  echo "draw.io desktop CLI not found (looked for drawio, draw.io and the macOS app bundle)." >&2
  echo "Install the draw.io desktop app, or open the file in the editor and export by hand." >&2
  exit 3
fi

status=0
for in_file in "${files[@]}"; do
  if [ ! -f "$in_file" ]; then echo "FAIL $in_file: no such file" >&2; status=1; continue; fi
  target="${out:-${in_file%.drawio}.drawio.$fmt}"
  args=(-x -f "$fmt" -o "$target")
  if [ "$fmt" = "png" ] || [ "$fmt" = "jpg" ]; then args+=(-s "$scale"); fi
  if [ "$fmt" = "png" ] && [ "$transparent" -eq 1 ]; then args+=(-t); fi
  err="$(mktemp "${TMPDIR:-/tmp}/drawio-export.XXXXXX")"
  "$cli" "${args[@]}" "$in_file" >/dev/null 2>"$err"
  rc=$?
  if [ $rc -ne 0 ] || [ ! -s "$target" ]; then
    echo "FAIL $in_file -> $target (exit $rc)" >&2
    sed 's/^/  stderr: /' "$err" >&2
    status=1
  else
    echo "OK $in_file -> $target ($(wc -c < "$target" | tr -d ' ') bytes)"
  fi
  rm -f "$err"
done
exit $status
