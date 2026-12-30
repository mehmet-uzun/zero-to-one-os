#!/usr/bin/env bash
# Scaffold a throwaway spike directory with a README that already holds the question and verdict template.
# Usage: new_spike.sh <slug> [--dir <base>] [--number NNN] ["Given ... when ... then ..."]
set -euo pipefail

usage() {
  cat <<'USAGE'
Usage: new_spike.sh <slug> [--dir <base>] [--number NNN] [question]
  slug      short kebab-case name, for example websocket-streaming
  --dir     base directory (default: ${TMPDIR:-/tmp}/spikes, outside any repository)
  --number  spike number (default: next free number in the base directory)
  question  Given/When/Then text recorded in the README
Prints the path of the created directory.
USAGE
}

slug=""; base="${TMPDIR:-/tmp}/spikes"; num=""; question="(write the Given / When / Then question here)"
while [ $# -gt 0 ]; do
  case "$1" in
    -h|--help) usage; exit 0 ;;
    --dir) base="${2:?--dir needs a value}"; shift 2 ;;
    --number) num="${2:?--number needs a value}"; shift 2 ;;
    -*) echo "unknown option: $1" >&2; usage >&2; exit 2 ;;
    *) if [ -z "$slug" ]; then slug="$1"; else question="$1"; fi; shift ;;
  esac
done
[ -n "$slug" ] || { usage >&2; exit 2; }
case "$slug" in *[!a-z0-9-]*|-*|*-) echo "slug must be lowercase letters, digits and hyphens" >&2; exit 2 ;; esac

mkdir -p "$base"
if [ -z "$num" ]; then
  last=$(ls -1 "$base" 2>/dev/null | sed -n 's/^\([0-9][0-9][0-9]\).*/\1/p' | sort | tail -n 1)
  num=$(printf '%03d' $((10#${last:-0} + 1)))
fi
dir="$base/$num-$slug"
[ ! -e "$dir" ] || { echo "already exists: $dir" >&2; exit 1; }
mkdir -p "$dir"
cat > "$dir/README.md" <<README
# $num: $slug

THROWAWAY SPIKE. Do not merge this code into production without a normal rewrite.

Question (Given / When / Then): $question
Approach: (two sentences)
How to run: (one command)

## Verdict: VALIDATED | PARTIAL | INVALIDATED
Evidence: (exact command, output or measurement)
What worked:
What failed or surprised us:
Edge case tried:
Recommendation: ship / adjust / avoid; next production step
README
echo "$dir"
