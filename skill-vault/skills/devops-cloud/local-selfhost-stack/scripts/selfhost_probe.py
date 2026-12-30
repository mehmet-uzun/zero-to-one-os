#!/usr/bin/env python3
"""selfhost_probe.py: read-only health and listener probe for a local self-hosted service stack.

    python3 selfhost_probe.py status [--service NAME ...] [--timeout 5] [--json]
    python3 selfhost_probe.py ports [--process NAME ...] [--json]
    python3 selfhost_probe.py --self-test

status  Probes each service in the profile (selfhost.services[]: name, url, health_path, expect, always_on,
        egress) with one GET on url + health_path, redirects not followed. expect "200": up on 2xx or 3xx
        (curl -f semantics); expect "<500": up on any answer below 500. No answer: unreachable.
        Without services the result is {"status": "needs-input", "missing": ["selfhost.services"]}, exit 0,
        and nothing is probed. Inside an isolated directory a service whose egress is set is skipped.
ports   Lists TCP listeners that are not bound to loopback (127.0.0.1, ::1): lsof when present, else
        `ss -ltnp`, else /proc/net/tcp and tcp6 (no process names). Needs no profile.

Profile: read with the z2o-os profile reader (../../../../scripts/profile.py); a missing or broken
reader means no services (needs-input) and, for isolation, fail-closed (every egress service skipped).
Standard library only, Python 3.8+, macOS and Linux. Writes nothing.
Exit codes: 0 ok (status: every probed service up, or needs-input; ports: no exposed listener),
1 a service down or unreachable / an exposed listener, 2 usage.
"""
import argparse
import importlib.util
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import urllib.error
import urllib.request

PROFILE_PY = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..", "..", "scripts", "profile.py"))
LOOPBACK = ("127.", "::1", "[::1]", "localhost")


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *a, **k):
        return None


def _profile_module():
    try:
        spec = importlib.util.spec_from_file_location("am_profile", PROFILE_PY)
        mod = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(mod)
        return mod
    except Exception:
        return None


def load_services():
    """(services, isolated) from the profile; a missing reader gives ([], True)."""
    mod = _profile_module()
    if mod is None:
        return [], True
    try:
        prof = mod.load()
        services = [s for s in (prof.get("selfhost") or {}).get("services") or [] if isinstance(s, dict) and s.get("url")]
        return services, bool(mod.is_isolated(os.getcwd()))
    except Exception:
        return [], True


def http_status(url, timeout):
    opener = urllib.request.build_opener(_NoRedirect)
    req = urllib.request.Request(url, headers={"User-Agent": "selfhost-probe/1.0", "Accept": "*/*"})
    try:
        with opener.open(req, timeout=timeout) as r:
            return r.status
    except urllib.error.HTTPError as e:
        return e.code
    except (urllib.error.URLError, OSError, ValueError):
        return 0


def judge(code, expect):
    if code == 0:
        return "unreachable"
    if expect == "<500":
        return "up" if code < 500 else "down"
    return "up" if 200 <= code < 400 else "down"


def cmd_status(args):
    services, isolated = load_services()
    if not services:
        out = {"status": "needs-input", "missing": ["selfhost.services"]}
        print(json.dumps(out) if args.json else "needs-input: selfhost.services (no services in the profile)")
        return 0
    wanted = set(args.service or [])
    unknown = sorted(wanted - {s.get("name") for s in services})
    if unknown:
        print("unknown service: " + ", ".join(unknown), file=sys.stderr)
        return 2
    rows = []
    for s in services:
        if wanted and s.get("name") not in wanted:
            continue
        expect = s.get("expect") or "200"
        path = s.get("health_path") or "/"
        url = str(s["url"]).rstrip("/") + ("/" + path.lstrip("/") if path != "/" else "/")
        row = {"name": s.get("name"), "health_url": url, "expect": expect, "always_on": bool(s.get("always_on"))}
        if isolated and s.get("egress"):
            row.update(state="skipped", http_status=None, note="skipped: isolated directory and the service sends data out")
        else:
            code = http_status(url, args.timeout)
            row.update(state=judge(code, expect), http_status=code)
        rows.append(row)
    bad = [r for r in rows if r["state"] in ("down", "unreachable")]
    if args.json:
        print(json.dumps({"status": "ok", "services": rows, "not_up": [r["name"] for r in bad]}, indent=2))
    else:
        for r in rows:
            code = "-" if r["http_status"] is None else "%03d" % r["http_status"]
            print("%-12s %-11s %s  %s%s" % (r["name"], r["state"], code, r["health_url"], "  (always on)" if r["always_on"] else ""))
    return 1 if bad else 0


