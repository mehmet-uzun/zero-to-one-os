---
name: disk-space-reclaim
description: "Disk full or low storage: read-only size survey, clear regenerable caches from a fixed allowlist, move the rest to trash only with approval, find app leftovers, large and duplicate files. free up space. Disk dolu, yer aç, önbellek temizle, kopya dosya bul. RAM ya da bulut depolama değil."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Disk space reclaim

Free disk space the way a careful engineer would: measure first, delete only what provably regenerates, make everything riskier reversible, ask before anything expensive, log every action and report honestly.

## When to use

- The disk or "storage" is full or nearly full, a low-storage warning appeared, or the user asks to free up space.
- The user asks to clear caches, remove junk, find what is eating the disk, clean up after uninstalled apps, or find large or duplicate files to reclaim space.

## When not to use

- RAM or memory pressure, swap, slow machine: not a disk problem.
- Cloud storage quotas (synced drives, photo clouds, mailbox size).
- A single named app's own "clear cache" button: point the user to it.
- Disk, logs, package caches or container images on a Linux server: use `server-administration`.
- Organizing folders without a space goal (renaming, sorting by type): out of scope.

## Requirements

- macOS for deletion. `bash` 3.2+ and standard tools (`du`, `df`, `find`, `awk`); `python3` 3.8+ for `find-dupes.py`.
- Moving to the Trash on macOS uses Finder automation (`osascript`): the terminal or agent app needs Automation permission for Finder. In a sandboxed agent shell, Apple Events may be blocked; then hand the user the exact command.
- Linux and other Unix-like systems: survey, extras and duplicate scan work read-only; `trash-items.sh --xdg` moves items into the freedesktop.org Trash; `clean-safe.sh` falls back to the survey and deletes nothing.
- No paid service, no network, no `sudo`.

## Principles

- **Safe tier → delete outright.** Pure caches from the fixed allowlist in `scripts/lib.sh`; the only cost is a slower next build or install. Space returns immediately.
- **Everything else → Trash, never `rm`.** Ask-tier caches, app leftovers, big files and duplicate copies go to the Trash with `trash-items.sh`, only after an explicit yes, so the user can restore them.
- **When unsure, demote a tier.** A slower rebuild is trivial; deleting a license, an unpushable archive or someone's only backup is not.
- **Never tier is reported, not touched.** Phone backups, photo and mail libraries, whole app-support folders, keys and credentials, local backup snapshots, system folders.
- **Every destructive run is logged** (macOS `~/Library/Logs/disk-space-reclaim/operations.log`, elsewhere `${XDG_STATE_HOME:-~/.local/state}/disk-space-reclaim/operations.log`).
- **Freed means freed.** Items that failed to trash, and items sitting in the Trash, are not reported as reclaimed space.

## Steps

Set `SKILL_DIR` to the directory containing this SKILL.md. Shell state does not persist between commands, so set it in each block.

1. **Survey (always first, read-only).**
   ```bash
   SKILL_DIR=<directory containing this SKILL.md>
   bash "$SKILL_DIR/scripts/survey.sh"
   ```
   It prints free space and sizes every cache that exists on this machine, grouped safe / ask / never / app data, plus app and browser cache subfolders. Never skip it: locations and sizes differ on every machine. Note the free space for the before/after report.

2. **Scan beyond caches (read-only).**
   ```bash
   bash "$SKILL_DIR/scripts/find-extras.sh"
   python3 "$SKILL_DIR/scripts/find-dupes.py" --min-size 1M "$HOME/Documents" "$HOME/Downloads" "$HOME/Desktop"
   ```
   `find-extras.sh` lists leftovers of uninstalled apps (macOS), stale installers and disk images, files over 500 MB and old Downloads. `find-dupes.py` groups duplicates by size, then content hash (SHA-256), counts hard links once, skips `.git`, `node_modules`, trash folders and app bundles, and recommends which copy to keep with a reason (stable location, no copy suffix, shallowest path, oldest). Missing folders are skipped with a note and nested folders are scanned once. Narrow the folders to what the user cares about; a whole-home duplicate scan is slow.

3. **Present one plan and get approval.** Before changing anything, show this plan (sizes from steps 1-2):
   ```markdown
   ## Cleanup plan for <volume> (free now: <X> of <Y>)
   ### Clear now: safe tier, regenerates by itself (<total>)
   - <path>  <size>
   ### Move to Trash: needs your yes, restorable (<total>)
   - <path>  <size>  <why it is a candidate>
   ### Duplicates: keep one, Trash the rest (<reclaimable>)
   - Set 1: keep <path> (<reason>); Trash <path>, <path>
   ### Needs your decision
   - <item>: <question, e.g. "do you still use <app>?">
   ### Not touching: user data, reported for awareness
   - <path>  <size>
   Proceed? (yes / no / change the list)
   ```
   The safe tier needs no per-item approval once the user has asked to free space; if they only asked what is using the disk, stop after the plan.

