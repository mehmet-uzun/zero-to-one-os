#!/bin/bash
# disk-space-reclaim EXTRAS: read-only discovery BEYOND caches. Finds the space
# hogs a cache sweep misses: leftovers of uninstalled apps (macOS), stale
# installers, big files and old downloads. Deletes nothing. Everything here is
# ask-tier: present candidates, let the user choose, then use trash-items.sh.
# Usage: find-extras.sh
set -u
DIR="$(cd "$(dirname "$0")" && pwd)"
. "$DIR/lib.sh"

line () { printf '%s\n' "--------------------------------------------------------------"; }

# Keep only folders that exist, so find does not print errors for missing ones.
existing () { local p; for p in "$@"; do [ -d "$p" ] && printf '%s\n' "$p"; done; }

echo "============== disk-space-reclaim extras (read-only, OS: $OS_KIND) =============="
echo

if [ "$OS_KIND" = mac ]; then
  echo "===== App data whose owner a quick check could NOT confirm as installed ====="
  echo "CANDIDATES ONLY (>=5MB). Spotlight misses un-indexed apps, so some of these"
  echo "ARE still installed. Confirm each app is really gone before removing, and"
  echo "remove via the Trash (reversible), never rm."
  if ! mdutil -s / 2>/dev/null | grep -qi 'indexing enabled'; then
    echo "  WARNING: Spotlight indexing looks OFF; the install check is UNRELIABLE here"
    echo "  and may list apps that are installed. Treat as informational only."
  fi
  IDS="$(installed_bundle_ids | sort -u)"; export IDS
  for d in "$HOME/Library/Containers/"*; do
    [ -d "$d" ] || continue
    name=$(basename "$d")
    case "$name" in
      com.apple.*) continue ;;
      # UUID-named group/anonymous containers are not bundle ids; listed below.
      [0-9A-Fa-f]*-[0-9A-Fa-f]*-[0-9A-Fa-f]*-*) continue ;;
    esac
    kb=$(size_kb "$d"); [ "${kb:-0}" -ge 5120 ] || continue   # cheap size gate first
    container_is_orphan "$name" || continue                    # Spotlight only for big ones
    printf '%s\t%s\n' "${kb:-0}" "$d"
  done | sort -rn | head -15 | while IFS="$(printf '\t')" read -r kb d; do
    printf '  %s\t%s\n' "$(human_kb "$kb")" "$d"
  done
  echo "  (if empty: nothing over 5MB looked unmatched)"
  echo
  echo "Review by hand (folder names are not bundle ids, so not auto-classified):"
  echo "  - large $APPDATA_ROOT entries:"
  for d in "$APPDATA_ROOT/"*; do [ -e "$d" ] || continue; du -sh "$d" 2>/dev/null; done | sort -rh | head -6
  echo "  - containers named by UUID or not by a plain bundle id (check what owns them):"
  for d in "$HOME/Library/Containers/"*; do
    [ -e "$d" ] || continue   # an unmatched glob stays literal on an empty dir
    name=$(basename "$d")
    case "$name" in
      [0-9A-Fa-f]*-[0-9A-Fa-f]*-[0-9A-Fa-f]*-*|*[!A-Za-z0-9.-]*) du -sh "$d" 2>/dev/null ;;
    esac
  done | sort -rh | head -8
  echo
fi

dl_dirs=$(existing "$HOME/Downloads" "$HOME/Desktop")
echo "===== Stale installers and disk images (Downloads, Desktop) ====="
if [ -n "$dl_dirs" ]; then
  printf '%s\n' "$dl_dirs" | while IFS= read -r base; do
    find "$base" -maxdepth 2 -type f \
      \( -iname '*.dmg' -o -iname '*.pkg' -o -iname '*.iso' -o -iname '*.msi' \
         -o -iname '*.deb' -o -iname '*.rpm' -o -iname '*.appimage' \) \
      -exec du -sh {} + 2>/dev/null
  done | sort -rh | head -20
fi
echo

echo "===== Biggest files in your home folders (>500MB, outside app data) ====="
big_dirs=$(existing "$HOME/Downloads" "$HOME/Desktop" "$HOME/Documents" "$HOME/Movies" "$HOME/Videos")
if [ -n "$big_dirs" ]; then
  printf '%s\n' "$big_dirs" | while IFS= read -r base; do
    find "$base" -type f -size +500M -exec du -sh {} + 2>/dev/null
  done | sort -rh | head -20
fi
echo

echo "===== Old Downloads (top level, not modified in 90+ days) ====="
if [ -d "$HOME/Downloads" ]; then
  # -mindepth 1: never count the Downloads folder itself.
  old=$(find "$HOME/Downloads" -mindepth 1 -maxdepth 1 -mtime +90 2>/dev/null | wc -l | tr -d ' ')
  if [ "${old:-0}" -gt 0 ]; then
    old_kb=$(find "$HOME/Downloads" -mindepth 1 -maxdepth 1 -mtime +90 -exec du -sk {} + 2>/dev/null \
      | awk '{s+=$1} END{print s+0}')
    echo "  $old item(s), $(human_kb "$old_kb") in total (list: find \"\$HOME/Downloads\" -mindepth 1 -maxdepth 1 -mtime +90)"
  else
    echo "  (none)"
  fi
else
  echo "  (no Downloads folder)"
fi
echo
line
echo "Duplicates (content hash, read-only):"
echo "  python3 \"$DIR/find-dupes.py\" \"\$HOME/Documents\" \"\$HOME/Downloads\""
echo "To remove candidates reversibly (Trash, restorable):"
if [ "$OS_KIND" = mac ]; then
  echo "  bash \"$DIR/trash-items.sh\" \"/path/one\" \"/path/two\" ..."
else
  echo "  bash \"$DIR/trash-items.sh\" --xdg \"/path/one\" \"/path/two\" ..."
fi
