#!/usr/bin/env bash
# List every tmux pane in one call: target, role label, foreground command,
# working directory and the last non-empty output line.
# Usage: find-sessions.sh [-L socket-name | -S socket-path] [-s session] [--json]
set -u

usage() { echo "usage: $0 [-L name | -S path] [-s session] [--json]" >&2; exit 2; }

tmux_args=()
session=""
json=0
while [ $# -gt 0 ]; do
  case "$1" in
    -L|-S) [ $# -ge 2 ] || usage; tmux_args+=("$1" "$2"); shift 2 ;;
    -s) [ $# -ge 2 ] || usage; session="$2"; shift 2 ;;
    --json) json=1; shift ;;
    -h|--help) usage ;;
    *) usage ;;
  esac
done

command -v tmux >/dev/null 2>&1 || { echo "error: tmux is not installed" >&2; exit 2; }

fmt='#{session_name}:#{window_index}.#{pane_index}	#{@role}	#{pane_current_command}	#{pane_current_path}'
if [ -n "$session" ]; then
  panes=$(tmux ${tmux_args[@]+"${tmux_args[@]}"} list-panes -s -t "$session" -F "$fmt" 2>&1) || { echo "error: $panes" >&2; exit 1; }
else
  panes=$(tmux ${tmux_args[@]+"${tmux_args[@]}"} list-panes -a -F "$fmt" 2>&1) || { echo "error: no tmux server or sessions ($panes)" >&2; exit 1; }
fi

first=1
[ "$json" -eq 1 ] && printf '['
while IFS=$'\t' read -r target role cmd path; do
  [ -n "$target" ] || continue
  last=$(tmux ${tmux_args[@]+"${tmux_args[@]}"} capture-pane -t "$target" -p 2>/dev/null | awk 'NF{l=$0} END{print l}')
  if [ "$json" -eq 1 ]; then
    [ "$first" -eq 1 ] || printf ','
    first=0
    python3 - "$target" "$role" "$cmd" "$path" "$last" <<'PY'
import json, sys
k = ["target", "role", "command", "path", "last_line"]
print(json.dumps(dict(zip(k, sys.argv[1:])), ensure_ascii=False), end="")
PY
  else
    printf '%s\trole=%s\tcmd=%s\tpath=%s\tlast=%s\n' "$target" "${role:--}" "$cmd" "$path" "$last"
  fi
done <<< "$panes"
[ "$json" -eq 1 ] && printf ']\n'
exit 0
