# Installable web apps and desktop web shells

## Progressive web app

- **Manifest**: `name`, `short_name`, `start_url`, `scope`, `display` (`standalone` usually), `theme_color`, `background_color`, icons at 192 and 512 px plus a maskable icon. Served over HTTPS (localhost is exempt for development).
- **Service worker scope**: register from the root (`/sw.js`) unless the app lives under a sub-path; scope cannot exceed the worker's directory without a header.
- **Caching strategy per resource**:

  | Resource | Strategy |
  |---|---|
  | Hashed static assets (JS, CSS, fonts) | Precache or cache-first; they never change under the same name |
  | HTML navigations | Network-first with an offline fallback page |
  | Public API GETs that tolerate staleness | Stale-while-revalidate with an expiry |
  | Authenticated or personal API responses | Network only, or a per-user cache cleared on logout |
  | Non-GET requests | Never cached; queue with background sync only if the server is idempotent |

- **Updates**: a new worker waits until all tabs close. Show "update available, reload" when a new worker is installed rather than calling `skipWaiting()` silently mid-session (mixed old and new assets break pages).
- Version cache names and delete old caches on `activate`.
- Prefer the framework or bundler plugin (Workbox-based) over a hand-written worker; test in a production build, never only in dev.
- Verify: browser devtools Application panel shows the manifest without errors, the worker is active, and the app loads offline to the fallback page.

## Desktop web shell (Electron, Tauri)

Electron renderer security baseline:
- `contextIsolation: true`, `nodeIntegration: false`, `sandbox: true` for every window.
- Expose a minimal, typed API from the preload script with `contextBridge.exposeInMainWorld`; never expose `ipcRenderer` or Node modules wholesale.
- In the main process validate every IPC message: check the sender frame's origin and validate arguments with a schema.
- Set a strict Content Security Policy; never load remote content into a privileged window; open external links with `shell.openExternal` only for allowlisted `https:` URLs and block in-app navigation to other origins (`will-navigate`, `setWindowOpenHandler`).
- Keep Electron current; old Chromium versions carry known vulnerabilities.

Tauri baseline:
- Grant the smallest set of capabilities and permissions per window; no wildcard filesystem or shell scopes.
- Set a CSP in the config; validate all command arguments on the Rust side.

Both: sign and notarize release builds through the release pipeline, ship auto-updates only over HTTPS with signature verification, and keep secrets out of the bundled web code (it is readable on disk).
