#!/usr/bin/env bash
# Capture one page at several widths with headless Chrome (no user profile, no login state).
# Usage: responsive_shots.sh <html-file-or-url> <out-dir> [width...]   (default widths: 375 768 1440)
set -euo pipefail
[[ $# -ge 2 ]] || { echo "usage: $0 <html-file-or-url> <out-dir> [width...]" >&2; exit 1; }
SRC="$1"; OUT="$2"; shift 2
WIDTHS=("$@"); [[ ${#WIDTHS[@]} -gt 0 ]] || WIDTHS=(375 768 1440)
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
mkdir -p "$OUT"
for w in "${WIDTHS[@]}"; do
  python3 "$HERE/html_shot.py" "$SRC" -o "$OUT/page-${w}.png" --width "$w" --height 800 --full-page
done
