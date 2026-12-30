#!/usr/bin/env python3
"""Structure and hygiene analyzer for one Terraform / OpenTofu directory (Python 3.8+, stdlib only).

Counts resources, data sources, variables, outputs and module calls, and checks:
standard files, variable descriptions/types/validation, secret-looking variables
not marked sensitive, output descriptions, naming, version pinning of Terraform,
providers and module sources, backend presence (root) or absence (child module),
provider blocks in child modules, count vs for_each on keyed collections, tagging,
and prevent_destroy on stateful resources. Text heuristics; no HCL parser, offline.

Usage:
  python3 tf_module_analyzer.py ./envs/prod                # root module (default)
  python3 tf_module_analyzer.py ./modules/network --child  # reusable child module
  python3 tf_module_analyzer.py ./envs/prod --output json --fail-on high
  python3 tf_module_analyzer.py --demo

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
NAME_OK = re.compile(r"^[a-z][a-z0-9_]*$")
SECRETISH = re.compile(r"(password|secret|token|api_key|private_key|credential)", re.IGNORECASE)
STATEFUL = re.compile(r"_(db_instance|rds_cluster|s3_bucket|dynamodb_table|sql_database_instance|storage_bucket|"
                      r"storage_account|mssql_server|postgresql_flexible_server|kms_key|ebs_volume|efs_file_system|"
                      r"bigquery_dataset|spanner_instance|redis_cluster)$")
EXPECTED = {"main.tf": "medium", "variables.tf": "medium", "outputs.tf": "low", "versions.tf": "high"}

DEMO = {
    "main.tf": '''
provider "aws" {
  region = var.region
}

resource "aws_instance" "WebServer" {
  ami           = var.ami_id
  instance_type = var.instance_type
}

resource "aws_s3_bucket" "data" {
  bucket = "acme-demo-data"
}

module "network" {
  source = "git::https://example.com/acme/tf-network.git"
}
''',
    "variables.tf": '''
variable "ami_id" {
  type = string
}

variable "instance_type" {
  default = "t3.micro"
}

variable "db_password" {
  description = "Database password"
  type        = string
}
''',
    "outputs.tf": '''
output "instance_id" {
  value = aws_instance.WebServer.id
}
''',
}


def block_iter(content, kind):
    """Yield (labels, body) for top-level blocks like: kind "a" "b" { ... } using brace matching."""
    for m in re.finditer(r'^' + kind + r'((?:\s+"[^"]*")*)\s*\{', content, re.MULTILINE):
        depth, i = 1, m.end()
        while i < len(content) and depth:
            depth += {"{": 1, "}": -1}.get(content[i], 0)
            i += 1
        yield re.findall(r'"([^"]*)"', m.group(1)), content[m.end():i - 1]


def analyze(files, child=False):
    allc = "\n".join(files.values())
    resources = [(l[0], l[1], b) for l, b in block_iter(allc, "resource") if len(l) >= 2]
    datas = [(l[0], l[1]) for l, _ in block_iter(allc, "data") if len(l) >= 2]
    variables = [(l[0], b) for l, b in block_iter(allc, "variable") if l]
    outputs = [(l[0], b) for l, b in block_iter(allc, "output") if l]
    modules = [(l[0], b) for l, b in block_iter(allc, "module") if l]
    providers = [(l[0], b) for l, b in block_iter(allc, "provider") if l]
    terraform_blocks = [b for _, b in block_iter(allc, "terraform")]
    F = []

    def add(sev, msg, fix):
        F.append({"severity": sev, "message": msg, "fix": fix})

    for name, sev in EXPECTED.items():
        if name not in files and not (name == "versions.tf" and terraform_blocks):
            add(sev, f"Missing {name}", "Keep the standard layout: main.tf, variables.tf, outputs.tf, versions.tf")
    tf = "\n".join(terraform_blocks)
    if not re.search(r"required_version\s*=", tf):
        add("medium", "No required_version constraint", 'Add required_version = ">= x.y" in the terraform block')
    if providers or resources:
        if "required_providers" not in tf:
            add("high", "No required_providers block", "Declare each provider with source and a version constraint")
        else:
            for pname, body in re.findall(r'(\w+)\s*=\s*\{([^}]*)\}', tf):
                if "source" in body and "version" not in body:
                    add("high", f"Provider '{pname}' has no version constraint", 'Add version = "~> X.Y" and commit the lock file')
    has_backend = re.search(r'\bbackend\s+"', tf) or re.search(r'^\s*cloud\s*\{', tf, re.MULTILINE)
    if child:
        if has_backend:
            add("high", "Backend configured in a child module", "Only root modules configure state backends")
        for pname, _ in providers:
            add("medium", f"Provider block '{pname}' in a child module", "Configure providers in the root; pass aliases via 'providers ='")
    elif not has_backend:
        add("high", "No remote backend configured: state is local", "Use a remote backend with locking and encryption")
    for mname, body in modules:
        src = (re.search(r'source\s*=\s*"([^"]+)"', body) or [None, ""])[1]
        if src.startswith(("./", "../")):
            continue
        if src.startswith("git::") or "github.com" in src or src.endswith(".git"):
            if "?ref=" not in src:
                add("high", f"Module '{mname}' source is a git URL without ?ref=", "Pin a tag or commit: ...git?ref=v1.2.3")
        elif not re.search(r'\bversion\s*=', body):
            add("high", f"Module '{mname}' from a registry has no version", 'Add version = "~> X.Y"')
    for rtype, rname, body in resources:
        if not NAME_OK.match(rname):
            add("medium", f"Resource name '{rtype}.{rname}' is not snake_case", "Use lowercase_with_underscores")
        if rname.startswith(rtype.split("_")[0] + "_"):
            add("low", f"Resource name '{rtype}.{rname}' repeats the provider prefix", "Drop the redundant prefix")
        cm = re.search(r'\bcount\s*=\s*length\(\s*var\.(\w+)\s*\)', body)
        if cm:
            add("medium", f"{rtype}.{rname} uses count over var.{cm.group(1)}",
                "Use for_each with stable keys; removing a middle item with count recreates every later one")
        if STATEFUL.search(rtype) and "prevent_destroy" not in body:
            add("low", f"Stateful resource {rtype}.{rname} has no lifecycle prevent_destroy",
                "Add lifecycle { prevent_destroy = true } (and deletion protection where the provider has it)")
    for dtype, dname in datas:
        if not NAME_OK.match(dname):
            add("medium", f"Data source name '{dtype}.{dname}' is not snake_case", "Use lowercase_with_underscores")
    for vname, body in variables:
        if "description" not in body:
            add("medium", f"Variable '{vname}' has no description", "Describe purpose, unit and allowed values")
        if not re.search(r'\btype\s*=', body):
            add("high", f"Variable '{vname}' has no type", "Add a type constraint (object types for related settings)")
        if SECRETISH.search(vname) and not re.search(r'sensitive\s*=\s*true', body):
            add("high", f"Variable '{vname}' looks secret but is not sensitive = true", "Add sensitive = true")
    for oname, body in outputs:
        if "description" not in body:
            add("low", f"Output '{oname}' has no description", "Describe what consumers get")
        if re.search(r"(password|secret|token|private_key)", oname + body, re.IGNORECASE) and not re.search(r'sensitive\s*=\s*true', body):
            add("high", f"Output '{oname}' may expose a secret", "Mark it sensitive = true or stop exporting it")
    if resources and not child and "default_tags" not in allc and not re.search(r'\b(tags|labels)\s*=', allc):
        add("low", "No tags or labels found", "Set provider default tags (environment, owner, service, cost-center) or per-resource tags")
    F.sort(key=lambda f: RANK[f["severity"]])
    summary = {"files": sorted(files), "resources": len(resources), "data_sources": len(datas), "variables": len(variables),
               "outputs": len(outputs), "modules": len(modules), "providers": sorted({r[0].split("_")[0] for r in resources})}
    return summary, F


def main():
    ap = argparse.ArgumentParser(description="Terraform/OpenTofu module analyzer (stdlib only, offline).")
    ap.add_argument("directory", nargs="?")
    ap.add_argument("--child", action="store_true", help="Treat as a reusable child module (no backend, no provider blocks)")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES, default="none")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        files = DEMO
    elif args.directory:
        d = Path(args.directory)
        if not d.is_dir():
            print(f"error: not a directory: {d}", file=sys.stderr)
            return 2
        files = {p.name: p.read_text(encoding="utf-8", errors="replace") for p in sorted(d.glob("*.tf"))}
        if not files:
            print(f"error: no .tf files in {d}", file=sys.stderr)
            return 2
    else:
        ap.print_usage(sys.stderr)
        return 2
    summary, findings = analyze(files, args.child)
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    score = max(0, 100 - sum(DEDUCT[f["severity"]] for f in findings))
    if args.output == "json":
        print(json.dumps({"score": score, "summary": summary, "finding_counts": counts, "findings": findings}, indent=2))
    else:
        s = summary
        print(f"Module analysis ({'child' if args.child else 'root'}): score {score}/100")
        print(f"  files {', '.join(s['files'])} | resources {s['resources']} | data {s['data_sources']} | "
              f"variables {s['variables']} | outputs {s['outputs']} | modules {s['modules']}")
        print("  findings: " + " | ".join(f"{counts[k]} {k}" for k in SEVERITIES))
        for f in findings:
            print(f"\n  {f['severity'].upper()}\n    {f['message']}\n    fix: {f['fix']}")
        if not findings:
            print("  no findings")
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
