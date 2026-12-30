#!/usr/bin/env bash
# Serve a sketch folder on 127.0.0.1 so loadFont()/loadImage()/loadJSON() work (file:// blocks them).
#
# Usage:
#   bash scripts/serve.sh [port] [directory]
#   bash scripts/serve.sh                 # current folder on http://127.0.0.1:8080
#   bash scripts/serve.sh 3000 ./piece    # ./piece on http://127.0.0.1:3000
# Stop with Ctrl+C. Requires python3. Bound to localhost only.

set -euo pipefail
PORT="${1:-8080}"
DIR="${2:-.}"
[[ "$PORT" =~ ^[0-9]+$ ]] || { echo "Port must be a number" >&2; exit 1; }
[[ -d "$DIR" ]] || { echo "Not a directory: $DIR" >&2; exit 1; }
command -v python3 >/dev/null 2>&1 || { echo "python3 is required" >&2; exit 1; }

echo "Serving $(cd "$DIR" && pwd) at http://127.0.0.1:$PORT  (Ctrl+C to stop)"
exec python3 -m http.server "$PORT" --bind 127.0.0.1 --directory "$DIR"
