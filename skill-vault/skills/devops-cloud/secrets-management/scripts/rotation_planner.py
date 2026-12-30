#!/usr/bin/env python3
"""Build a rotation schedule from a secret inventory (names and dates only, never values).

Inventory (JSON array):
  [{"name": "prod-db-password", "type": "database", "store": "secret-manager",
    "last_rotated": "2026-01-15", "owner": "team-a", "environment": "production",
    "expires": "2026-12-01"}]

The interval per secret is min(policy maximum, type default). "expires" (for
certificates and tokens with a hard expiry) pulls the due date forward to
expiry minus --expiry-lead-days. A missing or invalid last_rotated date counts
as overdue.

Urgency: CRITICAL overdue, HIGH due within 7 days, MEDIUM within 14, LOW later.

Usage
  python3 rotation_planner.py --inventory secrets.json [--policy 90d]
                              [--today YYYY-MM-DD] [--expiry-lead-days 14]
                              [--json] [--fail-on-overdue]
Exit: 0 ok, 1 overdue secrets with --fail-on-overdue, 2 input error.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta

POLICY_DAYS = {"30d": 30, "60d": 60, "90d": 90}

# type: (default interval in days, rotation method)
TYPES = {
    "database": (30, "dual-account swap"),
    "password": (30, "dual-account swap or overlap window"),
    "api-key": (90, "overlap window: issue new, deploy, verify, revoke old"),
    "oauth-secret": (90, "overlap window (most providers allow two client secrets)"),
    "webhook-secret": (90, "overlap window: accept both signatures during the switch"),
    "tls-certificate": (60, "automated renewal (ACME or internal CA) with graceful reload"),
    "ssh-key": (90, "short-lived signed certificates instead of static keys"),
    "service-token": (1, "dynamic, short-lived issuance"),
    "ci-credential": (90, "replace with OIDC short-lived identity where possible"),
    "encryption-key": (90, "key versioning: new version encrypts, old versions still decrypt, then rewrap"),
    "signing-key": (365, "publish new public key first, sign with new, retire old after verifiers update"),
}
URGENCY_ORDER = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}


def parse_date(s):
    try:
        return datetime.strptime(str(s), "%Y-%m-%d").date()
    except (TypeError, ValueError):
        return None


def load(path):
    with open(path, encoding="utf-8") as f:
        data = json.load(f)
    if not isinstance(data, list):
        raise ValueError("inventory must be a JSON array")
    out = []
    for i, e in enumerate(data):
        if not isinstance(e, dict):
            print(f"warning: entry {i} is not an object, skipped", file=sys.stderr)
            continue
        if any(k in e for k in ("value", "secret", "password", "token")):
            raise ValueError(f"entry {i} contains a secret value field; the inventory must hold metadata only")
        out.append(e)
    return out


def schedule(inv, policy_days, today, lead_days):
    rows = []
    for i, e in enumerate(inv):
        name = e.get("name", f"unnamed-{i}")
        typ = e.get("type", "unknown")
        type_days, method = TYPES.get(typ, (90, "overlap window"))
        interval = min(policy_days, type_days)
        last = parse_date(e.get("last_rotated"))
        if last is None:
            if e.get("last_rotated"):
                print(f"warning: '{name}' has an invalid last_rotated date, counted as overdue", file=sys.stderr)
            due = today
            days_until = -1
        else:
            due = last + timedelta(days=interval)
            days_until = (due - today).days
        exp = parse_date(e.get("expires"))
        if exp is not None:
            exp_due = exp - timedelta(days=lead_days)
            if exp_due < due:
                due = exp_due
                days_until = (due - today).days
        if days_until < 0 or last is None:
            urgency = "CRITICAL"
        elif days_until <= 7:
            urgency = "HIGH"
        elif days_until <= 14:
            urgency = "MEDIUM"
        else:
            urgency = "LOW"
        rows.append({"name": name, "type": typ, "store": e.get("store", "unknown"),
                     "owner": e.get("owner", "unassigned"), "environment": e.get("environment", "unknown"),
                     "last_rotated": last.isoformat() if last else "NEVER",
                     "interval_days": interval, "next_due": due.isoformat(), "days_until_due": days_until,
                     "expires": exp.isoformat() if exp else None, "urgency": urgency, "method": method})
    rows.sort(key=lambda r: (URGENCY_ORDER[r["urgency"]], r["days_until_due"]))
    return rows


def main(argv=None):
    ap = argparse.ArgumentParser(description="Rotation schedule from a secret inventory (metadata only).")
    ap.add_argument("--inventory", required=True)
    ap.add_argument("--policy", choices=list(POLICY_DAYS), default="90d", help="maximum interval (default 90d)")
    ap.add_argument("--today", help="YYYY-MM-DD (default: today), for reproducible reports")
    ap.add_argument("--expiry-lead-days", type=int, default=14)
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--fail-on-overdue", action="store_true")
    args = ap.parse_args(argv)
    today = parse_date(args.today) if args.today else date.today()
    if today is None:
        print("invalid --today", file=sys.stderr)
        return 2
    try:
        inv = load(args.inventory)
    except (OSError, ValueError) as exc:
        print(f"input error: {exc}", file=sys.stderr)
        return 2
    rows = schedule(inv, POLICY_DAYS[args.policy], today, args.expiry_lead_days)
    summary = {u: sum(1 for r in rows if r["urgency"] == u) for u in URGENCY_ORDER}
    if args.json:
        print(json.dumps({"policy": args.policy, "today": today.isoformat(), "summary": summary,
                          "schedule": rows}, indent=2))
    else:
        print(f"Rotation plan (policy {args.policy}, as of {today.isoformat()}): "
              + "  ".join(f"{k}={v}" for k, v in summary.items()))
        print(f"{'name':28} {'type':16} {'urgency':9} {'last':11} {'next due':11} owner")
        for r in rows:
            print(f"{r['name'][:28]:28} {r['type'][:16]:16} {r['urgency']:9} {r['last_rotated']:11} "
                  f"{r['next_due']:11} {r['owner']}")
        for r in rows:
            if r["urgency"] in ("CRITICAL", "HIGH"):
                print(f"  - {r['name']}: {r['method']}")
    if args.fail_on_overdue and summary["CRITICAL"]:
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
