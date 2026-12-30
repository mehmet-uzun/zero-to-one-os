#!/usr/bin/env python3
"""values.yaml validator (Python 3.8+, standard library only).

Checks documentation coverage (comment above or inline), key naming (camelCase),
nesting depth, default quality (:latest tag, pullPolicy Always, empty resources)
and secret-looking keys with non-empty defaults.

Usage:
  python3 values_validator.py path/to/values.yaml
  python3 values_validator.py values.yaml --output json
  python3 values_validator.py values.yaml --strict --fail-on high      # CI gate
  python3 values_validator.py --demo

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
SNAKE = re.compile(r"^[a-z][a-z0-9]*(_[a-z0-9]+)+$")
UPPER_START = re.compile(r"^[A-Z]")
SECRET = re.compile(r"(password|passwd|secret|token|apikey|api_key|api-key|privatekey|private_key|credentials)", re.IGNORECASE)
SAFE_DEFAULTS = {"", "null", "~", "{}", "[]", "changeme", "CHANGEME", "TODO", '""', "''"}
# Values rendered verbatim into Kubernetes fields (toYaml) are documented by the Kubernetes API itself;
# their child keys do not need their own comments.
PASSTHROUGH = {"podSecurityContext", "securityContext", "resources", "livenessProbe", "readinessProbe",
               "startupProbe", "affinity", "nodeSelector", "tolerations", "podAnnotations", "podLabels",
               "annotations", "labels", "env", "envFrom", "volumes", "volumeMounts", "extraEnv",
               "topologySpreadConstraints", "lifecycle", "strategy"}
# Keys that conventionally hold Kubernetes object names or env-var names, not secret values.
NAME_KEYS = re.compile(r"(existingSecret|secretName|secretRef|secretKey|SecretKeyRef|tokenSecret|secretKeyName|Name)$")

DEMO = """# Default values for demo-app
replicaCount: 1

image:
  repository: nginx
  tag: latest
  pullPolicy: Always

resources: {}

auth:
  password: demo-not-a-real-password
  existingSecret: ""

deeply:
  nested:
    structure:
      that:
        goes:
          too_deep: true

