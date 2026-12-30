#!/bin/bash
# disk-space-reclaim CLEAN: removes ONLY the vetted safe tier (pure caches) on macOS.
# Never touches the ask/never tiers, app data, models, VMs or backups. Handles
# read-only files (chmod) and reports anything the OS protects instead of failing.
# Run survey.sh first and show the user. On other systems it runs the survey only.
#
# Usage: clean-safe.sh [--dry-run] [--trash] [--no-tools]
#   --dry-run   list what would be removed, with sizes; change nothing
#   --trash     move safe-tier items to the Trash instead of deleting them
#               (restorable; space returns only when the Trash is emptied)
#   --no-tools  skip the package-manager and simulator cleanups
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/lib.sh"

DRY=0; TRASH=0; TOOLS=1
for a in "$@"; do
  case "$a" in
    --dry-run)  DRY=1 ;;
    --trash)    TRASH=1 ;;
    --no-tools) TOOLS=0 ;;
    -h|--help)  sed -n '2,12p' "$0"; exit 0 ;;
    *) echo "unknown option: $a (see --help)" >&2; exit 2 ;;
  esac
done

if [ "$OS_KIND" != mac ]; then
  echo "clean-safe.sh deletes only on macOS; this system is '$OS_KIND'."
  echo "Falling back to the read-only survey. Clear caches here with each tool's own"
  echo "command (see references/cache-catalog.md) after the user approves."
  echo
  exec bash "$DIR/survey.sh"
fi
[ -n "${HOME:-}" ] && [ "$HOME" != "/" ] || { echo "HOME is unset or '/'; refusing." >&2; exit 2; }

total_kb=0; skipped=0; failed=0
if [ "$DRY" -eq 1 ]; then
  echo "DRY RUN: nothing will be changed."
else
  log_writable || echo "WARNING: cannot write the audit log ($LOG_DIR/operations.log); this run will NOT be recorded."
fi
if [ "$TRASH" -eq 1 ]; then
  echo "Moving safe caches to the Trash (restorable)..."
else
  echo "Clearing safe caches (pure caches only)..."
fi

collect "${SAFE_PATHS[@]}"
# bash 3.2 throws "unbound variable" on "${FOUND[@]}" when the array is empty
# under `set -u` (a machine with no developer caches). Guard the loop.
if [ "${#FOUND[@]}" -gt 0 ]; then
  for p in "${FOUND[@]}"; do
    if ! allowed_target "$p"; then
      echo "  refused (outside the allowed roots): $p"; skipped=$((skipped + 1)); continue
    fi
    if [ -L "$p" ]; then
      # A symlinked cache usually points to another disk on purpose; removing
      # the link frees nothing and breaks the user's setup.
      echo "  skipped (symlink, left as is): $p"; skipped=$((skipped + 1)); continue
    fi
    kb=$(size_kb "$p"); kb=${kb:-0}
    if [ "$DRY" -eq 1 ]; then
      echo "  would $( [ "$TRASH" -eq 1 ] && echo trash || echo remove ) $(human_kb "$kb")  $p"
      total_kb=$((total_kb + kb)); continue
    fi
    if [ "$TRASH" -eq 1 ]; then
      if mac_trash "$p" && [ ! -e "$p" ]; then
        echo "  trashed $(human_kb "$kb")  $p"; log_op trashed "$(human_kb "$kb")" "$p"
        total_kb=$((total_kb + kb))
      else
        echo "  could NOT trash (Finder automation permission?): $p"; log_op trash-failed "$(human_kb "$kb")" "$p"
        failed=$((failed + 1))
      fi
      continue
    fi
    if ! rm -rf "$p" 2>/dev/null; then
      chmod -R u+w "$p" 2>/dev/null   # read-only cache files (Go, SwiftPM)
      rm -rf "$p" 2>/dev/null
    fi
    if [ -e "$p" ]; then
      echo "  skipped (protected by the OS or in use): $p"; log_op skipped "$(human_kb "$kb")" "$p"
      skipped=$((skipped + 1))
    else
      echo "  removed $(human_kb "$kb")  $p"; log_op removed "$(human_kb "$kb")" "$p"
      total_kb=$((total_kb + kb))
    fi
  done
else
  echo "  (no safe-tier caches present)"
fi

# Tool-native cleanups that are unambiguously safe. Their freed space is not in
# the total above; both are logged for the audit trail.
if [ "$TOOLS" -eq 1 ]; then
  if command -v brew >/dev/null 2>&1; then
    if [ "$DRY" -eq 1 ]; then
      echo "  would run: brew cleanup -s --prune=all"
    else
      echo "  brew cleanup -s --prune=all ..."
      brew cleanup -s --prune=all >/dev/null 2>&1 && { echo "  done: brew cleanup"; log_op cleaned "brew cache" "brew cleanup -s --prune=all"; }
    fi
  fi
  # Gate simctl on a REAL developer toolchain. /usr/bin/xcrun is a stub present on
  # every Mac, so `command -v xcrun` passes even without one, and calling it then
  # pops the "install command line developer tools" dialog on a non-developer's
  # machine. xcode-select -p succeeds only when a toolchain is actually selected.
  if xcode-select -p >/dev/null 2>&1 && command -v xcrun >/dev/null 2>&1; then
    if [ "$DRY" -eq 1 ]; then
      echo "  would run: xcrun simctl delete unavailable"
    else
      xcrun simctl delete unavailable >/dev/null 2>&1 && { echo "  done: removed unavailable simulators"; log_op cleaned "unavailable simulators" "simctl delete unavailable"; }
    fi
  fi
fi

echo
if [ "$DRY" -eq 1 ]; then
  echo "Would reclaim from cache paths: $(human_kb "$total_kb") (tool cleanups not counted)"
  exit 0
fi
if [ "$TRASH" -eq 1 ]; then
  echo "Moved to Trash: $(human_kb "$total_kb"). Space returns when the Trash is emptied."
else
  echo "Approx. reclaimed from cache deletions: $(human_kb "$total_kb") (tool cleanups free more, not counted here)"
fi
[ "$skipped" -gt 0 ] && echo "($skipped path(s) skipped; remove them in the file manager if they must go.)"
[ "$failed" -gt 0 ] && echo "($failed path(s) could NOT be trashed; nothing was freed for them.)"
echo
echo "Free space now:"
free_space
echo "(macOS may report freed space as 'purgeable'; df 'Avail' can lag behind.)"
echo "Log: $LOG_DIR/operations.log"
