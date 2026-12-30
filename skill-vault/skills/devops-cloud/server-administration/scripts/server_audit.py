#!/usr/bin/env python3
"""Read-only baseline audit of a Linux server.

Runs on the server itself (copy it over, or pipe it: `ssh host 'python3 -' < server_audit.py`).
It never changes anything: it only reads files under /proc, /etc and /sys and runs
query commands (systemctl, ss, sshd -T, ufw status, ...). Checks that need root or a
missing tool are reported as SKIP instead of failing.

Usage:
  python3 server_audit.py                 # table
  python3 server_audit.py --json          # JSON for diffing before/after a change
  python3 server_audit.py --strict        # exit 1 on WARN as well as FAIL
  sudo python3 server_audit.py            # root unlocks sshd -T, firewall and shadow checks

Exit code: 0 all PASS/INFO/SKIP (and WARN without --strict), 1 any FAIL, 2 usage error.
"""
import argparse
import glob
import json
import os
import platform
import re
import shutil
import stat
import subprocess

RESULTS = []


def add(area, check, status, detail=""):
    RESULTS.append({"area": area, "check": check, "status": status, "detail": detail})


def run(cmd, timeout=15):
    """Run a query command without a shell. Returns (rc, stdout) or (None, reason)."""
    if shutil.which(cmd[0]) is None:
        return None, f"{cmd[0]} not installed"
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout,
                           errors="replace")
        return p.returncode, p.stdout.strip()
    except (subprocess.SubprocessError, OSError) as exc:
        return None, str(exc)


def read(path):
    try:
        with open(path, encoding="utf-8", errors="replace") as fh:
            return fh.read().strip()
    except OSError:
        return None


def is_root():
    return hasattr(os, "geteuid") and os.geteuid() == 0


# --- checks -----------------------------------------------------------------

def check_system():
    osr = read("/etc/os-release") or ""
    pretty = next((ln.split("=", 1)[1].strip('"') for ln in osr.splitlines()
                   if ln.startswith("PRETTY_NAME=")), platform.system())
    add("system", "os", "INFO", f"{pretty}, kernel {platform.release()}")
    up = read("/proc/uptime")
    if up:
        days = float(up.split()[0]) / 86400
        add("system", "uptime", "INFO", f"{days:.1f} days")
    rc, out = run(["timedatectl", "show", "-p", "NTPSynchronized", "--value"])
    if rc is None:
        add("system", "time sync", "SKIP", out)
    else:
        add("system", "time sync", "PASS" if out == "yes" else "WARN",
            f"NTPSynchronized={out or 'unknown'}")


def check_units():
    rc, out = run(["systemctl", "--failed", "--no-legend", "--plain"])
    if rc is None:
        add("services", "failed units", "SKIP", out)
        return
    units = [ln.split()[0] for ln in out.splitlines() if ln.strip()]
    add("services", "failed units", "PASS" if not units else "FAIL",
        ", ".join(units) if units else "none")
    for svc in ("auditd", "fail2ban"):
        rc, out = run(["systemctl", "is-active", svc])
        if rc is not None:
            add("services", f"{svc} active", "PASS" if out == "active" else "INFO", out)
    persistent = os.path.isdir("/var/log/journal")
    add("logs", "journald persistent", "PASS" if persistent else "WARN",
        "/var/log/journal exists" if persistent else "journal is volatile, lost on reboot")


def check_listeners():
    rc, out = run(["ss", "-tulnH"])
    if rc is None:
        add("network", "listening sockets", "SKIP", out)
        return
    public = set()
    for ln in out.splitlines():
        parts = ln.split()
        if len(parts) < 5:
            continue
        proto, local = parts[0], parts[4]
        host, _, port = local.rpartition(":")
        host = host.strip("[]").split("%")[0]
        if host in ("127.0.0.1", "::1", "127.0.0.53", "127.0.0.54") or host.startswith("127."):
            continue
        public.add(f"{proto}/{port}")
    ports = sorted(public, key=lambda x: (x.split("/")[0], int(x.split("/")[1]) if x.split("/")[1].isdigit() else 0))
    add("network", "non-loopback listeners", "INFO",
        ", ".join(ports) if ports else "none")


