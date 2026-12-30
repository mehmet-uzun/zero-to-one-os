#!/usr/bin/env bash
# Check (and, once, request) macOS Screen Recording permission before a window or desktop capture.
set -euo pipefail

if [[ "$(uname)" != "Darwin" ]]; then
  echo "ensure_macos_permissions.sh only supports macOS" >&2
  exit 1
fi
command -v swift >/dev/null 2>&1 || { echo "swift is required (Xcode command line tools)" >&2; exit 1; }

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PERM_SWIFT="$SCRIPT_DIR/macos_permissions.swift"
MODULE_CACHE="${TMPDIR:-/tmp}/swift-module-cache"
mkdir -p "$MODULE_CACHE"

screen_capture_status() {
  local json
  json="$(swift -module-cache-path "$MODULE_CACHE" "$PERM_SWIFT" "$@")"
  python3 -c 'import json, sys; print("1" if json.loads(sys.argv[1]).get("screenCapture") else "0")' "$json"
}

if [[ "$(screen_capture_status)" == "1" ]]; then
  echo "Screen Recording permission already granted."
  exit 0
fi

cat <<'MSG'
Screenshots need macOS Screen Recording permission. macOS shows one system prompt;
approve it, or enable your terminal in System Settings > Privacy & Security > Screen Recording.
MSG
screen_capture_status --request >/dev/null || true

if [[ "$(screen_capture_status)" != "1" ]]; then
  echo "Screen Recording is still not granted. Enable it and rerun." >&2
  exit 2
fi
echo "Screen Recording permission granted."
