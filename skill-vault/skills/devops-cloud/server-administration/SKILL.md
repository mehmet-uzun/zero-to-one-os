---
name: server-administration
description: "Administer a Linux server or small fleet: systemd service units, reverse proxy and TLS certificate renewal, SSH hardening, firewall rules, users and permissions, disk and logs, package updates. Türkçe: sunucu yönetimi, servis birimi, sertifika yenileme, SSH sertleştirme."
metadata:
  source: "z2o-vault:library"
  runtime: "antigravity"
---

# Server administration

Operate one Linux server or a handful of them safely: diagnose read-only first, change one thing at a time with a backup and a tested rollback, never lose your own access, and prove the result from outside the host.

Bundled files (`references/...`, `scripts/...`, `assets/...`) are relative to the directory that contains this SKILL.md, not to the project being worked on. Run bundled scripts with that directory as prefix, for example `python3 <this directory>/scripts/server_audit.py --help`.

## When to use

- Writing or fixing a systemd service unit or timer, or replacing a cron job.
- Putting an app behind a reverse proxy (Caddy, nginx, HAProxy) with automatic TLS certificates; a certificate expired or renewal failed.
- Hardening SSH, setting up firewall rules (ufw, firewalld, nftables), fail2ban.
- Adding or removing users, sudo rights, service accounts, file permissions.
- Disk full, logs growing, journald or logrotate setup.
- Applying package and security updates, unattended upgrades, reboot planning.
- Applying a CIS-style hardening baseline to a host.

## When not to use

- Dockerfiles, compose files and image hardening: `container-images`. Kubernetes nodes and workloads: `container-orchestration`.
- Cloud resource design (VPCs, managed databases, IAM): `cloud-platform`; Terraform/OpenTofu code: `infra-as-code`.
- Rolling out a new app release: `safe-deploy`. "Is production healthy right now?": `prod-health-check`. A live outage: `/incident-response`.
- Client-side TLS, DNS or connection errors when calling an API: `network-api-triage`.
- Writing a general bash script: `shell-scripting`. Leaked keys and rotation: `secrets-management`.
- Backup restore drills and SLOs: `reliability-slo`.
- Independent pre-apply review of a firewall, network or proxy change: hand the plan to `infra-change-reviewer` (Step 4).

## Steps

1. **Identify the target and how it is managed.** Get the host name, address, distro and version, role, and who else administers it. Prove you are on the intended host before any write (`hostnamectl`, `hostname -I`); with several hosts or environments, never infer the target from a name alone. If the host is managed by configuration management or IaC (Ansible, Salt, Puppet, cloud-init, a golden image), change it there; a hand edit is drift that the next run reverts.

2. **Diagnose read-only and record a baseline.** Run `scripts/server_audit.py` on the host (it only reads; run with sudo for sshd, firewall and shadow checks) and the commands for the area in [references/diagnostics.md](references/diagnostics.md):

   ```bash
   scp scripts/server_audit.py admin@host:server_audit.py                      # into the admin's home, not shared /tmp
   ssh -t admin@host 'sudo python3 server_audit.py'                            # table
   ssh -t admin@host 'sudo python3 server_audit.py --json' > before.json       # for diffing
   # passwordless sudo only: ssh admin@host 'sudo python3 - --json' < scripts/server_audit.py
   ```

   Keep `before.json`; the same run after the change is your evidence.

3. **Write the change plan before touching anything.** One row per change:

   | # | Change | Files / units | Command | Verify | Rollback |
   |---|---|---|---|---|---|
   | 1 | Key-only SSH | `/etc/ssh/sshd_config.d/10-hardening.conf` | `sshd -t && systemctl reload ssh` | new session works; `sshd -T` values | remove drop-in, reload |

   Back up every file before editing (`sudo cp -a f f.bak.$(date +%Y%m%d%H%M%S)`, or etckeeper if installed). Prefer drop-ins (`*.d/` directories, `systemctl edit`) over editing vendor files.

4. **Gate risky changes.** SSH, firewall, network, proxy and sudoers changes can lock you out or take the service down: send the plan to `infra-change-reviewer` (PASS/WARNING/BLOCK) before applying. Remote write commands (`ssh host 'sudo ...'`) pass through the core `risky-action-gate`, which asks; answer with the plan row and rollback, never with a bypass flag. Every write needs a rollback command written down before it runs.

