# Linux hardening checklist (CIS-style baseline)

Derived from the CIS Benchmark section layout for Ubuntu, Debian and RHEL-family servers. Use it to scope a hardening change, then measure with a scanner. Every item is a change: back up the file, apply on one host first, verify, then roll out.

Pick the profile first: CIS has separate **server** and **workstation** benchmarks, each with Level 1 (low breakage) and Level 2 (defense in depth, may break apps). Default to Level 1 server.

## 1. Assess before and after

| Tool | Command | Notes |
|---|---|---|
| Built-in audit | `sudo python3 scripts/server_audit.py --json > before.json` | Read-only, quick baseline for diffing |
| OpenSCAP | `sudo oscap xccdf eval --profile xccdf_org.ssgproject.content_profile_cis_level1_server --results results.xml --report report.html /usr/share/xml/scap/ssg/content/ssg-<distro><ver>-ds.xml` | Packages `openscap-scanner` (or `openscap`) and `scap-security-guide`; data stream name varies by distro and version: `ls /usr/share/xml/scap/ssg/content/` |
| Lynis | `sudo lynis audit system --quick` | Hardening index plus suggestions; free |
| Ansible remediation | CIS roles run with `--check --diff` first | Only for fleets; review every task, set a skip list for exceptions |

Record each accepted exception with a reason (for example "ip_forward=1: container host"). Re-assess quarterly and after major upgrades.

## 2. Filesystem and boot (CIS section 1)

- Disable unused filesystem modules: drop-in `/etc/modprobe.d/cis.conf` with `install cramfs /bin/false` and `blacklist cramfs` (same for `freevxfs`, `jffs2`, `hfs`, `hfsplus`, `udf`). Skip `squashfs` on hosts that use snaps; skip `udf`/`vfat` where removable media or UEFI needs them.
- `/tmp` on its own mount with `nodev,nosuid,noexec` (tmpfs or partition). `noexec` breaks some installers that run from `/tmp`; test.
- `/dev/shm` with `nodev,nosuid,noexec` in `/etc/fstab`, then `mount -o remount /dev/shm`.
- Bootloader config `root:root 0600` (`/boot/grub/grub.cfg` or `/boot/grub2/grub.cfg`); bootloader password only where physical or console access is a threat.
- Keep packages updated and automatic security updates on (see SKILL.md step on updates).
- File integrity monitoring (AIDE) where required: initialize after hardening, not before.

## 3. Services (CIS section 2)

- List what is enabled: `systemctl list-unit-files --type=service --state=enabled`.
- Disable what the host role does not need, for example `avahi-daemon`, `cups`, `rpcbind`, `nfs-server`, `vsftpd`, `dovecot`, `smbd`, `squid`, `slapd`, `named`, `xinetd`: `systemctl disable --now <svc>`; `systemctl mask <svc>` if a package keeps re-enabling it.
- Time sync: one client only (`chrony` or `systemd-timesyncd`); check `timedatectl`.
- Mail transfer agent, if installed, listens on loopback only.

## 4. Network parameters (CIS section 3)

Drop-in `/etc/sysctl.d/60-hardening.conf`, apply with `sysctl --system`:

```
net.ipv4.conf.all.send_redirects = 0
net.ipv4.conf.default.send_redirects = 0
net.ipv4.conf.all.accept_redirects = 0
net.ipv4.conf.default.accept_redirects = 0
net.ipv4.conf.all.secure_redirects = 0
net.ipv4.conf.default.secure_redirects = 0
net.ipv4.conf.all.accept_source_route = 0
net.ipv4.conf.default.accept_source_route = 0
net.ipv4.conf.all.log_martians = 1
net.ipv4.conf.default.log_martians = 1
net.ipv4.icmp_echo_ignore_broadcasts = 1
net.ipv4.icmp_ignore_bogus_error_responses = 1
net.ipv4.conf.all.rp_filter = 1
net.ipv4.conf.default.rp_filter = 1
net.ipv4.tcp_syncookies = 1
net.ipv6.conf.all.accept_redirects = 0
net.ipv6.conf.default.accept_redirects = 0
# Only on hosts that are not routers, VPN gateways or container hosts:
# net.ipv4.ip_forward = 0
# Only where IPv6 router advertisements are not used for addressing:
# net.ipv6.conf.all.accept_ra = 0
```

