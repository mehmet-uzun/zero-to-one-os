# Cache catalog

The tiered inventory the skill reasons from. `scripts/survey.sh` sizes the common
roots automatically; read this when you hit something the survey did not cover,
need the exact reclaim command, or must judge a borderline location.

## Tiers

- **safe**: a pure cache. Deleting it can only make the next build, install or
  run slower. Zero risk to data the user or an app cannot regenerate. Auto-delete OK
  (macOS, via `clean-safe.sh`).
- **ask**: large but not a free cache. Expensive to restore (multi-GB re-download,
  long rebuild), or a directory that mixes cache with things the user may want
  (models, VM disks, simulator state). Always confirm first.
- **never**: user data or app state that does not regenerate. The scripts never
  touch these; they appear only so you can warn the user when something big (an
  old phone backup, a full Trash) is masquerading as "storage to clean".

Golden rule: **when unsure, demote a tier.** A slower rebuild is a shrug; deleting
a license file, an unpushable archive or someone's only local backup is not.

## Safe tier (macOS)

| Location | What | Reclaim | Regenerates on |
|---|---|---|---|
| `~/Library/Developer/Xcode/DerivedData` | Xcode build products, indexes | `rm -rf` | next Xcode / `xcodebuild` |
| `~/Library/Developer/Xcode/{iOS,watchOS,tvOS} DeviceSupport` | symbols copied from attached devices | `rm -rf` | re-copied when a device on that OS build is attached again (an OS build you no longer have a device for will not come back; only affects symbolicating that old build) |
| `~/Library/Developer/CoreSimulator/Caches` | simulator runtime caches | `rm -rf` | automatically |
| `~/Library/Caches/com.apple.dt.Xcode` | misc Xcode cache | `rm -rf` | automatically |
| `~/Library/Caches/org.swift.swiftpm` | SwiftPM download cache | `rm -rf` | next resolve |
| `~/Library/Caches/CocoaPods` | pod spec/download cache | `rm -rf` or `pod cache clean --all` | next `pod install` |
| `~/.gradle/caches` | Gradle dependency + build cache | `rm -rf` | next Gradle build |
| `~/.npm` | npm download cache (pure cache, fine whole) | `rm -rf` or `npm cache clean --force` | next `npm i` |
| `~/.bun/install/cache` | Bun install cache | `rm -rf` | next `bun i` |
| `~/Library/Caches/Yarn` | Yarn classic cache | `rm -rf` or `yarn cache clean` | next `yarn` |
| `~/Library/Caches/{node-gyp,typescript,electron,electron-builder}` | tool download/build caches | `rm -rf` | next use |
| `~/.cache/uv`, `~/Library/Caches/uv` | uv wheel/source cache | `uv cache clean` or `rm -rf` | next `uv` |
| `~/.cache/pip`, `~/Library/Caches/pip` | pip wheel cache | `pip cache purge` or `rm -rf` | next `pip install` |
| `~/Library/Caches/go-build` | Go compile cache | `go clean -cache` or `rm -rf` | next `go build` |
| `~/Library/Caches/Homebrew` + downloads | brew bottle/download cache | `brew cleanup -s --prune=all` | next `brew install` |
| `/private/tmp/{metro-*,haste-map-*,react-native-packager-cache-*,react-packager-cache-*}` | JS bundler temp caches | `rm -rf` | next bundler start |
| `~/Library/Caches/<app>` (generic, NOT on the list above) | most per-app caches | prefer `trash-items.sh` (reversible); `rm -rf` only once confirmed to be a pure cache | usually automatic, but some apps keep the only local copy of downloaded content or a login token here, so verify first |

**App and browser caches (safe, but quit the app first):** delete only the cache
subfolders, never the whole app-support folder, which holds real data.
- Electron-based desktop apps (chat, editor, notes apps):
  `~/Library/Application Support/<App>/{Cache,Code Cache,GPUCache,DawnWebGPUCache}`.
- Chromium-based browsers:
  `~/Library/Application Support/<Vendor>/<Browser>/<Profile>/{Cache,Code Cache,Service Worker/CacheStorage}`.
  Clearing `Service Worker/CacheStorage` drops sites' offline data (minor).
- Also safe but expensive to refill: `~/Library/Caches/ms-playwright*`,
  `~/.cache/puppeteer`, `~/Library/Caches/Cypress`, `~/Library/Caches/JetBrains`.
  They force a test-browser re-download or an IDE reindex, so they sit in **ask**;
  recommend them, do not delete them silently.

