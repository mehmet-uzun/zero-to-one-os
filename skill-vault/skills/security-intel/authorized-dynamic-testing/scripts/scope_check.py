#!/usr/bin/env python3
"""Scope-enforcement helper for authorized dynamic testing. Standard library only.

Checks whether a target URL or host is inside the written engagement scope BEFORE
any active request is issued. It sends no traffic of its own except, for CIDR
entries, a DNS lookup to resolve a hostname to an IP. Default is OUT OF SCOPE:
if a host is not clearly in scope, it is refused.

scope.txt format: one hostname or CIDR per line, '#' comments, no wildcards
(list each host explicitly, on purpose).

Usage:
  scope_check.py --scope scope.txt --url https://staging.example.com/login
  scope_check.py --scope scope.txt --host 10.0.5.5
Exit: 0 in scope, 1 out of scope / cannot decide, 2 usage error.
"""
import argparse
import ipaddress
import socket
import sys
from urllib.parse import urlparse


def load_scope(path):
    hosts, cidrs = set(), []
    for raw in open(path, encoding="utf-8", errors="ignore"):
        entry = raw.split("#", 1)[0].strip()
        if not entry:
            continue
        if "*" in entry:
            print(f"warning: wildcard '{entry}' ignored (list hosts explicitly)", file=sys.stderr)
            continue
        if "/" in entry:
            try:
                cidrs.append(ipaddress.ip_network(entry, strict=False))
            except ValueError:
                print(f"warning: bad CIDR '{entry}' ignored", file=sys.stderr)
        else:
            hosts.add(entry.lower())
    return hosts, cidrs


def in_scope(host, hosts, cidrs, resolve=True):
    host = (host or "").lower()
    if not host:
        return False, "empty host"
    if host in hosts:
        return True, "exact hostname match"
    # literal IP against CIDRs
    try:
        ip = ipaddress.ip_address(host)
        for net in cidrs:
            if ip in net:
                return True, f"ip in {net}"
        return False, "ip not in any scope CIDR"
    except ValueError:
        pass
    # hostname against CIDRs requires resolution
    if cidrs and resolve:
        try:
            ip = ipaddress.ip_address(socket.gethostbyname(host))
            for net in cidrs:
                if ip in net:
                    return True, f"resolved ip in {net}"
        except (OSError, ValueError):
            return False, "could not resolve host; default out of scope"
    return False, "host not in scope.txt (default out of scope)"


def main():
    ap = argparse.ArgumentParser(description="Scope enforcement for authorized dynamic testing")
    ap.add_argument("--scope", required=True)
    g = ap.add_mutually_exclusive_group(required=True)
    g.add_argument("--url"); g.add_argument("--host")
    ap.add_argument("--no-resolve", action="store_true", help="do not DNS-resolve hostnames for CIDR checks")
    a = ap.parse_args()
    host = urlparse(a.url).hostname if a.url else a.host
    if not host:
        print("error: could not parse host", file=sys.stderr)
        sys.exit(2)
    hosts, cidrs = load_scope(a.scope)
    ok, why = in_scope(host, hosts, cidrs, resolve=not a.no_resolve)
    print(f"{'IN-SCOPE' if ok else 'OUT-OF-SCOPE'} host={host}  ({why})")
    sys.exit(0 if ok else 1)


if __name__ == "__main__":
    main()
