---
# am-template: selfhost@1
paths:
  - "{{?selfhost.dir|dirglob}}"
  - "**/docker-compose*.yml"
  - "**/docker-compose*.yaml"
  - "**/compose.y*ml"
---
# Self-host (local containers)
- Full checklist: z2o-os library method `local-selfhost-stack` (`references/compose-hardening.md`). In short: publish every port as `127.0.0.1:<host>:<container>` (an admin UI reachable from the LAN exposes its data); check the port is free first (macOS `lsof -nP -iTCP -sTCP:LISTEN`, Linux `ss -ltn`); replace upstream `CHANGEME` secrets, keep them out of compose files and git (`.env` ignored, mode 600); pin image versions instead of `:latest` and upgrade as a separate change: volume backup, then status and health check.
- Manage services with `{{?selfhost.cli}} up|down|status|logs <svc>`; VM memory and CPU are limited.
- Local first. On demand, start when down (`{{?selfhost.cli}} up <svc>`, health check, one retry, `down` after the job): {{#each selfhost.services where on_demand}}{{.name}}{{/each}}.
- Cloud twin (paid) only for a listed capability local lacks or a failed start, one reason line: {{#each selfhost.services where cloud_twin}}{{.name}} → {{.cloud_twin.name}}{{/each}}. Out of cloud credits: local is mandatory.
- Twin capabilities: {{#each selfhost.services where cloud_twin}}{{.name}} ({{.cloud_twin.capabilities}}){{/each}}.
- Always on: {{#each selfhost.services where always_on}}{{.name}}{{/each}}.
- Record image, version and upgrade changes in `{{?queues.supply_chain_log}}`.
- `docker compose down -v` and `docker volume rm` delete data irreversibly: run them only after an approval card (z2o-os `irreversible-action-approval`).
- {{?_vm_delete}} deletes the container VM with every volume: same approval card.
- Self-hosted Firecrawl ({{?search.firecrawl_url}}): search with `firecrawl search "<query>" --sources web`; the default `web,alexandria` needs a cloud key. Screenshots, interaction, agent and anti-bot are cloud-only: use local browser automation.
- Point clients at the local URL; without a base URL most SDKs fall back to the vendor cloud. A web UI's cookie and CORS settings must match its frontend URL.
- Client settings: {{#each selfhost.services where client_env}}{{.name}} `{{.client_env}}`{{/each}}.
- Activating an automation workflow or scheduling a post on a self-hosted publisher: approval card first (G1_publish `{{approval_gates.G1_publish}}`, G4_persistent_config `{{approval_gates.G4_persistent_config}}`).
- Before saying a service works, send it a real request and see the expected status: {{#each selfhost.services}}{{.name}} `{{.url}}{{.health_path}}` ({{.expect}}){{/each}}.
- Isolated directories ({{#each isolated_dirs}}`{{.path}}`{{/each}}) do not use these services.
