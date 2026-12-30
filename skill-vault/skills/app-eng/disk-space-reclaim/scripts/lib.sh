#!/bin/bash
# Shared definitions for disk-space-reclaim. Sourced by the other scripts.
# bash 3.2 compatible (the default bash on macOS). No side effects on source.

OS_KIND=other
case "$(uname -s 2>/dev/null)" in
  Darwin) OS_KIND=mac ;;
  Linux)  OS_KIND=linux ;;
esac
# Tests only: DSR_OS_KIND=linux exercises the non-macOS code paths on any machine.
case "${DSR_OS_KIND:-}" in mac|linux|other) OS_KIND="$DSR_OS_KIND" ;; esac

if [ "$OS_KIND" = mac ]; then
  # --- SAFE tier (macOS) ----------------------------------------------------
  # Pure caches. Deleting one can ONLY make the next build/install/run slower;
  # it can never lose data an app or the user cannot regenerate on its own.
  # Globs are allowed. $HOME is expanded here (double-quoted), glob chars are not.
  SAFE_PATHS=(
    # Apple developer tools
    "$HOME/Library/Developer/Xcode/DerivedData"
    "$HOME/Library/Developer/Xcode/iOS DeviceSupport"
    "$HOME/Library/Developer/Xcode/watchOS DeviceSupport"
    "$HOME/Library/Developer/Xcode/tvOS DeviceSupport"
    "$HOME/Library/Developer/CoreSimulator/Caches"
    "$HOME/Library/Caches/org.swift.swiftpm"
    "$HOME/Library/Caches/com.apple.dt.Xcode"
    "$HOME/Library/Caches/CocoaPods"
    # JS / Node
    "$HOME/.npm"
    "$HOME/.bun/install/cache"
    "$HOME/Library/Caches/Yarn"
    "$HOME/Library/Caches/node-gyp"
    "$HOME/Library/Caches/typescript"
    "$HOME/Library/Caches/electron"
    "$HOME/Library/Caches/electron-builder"
    # Python
    "$HOME/.cache/uv"
    "$HOME/Library/Caches/uv"
    "$HOME/.cache/pip"
    "$HOME/Library/Caches/pip"
    # JVM / Android build caches (caches/ only, never all of ~/.gradle)
    "$HOME/.gradle/caches"
    # Other
    "$HOME/Library/Caches/Homebrew"
    "$HOME/Library/Caches/go-build"
    # Namespaced bundler temp caches only. NOT a bare "react-*", which would match
    # a user's own /private/tmp/react-native-fork clone or scratch dir.
    "/private/tmp/metro-*"
    "/private/tmp/haste-map-*"
    "/private/tmp/react-native-packager-cache-*"
    "/private/tmp/react-packager-cache-*"
  )

  # --- ASK tier (macOS) -----------------------------------------------------
  # Large but either not a pure cache, expensive to restore (multi-GB
  # re-download, long rebuild), or a directory that mixes cache with content
  # the user may want. Report with sizes; NEVER delete without an explicit yes.
  ASK_PATHS=(
    "$HOME/Library/Containers/com.docker.docker"      # VM disk + images, not a cache
    "$HOME/.cache/huggingface"                        # ML models, multi-GB re-download
    "$HOME/.cache/torch"
    "$HOME/.ollama/models"                            # local LLM weights
    "$HOME/Library/Developer/CoreSimulator/Devices"   # simulator state + installed apps
    "$HOME/Library/Developer/Xcode/Archives"          # dSYMs for crash symbolication
    "$HOME/Library/pnpm/store"                        # content store all projects link from
    "$HOME/.pnpm-store"
    "$HOME/go/pkg/mod"                                # read-only files; use: go clean -modcache
    "$HOME/.cargo/registry"                           # crates re-download / re-extract
    "$HOME/.m2/repository"                            # never ~/.m2 itself (settings.xml)
    "$HOME/.gradle/wrapper/dists"                     # downloaded Gradle distributions
    "$HOME/Library/Caches/JetBrains"                  # IDE indexes; forces a reindex
    "$HOME/Library/Caches/ms-playwright"              # test browsers, re-download
    "$HOME/Library/Caches/ms-playwright-go"
    "$HOME/.cache/puppeteer"
    "$HOME/Library/Caches/Cypress"
    "$HOME/Library/Caches/deno"                       # modules from arbitrary URLs; a source can vanish
    "$HOME/.cache/deno"
  )

  # --- NEVER tier (macOS) ---------------------------------------------------
  # Not caches. User data that does not come back. Reported for awareness only.
  NEVER_PATHS=(
    "$HOME/Library/Application Support/MobileSync/Backup"  # local phone/tablet backups
    "$HOME/.Trash"                                          # emptying is the user's call
  )
  CACHE_ROOT="$HOME/Library/Caches"
  APPDATA_ROOT="$HOME/Library/Application Support"
  LOG_DIR="$HOME/Library/Logs/disk-space-reclaim"
