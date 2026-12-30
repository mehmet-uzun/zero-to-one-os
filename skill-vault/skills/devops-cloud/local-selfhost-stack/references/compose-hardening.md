# Compose hardening for a local stack

Rules for every service directory under `selfhost.dir`. `scripts/selfhost.sh check` enforces the port and network rules; the rest are review items before an approved change.

## Ports and networks

- Publish every port as `"127.0.0.1:<host>:<container>"`. Some upstream compose files publish ports on all interfaces (the web UI, an object store console, a workflow engine and its UI); a service reachable from the LAN exposes whatever data it holds.
- No `network_mode: host`: it forwards every listening port to all host interfaces. `check` fails on it; `privileged: true` and a mounted Docker socket are reported as warnings.
- Before adding a port, confirm it is free: `python3 scripts/selfhost_probe.py ports` (or `lsof -nP -iTCP -sTCP:LISTEN`, `ss -ltnp`). Multi-container stacks often take extra ports (an internal UI on 8080 is common) and a conflict stops the service from starting.

## Secrets

- Replace upstream `# CHANGEME` defaults (database passwords, salts, all-zero encryption keys). Secrets never go into a compose file or git.
- Put placeholders in the env template (`.env.example`, `env.example`, `.env.template` or `.env.sample`) and let `selfhost.sh secrets` (or `up`) fill them into the env file with mode 600:
  - `__GENERATE_<N>B_HEX__`, `__GENERATE_<N>B_B64__`, `__GENERATE_<N>B_B64URL__`, `__GENERATE_<N>C_ALNUM__`, `__GENERATE_PASSWORD__`, `__GENERATE_FERNET__`, `__GENERATE_UUID__`;
  - a label makes one value per distinct token (`__GENERATE_32B_HEX_APP_DB__` twice gives the same value), no label makes a fresh value each time;
  - also accepted: `__GEN_HEX<N>_<LABEL>__` and `__<LABEL>_<N>B_HEX__`.
- Existing values are never overwritten; a malformed placeholder stops the run and nothing is written. Any other `__UPPER_CASE__` token is a value to fill by hand and is reported by key name.
- Derived values (bcrypt hashes, JWTs signed with a generated secret) are not generated; create them with the service's own tool after `secrets`.
- The env file stays out of git and is never printed or pasted.

## Images and upgrades

- Pin every image to a version tag (or digest); no `:latest`. Upstream files that use `:latest` change the running version silently.
- An upgrade is its own change: back up the data volume first, change one image, `up`, then `selfhost_probe.py status` and the service's own health endpoint.
- Keep a record of each upgrade (image, old and new version, date, reason) in `queues.supply_chain_log` when the profile names one; otherwise show the record in the reply and do not create a file.

## Destructive commands

- `docker compose down -v`, `docker volume rm` and deleting the runtime VM delete data irreversibly. Run them only after a backup and an explicit yes; the CLI's `down` keeps volumes.

## Clients

- Bind every client to loopback through its URL variable (`<TOOL>_API_URL`, `<TOOL>_BASE_URL`, ...). Without it many SDKs and CLIs fall back to the vendor's cloud endpoint and send data there. Record the pairs in `selfhost.services[].client_env`.
- Web apps that check origins (cookies, CORS) need the same host name in the browser and in their frontend URL setting (`localhost` and `127.0.0.1` are different origins).

## Self-hosted crawler search

- A self-hosted crawler's search command may default to sources that need the vendor's cloud key; restrict it to web sources (for example `--sources web`). Screenshots, browser interaction, agent modes and anti-bot features are often cloud-only; use a local browser automation tool for those.

## Outside effects

- Activating an automation workflow or scheduling a post through a local service is an action with an outside effect: publish gate (`approval_gates.G1_publish`) and, for persistent schedules, the persistent-configuration gate (`approval_gates.G4_persistent_config`).