5. **Apply by area**, one change at a time, verifying each before the next:

   - **Service units.** Start from [assets/app.service](assets/app.service): dedicated system user, loopback bind, secrets in a root-only `EnvironmentFile`, sandboxing directives, start-limit. `systemd-analyze verify`, `daemon-reload`, `enable --now`, then `systemctl status` and `journalctl -u`. Change packaged units only with drop-ins (`systemctl edit`). Replace cron with timers (`OnCalendar`, `Persistent=true`). Details: [references/service-units.md](references/service-units.md).
   - **Reverse proxy and TLS.** App on `127.0.0.1`, proxy owns 80 and 443. Caddy for automatic certificates with no extra tooling; nginx plus an ACME client otherwise. Validate config before reload (`caddy validate`, `nginx -t`), reload rather than restart. Renewal must be automatic (`certbot renew --dry-run` passes, a deploy hook reloads the proxy) and expiry monitored with `scripts/tls_expiry.py`. Details and acceptance list: [references/proxy-and-tls.md](references/proxy-and-tls.md).
   - **SSH.** Confirm key login for a named sudo admin, keep a second session open, install [assets/sshd-hardening.conf](assets/sshd-hardening.conf) as a `10-` drop-in, `sshd -t`, reload, then open a NEW session before closing the old one. Check effective values with `sshd -T`.
   - **Firewall.** One tool per host. Allow SSH (ideally from the management network) before setting default deny; arm an automatic rollback timer on remote hosts; verify from another machine with `nc -zv`. Container hosts: publish container ports on `127.0.0.1`, because Docker rules bypass ufw. Procedure for ufw, firewalld, nftables and fail2ban: [references/access-and-firewall.md](references/access-and-firewall.md).
   - **Users and permissions.** Named accounts, sudo through a group, sudoers drop-ins validated with `visudo -c` and mode `0440`, service accounts with `nologin`, offboarding with lock plus expiry. Commands in [references/access-and-firewall.md](references/access-and-firewall.md#users-and-privileges).
   - **Disk and logs.** Find the consumer read-only first (`df -hT`, `df -i`, `du -xh --max-depth=1`, `lsof +L1`). Cap journald (`SystemMaxUse`), rotate app logs (`logrotate -d` dry run first), never delete the open log of a running process.
   - **Package updates.** See what would change (`apt list --upgradable`, `dnf check-update`), snapshot or confirm backups, record failed units before, apply (security-only where possible), compare failed units after, check reboot need (`/var/run/reboot-required`, `needs-restarting -r`) and schedule the reboot in a maintenance window. Turn on unattended security updates (`unattended-upgrades`, `dnf-automatic.timer`) and pin what must not move (`apt-mark hold`, `dnf versionlock`).
   - **Hardening baseline.** Pick CIS Level 1 server, assess with OpenSCAP or Lynis, apply section by section with documented exceptions, re-assess: [references/hardening-checklist.md](references/hardening-checklist.md).

6. **Roll out across a small fleet** one host first (canary), verify, then the rest in small batches. Beyond a few hosts or for anything repeated, write it as configuration management and run it with a dry run first (for Ansible: `--check --diff --limit <canary>`); do not loop raw `ssh 'sudo ...'` over a host list.

7. **Verify and record.** Re-run the audit and compare with the baseline; run the area's checks from the Verification table; update the host's runbook (`runbook-postmortem` writes it) with what changed, why, and the rollback.

## Verification

Done means every applicable row has evidence:

| Area | Evidence |
|---|---|
| Any change | `server_audit.py --json` after vs before: no new FAIL, no new failed units (`systemctl --failed`) |
| Service unit | `systemctl is-active` = active; health endpoint answers on loopback; survives `systemctl restart`; `systemd-analyze security` score recorded |
| Proxy and TLS | `tls_expiry.py host` PASS with chain verified; `curl -sSI http://host` redirects to https; renewal dry run succeeds; app port closed from outside |
| SSH | a NEW session with a key succeeds; password login refused (`ssh -o PubkeyAuthentication=no -o PreferredAuthentications=password host` fails); `sshd -T` shows intended values |
| Firewall | port check from another machine shows only intended ports; rollback timer cancelled only after that |
| Users | `sudo -l -U <user>` matches intent; removed users locked and expired |
| Disk and logs | usage back under 80 percent; journald cap active (`journalctl --disk-usage`); `logrotate -d` clean |
| Updates | no pending security updates; reboot done or scheduled; app smoke test passes after reboot |

If something could not be verified (no outside vantage point, no console access), say "not verified" and why.

## Pitfalls

- Enabling a firewall default-deny before allowing SSH, or reloading sshd without a second open session: permanent lockout on remote hosts.
- A vendor drop-in (`50-cloud-init.conf`) silently re-enabling password login because sshd keeps the first value read; check with `sshd -T`, not by reading files.
- `systemctl restart` on a proxy or sshd where `reload` would do: drops live connections.
- Docker-published ports reachable from the internet despite ufw rules.
- Editing units under `/usr/lib/systemd/system`; the next package upgrade reverts them. Forgetting `daemon-reload` after editing a unit.
- Secrets in `Environment=` lines or unit files (world-readable), or in shell history.
- Applying `ip_forward=0` or strict `rp_filter` on container hosts, routers or VPN gateways.
- Certificates renewed but the proxy never reloaded, so the old one keeps serving until it expires; relying on CA e-mails for expiry warnings.
- Hand-fixing a host that config management owns; the fix disappears on the next run.
- `rm` of an active log file: space is not freed until the process closes it.
- Unattended reboots without a maintenance window, or kernel updates applied with no reboot ever (`reboot-required` piling up).
- Copying hardening scripts that append to config files: re-running duplicates lines. Use drop-in files you overwrite as a whole.

## Requirements

- SSH access with sudo on the target host. No paid services.
- `scripts/server_audit.py` and `scripts/tls_expiry.py`: Python 3.8+ standard library only, read-only. Run them with `python3 scripts/<name>.py --help`; `server_audit.py` needs root for the sshd, firewall and shadow checks and reports SKIP otherwise.
- Optional, free: OpenSCAP with SCAP Security Guide content, Lynis, fail2ban, certbot or Caddy, `nmap`/`nc` on a second machine for outside checks.

## References

- [references/diagnostics.md](references/diagnostics.md): read-only command catalog and baseline snapshot.
- [references/service-units.md](references/service-units.md): unit workflow, drop-ins, sandboxing trade-offs, timers, journald, logrotate.
- [references/proxy-and-tls.md](references/proxy-and-tls.md): Caddy and nginx configs, ACME renewal, TLS validation, HSTS rollout.
- [references/access-and-firewall.md](references/access-and-firewall.md): lockout-safe pattern, SSH, users and sudo, ufw, firewalld, nftables, fail2ban.
- [references/hardening-checklist.md](references/hardening-checklist.md): CIS-style baseline by section with assessment tools.
- [assets/app.service](assets/app.service), [assets/sshd-hardening.conf](assets/sshd-hardening.conf): templates.
