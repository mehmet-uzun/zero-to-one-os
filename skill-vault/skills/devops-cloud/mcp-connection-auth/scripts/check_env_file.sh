#!/usr/bin/env bash
# Usage: check_env_file.sh <env-file> KEY [KEY...]
# Reports set / placeholder / missing per key. Never prints values.
# Exit 0 when every key is set, 1 otherwise, 2 on usage error.
set -u
[ $# -ge 2 ] || { echo "usage: $0 <env-file> KEY [KEY...]" >&2; exit 2; }
file=$1; shift
[ -f "$file" ] || { echo "no such file: $file" >&2; exit 2; }
bad=0
for key in "$@"; do
  line=$(grep -E "^[[:space:]]*(export[[:space:]]+)?${key}=" "$file" | tail -n 1)
  if [ -z "$line" ]; then
    echo "$key: missing"; bad=1; continue
  fi
  val=${line#*=}
  val=${val%\"}; val=${val#\"}; val=${val%\'}; val=${val#\'}
  case "$val" in
    ""|PASTE_*|CHANGE_ME*|your_*|YOUR_*|xxx*|\<*\>) echo "$key: placeholder"; bad=1 ;;
    *) echo "$key: set (${#val} chars)" ;;
  esac
done
perm=$(stat -f '%Lp' "$file" 2>/dev/null || stat -c '%a' "$file" 2>/dev/null)
case "${perm:-}" in 600|400) ;; *) echo "warning: $file permissions ${perm:-unknown}, expected 600" >&2 ;; esac
exit $bad