AnotherValue: 42
"""


def parse_values(content):
    entries, stack, prev_comment = [], [], None  # stack of (indent, key)
    for no, line in enumerate(content.splitlines(), 1):
        s = line.strip()
        if s.startswith("#"):
            prev_comment = s
            continue
        if not s:
            prev_comment = None
            continue
        indent = len(line) - len(line.lstrip())
        if s.startswith("-"):
            prev_comment = None
            continue  # list items are values, not keys
        m = re.match(r"^([^\s:#][^:#]*?|\"[^\"]+\"|'[^']+')\s*:(\s+(.*))?$", s)
        if not m:
            prev_comment = None
            continue
        while stack and stack[-1][0] >= indent:
            stack.pop()
        key = m.group(1).strip("\"'")
        raw = (m.group(3) or "").strip()
        inline = None
        if " #" in raw or raw.startswith("#"):
            raw, _, inline = raw.partition("#")
            raw = raw.strip()
        path = ".".join([k for _, k in stack] + [key])
        if not raw or raw in ("|", ">", "|-", ">-"):
            vtype = "map" if not raw else "block"
            if not raw:
                stack.append((indent, key))
        elif raw in ("true", "false"):
            vtype = "boolean"
        elif raw in ("null", "~"):
            vtype = "null"
        elif raw == "{}":
            vtype = "empty_map"
        elif raw == "[]":
            vtype = "empty_list"
        elif re.fullmatch(r"-?\d+", raw):
            vtype = "integer"
        else:
            vtype = "string"
        entries.append({"key": key, "path": path, "value": raw, "type": vtype, "depth": len(path.split(".")),
                        "line": no, "documented": prev_comment is not None or bool(inline)})
        prev_comment = None
    return entries


def to_camel(name):
    parts = re.split(r"[-_]", name)
    return parts[0].lower() + "".join(p.capitalize() for p in parts[1:])


def validate(entries, strict=False):
    out = []

    def add(sev, cat, msg, fix, line=0):
        out.append({"severity": sev, "category": cat, "message": msg, "fix": fix, "line": line})

    for e in entries:
        k = e["key"]
        if "/" in k or "." in k:
            continue  # annotation or label keys keep their upstream spelling
        if SNAKE.match(k) or "-" in k:
            add("medium", "naming", f"Key '{e['path']}' is not camelCase", f"Rename to {to_camel(k)}", e["line"])
        elif UPPER_START.match(k) and not k.isupper():
            add("medium", "naming", f"Key '{e['path']}' starts with uppercase", f"Rename to {k[0].lower() + k[1:]}", e["line"])
    scoped = [e for e in entries if not set(e["path"].split(".")[:-1]) & PASSTHROUGH]
    total = len(scoped)
    documented = sum(1 for e in scoped if e["documented"])
    if total:
        cov = documented * 100 / total
        if cov < 50:
            add("high", "documentation", f"Only {cov:.0f}% of keys documented ({documented}/{total})",
                "Comment every key: purpose, type, allowed values")
        elif cov < 80:
            add("medium", "documentation", f"{cov:.0f}% of keys documented ({documented}/{total}); aim for 80%+",
                "Comment the remaining keys")
    for e in entries:
        if e["depth"] == 1 and not e["documented"]:
            add("low", "documentation", f"Top-level key '{e['key']}' has no comment", "Add a comment line above it", e["line"])
        v = e["value"].strip("'\"")
        if e["key"] == "tag" and v == "latest":
            add("high", "defaults", f"{e['path']} defaults to latest", "Default to empty and fall back to .Chart.AppVersion in the template", e["line"])
        if e["key"] == "pullPolicy" and v == "Always":
            add("low", "defaults", f"{e['path']} defaults to Always", "Use IfNotPresent with immutable tags", e["line"])
        if e["key"] == "resources" and e["type"] == "empty_map":
            add("medium", "defaults", "resources defaults to {}", "Ship default requests and limits", e["line"])
        if SECRET.search(e["path"]) and not NAME_KEYS.search(e["key"]) and e["type"] not in ("map", "boolean", "empty_map", "empty_list", "null"):
            if v not in SAFE_DEFAULTS and "{{" not in v and not v.startswith(("${", "<")):
                add("critical", "security", f"Secret-looking key with a default value: {e['path']}",
                    "Leave it empty; read from an existing Secret or an external secret store", e["line"])
    deep = [e for e in entries if e["depth"] > 4]
    for e in deep[:3]:
        add("medium", "structure", f"Key nested {e['depth']} levels: {e['path']}", "Flatten to at most 3-4 levels", e["line"])
    if strict:
        for f in out:
            f["severity"] = {"medium": "high", "low": "medium"}.get(f["severity"], f["severity"])
    out.sort(key=lambda f: (RANK[f["severity"]], f["line"]))
    return out


def main():
    ap = argparse.ArgumentParser(description="values.yaml validator (stdlib only).")
    ap.add_argument("valuesfile", nargs="?")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--strict", action="store_true", help="Raise low to medium and medium to high")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES, default="none")
    ap.add_argument("--demo", action="store_true")
    args = ap.parse_args()
    if args.demo:
        content = DEMO
    elif args.valuesfile:
        p = Path(args.valuesfile)
        if not p.is_file():
            print(f"error: file not found: {p}", file=sys.stderr)
            return 2
        content = p.read_text(encoding="utf-8", errors="replace")
    else:
        ap.print_usage(sys.stderr)
        return 2
    entries = parse_values(content)
    findings = validate(entries, args.strict)
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    score = max(0, 100 - sum(DEDUCT[f["severity"]] for f in findings))
    scoped = [e for e in entries if not set(e["path"].split(".")[:-1]) & PASSTHROUGH]
    documented = sum(1 for e in scoped if e["documented"])
    result = {"score": score, "keys": len(scoped), "documented": documented,
              "max_depth": max((e["depth"] for e in entries), default=0), "finding_counts": counts, "findings": findings}
    if args.output == "json":
        print(json.dumps(result, indent=2))
    else:
        print(f"values.yaml validation: score {score}/100 | keys needing docs {len(scoped)} | documented {documented} | max depth {result['max_depth']}")
        print("  findings: " + " | ".join(f"{counts[s]} {s}" for s in SEVERITIES))
        for f in findings:
            where = f" (line {f['line']})" if f["line"] else ""
            print(f"\n  {f['severity'].upper()} [{f['category']}]{where}\n    {f['message']}\n    fix: {f['fix']}")
        if not findings:
            print("  no findings")
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
