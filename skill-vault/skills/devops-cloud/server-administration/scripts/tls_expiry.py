#!/usr/bin/env python3
"""Report days until TLS certificate expiry for one or more endpoints.

Connects with full certificate and hostname verification (the same check a browser
does), sends SNI, reads notAfter and the negotiated protocol. A verification failure
is itself a FAIL: an expired, self-signed or wrong-name certificate is what this
script exists to catch. Read-only, standard library only.

Usage:
  python3 tls_expiry.py app.example.com
  python3 tls_expiry.py app.example.com:8443 api.example.com --warn-days 21 --fail-days 7
  python3 tls_expiry.py '[2001:db8::10]:443'
  python3 tls_expiry.py app.example.com --json

Exit code: 0 all PASS, 1 any FAIL (or WARN with --strict), 2 usage error.
"""
import argparse
import json
import socket
import ssl
from datetime import datetime, timezone


def split_target(target):
    """host, host:port, [v6addr] or [v6addr]:port -> (host, port)."""
    if target.startswith("["):
        host, _, rest = target[1:].partition("]")
        port = rest.lstrip(":")
    elif target.count(":") > 1:  # bare IPv6 address without a port
        host, port = target, ""
    else:
        host, _, port = target.partition(":")
    if port and not port.isdigit():
        raise ValueError(f"bad port in {target!r}")
    return host, int(port) if port else 443


def check(target, warn_days, fail_days, timeout):
    try:
        host, port = split_target(target)
    except ValueError as exc:
        return {"target": target, "status": "FAIL", "days_left": None, "not_after": None,
                "protocol": None, "issuer": None, "detail": str(exc)}
    shown = f"[{host}]:{port}" if ":" in host else f"{host}:{port}"
    row = {"target": shown, "status": "FAIL", "days_left": None,
           "not_after": None, "protocol": None, "issuer": None, "detail": ""}
    ctx = ssl.create_default_context()
    try:
        with socket.create_connection((host, port), timeout=timeout) as sock:
            with ctx.wrap_socket(sock, server_hostname=host) as tls:
                cert = tls.getpeercert()
                row["protocol"] = tls.version()
    except ssl.SSLCertVerificationError as exc:
        row["detail"] = f"verification failed: {exc.verify_message or exc}"
        return row
    except (OSError, ssl.SSLError) as exc:
        row["detail"] = f"connection failed: {exc}"
        return row
    not_after = datetime.fromtimestamp(ssl.cert_time_to_seconds(cert["notAfter"]), tz=timezone.utc)
    days = (not_after - datetime.now(timezone.utc)).days
    issuer = dict(x[0] for x in cert.get("issuer", ()))
    row.update(days_left=days, not_after=not_after.isoformat(),
               issuer=issuer.get("organizationName") or issuer.get("commonName"))
    if days <= fail_days:
        row["status"], row["detail"] = "FAIL", f"expires in {days} days"
    elif days <= warn_days:
        row["status"], row["detail"] = "WARN", f"expires in {days} days, check renewal"
    else:
        row["status"], row["detail"] = "PASS", f"{days} days left"
    if row["protocol"] in ("TLSv1", "TLSv1.1"):
        row["status"], row["detail"] = "FAIL", row["detail"] + f"; legacy protocol {row['protocol']}"
    return row


def main():
    ap = argparse.ArgumentParser(description="TLS certificate expiry check")
    ap.add_argument("targets", nargs="+", help="host or host:port (default port 443)")
    ap.add_argument("--warn-days", type=int, default=21)
    ap.add_argument("--fail-days", type=int, default=7)
    ap.add_argument("--timeout", type=float, default=10.0)
    ap.add_argument("--strict", action="store_true", help="exit 1 on WARN too")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    if args.fail_days >= args.warn_days:
        ap.error("--fail-days must be lower than --warn-days")

    rows = [check(t, args.warn_days, args.fail_days, args.timeout) for t in args.targets]
    if args.json:
        print(json.dumps(rows, indent=2))
    else:
        for r in rows:
            extra = f" ({r['protocol']}, {r['issuer']})" if r["protocol"] else ""
            print(f"{r['status']:<5} {r['target']:<35} {r['detail']}{extra}")
    bad = any(r["status"] == "FAIL" for r in rows) or (args.strict and any(r["status"] == "WARN" for r in rows))
    return 1 if bad else 0


if __name__ == "__main__":
    raise SystemExit(main())