# ---- listeners ---------------------------------------------------------------------------------------
def _split_addr(a):
    a = a.strip()
    if a.startswith("[") and "]:" in a:
        host, port = a[1:].rsplit("]:", 1)
    elif a.count(":") > 1 and not a.startswith("["):
        host, port = a.rsplit(":", 1)
    else:
        host, _, port = a.rpartition(":")
    return host, port


def _is_loopback(host):
    h = host.strip("[]").lower()
    return h.startswith("127.") or h in ("::1", "localhost") or h.startswith("::ffff:127.")


def from_lsof(text):
    out = []
    for line in text.splitlines()[1:]:
        f = line.split()
        if len(f) < 9:
            continue
        for tok in f[8:]:
            if re.search(r":\d+$", tok):
                host, port = _split_addr(tok)
                out.append({"process": f[0], "pid": f[1], "host": host or "*", "port": int(port)})
                break
    return out


def from_ss(text):
    out = []
    for line in text.splitlines():
        f = line.split()
        if len(f) < 4 or not f[0].upper().startswith("LISTEN"):
            continue
        host, port = _split_addr(f[3])
        m = re.search(r'users:\(\("([^"]+)",pid=(\d+)', line)
        if port.isdigit():
            out.append({"process": m.group(1) if m else None, "pid": m.group(2) if m else None, "host": host or "*", "port": int(port)})
    return out


def from_proc(paths=("/proc/net/tcp", "/proc/net/tcp6")):
    out = []
    for p in paths:
        try:
            lines = open(p, encoding="ascii").read().splitlines()[1:]
        except OSError:
            continue
        for line in lines:
            f = line.split()
            if len(f) < 4 or f[3] != "0A":  # 0A = LISTEN
                continue
            hexip, hexport = f[1].split(":")
            if len(hexip) == 8:
                b = bytes.fromhex(hexip)[::-1]
                host = ".".join(str(x) for x in b)
            else:
                words = [hexip[i:i + 8] for i in range(0, 32, 8)]
                raw = b"".join(bytes.fromhex(w)[::-1] for w in words)
                host = ":".join(raw[i:i + 2].hex() for i in range(0, 16, 2))
                host = "::1" if raw == b"\0" * 15 + b"\1" else ("::" if raw == b"\0" * 16 else host)
                if raw[:12] == b"\0" * 10 + b"\xff\xff":
                    host = "::ffff:" + ".".join(str(x) for x in raw[12:])
            out.append({"process": None, "pid": None, "host": host, "port": int(hexport, 16)})
    return out


def _linux_non_root():
    return sys.platform.startswith("linux") and hasattr(os, "geteuid") and os.geteuid() != 0


def listeners():
    """(rows, source); source is lsof, ss, proc or none. Linux without root: ss first, because lsof run by a user
    lists only that user's sockets and a rootful docker-proxy would not appear at all."""
    if _linux_non_root() and shutil.which("ss"):
        r = subprocess.run(["ss", "-ltnpH"], capture_output=True, text=True, timeout=20)
        return from_ss(r.stdout), "ss"
    if shutil.which("lsof"):
        r = subprocess.run(["lsof", "-nP", "-iTCP", "-sTCP:LISTEN"], capture_output=True, text=True, timeout=20)
        return from_lsof(r.stdout), "lsof"
    if shutil.which("ss"):
        r = subprocess.run(["ss", "-ltnpH"], capture_output=True, text=True, timeout=20)
        return from_ss(r.stdout), "ss"
    if os.path.exists("/proc/net/tcp"):
        return from_proc(), "proc"
    return [], "none"


