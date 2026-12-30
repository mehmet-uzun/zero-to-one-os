#!/usr/bin/env python3
"""Security scanner for Terraform / OpenTofu .tf files (Python 3.8+, standard library only).

Text heuristics, no HCL parser, no provider calls, no network. Catches the
common mistakes early; run a full open-source IaC scanner and `plan` review too.

Checks:
  SEC001-005  hardcoded credentials, passwords, tokens, private keys
  SEC010-013  IAM policies with wildcard Action / Resource (HCL and JSON forms)
  SEC020-024  ingress from 0.0.0.0/0 or ::/0 on sensitive ports (SSH, RDP, databases,
              caches, all ports) in security groups, security group rules, firewall rules
  SEC030-032  missing encryption on object storage, managed databases, block volumes
  SEC040-041  publicly accessible databases, public bucket ACLs
  SEC050-051  secret-looking variables not marked sensitive, or with defaults

Usage:
  python3 tf_security_scanner.py ./infra                 # directory (add --recursive for modules)
                                                         # scan directories, not single files: a bucket and its
                                                         # encryption resource in different files are matched per directory
  python3 tf_security_scanner.py main.tf --output json
  python3 tf_security_scanner.py ./infra --recursive --fail-on high      # CI gate
  python3 tf_security_scanner.py --demo

Exit codes: 0 = ok, 1 = finding at or above --fail-on, 2 = usage error.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SEVERITIES = ["critical", "high", "medium", "low"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
DEDUCT = {"critical": 25, "high": 15, "medium": 5, "low": 2}
SENSITIVE_PORTS = {22: "SSH", 3389: "RDP", 3306: "MySQL", 5432: "PostgreSQL", 1433: "SQL Server", 1521: "Oracle DB",
                   6379: "Redis", 11211: "Memcached", 27017: "MongoDB", 9200: "Elasticsearch", 2379: "etcd",
                   5601: "Kibana", 9092: "Kafka", 2375: "container engine API", 6443: "Kubernetes API"}
OPEN_CIDR = re.compile(r'"(0\.0\.0\.0/0|::/0)"|"\*"|"Internet"')

DEMO = '''
provider "aws" {
  region     = "us-east-1"
  secret_key = "demoOnlyNotARealKey0000000000000000000000"
}

variable "db_password" {
  type    = string
  default = "demo-not-a-real-password"
}

resource "aws_security_group" "web" {
  name = "web-sg"

  ingress {
    from_port   = 22
    to_port     = 22
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }

  ingress {
    from_port   = 0
    to_port     = 65535
    protocol    = "tcp"
    cidr_blocks = ["0.0.0.0/0"]
  }
}

resource "aws_iam_policy" "admin" {
  name = "admin-policy"
  policy = jsonencode({
    Version = "2012-10-17"
    Statement = [{ Effect = "Allow", Action = "*", Resource = "*" }]
  })
}

resource "aws_s3_bucket" "data" {
  bucket = "acme-demo-data"
}

resource "aws_db_instance" "main" {
  engine              = "mysql"
  instance_class      = "db.t3.micro"
  password            = "demo-not-a-real-password"
  publicly_accessible = true
}
'''

SECRET_RULES = {"SEC001", "SEC002", "SEC003", "SEC004", "SEC005"}

REGEX_RULES = [
    ("SEC001", "critical", r'(?:access_key|aws_access_key_id)\s*=\s*"[A-Z0-9]{16,}"', "Cloud access key hardcoded",
     "Use workload identity, short-lived credentials or environment variables; rotate the exposed key"),
    ("SEC002", "critical", r'(?:secret_key|aws_secret_access_key|client_secret)\s*=\s*"[^"$]{16,}"', "Cloud secret key hardcoded",
     "Remove it, rotate it, and authenticate with identity federation or env vars"),
    ("SEC003", "critical", r'\b(?:password|passwd|admin_password|master_password)\s*=\s*"(?!\$\{)[^"]{4,}"', "Password hardcoded",
     "Use a sensitive variable fed from a secret store, or a generated password resource"),
    ("SEC004", "critical", r'\b(?:secret|token|api_key|apikey|auth_token)\s*=\s*"(?!\$\{)[^"]{8,}"', "Secret or token hardcoded",
     "Use a sensitive variable or a secret store data source"),
    ("SEC005", "critical", r'-----BEGIN (?:RSA |EC |DSA |OPENSSH )?PRIVATE KEY-----', "Private key embedded in configuration",
     "Load it from a secret store; never commit key material"),
    ("SEC010", "critical", r'\bActions?\s*=\s*(?:\[\s*)?"\*"', "IAM policy with wildcard Action", "List the specific actions needed"),
    ("SEC011", "critical", r'"Actions?"\s*:\s*(?:\[\s*)?"\*"', "IAM policy JSON with wildcard Action", "List the specific actions needed"),
    ("SEC012", "high", r'\bResources?\s*=\s*(?:\[\s*)?"\*"', "IAM policy with wildcard Resource", "Scope to specific resource identifiers"),
    ("SEC013", "high", r'"Resources?"\s*:\s*(?:\[\s*)?"\*"', "IAM policy JSON with wildcard Resource", "Scope to specific resource identifiers"),
    ("SEC040", "high", r'publicly_accessible\s*=\s*true', "Database instance is publicly accessible",
     "Set publicly_accessible = false; reach it through private networking"),
    ("SEC041", "high", r'\bacl\s*=\s*"public-read(?:-write)?"', "Bucket with public ACL", "Remove the ACL and block public access"),
]


def blocks(content, rtype):
    """Yield (name, body) for top-level resource blocks of a type, using brace matching."""
    for m in re.finditer(r'resource\s+"' + re.escape(rtype) + r'"\s+"([^"]+)"\s*\{', content):
        depth, i = 1, m.end()
        while i < len(content) and depth:
            depth += {"{": 1, "}": -1}.get(content[i], 0)
            i += 1
        yield m.group(1), content[m.end():i - 1]


def sub_blocks(body, name):
    for m in re.finditer(r'\b' + name + r'\s*\{', body):
        depth, i = 1, m.end()
        while i < len(body) and depth:
            depth += {"{": 1, "}": -1}.get(body[i], 0)
            i += 1
        yield body[m.end():i - 1]


def int_attr(body, key):
    m = re.search(r'\b' + key + r'\s*=\s*"?(\d+)"?', body)
    return int(m.group(1)) if m else None


def port_findings(where, lo, hi, proto=""):
    out = []
    if proto in ("-1", "all", "*") or (lo == 0 and (hi is None or hi >= 65535)):
        out.append(("SEC022", "critical", f"{where}: all ports open to the internet", "Open only the ports the service needs"))
        return out
    if lo is None:
        return out
    hi = lo if hi is None else hi
    for port, label in SENSITIVE_PORTS.items():
        if lo <= port <= hi:
            sev = "critical" if port in (22, 3389, 2375, 6443) else "high"
            out.append(("SEC020" if port in (22, 3389) else "SEC021", sev, f"{where}: {label} ({port}) open to the internet",
                        "Restrict the CIDR, use a bastion or session manager, or private networking"))
    return out


def check_network(content):
    out = []
    for name, body in blocks(content, "aws_security_group"):
        for ing in sub_blocks(body, "ingress"):
            if OPEN_CIDR.search(ing):
                proto = (re.search(r'protocol\s*=\s*"([^"]+)"', ing) or [None, ""])[1]
                out += port_findings(f"aws_security_group.{name}", int_attr(ing, "from_port"), int_attr(ing, "to_port"), proto)
    for name, body in blocks(content, "aws_security_group_rule"):
        if re.search(r'type\s*=\s*"ingress"', body) and OPEN_CIDR.search(body):
            proto = (re.search(r'protocol\s*=\s*"([^"]+)"', body) or [None, ""])[1]
            out += port_findings(f"aws_security_group_rule.{name}", int_attr(body, "from_port"), int_attr(body, "to_port"), proto)
    for name, body in blocks(content, "aws_vpc_security_group_ingress_rule"):
        if re.search(r'cidr_ipv[46]\s*=\s*"(0\.0\.0\.0/0|::/0)"', body):
            proto = (re.search(r'ip_protocol\s*=\s*"([^"]+)"', body) or [None, ""])[1]
            out += port_findings(f"aws_vpc_security_group_ingress_rule.{name}", int_attr(body, "from_port"), int_attr(body, "to_port"), proto)
    for name, body in blocks(content, "google_compute_firewall"):
        if re.search(r'source_ranges\s*=\s*\[[^\]]*"0\.0\.0\.0/0"', body) and not re.search(r'direction\s*=\s*"EGRESS"', body):
            for allow in sub_blocks(body, "allow"):
                ports = re.findall(r'"(\d+)(?:-(\d+))?"', (re.search(r'ports\s*=\s*\[([^\]]*)\]', allow) or [None, ""])[1])
                if not ports:
                    out += port_findings(f"google_compute_firewall.{name}", 0, 65535)
                for lo, hi in ports:
                    out += port_findings(f"google_compute_firewall.{name}", int(lo), int(hi) if hi else None)
    for name, body in blocks(content, "azurerm_network_security_rule"):
        if re.search(r'direction\s*=\s*"Inbound"', body) and re.search(r'access\s*=\s*"Allow"', body) \
                and re.search(r'source_address_prefix\s*=\s*"(\*|0\.0\.0\.0/0|Internet)"', body):
            rng = (re.search(r'destination_port_range\s*=\s*"([^"]+)"', body) or [None, ""])[1]
            if rng == "*":
                out += port_findings(f"azurerm_network_security_rule.{name}", 0, 65535)
            elif rng:
                lo, _, hi = rng.partition("-")
                if lo.isdigit():
                    out += port_findings(f"azurerm_network_security_rule.{name}", int(lo), int(hi) if hi.isdigit() else None)
    return [{"id": i, "severity": s, "message": m, "fix": f, "match": m.split(":")[0]} for i, s, m, f in out]


def check_encryption(content, module_content=None):
    """module_content: every .tf file of the same directory, so a bucket in one file and its
    encryption resource in another file are matched (a module is a directory, not a file)."""
    out = []
    module_content = module_content if module_content is not None else content
    sse_bodies = [b for _, b in blocks(module_content, "aws_s3_bucket_server_side_encryption_configuration")]
    for b, body in blocks(content, "aws_s3_bucket"):
        ref = re.compile(r"aws_s3_bucket\." + re.escape(b) + r"[.\[]")
        if "server_side_encryption_configuration" in body or any(ref.search(s) for s in sse_bodies):
            continue
        out.append({"id": "SEC030", "severity": "medium", "match": f"aws_s3_bucket.{b}",
                    "message": "Bucket without an explicit server-side encryption configuration (provider default may apply)",
                    "fix": "Add a server-side encryption configuration with a managed or customer key"})
    for rtype, attr in (("aws_db_instance", "storage_encrypted"), ("aws_rds_cluster", "storage_encrypted"), ("aws_ebs_volume", "encrypted")):
        for n, body in blocks(content, rtype):
            if not re.search(attr + r'\s*=\s*true', body):
                out.append({"id": "SEC031" if rtype != "aws_ebs_volume" else "SEC032", "severity": "high",
                            "match": f"{rtype}.{n}", "message": f"{rtype} without {attr} = true",
                            "fix": f"Set {attr} = true (encryption cannot be added in place later for most databases)"})
    return out


def check_variables(content):
    out = []
    for m in re.finditer(r'variable\s+"([^"]+)"\s*\{', content):
        depth, i = 1, m.end()
        while i < len(content) and depth:
            depth += {"{": 1, "}": -1}.get(content[i], 0)
            i += 1
        name, body = m.group(1), content[m.end():i - 1]
        if re.search(r"(password|secret|token|api_key|private_key|credential)", name, re.IGNORECASE):
            if not re.search(r'sensitive\s*=\s*true', body):
                out.append({"id": "SEC050", "severity": "medium", "match": f'variable "{name}"',
                            "message": f"Variable '{name}' looks secret but is not sensitive = true",
                            "fix": "Add sensitive = true (hides it in plan output; it is still stored in state)"})
            d = re.search(r'default\s*=\s*"([^"]+)"', body)
            if d:
                out.append({"id": "SEC051", "severity": "critical", "match": f'variable "{name}"',
                            "message": f"Variable '{name}' has a default value for a secret",
                            "fix": "Remove the default; supply it at run time from a secret store or env var"})
    return out


def strip_comments(content):
    return "\n".join(l for l in content.splitlines() if not l.lstrip().startswith(("#", "//")))


def scan(content, strict=False, module_content=None):
    found = []
    stripped = strip_comments(content)
    for fid, sev, pat, msg, fix in REGEX_RULES:
        for m in re.finditer(pat, stripped, re.IGNORECASE | re.MULTILINE):
            shown = m.group(0).strip()[:60]
            if fid in SECRET_RULES:  # never echo a secret value into logs or CI output
                shown = re.sub(r'"[^"]*"', '"***"', shown) if fid != "SEC005" else "[private key material redacted]"
            found.append({"id": fid, "severity": sev, "message": msg, "fix": fix, "match": shown})
    module_stripped = strip_comments(module_content) if module_content is not None else stripped
    found += check_network(stripped) + check_encryption(stripped, module_stripped) + check_variables(stripped)
    if strict:
        for f in found:
            f["severity"] = {"medium": "high", "low": "medium"}.get(f["severity"], f["severity"])
    uniq, seen = [], set()
    for f in found:
        k = (f["id"], f["match"], f["message"])
        if k not in seen:
            seen.add(k)
            uniq.append(f)
    uniq.sort(key=lambda f: RANK[f["severity"]])
    return uniq


def collect(target, recursive):
    if target.is_file():
        return {str(target): target.read_text(encoding="utf-8", errors="replace")}
    pattern = "**/*.tf" if recursive else "*.tf"
    return {str(p): p.read_text(encoding="utf-8", errors="replace")
            for p in sorted(target.glob(pattern)) if ".terraform" not in p.parts}


def main():
    ap = argparse.ArgumentParser(description="Terraform/OpenTofu security scanner (stdlib only, offline).")
    ap.add_argument("target", nargs="?", help=".tf file or directory")
    ap.add_argument("--recursive", "-r", action="store_true", help="Include subdirectories (skips .terraform/)")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--strict", action="store_true", help="Raise low to medium and medium to high")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES, default="none")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        files = {"demo.tf": DEMO}
    elif args.target:
        t = Path(args.target)
        if not t.exists():
            print(f"error: not found: {t}", file=sys.stderr)
            return 2
        files = collect(t, args.recursive)
        if not files:
            print(f"error: no .tf files in {t}", file=sys.stderr)
            return 2
    else:
        ap.print_usage(sys.stderr)
        return 2
    by_dir = {}
    for path, content in files.items():
        by_dir.setdefault(str(Path(path).parent), []).append(content)
    findings = []
    for path, content in files.items():
        module_content = "\n".join(by_dir[str(Path(path).parent)])
        for f in scan(content, args.strict, module_content):
            f["file"] = path
            findings.append(f)
    findings.sort(key=lambda f: RANK[f["severity"]])
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    score = max(0, 100 - sum(DEDUCT[f["severity"]] for f in findings))
    if args.output == "json":
        print(json.dumps({"score": score, "files": list(files), "finding_counts": counts, "findings": findings}, indent=2))
    else:
        print(f"IaC security scan: {len(files)} file(s) | score {score}/100")
        print("  findings: " + " | ".join(f"{counts[s]} {s}" for s in SEVERITIES))
        for f in findings:
            print(f"\n  [{f['id']}] {f['severity'].upper()} {f['file']}\n    {f['message']}\n    match: {f['match']}\n    fix: {f['fix']}")
        if not findings:
            print("  no findings")
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