else
  # Linux and other Unix-like systems: measured by survey.sh only.
  # clean-safe.sh does not delete on these systems.
  SAFE_PATHS=(
    "$HOME/.npm"
    "$HOME/.bun/install/cache"
    "${XDG_CACHE_HOME:-$HOME/.cache}/uv"
    "${XDG_CACHE_HOME:-$HOME/.cache}/pip"
    "${XDG_CACHE_HOME:-$HOME/.cache}/yarn"
    "${XDG_CACHE_HOME:-$HOME/.cache}/node-gyp"
    "${XDG_CACHE_HOME:-$HOME/.cache}/go-build"
    "${XDG_CACHE_HOME:-$HOME/.cache}/electron"
    "${XDG_CACHE_HOME:-$HOME/.cache}/Homebrew"
    "$HOME/.gradle/caches"
  )
  ASK_PATHS=(
    "${XDG_CACHE_HOME:-$HOME/.cache}/huggingface"
    "${XDG_CACHE_HOME:-$HOME/.cache}/torch"
    "$HOME/.ollama/models"
    "${XDG_DATA_HOME:-$HOME/.local/share}/pnpm/store"
    "$HOME/.pnpm-store"
    "$HOME/go/pkg/mod"
    "$HOME/.cargo/registry"
    "$HOME/.m2/repository"
    "$HOME/.gradle/wrapper/dists"
    "${XDG_CACHE_HOME:-$HOME/.cache}/JetBrains"
    "${XDG_CACHE_HOME:-$HOME/.cache}/ms-playwright"
    "${XDG_CACHE_HOME:-$HOME/.cache}/puppeteer"
    "${XDG_CACHE_HOME:-$HOME/.cache}/Cypress"
    "${XDG_CACHE_HOME:-$HOME/.cache}/deno"
  )
  NEVER_PATHS=(
    "${XDG_DATA_HOME:-$HOME/.local/share}/Trash"
  )
  CACHE_ROOT="${XDG_CACHE_HOME:-$HOME/.cache}"
  APPDATA_ROOT="${XDG_DATA_HOME:-$HOME/.local/share}"
  LOG_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/disk-space-reclaim"
fi

# collect PATTERNS... -> fills global array FOUND with existing matches.
# Handles globs (word-split; none of our glob patterns contain spaces) and plain
# paths with spaces (quoted -e test). Resets FOUND on each call.
collect () {
  FOUND=()
  local pat m
  for pat in "$@"; do
    case "$pat" in
      *'*'*|*'?'*|*'['*)
        for m in $pat; do [ -e "$m" ] && FOUND+=("$m"); done ;;
      *)
        [ -e "$pat" ] && FOUND+=("$pat") ;;
    esac
  done
}

# du -sk of a path in kilobytes (empty if missing), for arithmetic.
size_kb () { du -sk "$1" 2>/dev/null | awk '{print $1}'; }

# Pretty-print a kilobyte total as human units.
human_kb () {
  awk -v k="${1:-0}" 'BEGIN{
    split("K M G T",u); s=k; i=1;
    while (s>=1024 && i<4){ s/=1024; i++ }
    printf("%.1f%s", s, u[i]);
  }'
}

# Free space on the volume that holds user data.
free_space () {
  if [ -d /System/Volumes/Data ]; then
    df -h /System/Volumes/Data 2>/dev/null | sed -n '1p;$p'
  else
    df -h "$HOME" 2>/dev/null | sed -n '1p;$p'
  fi
}

