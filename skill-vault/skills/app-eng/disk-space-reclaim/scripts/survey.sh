#!/bin/bash
# disk-space-reclaim SURVEY: 100% read-only. Sizes the caches that actually exist
# on this machine, grouped safe / ask / never / app data. Deletes nothing.
# Usage: survey.sh
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/lib.sh"

line () { printf '%s\n' "--------------------------------------------------------------"; }

echo "============ disk-space-reclaim survey (read-only, OS: $OS_KIND) ============"
echo
echo "Free space:"
free_space
echo

if [ "$OS_KIND" = mac ]; then
  echo "===== SAFE caches: auto-clearable (only cost: slower next build/install) ====="
else
  echo "===== SAFE-type caches (measured only; clean-safe.sh does not delete on this OS) ====="
fi
collect "${SAFE_PATHS[@]}"
if [ "${#FOUND[@]}" -gt 0 ]; then
  du -sh "${FOUND[@]}" 2>/dev/null | sort -rh
  line
  du -sch "${FOUND[@]}" 2>/dev/null | tail -1 | awk '{print "reclaimable in safe tier: "$1}'
else
  echo "  (none present)"
fi
echo

echo "===== Other large entries in $CACHE_ROOT (usually caches: verify, Trash if unsure) ====="
echo "Only the vetted safe list above is ever auto-deleted; these are for review."
du -sh "$CACHE_ROOT/"* 2>/dev/null | sort -rh | head -12
echo

# Electron-style app caches and Chromium-style browser profile caches. Clear only
# these subfolders, with the app quit; never the whole app folder.
if [ "$OS_KIND" = mac ]; then
  APP_CACHE_SCAN_ROOTS="$APPDATA_ROOT"
else
  APP_CACHE_SCAN_ROOTS="$HOME/.config"
fi
echo "===== App and browser cache subfolders (safe; quit the app first) ====="
app_caches=$(find "$APP_CACHE_SCAN_ROOTS" -maxdepth 5 -type d \
  \( -name Cache -o -name "Code Cache" -o -name GPUCache -o -name DawnWebGPUCache -o -name CacheStorage \) \
  -prune 2>/dev/null)
if [ -n "$app_caches" ]; then
  printf '%s\n' "$app_caches" | while IFS= read -r d; do du -sh "$d" 2>/dev/null; done | sort -rh | head -15
else
  echo "  (scan found nothing; some folders may be privacy-protected)"
fi
echo

echo "===== ASK first: big, but expensive to restore or not a cache ====="
collect "${ASK_PATHS[@]}"
if [ "${#FOUND[@]}" -gt 0 ]; then
  du -sh "${FOUND[@]}" 2>/dev/null | sort -rh
else
  echo "  (none present)"
fi
d="$HOME/Library/Containers/com.docker.docker/Data/vms/0/data/Docker.raw"
[ -f "$d" ] && stat -f '  Docker.raw last modified: %Sm' "$d" 2>/dev/null
echo

echo "===== NEVER auto-delete: user data (reported for awareness only) ====="
collect "${NEVER_PATHS[@]}"
if [ "${#FOUND[@]}" -gt 0 ]; then
  du -sh "${FOUND[@]}" 2>/dev/null | sort -rh
else
  echo "  (none present)"
fi
if [ "$OS_KIND" = mac ]; then
  snap=$(tmutil listlocalsnapshots / 2>/dev/null | grep -c 'com.apple.TimeMachine')
  [ "${snap:-0}" -gt 0 ] && echo "  Local backup snapshots: $snap (backups; they hold 'purgeable' space that macOS releases on demand)"
fi
echo

echo "===== Top entries in $APPDATA_ROOT (app DATA, not cache) ====="
du -sh "$APPDATA_ROOT/"* 2>/dev/null | sort -rh | head -8
echo
line
if [ "$OS_KIND" = mac ]; then
  echo "NOTE: after deleting, macOS may report freed space as 'purgeable' (especially"
  echo "when local backup snapshots reference it), so df 'Avail' can lag. It is"
  echo "released on demand; nothing more needs to be done."
fi