def cmd_ports(args):
    rows, source = listeners()
    want = set(args.process or [])
    seen, exposed, hidden = set(), [], set()
    for r in rows:
        if _is_loopback(r["host"]):
            continue
        if want and r["process"] is None:
            hidden.add((r["host"], r["port"]))  # a socket whose owner this user cannot see (root process)
            continue
        if want and r["process"] not in want:
            continue
        key = (r["process"], r["pid"], r["host"], r["port"])
        if key not in seen:
            seen.add(key)
            exposed.append(r)
    exposed.sort(key=lambda r: (r["port"], str(r["process"])))
    if args.json:
        print(json.dumps({"source": source, "exposed": exposed, "unattributed": len(hidden)}, indent=2))
    else:
        if source == "none":
            print("no listener source (lsof, ss, /proc/net/tcp); nothing checked")
        for r in exposed:
            print("%-20s pid %-7s %s:%d" % (r["process"] or "?", r["pid"] or "?", r["host"], r["port"]))
        if hidden:
            print("not measured: %d listener(s) off loopback belong to processes this user cannot see; run as root"
                  % len(hidden))
        if not exposed and not hidden and source != "none":
            print("every TCP listener%s is on loopback (source: %s)" % (" of " + "/".join(sorted(want)) if want else "", source))
    return 1 if exposed else 0


# ---- self-test ---------------------------------------------------------------------------------------
def self_test():
    fails = []

    def ok(name, cond):
        print(("PASS  " if cond else "FAIL  ") + name)
        if not cond:
            fails.append(name)

    ok("judge 200", judge(200, "200") == "up" and judge(302, "200") == "up" and judge(404, "200") == "down")
    ok("judge <500", judge(404, "<500") == "up" and judge(500, "<500") == "down" and judge(0, "<500") == "unreachable")
    lsof = ("COMMAND PID USER FD TYPE DEVICE SIZE/OFF NODE NAME\n"
            "ssh 10 u 5u IPv4 0x1 0t0 TCP 127.0.0.1:3000 (LISTEN)\n"
            "ssh 10 u 6u IPv4 0x2 0t0 TCP *:8080 (LISTEN)\n"
            "svc 11 u 7u IPv6 0x3 0t0 TCP [::1]:9000 (LISTEN)\n")
    rows = from_lsof(lsof)
    ok("lsof parse", [(r["host"], r["port"]) for r in rows] == [("127.0.0.1", 3000), ("*", 8080), ("::1", 9000)])
    ok("loopback", _is_loopback("127.0.0.1") and _is_loopback("[::1]") and not _is_loopback("*") and not _is_loopback("0.0.0.0"))
    ss = ('LISTEN 0 4096 0.0.0.0:5432 0.0.0.0:* users:(("docker-proxy",pid=99,fd=4))\n'
          "LISTEN 0 128 127.0.0.1:631 0.0.0.0:*\n"
          'LISTEN 0 4096 [::]:5432 [::]:* users:(("docker-proxy",pid=98,fd=4))\n')
    rows = from_ss(ss)
    ok("ss parse", [(r["process"], r["host"], r["port"]) for r in rows]
       == [("docker-proxy", "0.0.0.0", 5432), (None, "127.0.0.1", 631), ("docker-proxy", "::", 5432)])
    with tempfile.TemporaryDirectory() as d:
        p4 = os.path.join(d, "tcp")
        with open(p4, "w") as f:
            f.write("  sl  local_address rem_address   st\n"
                    "   0: 0100007F:0BB8 00000000:0000 0A\n"
                    "   1: 00000000:1F90 00000000:0000 0A\n"
                    "   2: 00000000:1F91 00000000:0000 01\n")
        rows = from_proc((p4,))
        ok("proc parse", [(r["host"], r["port"]) for r in rows] == [("127.0.0.1", 3000), ("0.0.0.0", 8080)])
    print("%d failed" % len(fails) if fails else "all passed")
    return 1 if fails else 0


def main(argv=None):
    if argv is None:
        argv = sys.argv[1:]
    if argv[:1] == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd")
    s = sub.add_parser("status", help="probe the health endpoint of each profile service")
    s.add_argument("--service", action="append", metavar="NAME")
    s.add_argument("--timeout", type=float, default=5)
    s.add_argument("--json", action="store_true")
    p = sub.add_parser("ports", help="list TCP listeners off loopback")
    p.add_argument("--process", action="append", metavar="NAME")
    p.add_argument("--json", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "status":
        return cmd_status(a)
    if a.cmd == "ports":
        return cmd_ports(a)
    ap.print_help(sys.stderr)
    return 2


if __name__ == "__main__":
    sys.exit(main())