# Absolute path WITHOUT following the last component (a symlink is handled as the
# link itself). "." and ".." as the last component are resolved as directories, so
# "$HOME/Documents/.." can never slip past the checks below as a child of $HOME.
# Prints nothing and returns 1 if the parent folder cannot be entered.
resolve_path () {
  local p="$1" d b
  b="$(basename "$p")"
  case "$b" in
    .|..) (cd "$p" 2>/dev/null && pwd) ;;
    *) d="$(cd "$(dirname "$p")" 2>/dev/null && pwd)" || return 1
       printf '%s/%s\n' "${d%/}" "$b" ;;
  esac
}

# Refuse targets that are not strictly inside $HOME or /private/tmp, and refuse
# $HOME itself or any of its ancestors. Expects an absolute path from
# resolve_path. Returns 0 when the path may be touched.
allowed_target () {
  local p="$1"
  [ -n "${HOME:-}" ] && [ "$HOME" != "/" ] || return 1
  case "$p" in ''|/) return 1 ;; */./*|*/../*|*/.|*/..) return 1 ;; esac
  case "$HOME/" in "$p"/*|"$p") return 1 ;; esac
  case "$p" in
    "$HOME"/?*|/private/tmp/?*) return 0 ;;
  esac
  return 1
}

# Never tier, enforced: returns 0 (protected) for standard top-level folders
# themselves and for anything inside credential stores, phone backups, mail and
# message stores, photo libraries or the Trash. Removing those is the user's own
# action in the file manager, never this skill's.
protected_target () {
  local p="$1" x
  for x in "$HOME/.ssh" "$HOME/.gnupg" "$HOME/.aws" "$HOME/.kube" "$HOME/.docker" \
           "$HOME/Library/Keychains" "$HOME/Library/Application Support/MobileSync" \
           "$HOME/Library/Mail" "$HOME/Library/Messages" "$HOME/.Trash" \
           "${XDG_DATA_HOME:-$HOME/.local/share}/Trash"; do
    case "$p" in "$x"|"$x"/*) return 0 ;; esac
  done
  case "$p" in *.photoslibrary|*.photoslibrary/*) return 0 ;; esac
  for x in "$HOME/Library" "$HOME/Library/Application Support" "$HOME/Library/Containers" \
           "$HOME/Library/Group Containers" "$HOME/Library/Caches" "$HOME/Library/Preferences" \
           "$HOME/Library/Logs" "$HOME/Applications" "$HOME/Desktop" "$HOME/Documents" \
           "$HOME/Downloads" "$HOME/Movies" "$HOME/Music" "$HOME/Pictures" "$HOME/Videos" \
           "$HOME/.config" "$HOME/.local" "$HOME/.local/share" "$HOME/.cache"; do
    [ "$p" = "$x" ] && return 0
  done
  return 1
}

# --- Operation log ----------------------------------------------------------
# Every destructive action appends here (timestamp, action, size, path), so a
# run is auditable and the user can see exactly what was removed.
log_op () {  # log_op <action> <size> <path>; best-effort, suppresses its own errors
  mkdir -p "$LOG_DIR" 2>/dev/null
  printf '%s\t%s\t%s\t%s\n' "$(date '+%Y-%m-%d %H:%M:%S')" "$1" "$2" "$3" >> "$LOG_DIR/operations.log" 2>/dev/null
}
# True only if the audit log can actually be written. Callers warn the user when
# it cannot, so a run is never silently unlogged while claiming to log everything.
log_writable () {
  mkdir -p "$LOG_DIR" 2>/dev/null && : >> "$LOG_DIR/operations.log" 2>/dev/null
}

# --- Reversible delete --------------------------------------------------------
# macOS: move a path to the Trash via Finder instead of rm, so it can be restored.
# The path is passed as an argv value, NOT interpolated into the script text: a
# filename containing " or \ would otherwise break (or inject into) the script.
# Returns non-zero if it could not be trashed (for example no Automation permission).
mac_trash () {
  local p="$1"
  [ -e "$p" ] || return 0
  osascript - "$p" >/dev/null 2>&1 <<'APPLESCRIPT'
on run argv
  tell application "Finder" to delete (POSIX file (item 1 of argv) as alias)
end run
APPLESCRIPT
}

# Other Unix-like systems (opt-in): move into the freedesktop.org Trash
# (${XDG_DATA_HOME:-~/.local/share}/Trash/files + info/<name>.trashinfo), so file
# managers can restore it. Crossing filesystems makes mv copy then delete (slow).
xdg_trash () {
  local p="$1" td base name n abs enc
  [ -e "$p" ] || [ -L "$p" ] || return 0
  td="${XDG_DATA_HOME:-$HOME/.local/share}/Trash"
  mkdir -p "$td/files" "$td/info" 2>/dev/null || return 1
  abs="$(resolve_path "$p")" && [ -n "$abs" ] || return 1
  base="$(basename "$abs")"; name="$base"; n=1
  while [ -e "$td/files/$name" ] || [ -e "$td/info/$name.trashinfo" ]; do
    n=$((n + 1)); name="$base.$n"
  done
  if command -v python3 >/dev/null 2>&1; then
    enc="$(python3 -c 'import sys,urllib.parse;print(urllib.parse.quote(sys.argv[1]))' "$abs" 2>/dev/null)"
  fi
  [ -n "${enc:-}" ] || enc="$abs"
  printf '[Trash Info]\nPath=%s\nDeletionDate=%s\n' "$enc" "$(date '+%Y-%m-%dT%H:%M:%S')" \
    > "$td/info/$name.trashinfo" 2>/dev/null || return 1
  mv "$p" "$td/files/$name" 2>/dev/null || { rm -f "$td/info/$name.trashinfo"; return 1; }
}

# --- Installed apps -> bundle identifiers (macOS) -----------------------------
# Fast prefilter for orphan detection. Not authoritative on its own (apps can
# live outside these dirs), so container_is_orphan double-checks with Spotlight.
installed_bundle_ids () {
  local base app id
  for base in /Applications "$HOME/Applications" /System/Applications /System/Applications/Utilities; do
    [ -d "$base" ] || continue
    for app in "$base"/*.app "$base"/*/*.app; do
      [ -d "$app" ] || continue
      id=$(defaults read "$app/Contents/Info" CFBundleIdentifier 2>/dev/null)
      [ -n "$id" ] && printf '%s\n' "$id"
    done
  done
}

