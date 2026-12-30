# Read-only diagnostics

Everything on this page only reads. Run it before any change to record a baseline, and after to compare. Commands marked (root) give partial or no output without sudo.

## Identity: am I on the right host?

```bash
hostnamectl                        # hostname, OS, kernel, virtualization
hostname -I                        # addresses
cat /etc/os-release
uptime; who -b                     # load, last boot
```

Compare hostname and address with the host named in the change plan before the first write.

## Baseline snapshot

```bash
sudo python3 scripts/server_audit.py --json > "audit-$(hostname)-before.json"
systemctl list-units --state=failed --no-legend > "failed-$(hostname)-before.txt"
ss -tulpn                          # listeners with process (root)
systemctl list-unit-files --state=enabled --type=service
```

Run the same after the change and diff (`diff <(jq -S . before.json) <(jq -S . after.json)`).

## Services

```bash
systemctl status <unit> --no-pager
systemctl --failed
journalctl -u <unit> -b --no-pager -n 100
systemctl cat <unit>               # effective unit incl. drop-ins
systemctl show <unit> -p ActiveState,SubState,NRestarts,ExecMainStatus
```

## Resources

```bash
free -h
vmstat 1 5                         # r (run queue), si/so (swap), wa (IO wait)
top -b -n 1 | head -20
ps -eo pid,user,%cpu,%mem,etime,cmd --sort=-%mem | head -15
iostat -xz 1 3                     # sysstat package; await and %util per device
dmesg -T --level=err,warn | tail -50   # (root on some distros) OOM kills, disk and NIC errors
```

## Disk

```bash
df -hT                             # space per filesystem
df -i                              # inodes: full inodes look like "disk full" with free space
sudo du -xh --max-depth=1 /var 2>/dev/null | sort -h | tail -15
sudo lsof +L1                      # deleted files still held open
journalctl --disk-usage
docker system df                   # if Docker is installed
```

Common culprits: journal without a cap, app logs without rotation, package caches (`apt-get clean`, `dnf clean all`; write actions), old kernels, container images and volumes, core dumps (`coredumpctl list`).

## Network

```bash
ip -br addr; ip route
ss -s                              # socket summary
ss -tn state established '( dport = :443 or sport = :443 )' | head
resolvectl status                  # DNS on systemd-resolved hosts
dig +short app.example.com
curl -fsS -o /dev/null -w '%{http_code} %{time_total}s\n' http://127.0.0.1:8080/health
nc -zv -w 3 db.internal 5432
```

## Packages and updates

| Question | Debian/Ubuntu | RHEL family |
|---|---|---|
| What would upgrade? | `apt list --upgradable` (after `sudo apt-get update`) | `dnf check-update` |
| Security only? | `sudo unattended-upgrade --dry-run -d` | `dnf updateinfo list --security` |
| Reboot needed? | `test -f /var/run/reboot-required && cat /var/run/reboot-required.pkgs` | `sudo needs-restarting -r` (dnf-utils) |
| Services needing restart? | `sudo needrestart -r l` | `sudo needs-restarting -s` |
| Held or locked packages | `apt-mark showhold` | `dnf versionlock list` |
| Package owning a file | `dpkg -S /path` | `rpm -qf /path` |
| Recent package history | `/var/log/apt/history.log` | `dnf history` |

## Security signals

```bash
sudo journalctl -u ssh -u sshd --since today | grep -Ei 'failed|invalid' | tail
sudo lastb | head                  # failed logins (root)
last -n 20
sudo ausearch -k identity -ts today    # if auditd rules are loaded
sudo fail2ban-client status sshd       # if installed
```

## Hand-off format

Report the snapshot as a table: check, value before, value after, status. Attach the JSON from `server_audit.py` for both runs.
