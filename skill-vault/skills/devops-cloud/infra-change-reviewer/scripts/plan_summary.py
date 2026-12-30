#!/usr/bin/env python3
"""Summarize and risk-flag an IaC plan in JSON form (Python 3.8+, standard library only).

Input is the machine-readable plan from `terraform show -json tfplan` or
`tofu show -json tfplan`. Prints add/change/destroy/replace counts, lists every
destroy and replace (with the attributes that force replacement), and flags:
  - destroy or replace of stateful resources (databases, buckets, disks, keys, zones)
  - ingress open to 0.0.0.0/0 or ::/0, worst on admin and database ports or all protocols;
    an update that opens a previously internal rule is flagged as new exposure
  - IAM policy documents with wildcard actions
  - encryption turned off, public access turned on
  - secret-looking attributes not marked sensitive
  - missing required tags (--required-tags)
  - drift detected outside the code (resource_drift) and providers without version constraints
It reads a file only; it does not call any provider or cloud API.

Usage:
  terraform show -json tfplan > plan.json
  python3 plan_summary.py plan.json
  python3 plan_summary.py plan.json --required-tags environment,owner --output json
  python3 plan_summary.py plan.json --fail-on high          # CI gate

Exit codes: 0 = no finding at or above --fail-on, 1 = finding at or above --fail-on, 2 = usage error.
"""

import argparse
import json
import re
import sys