## Ask tier

| Location | Why not auto | Right move |
|---|---|---|
| `~/Library/Containers/com.docker.docker` (`Docker.raw`) | VM disk with images and volumes, not a cache | Start Docker, run `docker system prune -a` (and `docker volume prune` only after checking volumes). Never `rm` the `.raw` file. |
| `~/.cache/huggingface`, `~/.ollama/models`, `~/.cache/torch`, other local model folders | multi-GB model re-downloads | Confirm. If duplicate variants of one model exist (same model in several formats or sizes), point it out and remove the unused ones. |
| `~/Library/Developer/CoreSimulator/Devices` | simulator state + installed apps | `xcrun simctl delete unavailable` is safe (orphans only). Deleting active devices wipes their state: ask. |
| `~/Library/Developer/Xcode/Archives` | dSYMs + shippable builds | **Warn:** deleting loses crash symbolication and re-upload ability. Ask. |
| `~/Library/pnpm/store`, `~/.pnpm-store` | content store all projects link from | `pnpm store prune` removes only unreferenced packages; safer than `rm -rf`. |
| `~/go/pkg/mod` | module cache, files are read-only | `go clean -modcache` (plain `rm -rf` fails on permissions). Re-downloads. |
| `~/.cargo/registry` (`cache/`, `src/`) | crate cache | `rm -rf ~/.cargo/registry/{cache,src}` only. **Never** `~/.cargo`: it holds `bin/` (installed binaries) and `config.toml`. |
| `~/Library/Caches/deno`, `~/.cache/deno` | modules fetched from arbitrary URLs; unlike a registry, a source can disappear permanently | `deno clean` or `rm -rf` after asking. |
| `~/.gradle/wrapper/dists` | downloaded Gradle distributions | re-download; ask. Only `caches/` and `wrapper/dists` ever, never all of `~/.gradle`. |
| `~/.m2/repository` | Maven local repo | cache-like but large; **never** `~/.m2` itself (`settings.xml` lives at its root). |
| `~/Library/Caches/JetBrains`, `~/Library/Application Support/JetBrains/*/caches` | IDE indexes | forces a full reindex; recommend, do not auto-delete. |
| project `node_modules` / `target/` / `build/` / `.next` / `Pods` | per-project, huge in aggregate | see the stale-project sweep below. |

## Never tier (warn only)

- `~/Library/Application Support/MobileSync/Backup`: local phone and tablet backups. User data.
- Call history, contacts, message and mail databases under `~/Library`: app data.
- `~/Pictures/*.photoslibrary`: the photo library itself.
- `~/.Trash`: emptying is fine but it is the user's decision; offer, do not assume.
- `~/Library/Application Support/<app>` (whole folder), `~/Library/Preferences`,
  `~/Library/Keychains`, anything under `~/.ssh`, `~/.aws` or credential files in `~/.config`.
- Local backup snapshots (`tmutil listlocalsnapshots /`): these are backups. They
  hold "purgeable" space that macOS releases on demand. Report the count; do not
  delete or thin them.
- `/System`, `/Library/Caches`, `/private/var/folders`, the dyld shared cache:
  system-owned or SIP-protected. Leave them to the OS; never reach for `sudo`.

## In-app tier (point the user to the app's own control)

Some large "caches" are user content the app manages itself. Deleting the files
can lose downloaded media or force a re-login.

- **Messaging apps**: their caches hold received photos, videos and files. Use the
  app's storage-management screen so the user chooses what to drop.
- **Chat and collaboration desktop apps** (Electron): the `Cache`, `Code Cache` and
  `GPUCache` subfolders are safe (see above); the rest of their app-support folder
  is real state. Leave it.
- **Music and video streaming apps**: offline downloads live in their caches. Use
  the app's storage or offline-downloads setting.
- **Photo and music libraries**: use the OS "optimize storage" options, never
  manual deletion inside the library bundle.

## App leftovers (uninstalled apps, macOS)

Dragging an app to the Trash leaves its data scattered across the library. For an
app **confirmed uninstalled**, its leftovers live here; match by bundle id
(`com.acme.Editor`) or app name. `find-extras.sh` flags the sandbox-container ones;
the rest need a name or id match. Always Trash, never `rm`, and verify the app is
truly gone first (a live app here means data loss).

