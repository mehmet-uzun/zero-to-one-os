# SSH, users and firewall without locking yourself out

Every change here can cut the connection you are using. The rule is always the same: prove the new path works from a second session before you remove the old one, and arm an automatic rollback when the change is remote.

## Lockout-safe change pattern

1. Open two SSH sessions. Session A makes the change; session B stays idle as a lifeline.
2. Arm a dead-man switch before a risky firewall change on a remote host (transient timer that undoes it):

   ```bash
   # ufw: disable automatically in 5 minutes unless cancelled
   sudo systemd-run --unit=fw-rollback --on-active=5min /usr/sbin/ufw disable
   # after verifying a NEW session works:
   sudo systemctl stop fw-rollback.timer
   ```

   firewalld has this built in: runtime-only changes (no `--permanent`) vanish on `firewall-cmd --reload`, and rich rules accept `--timeout=300`. Commit with `firewall-cmd --runtime-to-permanent` only after verification.
   nftables: save the current ruleset first (`sudo nft list ruleset > /root/nft-before.nft`), arm `systemd-run --on-active=5min /bin/sh -c 'nft flush ruleset && nft -f /root/nft-before.nft'`, then apply.
3. Apply, then open a fresh session C from outside. Only when C works, cancel the rollback and close A.
4. If you have out-of-band console access (provider web console, IPMI, serial), confirm it works before step 1.

## SSH daemon

- Use a drop-in (`assets/sshd-hardening.conf` to `/etc/ssh/sshd_config.d/10-hardening.conf`) instead of editing the main file. sshd keeps the first value it reads for most keywords and reads included files in lexical order, so `10-` wins over a vendor `50-cloud-init.conf` that may set `PasswordAuthentication yes`. The `Include` line must be near the top of `sshd_config`.
- Validate and reload, never restart blindly: `sudo sshd -t && sudo systemctl reload ssh` (Debian/Ubuntu unit `ssh`, RHEL family `sshd`). On recent Ubuntu, sshd is socket-activated: a `Port` or `ListenAddress` change needs `sudo systemctl daemon-reload && sudo systemctl restart ssh.socket`.
- Check the effective result, not the file: `sudo sshd -T | grep -Ei 'permitrootlogin|passwordauthentication|kbdinteractive|maxauthtries|allowtcpforwarding'`. `sshd -T -C user=acme-admin,host=x,addr=203.0.113.5` shows what a `Match` block resolves to.
- Before `PasswordAuthentication no`: confirm every admin has a working key; keys are ed25519 (`ssh-keygen -t ed25519`), `~/.ssh` is `700` and `authorized_keys` is `600`, owned by the user.
- Changing the SSH port reduces log noise, not risk; if you do it, open the new port in the firewall (and SELinux: `semanage port -a -t ssh_port_t -p tcp 2222`) before restarting.
- Brute-force noise: rate-limit at the firewall (`ufw limit 22/tcp`) or fail2ban (below). Neither replaces key-only auth.

## Users and privileges

```bash
# named admin with sudo (Debian family group: sudo; RHEL family: wheel)
sudo useradd -m -s /bin/bash -G sudo acme-admin
sudo install -d -m 700 -o acme-admin -g acme-admin /home/acme-admin/.ssh
sudo install -m 600 -o acme-admin -g acme-admin acme-admin.pub /home/acme-admin/.ssh/authorized_keys

# service account: no login, no home
sudo useradd --system --no-create-home --shell /usr/sbin/nologin acme-app

# sudoers drop-in, validated before it is live
echo '%acme-ops ALL=(ALL) ALL' | sudo tee /etc/sudoers.d/acme-ops.tmp >/dev/null
sudo visudo -cf /etc/sudoers.d/acme-ops.tmp && sudo install -m 0440 /etc/sudoers.d/acme-ops.tmp /etc/sudoers.d/acme-ops
sudo rm /etc/sudoers.d/acme-ops.tmp

# offboarding: lock and expire, keep files for review
sudo usermod -L -e 1 acme-leaver
sudo -l -U acme-leaver          # confirm no sudo left
```

Review regularly: `getent group sudo wheel`, `last -n 20`, `lastlog | grep -v Never`, UID 0 accounts (`awk -F: '$3==0' /etc/passwd`), `NOPASSWD` lines in `/etc/sudoers.d/`. Never share the root account; never put credentials in shell history (`HISTCONTROL=ignorespace` is not a secret store).

## Firewall

Use exactly one front end per host: `ufw` (Debian/Ubuntu), `firewalld` (RHEL family) or raw `nftables`. Two tools managing the same tables produce rules nobody can reason about.

### ufw

```bash
sudo ufw allow from 203.0.113.0/24 to any port 22 proto tcp   # management network; or: sudo ufw limit 22/tcp
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 80,443/tcp
sudo ufw show added          # review before enabling
sudo ufw enable
sudo ufw status verbose
```

Undo a rule: `sudo ufw status numbered` then `sudo ufw delete <n>`.

### firewalld

```bash
sudo firewall-cmd --get-active-zones
sudo firewall-cmd --zone=public --add-service=https            # runtime only
sudo firewall-cmd --zone=public --add-rich-rule='rule family=ipv4 source address=203.0.113.0/24 service name=ssh accept'
sudo firewall-cmd --zone=public --remove-service=ssh           # only after the rich rule is verified
sudo firewall-cmd --runtime-to-permanent                       # persist once verified
sudo firewall-cmd --list-all
```

### nftables

Edit `/etc/nftables.conf`, check syntax with `sudo nft -c -f /etc/nftables.conf`, apply with `sudo nft -f /etc/nftables.conf`. Minimal inbound policy:

```
table inet filter {
  chain input {
    type filter hook input priority 0; policy drop;
    ct state established,related accept
    ct state invalid drop
    iif "lo" accept
    meta l4proto { icmp, ipv6-icmp } accept
    ip saddr 203.0.113.0/24 tcp dport 22 accept
    tcp dport { 80, 443 } accept
  }
}
```

### Container hosts

Docker writes its own iptables/nftables rules ahead of ufw and firewalld zones: a container started with `-p 8080:8080` is reachable from the internet even when ufw denies 8080. Publish on loopback (`-p 127.0.0.1:8080:8080`, or `"127.0.0.1:8080:8080"` in compose) and expose only the reverse proxy. If you must filter published ports, put rules in the `DOCKER-USER` chain.

### Verify from outside

The host's own view is not proof. From another machine: `nc -zv -w 3 app.example.com 22 80 443 5432` (or `nmap -Pn -p 1-65535 app.example.com` against hosts you own). Expect only the intended ports open.

## fail2ban (optional)

```ini
# /etc/fail2ban/jail.local   (never edit jail.conf; package upgrades overwrite it)
[DEFAULT]
bantime = 1h
findtime = 10m
maxretry = 5
backend = systemd
ignoreip = 127.0.0.1/8 ::1 203.0.113.0/24

[sshd]
enabled = true
maxretry = 3
```

`sudo fail2ban-client -t` validates, `sudo systemctl restart fail2ban`, then `sudo fail2ban-client status sshd`. Put your management network in `ignoreip` so a typo does not ban you. fail2ban does not stop distributed attacks; it reduces noise.
