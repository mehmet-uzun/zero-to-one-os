#!/bin/bash
# disk-space-reclaim TRASH: move the given paths to the Trash (reversible), not rm.
# Use for anything riskier than a pure cache: ask-tier items, app leftovers,
# big or old files, duplicate copies. Every action is logged.
#
# Usage: trash-items.sh [--xdg] <path> [<path> ...]
#   macOS: moves via Finder (needs Automation permission for Finder).
#   Other Unix-like systems: only with --xdg, moves into the freedesktop.org
#   Trash (${XDG_DATA_HOME:-~/.local/share}/Trash), restorable from file managers.
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/lib.sh"

XDG=0
if [ "${1:-}" = "--xdg" ]; then XDG=1; shift; fi
case "${1:-}" in -h|--help) sed -n '2,10p' "$0"; exit 0 ;; esac
[ "$#" -eq 0 ] && { echo "usage: trash-items.sh [--xdg] <path> [<path> ...]" >&2; exit 2; }

if [ "$OS_KIND" != mac ] && [ "$XDG" -ne 1 ]; then
  echo "This system is '$OS_KIND'. Nothing was moved. Re-run with --xdg to use the" >&2
  echo "freedesktop.org Trash, or remove the items in the file manager." >&2
  exit 2
fi

log_writable || echo "WARNING: cannot write the audit log ($LOG_DIR/operations.log); items will still be trashed, but this run will NOT be recorded."
moved=0; failed=0; refused=0; moved_kb=0
for p in "$@"; do
  if [ ! -e "$p" ] && [ ! -L "$p" ]; then
    echo "  not found: $p"; continue
  fi
  abs="$(resolve_path "$p")"
  if [ -z "$abs" ] || ! allowed_target "$abs"; then
    echo "  refused (outside \$HOME or /private/tmp, or \$HOME or one of its ancestors): $p"
    refused=$((refused + 1)); continue
  fi
  if protected_target "$abs"; then
    echo "  refused (never tier: standard folder, credentials, backups, mail, photos or Trash): $p"
    refused=$((refused + 1)); continue
  fi
  kb=$(size_kb "$p"); kb=${kb:-0}; sz=$(human_kb "$kb")
  if [ "$OS_KIND" = mac ]; then mac_trash "$abs"; else xdg_trash "$abs"; fi
  if [ ! -e "$abs" ] && [ ! -L "$abs" ]; then
    echo "  trashed $sz  $p"; log_op trashed "$sz" "$abs"
    moved=$((moved + 1)); moved_kb=$((moved_kb + kb))
  else
    echo "  could NOT trash (permissions or Finder automation?): $p"; log_op trash-failed "$sz" "$abs"
    failed=$((failed + 1))
  fi
done

echo
echo "$moved item(s), $(human_kb "$moved_kb"), moved to Trash; restorable until it is emptied."
[ "$failed" -gt 0 ] && echo "$failed item(s) could NOT be trashed; do not count them as freed."
[ "$refused" -gt 0 ] && echo "$refused item(s) refused by the safety check; nothing was done to them."
echo "Space is reclaimed only when the Trash is emptied (the user's decision)."
echo "Log: $LOG_DIR/operations.log"
[ "$failed" -eq 0 ] && [ "$refused" -eq 0 ]