- `~/Library/Containers/<bundle id>`: sandboxed app data (usually the biggest)
- `~/Library/Group Containers/<group id>`: shared between an app and its extensions
- `~/Library/Application Support/<app or id>`
- `~/Library/Caches/<id>` and `~/Library/Caches/<id>.ShipIt`
- `~/Library/Preferences/<id>.plist`
- `~/Library/HTTPStorages/<id>`
- `~/Library/WebKit/<id>`
- `~/Library/Saved Application State/<id>.savedState`
- `~/Library/Logs/<app>`
- `~/Library/Cookies/<id>.binarycookies`
- `~/Library/LaunchAgents/<id>.plist` (and `/Library/LaunchAgents`, `/Library/LaunchDaemons`, which need admin: tell the user, do not `sudo`)

Verify installed state with more than one signal before trashing:
`mdfind "kMDItemCFBundleIdentifier == '<id>'"` (only with an id made of letters,
digits, dots and hyphens), a look in `/Applications` and `~/Applications`, or ask
the user. The skill's job is to surface the space and let the user decide.

## Linux and other Unix-like systems (survey only)

`survey.sh` measures `~/.npm`, `~/.bun/install/cache`, `~/.gradle/caches` and the
`$XDG_CACHE_HOME` (default `~/.cache`) entries for uv, pip, yarn, node-gyp,
go-build, electron and Homebrew, plus the ask-tier model, package-store and
test-browser folders. `clean-safe.sh` does not delete there. After the user
approves, clear each with the tool's own command: `npm cache clean --force`,
`pip cache purge`, `uv cache clean`, `yarn cache clean`, `go clean -cache`,
`brew cleanup -s --prune=all`, `pnpm store prune`, `go clean -modcache`.
Electron app caches live in `~/.config/<App>/{Cache,Code Cache,GPUCache}`.
System package caches, journal logs and container images on a server belong to
server administration, not to this skill.

## Reversible deletion

Prefer `trash-items.sh` for anything outside the pure safe tier. Trade-off:
trashed items still occupy disk until the Trash is emptied, so for pure caches a
direct `rm` (`clean-safe.sh`) is better: space returns now and reversibility is
pointless for a cache. Rule of thumb: **cache → rm; anything a human might miss →
Trash.** `clean-safe.sh --trash` exists for users who want even caches restorable.
Every action is appended to the operations log (timestamp, action, size, path):
macOS `~/Library/Logs/disk-space-reclaim/operations.log`, elsewhere
`${XDG_STATE_HOME:-~/.local/state}/disk-space-reclaim/operations.log`.

## Stale-project sweep (optional, ask tier)

Old projects' `node_modules`, `target` and `build` folders often dwarf every cache
combined. Deleting them is safe (they rebuild via install or build) but can be
surprising. List candidates by size without touching anything:

```bash
for base in ~/Desktop ~/Documents ~/Developer ~/Projects ~/code; do
  [ -d "$base" ] && find "$base" -type d \
    \( -name node_modules -o -name target -o -name .next -o -name build -o -name Pods \) -prune
done 2>/dev/null | while IFS= read -r d; do du -sh "$d"; done | sort -rh | head -30
```

Check the last commit or modification date of each project before proposing it.

## Gotchas

- **Privacy protection.** `.app` bundles cached under `~/Library/Caches` (some
  developer tools) are protected by macOS App Management; `rm` and `chmod` return
  "Operation not permitted" even outside any sandbox. Skip them and say so; the
  file manager can delete them.
- **Read-only cache files.** Go and some SwiftPM caches are read-only;
  `chmod -R u+w <dir>` before `rm -rf` (`clean-safe.sh` already does this).
- **Symlinked caches.** A cache folder that is a symlink usually points to another
  disk on purpose. `clean-safe.sh` skips it; removing the link frees nothing.
- **Running apps.** Clearing a live browser or Electron cache can glitch it;
  prefer the app quit. Never delete a database an app has open.
- **`rm -rf a b c` continues past errors**: a failure on one path does not imply
  the others failed. Verify with `du`, do not assume.
- **Purgeable space (APFS).** After large deletions `df` "Avail" may not move: the
  space becomes "purgeable" (released on demand), especially when local backup
  snapshots reference the deleted files. Report the reclaimed size measured before
  deletion rather than trusting the `df` delta.
- **Per-user temp** (`/private/var/folders/.../C`) is usually small and OS-managed. Leave it.