SEVERITIES = ["critical", "high", "medium", "low", "info"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
STATEFUL = re.compile(
    r"(db_instance|db_cluster|rds|database|sql|spanner|bigtable|cosmos|dynamodb|_table$|bucket|storage_account|"
    r"blob|disk|volume|ebs|efs|filesystem|file_share|redis|elasticache|memorystore|cache_cluster|kms|key_vault|"
    r"crypto_key|secret|dns_zone|managed_zone|route53_zone|hosted_zone|snapshot|backup|persistent|opensearch|"
    r"elasticsearch|kafka|msk|queue|topic)", re.IGNORECASE)
OPEN_CIDR = {"0.0.0.0/0", "::/0", "*", "Internet", "any"}
CIDR_KEYS = re.compile(r"(cidr|source_range|source_address_prefix|remote_ip_prefix|ip_range|prefixes)", re.IGNORECASE)
ADMIN_PORTS = {22: "SSH", 3389: "RDP", 23: "Telnet", 2375: "Docker API", 2376: "Docker API TLS", 5985: "WinRM", 5986: "WinRM"}
DATA_PORTS = {3306: "MySQL", 5432: "PostgreSQL", 1433: "SQL Server", 1521: "Oracle", 6379: "Redis", 11211: "Memcached",
              27017: "MongoDB", 9200: "Elasticsearch", 9042: "Cassandra", 5984: "CouchDB", 9092: "Kafka"}
SECRET_KEY = re.compile(r"(password|passwd|secret|token|private_key|api_key|apikey|access_key|connection_string)", re.IGNORECASE)
NOT_SECRET_KEY = re.compile(r"(_arn$|_id$|_name$|_version$|length|_wo_version|rotation|policy|_kms_|enabled)", re.IGNORECASE)


def actions_of(rc):
    a = rc.get("change", {}).get("actions", [])
    if "delete" in a and "create" in a:
        return "replace"
    if a == ["create"]:
        return "create"
    if a == ["update"]:
        return "update"
    if a == ["delete"]:
        return "delete"
    if a == ["read"]:
        return "read"
    return "no-op"


def walk(value, path=""):
    if isinstance(value, dict):
        for k, v in value.items():
            yield from walk(v, "%s.%s" % (path, k) if path else k)
    elif isinstance(value, list):
        for i, v in enumerate(value):
            yield from walk(v, "%s[%d]" % (path, i))
    else:
        yield path, value


def is_sensitive(sens, path):
    node = sens
    for part in re.findall(r"[^.\[\]]+", path):
        if node is True:
            return True
        if isinstance(node, dict):
            node = node.get(part, False)
        elif isinstance(node, list) and part.isdigit() and int(part) < len(node):
            node = node[int(part)]
        else:
            return False
    return node is True


def port_range(obj):
    lo = obj.get("from_port", obj.get("port"))
    hi = obj.get("to_port", lo)
    for key in ("port_range", "destination_port_range"):
        if isinstance(obj.get(key), str) and obj[key]:
            parts = obj[key].replace("*", "0-65535").split("-")
            lo, hi = parts[0], parts[-1]
    ports = obj.get("ports") or obj.get("destination_port_ranges")
    if lo is None and not ports and isinstance(obj.get("allow"), list):
        ports = []
        for rule in obj["allow"]:
            if isinstance(rule, dict):
                if str(rule.get("protocol", "")).lower() in ("all", "-1") or not rule.get("ports"):
                    ports.append("0-65535")
                else:
                    ports.extend(rule["ports"])
    if isinstance(ports, list) and ports and lo is None:
        nums = []
        for p in ports:
            for piece in str(p).replace("*", "0-65535").split(","):
                bounds = piece.split("-")
                if bounds[0].strip().isdigit():
                    nums.append((int(bounds[0]), int(bounds[-1])))
        if nums:
            return min(n[0] for n in nums), max(n[1] for n in nums)
    try:
        return int(lo), int(hi)
    except (TypeError, ValueError):
        return None


def ingress_objects(after):
    """Yield dicts that carry an open CIDR, with a hint whether they are egress rules."""
    stack = [(after, "")]
    while stack:
        node, path = stack.pop()
        if isinstance(node, dict):
            for k, v in node.items():
                if CIDR_KEYS.search(k):
                    vals = v if isinstance(v, list) else [v]
                    if any(isinstance(x, str) and x in OPEN_CIDR for x in vals):
                        yield node, path
                        break
            for k, v in node.items():
                if isinstance(v, (dict, list)):
                    stack.append((v, "%s.%s" % (path, k) if path else k))
        elif isinstance(node, list):
            for i, v in enumerate(node):
                stack.append((v, "%s[%d]" % (path, i)))


def policy_docs(after):
    for path, v in walk(after):
        if isinstance(v, str) and '"Statement"' in v:
            try:
                yield path, json.loads(v)
            except ValueError:
                continue


def check_resource(rc, kind, required_tags):
    f = []
    addr, rtype = rc.get("address", "?"), rc.get("type", "")
    ch = rc.get("change", {})
    after = ch.get("after") or {}
    before = ch.get("before") or {}
    sens = ch.get("after_sensitive") or {}

    def add(sev, rule, detail):
        f.append({"severity": sev, "rule": rule, "address": addr, "detail": detail})

    if kind in ("delete", "replace"):
        forced = [".".join(str(p) for p in rp) for rp in ch.get("replace_paths", [])]
        why = (" (forced by %s)" % ", ".join(forced)) if forced else ""
        if STATEFUL.search(rtype):
            add("critical", "stateful_" + kind, "%s of stateful resource %s%s: confirm backup, data migration and intent" % (kind, rtype, why))
        else:
            add("high" if kind == "delete" else "medium", kind, "%s of %s%s" % (kind, rtype, why))
    if kind in ("create", "update", "replace"):
        # paths that were already open before an update; anything else the update opens is new exposure
        before_open = {p for _, p in ingress_objects(before)} if kind == "update" else None
        for obj, path in ingress_objects(after):
            if re.search(r"egress|outbound", " ".join([rtype, path, str(obj.get("type", "")), str(obj.get("direction", ""))]), re.IGNORECASE):
                continue
            if str(obj.get("access", obj.get("rule_action", obj.get("action", "allow")))).lower() == "deny":
                continue
            pr = port_range(obj)
            proto = str(obj.get("protocol", obj.get("ip_protocol", ""))).lower()
            if proto in ("-1", "all", "*"):
                # all protocols: the port fields are ignored by the provider (AWS uses 0-0 here)
                add("critical", "open_ingress", "all ports and protocols open to the internet at %s" % (path or "root"))
                continue
            if pr is None:
                add("medium", "open_ingress", "open CIDR at %s (port range unknown)" % (path or "root"))
                continue
            lo, hi = pr
            hits = [name for port, name in {**ADMIN_PORTS, **DATA_PORTS}.items() if lo <= port <= hi]
            if (lo, hi) in ((0, 0), (0, 65535)):
                add("critical", "open_ingress", "all ports open to the internet at %s" % (path or "root"))
            elif hi - lo >= 1000:
                add("critical", "open_ingress", "ports %d-%d open to the internet at %s" % (lo, hi, path or "root"))
            elif hits:
                add("critical", "open_ingress", "%s open to the internet (ports %d-%d) at %s" % ("/".join(hits), lo, hi, path or "root"))
            elif before_open is not None and path not in before_open:
                add("high", "newly_public", "update opens ports %d-%d to the internet at %s (was internal)"
                    % (lo, hi, path or "root"))
            elif not {lo, hi} <= {80, 443}:
                add("medium", "open_ingress", "ports %d-%d open to the internet at %s" % (lo, hi, path or "root"))
            else:
                add("info", "public_web", "ports %d-%d public at %s (confirm intended)" % (lo, hi, path or "root"))
        for path, doc in policy_docs(after):
            stmts = doc.get("Statement", [])
            for st in stmts if isinstance(stmts, list) else [stmts]:
                if not isinstance(st, dict) or st.get("Effect", "Allow") != "Allow":
                    continue
                acts = st.get("Action", [])
                acts = acts if isinstance(acts, list) else [acts]
                if "*" in acts:
                    add("high", "iam_wildcard", "Action \"*\" in %s" % path)
                elif any(isinstance(a, str) and a.endswith(":*") for a in acts):
                    add("medium", "iam_service_wildcard", "service-wide action %s in %s" % ([a for a in acts if str(a).endswith(":*")], path))
        for path, v in walk(after):
            leaf = path.split(".")[-1]
            if leaf in ("encrypted", "storage_encrypted", "encryption_enabled", "enable_encryption") and v is False:
                add("high", "encryption_off", "%s = false" % path)
            if leaf in ("publicly_accessible", "public_network_access_enabled", "allow_blob_public_access") and v is True:
                add("high", "public_access", "%s = true" % path)
            if leaf == "acl" and v in ("public-read", "public-read-write"):
                add("high", "public_access", "%s = %s" % (path, v))
            if (SECRET_KEY.search(leaf) and not NOT_SECRET_KEY.search(leaf) and isinstance(v, str) and v
                    and not is_sensitive(sens, path)):
                add("high", "secret_not_sensitive", "%s has a literal value and is not marked sensitive (stored in plan and state)" % path)
        if required_tags and isinstance(after, dict) and "tags" in after:
            tags = after.get("tags") or {}
            missing = [t for t in required_tags if t not in tags]
            if missing:
                add("medium", "tags", "missing required tags: %s" % ", ".join(missing))
    if kind == "update" and before and after:
        old_vals = dict(walk(before))
        changed = sorted({p.split(".")[0] for p, v in walk(after) if old_vals.get(p, object()) != v})
        if changed:
            f.append({"severity": "info", "rule": "changed_attributes", "address": addr, "detail": ", ".join(changed[:12])})
    return f


def summarize(plan, required_tags):
    counts = {"create": 0, "update": 0, "delete": 0, "replace": 0, "read": 0, "no-op": 0}
    changes, findings = [], []
    for rc in plan.get("resource_changes", []):
        if rc.get("mode") == "data":
            counts["read"] += 1
            continue
        kind = actions_of(rc)
        counts[kind] += 1
        if kind != "no-op":
            changes.append({"address": rc.get("address"), "type": rc.get("type"), "action": kind})
        findings.extend(check_resource(rc, kind, required_tags))
    for d in plan.get("resource_drift", []) or []:
        findings.append({"severity": "medium", "rule": "drift", "address": d.get("address", "?"),
                         "detail": "changed outside the code (%s); the plan may revert a manual or emergency change" % ",".join(d.get("change", {}).get("actions", []))})
    for name, cfg in (plan.get("configuration", {}).get("provider_config", {}) or {}).items():
        if not cfg.get("version_constraint"):
            findings.append({"severity": "low", "rule": "provider_unpinned", "address": "provider.%s" % name,
                             "detail": "no version constraint"})
    findings.sort(key=lambda x: (RANK[x["severity"]], x["address"]))
    return {"format_version": plan.get("format_version"), "tool_version": plan.get("terraform_version"),
            "counts": counts, "changes": changes, "findings": findings}


def format_text(s):
    c = s["counts"]
    out = ["PLAN SUMMARY  add %d, change %d, destroy %d, replace %d (data reads %d, no-op %d)" % (
        c["create"], c["update"], c["delete"], c["replace"], c["read"], c["no-op"])]
    for ch in s["changes"]:
        if ch["action"] in ("delete", "replace"):
            out.append("  %-8s %s" % (ch["action"].upper(), ch["address"]))
    by = {}
    for f in s["findings"]:
        by[f["severity"]] = by.get(f["severity"], 0) + 1
    out.append("findings: " + ", ".join("%s %d" % (k, by.get(k, 0)) for k in SEVERITIES))
    for f in s["findings"]:
        out.append("[%s] %s %s: %s" % (f["severity"].upper(), f["rule"], f["address"], f["detail"]))
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Summarize and risk-flag a JSON IaC plan")
    ap.add_argument("plan", help="file from `terraform show -json tfplan` (use - for stdin)")
    ap.add_argument("--required-tags", default="", help="comma-separated tag keys every taggable resource must carry")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES[:-1], default="none")
    args = ap.parse_args()
    try:
        raw = sys.stdin.read() if args.plan == "-" else open(args.plan).read()
        plan = json.loads(raw)
        if "resource_changes" not in plan and "planned_values" not in plan:
            raise ValueError("not a JSON plan (expected resource_changes); run `show -json <planfile>`")
    except (OSError, ValueError) as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 2
    tags = [t.strip() for t in args.required_tags.split(",") if t.strip()]
    s = summarize(plan, tags)
    print(json.dumps(s, indent=2) if args.output == "json" else format_text(s))
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in s["findings"]):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