def sshd_effective():
    """Effective sshd settings: `sshd -T` when root, else first-value-wins file parse."""
    if is_root():
        rc, out = run(["sshd", "-T"])
        if rc == 0 and out:
            cfg = {}
            for ln in out.splitlines():
                k, _, v = ln.partition(" ")
                cfg.setdefault(k.lower(), v.strip().lower())
            return cfg, "sshd -T"
    main = "/etc/ssh/sshd_config"
    if not os.path.exists(main):
        return None, "no /etc/ssh/sshd_config"
    cfg = {}

    def parse(path, depth=0):
        text = read(path)
        if text is None or depth > 3:
            return
        for raw in text.splitlines():
            ln = raw.split("#", 1)[0].strip()
            if not ln:
                continue
            # sshd_config separates keyword and value by whitespace or "="
            key, val = (re.split(r"\s*=\s*|\s+", ln, maxsplit=1) + [""])[:2]
            key = key.lower()
            if key == "match":
                return  # settings below Match are conditional; stop here
            if key == "include":
                for pattern in val.split():
                    if not pattern.startswith("/"):
                        pattern = os.path.join("/etc/ssh", pattern)
                    for inc in sorted(glob.glob(pattern)):
                        parse(inc, depth + 1)
                continue
            cfg.setdefault(key, val.strip().lower())  # first value wins

    parse(main)
    return cfg, "file parse (run as root for sshd -T)"


def check_ssh():
    cfg, source = sshd_effective()
    if cfg is None:
        add("ssh", "sshd config", "SKIP", source)
        return
    add("ssh", "config source", "INFO", source)
    wanted = {
        "permitrootlogin": (("no",), ("prohibit-password", "without-password"), "FAIL"),
        "passwordauthentication": (("no",), (), "FAIL"),
        "kbdinteractiveauthentication": (("no",), (), "WARN"),
        "permitemptypasswords": (("no",), (), "FAIL"),
        "x11forwarding": (("no",), (), "WARN"),
    }
    defaults = {"permitrootlogin": "prohibit-password", "passwordauthentication": "yes",
                "kbdinteractiveauthentication": "yes", "permitemptypasswords": "no",
                "x11forwarding": "no", "maxauthtries": "6"}
    for key, (good, soft, bad_status) in wanted.items():
        val = cfg.get(key, defaults.get(key, "unset"))
        if val in good:
            status = "PASS"
        elif val in soft:
            status = "WARN"
        else:
            status = bad_status
        add("ssh", key, status, val)
    tries = cfg.get("maxauthtries", defaults["maxauthtries"])
    add("ssh", "maxauthtries", "PASS" if tries.isdigit() and int(tries) <= 4 else "WARN", tries)


def check_firewall():
    found = False
    rc, out = run(["ufw", "status"])
    if rc is not None:
        found = True
        if "Status: active" in out:
            add("firewall", "ufw", "PASS", "active")
        elif rc != 0 or not out:
            add("firewall", "ufw", "SKIP", "needs root")
        else:
            add("firewall", "ufw", "WARN", out.splitlines()[0] if out else "inactive")
    rc, out = run(["firewall-cmd", "--state"])
    if rc is not None:
        found = True
        add("firewall", "firewalld", "PASS" if out == "running" else "WARN", out or "not running")
    if not found:
        rc, out = run(["nft", "list", "ruleset"])
        if rc is None:
            add("firewall", "host firewall", "SKIP", "no ufw, firewalld or nft found")
        elif rc != 0:
            add("firewall", "nftables", "SKIP", "needs root")
        else:
            add("firewall", "nftables", "PASS" if "hook input" in out else "WARN",
                "input chain present" if "hook input" in out else "no input chain")


def check_sysctl():
    params = {
        "net/ipv4/tcp_syncookies": ("1",),
        "net/ipv4/conf/all/accept_redirects": ("0",),
        "net/ipv4/conf/all/send_redirects": ("0",),
        "net/ipv4/conf/all/accept_source_route": ("0",),
        "net/ipv4/conf/all/log_martians": ("1",),
        "net/ipv4/conf/all/rp_filter": ("1", "2"),
    }
    for path, good in params.items():
        val = read("/proc/sys/" + path)
        name = path.replace("/", ".")
        if val is None:
            add("kernel", name, "SKIP", "not available")
        else:
            add("kernel", name, "PASS" if val in good else "WARN", f"{val} (want {'/'.join(good)})")
    fwd = read("/proc/sys/net/ipv4/ip_forward")
    if fwd is not None:
        add("kernel", "net.ipv4.ip_forward", "INFO",
            f"{fwd} (1 is expected on routers and container hosts, 0 elsewhere)")