# Decide whether a sandbox-container bundle id belongs to NO installed app.
# Conservative on purpose: a false "orphan" that trashes a live app's data would
# wreck trust, so a container counts as live on ANY of:
#   - the name is not a plain bundle id (only A-Z a-z 0-9 . - allowed); this also
#     keeps anything else out of the Spotlight query string
#   - exact match to an installed id
#   - it is an extension of an installed app  (id.SomeExtension)
#   - an installed id is an extension of it   (rare, helper bundles)
#   - Spotlight finds an app bundle anywhere carrying this id or its 3-part root
# $IDS (newline list from installed_bundle_ids) must be set by the caller.
# Returns 0 if the container looks orphaned, 1 if it belongs to a live app.
container_is_orphan () {
  local n="$1" id root
  case "$n" in ''|*[!A-Za-z0-9.-]*) return 1 ;; esac
  while IFS= read -r id; do
    [ -z "$id" ] && continue
    case "$n" in "$id"|"$id".*) return 1 ;; esac
    case "$id" in "$n".*) return 1 ;; esac
  done <<EOF
${IDS:-}
EOF
  if mdfind "kMDItemContentTypeTree == 'com.apple.application-bundle' && kMDItemCFBundleIdentifier == '$n'" 2>/dev/null | grep -q .; then
    return 1
  fi
  root=$(printf '%s' "$n" | awk -F. 'NF>=3{printf "%s.%s.%s",$1,$2,$3; next} {print}')
  if [ "$root" != "$n" ] && \
     mdfind "kMDItemContentTypeTree == 'com.apple.application-bundle' && kMDItemCFBundleIdentifier == '$root'" 2>/dev/null | grep -q .; then
    return 1
  fi
  return 0
}