`ip_forward = 0` breaks Docker, Kubernetes nodes, VPN and NAT gateways. `rp_filter = 1` (strict) can break asymmetric routing; use `2` (loose) there. Test networking after `sysctl --system`.

Host firewall: default deny inbound, explicit allows, see [access-and-firewall.md](access-and-firewall.md).

## 5. Logging and auditing (CIS section 4)

- journald persistent: `/etc/systemd/journald.conf.d/50-persistent.conf` with `[Journal]`, `Storage=persistent`, `SystemMaxUse=1G`; `systemctl restart systemd-journald`.
- auditd installed and enabled (`auditd`, plus `audispd-plugins` on Debian family). Rules in `/etc/audit/rules.d/50-baseline.rules`, load with `augenrules --load`:

```
-w /etc/sudoers -p wa -k scope
-w /etc/sudoers.d/ -p wa -k scope
-w /etc/passwd -p wa -k identity
-w /etc/shadow -p wa -k identity
-w /etc/group -p wa -k identity
-w /etc/gshadow -p wa -k identity
-w /etc/ssh/sshd_config -p wa -k sshd
-w /etc/ssh/sshd_config.d/ -p wa -k sshd
-a always,exit -F arch=b64 -S adjtimex,settimeofday,clock_settime -k time-change
-a always,exit -F arch=b64 -S sethostname,setdomainname -k system-locale
-a always,exit -F arch=b64 -S chmod,fchmod,fchmodat -F auid>=1000 -F auid!=unset -k perm_mod
-a always,exit -F arch=b64 -S unlink,unlinkat,rename,renameat -F auid>=1000 -F auid!=unset -k delete
-w /sbin/insmod -p x -k modules
-w /sbin/modprobe -p x -k modules
# Make the ruleset immutable until reboot; add LAST and only once rules are final:
# -e 2
```

  Query with `ausearch -k identity -ts today` and `aureport --summary`. With `-e 2`, rule changes need a reboot.
- Remote log shipping (rsyslog, journald upload or an agent) to a host the server cannot delete from. Use TLS for the transport.

## 6. Access, authentication, authorization (CIS section 5)

- SSH: drop-in from `assets/sshd-hardening.conf`, lockout-safe procedure in [access-and-firewall.md](access-and-firewall.md). `Protocol 2` is obsolete (protocol 1 support was removed from OpenSSH); do not add it.
- sudo: named accounts in a group, `Defaults use_pty`, `Defaults logfile=/var/log/sudo.log`; validate every edit with `visudo -c`.
- Password policy for local passwords (`/etc/security/pwquality.conf`): `minlen = 14`, `minclass = 4` or the per-class credits. `/etc/login.defs`: `PASS_MAX_DAYS 365`, `PASS_MIN_DAYS 1`, `PASS_WARN_AGE 7`. Lock inactive accounts after 30 days: `useradd -D -f 30`. Key-only SSH makes these matter mostly for console and sudo.
- Failed-login lockout (`pam_faillock`) only with a tested console recovery path.

## 7. System maintenance (CIS section 6)

| File | Owner | Max mode |
|---|---|---|
| `/etc/passwd` | root:root | 644 |
| `/etc/group` | root:root | 644 |
| `/etc/shadow` | root:shadow (Debian) or root:root | 640 (000 on RHEL family) |
| `/etc/gshadow` | root:shadow or root:root | 640 (000 on RHEL family) |
| `/etc/ssh/sshd_config` | root:root | 600 |

Read-only sweeps:

```bash
# world-writable files on local filesystems (should be none outside /tmp-like dirs)
sudo find / -xdev -type f -perm -0002 -print 2>/dev/null
# world-writable dirs without sticky bit
sudo find / -xdev -type d -perm -0002 ! -perm -1000 -print 2>/dev/null
# SUID/SGID inventory: compare against the previous run, investigate new entries
sudo find / -xdev \( -perm -4000 -o -perm -2000 \) -type f -print 2>/dev/null | sort
# files with no owner
sudo find / -xdev \( -nouser -o -nogroup \) -print 2>/dev/null
# accounts with UID 0 other than root
awk -F: '$3==0 {print $1}' /etc/passwd
```

## Rollout

1. Assess on one host, write the change list with exceptions.
2. Apply on a staging or canary host, run the app's smoke tests, re-assess.
3. Roll out in batches; re-run the scanner after each batch.
4. Schedule re-assessment (quarterly, and after distro upgrades).
