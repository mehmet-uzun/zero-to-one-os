# systemd units, timers and logs

## Service unit workflow

1. Start from `assets/app.service`. One process per unit; the app logs to stdout/stderr (journald collects it) and listens on loopback.
2. Create the account and directories: `sudo useradd --system --no-create-home --shell /usr/sbin/nologin acme-app`; prefer `StateDirectory=`, `LogsDirectory=`, `RuntimeDirectory=` over manual `mkdir` and `chown`.
3. Secrets go in `EnvironmentFile=` owned by root with mode `0600` (`sudo install -m 600 -o root -g root /dev/null /etc/acme-app/acme-app.env`, then edit). Unit files are world-readable; `systemctl show` prints `Environment=` values.
4. Validate: `sudo systemd-analyze verify /etc/systemd/system/acme-app.service`.
5. Apply: `sudo systemctl daemon-reload && sudo systemctl enable --now acme-app`.
6. Check: `systemctl status acme-app --no-pager`, `journalctl -u acme-app -b --no-pager -n 50`, `curl -fsS http://127.0.0.1:8080/health`.
7. Measure sandboxing: `systemd-analyze security acme-app.service`. Tighten until the app breaks, then back off one directive and record why.

### Changing a unit you did not write

Never edit a packaged unit under `/usr/lib/systemd/system` or `/lib/systemd/system`; upgrades overwrite it. Use a drop-in:

```bash
sudo systemctl edit nginx          # creates /etc/systemd/system/nginx.service.d/override.conf
systemctl cat nginx                # shows the merged result
```

To replace a list-type setting such as `ExecStart=`, clear it first in the drop-in (`ExecStart=` on its own line, then the new value).

### Restart behavior

| Setting | Meaning |
|---|---|
| `Restart=on-failure` | restart after non-zero exit, signal or watchdog; the usual choice |
| `Restart=always` | also after a clean exit; for daemons that must never stop |
| `RestartSec=5s` | wait between restarts |
| `StartLimitIntervalSec=600` + `StartLimitBurst=5` (in `[Unit]`) | stop the loop and leave the unit `failed` so alerting sees it |

After hitting the start limit: fix the cause, then `sudo systemctl reset-failed acme-app && sudo systemctl start acme-app`.

### Sandboxing directives, what they break

| Directive | Breaks when the app |
|---|---|
| `ProtectSystem=strict` | writes anywhere outside `ReadWritePaths=` and the `*Directory=` paths |
| `ProtectHome=true` | reads or writes under `/home`, `/root` |
| `PrivateTmp=true` | shares files with other processes through `/tmp` |
| `PrivateDevices=true` | needs hardware devices (GPU, serial) |
| `RestrictAddressFamilies=` | uses netlink, packet or Bluetooth sockets |
| `CapabilityBoundingSet=` (empty) | binds ports below 1024 (add `CAP_NET_BIND_SERVICE` to both bounding and ambient sets, or keep the port above 1024 behind the proxy) |
| `MemoryDenyWriteExecute=true` | is a JIT runtime (Node.js, Java, .NET, PyPy); leave it out there |

## Timers instead of cron

```ini
# /etc/systemd/system/acme-backup.service
[Unit]
Description=Acme nightly backup
[Service]
Type=oneshot
User=acme-app
ExecStart=/opt/acme-app/bin/backup

# /etc/systemd/system/acme-backup.timer
[Unit]
Description=Run acme-backup daily
[Timer]
OnCalendar=*-*-* 02:30:00
RandomizedDelaySec=15m
Persistent=true
[Install]
WantedBy=timers.target
```

`systemd-analyze calendar '*-*-* 02:30:00'` previews the schedule. Enable with `sudo systemctl enable --now acme-backup.timer`; inspect with `systemctl list-timers` and `journalctl -u acme-backup`. `Persistent=true` runs a missed job after downtime. Failures are visible in `systemctl --failed`, unlike silent cron mail.

## Logs

### journald

```bash
journalctl -u acme-app --since "1 hour ago" --no-pager
journalctl -p warning -b --no-pager            # warnings and worse since boot
journalctl -b -1 -p err --no-pager             # errors from the previous boot (needs persistent storage)
journalctl -k --since today                    # kernel: OOM kills, disk errors
journalctl --disk-usage
```

Persistent storage and a size cap, as a drop-in `/etc/systemd/journald.conf.d/50-retention.conf`:

```ini
[Journal]
Storage=persistent
SystemMaxUse=1G
MaxRetentionSec=1month
```

Then `sudo systemctl restart systemd-journald`. One-off cleanup (write action, needs approval): `sudo journalctl --vacuum-time=14d` or `--vacuum-size=500M`.

### logrotate for apps that write files

```
# /etc/logrotate.d/acme-app
/var/log/acme-app/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 acme-app adm
    sharedscripts
    postrotate
        systemctl reload acme-app >/dev/null 2>&1 || true
    endscript
}
```

Dry run: `sudo logrotate -d /etc/logrotate.d/acme-app` (debug mode changes nothing). Use `copytruncate` only for apps that cannot reopen their log file on a signal; it can lose lines written during the copy.

### Disk filled by logs

- A deleted log still held open keeps its space: `sudo lsof +L1` lists them; reload or restart the owning service to release it.
- Never `rm` the active log of a running process to free space; truncate it (`sudo truncate -s 0 file`) or rotate it.