4. **Clear the safe tier.** Preview, then run:
   ```bash
   bash "$SKILL_DIR/scripts/clean-safe.sh" --dry-run
   bash "$SKILL_DIR/scripts/clean-safe.sh"            # add --trash to keep even caches restorable
   ```
   It removes only the allowlist (the survey's "other large entries" are for review, never auto-deleted), makes read-only cache files writable before removal, skips symlinked caches and anything the OS protects (reporting instead of failing), runs `brew cleanup -s --prune=all` and `xcrun simctl delete unavailable` when those tools are really installed (`--no-tools` skips them), logs each deletion and prints what it reclaimed. If the user wanted only specific items, remove just those. On non-macOS systems it runs the survey; give the tool-native commands from `references/cache-catalog.md` instead.

5. **Handle the ask tier with tool-native commands.** List each item with size and a specific recommendation; act only on a yes:
   - Docker: `docker system prune -a`; never `rm` the VM disk image.
   - Local ML models: often duplicated variants of one model; offer to remove the unused ones.
   - Simulators: only `xcrun simctl delete unavailable` is safe; deleting active devices wipes their state.
   - Xcode Archives: warn that they hold dSYMs for crash symbolication and shippable builds.
   - Package stores: `pnpm store prune`, `go clean -modcache`; in mixed folders clear only the cache subfolder (`~/.cargo/registry`, `~/.m2/repository`, `~/.gradle/caches`), never the parent, which holds binaries or settings.
   - App and browser caches: only the `Cache`, `Code Cache`, `GPUCache` subfolders the survey lists, with the app quit; never the whole app folder.

6. **Trash approved candidates.**
   ```bash
   bash "$SKILL_DIR/scripts/trash-items.sh" "/path/one" "/path/two"          # macOS
   bash "$SKILL_DIR/scripts/trash-items.sh" --xdg "/path/one" "/path/two"    # Linux, opt-in
   ```
   Paths are passed as arguments (never interpolated into script text) and resolved first, so `..` cannot escape the checks. It refuses anything outside `$HOME` or `/private/tmp`, `$HOME` itself or its ancestors, and the never tier (standard folders such as `~/Documents` or `~/Library` themselves; anything inside key and credential stores, phone backups, mail and message stores, photo libraries or the Trash). It logs each move and exits non-zero if any item was refused or could not be trashed. Before trashing an app leftover, **confirm the app is really gone** (look in `/Applications` and `~/Applications`, run `mdfind`, or ask "do you still use X?"); Spotlight misses un-indexed apps. For a confirmed-uninstalled app's other leftovers, see the location list in `references/cache-catalog.md`.

7. **Report** in the user's language: free space before → after (`df -h /System/Volumes/Data` on macOS, `df -h "$HOME"` elsewhere); what was cleared or trashed, with sizes; a note that the first build or install afterwards will be slower; what sits in the Trash until the user empties it; the remaining large ask items with a recommendation each; the log path. Emptying the Trash is the user's call.

## Verification

- `survey.sh` ran before any change, and the plan from step 3 was shown.
- Each removed or trashed path no longer exists (`ls -d <path>` fails) and appears in the operations log; nothing in the never tier was touched.
- Reported reclaimed space equals the sum of sizes measured before deletion for items that are really gone; `trash-failed`, `skipped` and refused items are excluded.
- Script self-checks: `bash -n "$SKILL_DIR"/scripts/*.sh`, `python3 "$SKILL_DIR/scripts/find-dupes.py" --selftest`, `bash "$SKILL_DIR/scripts/clean-safe.sh" --dry-run` (changes nothing).

## Pitfalls

- **Messaging and media apps keep user content in their caches.** Received photos, videos and offline downloads are not regenerable caches; point the user to the app's own storage screen.
- **Never `sudo`** into `/System`, `/Library/Caches`, `/private/var/folders` or SIP-protected areas; that is the OS's job.
- **Mixed directories:** `~/.cargo` (installed binaries: clear only `registry/`), `~/.m2` (`settings.xml`: only `repository/`), `~/.gradle` (only `caches/` and `wrapper/dists`). `~/.npm` is pure cache and fine whole.
- **"Could NOT trash" for every item** usually means the controlling app lacks Automation permission for Finder (a normal first-run state), or the agent shell is sandboxed. Ask the user to allow it under Privacy & Security › Automation and re-run, or to move the items in Finder. Report nothing as freed for those items.
- **Purgeable space:** if free space rose less than the reclaimed size, explain that APFS may hold freed space as "purgeable" (often referenced by local backup snapshots) and release it on demand. Do not chase it with `sudo` or by deleting snapshots.
- **`rm -rf a b c` continues past errors**; verify with `du` or `ls`, never assume total success or failure.
- **Spotlight off** makes the leftover check unreliable; `find-extras.sh` warns, and every candidate must be confirmed by hand.
- **Duplicates inside libraries or bundles** are not independent copies; the duplicate scan skips them by default. Do not use `--include-all` results to propose deletions inside a library.

## References

- `references/cache-catalog.md`: full tiered inventory with exact reclaim commands, in-app tier, app-leftover locations, Linux notes, stale-project sweep, gotchas.
- `scripts/lib.sh`: tier lists (the single source of the safe allowlist), path resolution and target guards, logging, Trash helpers, orphan check.
- `scripts/survey.sh`, `scripts/find-extras.sh`, `scripts/find-dupes.py`: read-only scans.
- `scripts/clean-safe.sh` (`--dry-run`, `--trash`, `--no-tools`), `scripts/trash-items.sh` (`--xdg`): the only scripts that change files.
