#!/usr/bin/env bash
# Poll a tmux pane until its output matches a pattern.
# Usage: wait-for-text.sh -t <session:window.pane> -p <regex> [-T seconds] [-i seconds] [-n lines] [-F] [-L name | -S path]
# -F treats the pattern as a fixed string instead of a regex.
# Exit codes: 0 matched (matching line printed), 1 timed out, 2 usage or tmux error.
set -u

usage() {
  echo "usage: $0 -t target -p regex [-T timeout=15] [-i interval=0.5] [-n lines=200] [-F] [-L name | -S path]" >&2
  exit 2
}

target=""; pattern=""; timeout=15; interval=0.5; lines=200; fixed=0
tmux_args=()
while getopts "t:p:T:i:n:L:S:Fh" opt; do
  case "$opt" in
    t) target="$OPTARG" ;;
    p) pattern="$OPTARG" ;;
    T) timeout="$OPTARG" ;;
    i) interval="$OPTARG" ;;
    n) lines="$OPTARG" ;;
    F) fixed=1 ;;
    L|S) tmux_args+=("-$opt" "$OPTARG") ;;
    *) usage ;;
  esac
done
[ -n "$target" ] && [ -n "$pattern" ] || usage
case "$timeout$lines" in *[!0-9]*) echo "error: -T and -n must be whole numbers" >&2; exit 2 ;; esac
command -v tmux >/dev/null 2>&1 || { echo "error: tmux is not installed" >&2; exit 2; }
tmux ${tmux_args[@]+"${tmux_args[@]}"} display-message -p -t "$target" '#{pane_id}' >/dev/null 2>&1 \
  || { echo "error: pane not found: $target" >&2; exit 2; }

end=$(( $(date +%s) + timeout ))
while :; do
  out=$(tmux ${tmux_args[@]+"${tmux_args[@]}"} capture-pane -t "$target" -p -S "-$lines" 2>/dev/null)
  if [ "$fixed" = 1 ]; then
    hit=$(printf '%s\n' "$out" | grep -F -- "$pattern" | tail -1)
  else
    hit=$(printf '%s\n' "$out" | grep -E -- "$pattern" | tail -1)
  fi
  if [ -n "$hit" ]; then printf '%s\n' "$hit"; exit 0; fi
  [ "$(date +%s)" -ge "$end" ] && break
  sleep "$interval"
done
echo "timeout: pattern not seen within ${timeout}s in $target" >&2
exit 1