def check_permissions():
    # allowed = the most permissive mode accepted; any extra bit is a finding
    files = {"/etc/passwd": 0o644, "/etc/group": 0o644, "/etc/shadow": 0o640, "/etc/gshadow": 0o640}
    for path, allowed in files.items():
        try:
            st = os.stat(path)
        except OSError:
            continue
        mode = stat.S_IMODE(st.st_mode)
        extra = mode & ~allowed
        add("files", f"{path} mode", "PASS" if extra == 0 else "FAIL",
            f"{oct(mode)} (max {oct(allowed)})")
    passwd = read("/etc/passwd")
    if passwd is None:
        add("users", "uid 0 accounts", "SKIP", "cannot read /etc/passwd")
    else:
        uid0 = [ln.split(":")[0] for ln in passwd.splitlines()
                if ln.count(":") >= 3 and ln.split(":")[2] == "0"]
        add("users", "uid 0 accounts", "PASS" if uid0 == ["root"] else "FAIL", ", ".join(uid0))
    shadow = read("/etc/shadow") if is_root() else None
    if shadow is not None:
        # only account names are reported; hash fields are never printed
        empty = [ln.split(":")[0] for ln in shadow.splitlines()
                 if ln.count(":") >= 1 and ln.split(":")[1] == ""]
        add("users", "empty passwords", "PASS" if not empty else "FAIL",
            ", ".join(empty) if empty else "none")
    else:
        add("users", "empty passwords", "SKIP", "needs root")


def check_disk():
    seen = set()
    real = {"ext2", "ext3", "ext4", "xfs", "btrfs", "zfs", "f2fs", "vfat", "apfs"}
    mounts = read("/proc/mounts")
    if mounts is None:
        add("disk", "mounts", "SKIP", "/proc/mounts not available")
        return
    for ln in mounts.splitlines():
        parts = ln.split()
        if len(parts) < 3 or parts[2] not in real or parts[1] in seen:
            continue
        mnt = parts[1]
        seen.add(mnt)
        try:
            vfs = os.statvfs(mnt)
        except OSError:
            continue
        if vfs.f_blocks:
            used = 100 * (vfs.f_blocks - vfs.f_bfree) / vfs.f_blocks
            status = "FAIL" if used >= 95 else "WARN" if used >= 85 else "PASS"
            add("disk", f"{mnt} space", status, f"{used:.0f}% used")
        if vfs.f_files:
            iused = 100 * (vfs.f_files - vfs.f_ffree) / vfs.f_files
            status = "FAIL" if iused >= 95 else "WARN" if iused >= 85 else "PASS"
            add("disk", f"{mnt} inodes", status, f"{iused:.0f}% used")


def check_updates():
    if os.path.exists("/var/run/reboot-required"):
        pkgs = (read("/var/run/reboot-required.pkgs") or "").split()
        add("updates", "reboot required", "WARN", ", ".join(pkgs[:8]) or "yes")
    elif shutil.which("needs-restarting"):
        rc, _ = run(["needs-restarting", "-r"], timeout=30)
        if rc is not None:
            add("updates", "reboot required", "PASS" if rc == 0 else "WARN",
                "no" if rc == 0 else "yes (needs-restarting -r)")
    else:
        add("updates", "reboot required", "PASS", "no marker file")
    auto = read("/etc/apt/apt.conf.d/20auto-upgrades")
    if auto is not None:
        on = 'Unattended-Upgrade "1"' in auto
        add("updates", "unattended-upgrades", "PASS" if on else "WARN", "enabled" if on else "disabled")
    else:
        rc, out = run(["systemctl", "is-enabled", "dnf-automatic.timer"])
        if rc is not None and out in ("enabled", "disabled"):
            add("updates", "dnf-automatic.timer", "PASS" if out == "enabled" else "WARN", out)
        else:
            add("updates", "automatic security updates", "SKIP", "no apt or dnf-automatic config found")


def main():
    ap = argparse.ArgumentParser(description="Read-only Linux server baseline audit")
    ap.add_argument("--json", action="store_true", help="print JSON")
    ap.add_argument("--strict", action="store_true", help="exit 1 on WARN too")
    args = ap.parse_args()

    if platform.system() != "Linux":
        add("system", "platform", "SKIP", f"{platform.system()}: most checks are Linux-only")
    for fn in (check_system, check_units, check_listeners, check_ssh, check_firewall,
               check_sysctl, check_permissions, check_disk, check_updates):
        try:
            fn()
        except Exception as exc:  # one broken check must not hide the others
            add(fn.__name__.replace("check_", ""), "check error", "SKIP", str(exc))

    counts = {s: sum(1 for r in RESULTS if r["status"] == s) for s in ("PASS", "WARN", "FAIL", "SKIP", "INFO")}
    if args.json:
        print(json.dumps({"host": platform.node(), "root": is_root(), "summary": counts,
                          "results": RESULTS}, indent=2))
    else:
        width = max(len(r["check"]) for r in RESULTS) if RESULTS else 10
        for r in RESULTS:
            print(f"{r['status']:<5} {r['area']:<9} {r['check']:<{width}}  {r['detail']}")
        print(" ".join(f"{k}={v}" for k, v in counts.items()) + f" root={is_root()}")
    if counts["FAIL"] or (args.strict and counts["WARN"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
