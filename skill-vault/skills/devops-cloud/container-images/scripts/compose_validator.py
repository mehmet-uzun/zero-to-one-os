#!/usr/bin/env python3
"""Compose file validator (Python 3.8+, standard library only).

Checks healthchecks, image pinning, inline secrets, dependency conditions,
dangerous mounts and privileges, exposed data ports, port conflicts, restart
policy, resource limits and runtime hardening. Never runs the engine.

Input: a compose YAML file, or the JSON printed by `docker compose config --format json`
(recommended: it resolves overrides, profiles, anchors and variables). YAML is read with
PyYAML when installed, otherwise with a built-in parser for the block-style subset
compose files use (no anchors or merge keys; resolve those with `compose config`).

Usage:
  python3 compose_validator.py compose.yaml
  docker compose config --format json > /tmp/compose.json && python3 compose_validator.py /tmp/compose.json
  python3 compose_validator.py compose.yaml --strict --fail-on high      # CI gate
  python3 compose_validator.py --demo

Exit codes: 0 = report written (no finding at or above --fail-on), 1 = gate failed, 2 = usage or parse error.
"""

import argparse
import json
import re
import sys
from pathlib import Path

SEVERITIES = ["critical", "high", "medium", "low"]
RANK = {s: i for i, s in enumerate(SEVERITIES)}
DEDUCT = {"critical": 25, "high": 15, "medium": 5, "low": 2}
SECRET_KEY = re.compile(r"(PASSWORD|PASSWD|SECRET|TOKEN|API_?KEY|PRIVATE_?KEY|ACCESS_?KEY|CREDENTIALS?)", re.IGNORECASE)
DATA_PORTS = {"5432": "PostgreSQL", "3306": "MySQL", "6379": "Redis", "27017": "MongoDB", "9200": "Elasticsearch",
              "11211": "Memcached", "5672": "AMQP", "2379": "etcd", "9092": "Kafka"}
# Host paths that must not be bind-mounted: the path itself and anything below it.
SENSITIVE_TREES = ["/var/run/docker.sock", "/run/docker.sock", "/etc", "/root", "/proc", "/sys", "/boot", "/dev", "~/.ssh"]
# Whole home directories (but not project folders inside them): exact match only.
WHOLE_HOME = re.compile(r"^(~|/home(/[^/]+)?|/Users(/[^/]+)?)/?$")

DEMO = """
version: '3.8'
services:
  web:
    build: .
    ports:
      - "3000:3000"
    environment:
      - DATABASE_URL=postgres://app@db:5432/app
      - SECRET_KEY=demo-not-a-real-secret
    depends_on:
      - db
  db:
    image: postgres:latest
    ports:
      - "5432:5432"
    environment:
      POSTGRES_PASSWORD: demo-not-a-real-password
    volumes:
      - ./data:/var/lib/postgresql/data
  agent:
    image: example/agent
    privileged: true
    volumes:
      - /var/run/docker.sock:/var/run/docker.sock
    ports:
      - "3000:8080"
"""


# ---------------------------------------------------------------- mini YAML (block subset)

def _strip_comment(s):
    out, quote = [], None
    for i, ch in enumerate(s):
        if quote:
            if ch == quote:
                quote = None
        elif ch in "\"'":
            quote = ch
        elif ch == "#" and (i == 0 or s[i - 1] in " \t"):
            break
        out.append(ch)
    return "".join(out).rstrip()


def _scalar(v):
    v = v.strip()
    if not v:
        return None
    if v[0] in "\"'" and v[-1] == v[0] and len(v) >= 2:
        return v[1:-1]
    if v.startswith("[") and v.endswith("]"):
        inner = v[1:-1].strip()
        return [_scalar(x) for x in _split_flow(inner)] if inner else []
    if v.startswith("{") and v.endswith("}"):
        inner = v[1:-1].strip()
        res = {}
        for part in _split_flow(inner) if inner else []:
            if ":" in part:
                k, _, val = part.partition(":")
                res[k.strip().strip("\"'")] = _scalar(val)
        return res
    low = v.lower()
    if low in ("true", "yes", "on"):
        return True
    if low in ("false", "no", "off"):
        return False
    if low in ("null", "~"):
        return None
    return v


def _split_flow(s):
    parts, depth, cur, quote = [], 0, "", None
    for ch in s:
        if quote:
            cur += ch
            if ch == quote:
                quote = None
            continue
        if ch in "\"'":
            quote = ch
        elif ch in "[{":
            depth += 1
        elif ch in "]}":
            depth -= 1
        elif ch == "," and depth == 0:
            parts.append(cur.strip())
            cur = ""
            continue
        cur += ch
    if cur.strip():
        parts.append(cur.strip())
    return parts


def _key_value(text):
    m = re.match(r"^(\"[^\"]*\"|'[^']*'|[^\s:][^:]*?)\s*:(\s+(.*))?$", text)
    if not m:
        return None
    return m.group(1).strip("\"'"), (m.group(3) or "")


def mini_yaml(text):
    lines = []
    for line in text.splitlines():
        if not line.strip() or line.lstrip().startswith("#") or line.strip() in ("---", "..."):
            continue
        lines.append((len(line) - len(line.lstrip(" ")), _strip_comment(line.strip())))
    # Block scalars (| and >) are collapsed into one placeholder value; checks never need their text.
    merged, i = [], 0
    while i < len(lines):
        ind, s = lines[i]
        if re.search(r"(^-|:)\s*[|>][+-]?\d*$", s):
            j = i + 1
            while j < len(lines) and lines[j][0] > ind:
                j += 1
            merged.append((ind, re.sub(r"[|>][+-]?\d*$", "", s).rstrip() + ' "<block scalar>"'))
            i = j
            continue
        merged.append((ind, s))
        i += 1
    pos = [0]

    def is_item(s):
        return s == "-" or s.startswith("- ")

    def parse_block(indent):
        if pos[0] >= len(merged):
            return None
        return parse_seq(indent) if is_item(merged[pos[0]][1]) else parse_map(indent)

    def parse_map(indent):
        res = {}
        while pos[0] < len(merged):
            ind, s = merged[pos[0]]
            if ind < indent or (ind == indent and is_item(s)):
                break
            pos[0] += 1
            if ind > indent:
                continue  # malformed or unsupported construct: skip
            kv = _key_value(s)
            if not kv:
                continue
            k, v = kv
            if v.strip():
                res[k] = _scalar(v)
            elif pos[0] < len(merged) and (merged[pos[0]][0] > ind or
                                           (merged[pos[0]][0] == ind and is_item(merged[pos[0]][1]))):
                res[k] = parse_block(merged[pos[0]][0])
            else:
                res[k] = None
        return res

    def parse_seq(indent):
        res = []
        while pos[0] < len(merged):
            ind, s = merged[pos[0]]
            if ind != indent or not is_item(s):
                break
            item = s[1:].strip()
            if not item:
                pos[0] += 1
                nested = pos[0] < len(merged) and merged[pos[0]][0] > ind
                res.append(parse_block(merged[pos[0]][0]) if nested else None)
                continue
            kv = None if item[0] in "\"'[{" else _key_value(item)
            if kv:
                merged[pos[0]] = (ind + 2, item)  # continue the item as a mapping at its content indent
                res.append(parse_map(ind + 2))
            else:
                pos[0] += 1
                res.append(_scalar(item))
        return res

    result = parse_block(0)
    return result if isinstance(result, dict) else {}


def load(text, path_name):
    if path_name.endswith(".json") or text.lstrip().startswith("{"):
        return json.loads(text)
    try:
        import yaml  # type: ignore
    except ImportError:
        return mini_yaml(text)
    try:
        return yaml.safe_load(text) or {}
    except yaml.YAMLError as e:
        raise ValueError(f"YAML parse error: {e}")


# ---------------------------------------------------------------- checks

def env_items(env):
    if isinstance(env, dict):
        return [(str(k), "" if v is None else str(v)) for k, v in env.items()]
    items = []
    for e in env or []:
        k, sep, v = str(e).partition("=")
        items.append((k, v if sep else ""))
    return items


def is_literal_secret(value):
    v = value.strip().strip("\"'")
    return bool(v) and not re.fullmatch(r"\$\{?[A-Za-z_][A-Za-z0-9_]*(:?[-?][^}]*)?\}?", v)


def ports_of(svc):
    out = []
    for p in svc.get("ports") or []:
        if isinstance(p, dict):
            host_ip = str(p.get("host_ip") or "")
            pub, tgt = p.get("published"), p.get("target")
            if pub:
                out.append((host_ip, str(pub), str(tgt)))
            continue
        s = str(p).split("/")[0]
        parts = s.rsplit(":", 2) if s.count(":") >= 2 and not s.startswith("[") else s.split(":")
        if len(parts) == 3:
            out.append((parts[0], parts[1], parts[2]))
        elif len(parts) == 2:
            out.append(("", parts[0], parts[1]))
    return out


def volume_sources(svc):
    out = []
    for v in svc.get("volumes") or []:
        if isinstance(v, dict):
            out.append(str(v.get("source") or ""))
        else:
            out.append(str(v).split(":")[0])
    return out


def validate(doc, strict=False):
    F = []

    def add(sev, cat, service, msg, fix):
        F.append({"severity": sev, "category": cat, "service": service, "message": msg, "fix": fix})

    if not isinstance(doc, dict) or not isinstance(doc.get("services"), dict):
        raise ValueError("no 'services' mapping found")
    if "version" in doc:
        add("low", "deprecation", "(top-level)", "'version' key is obsolete in Compose v2", "Remove the version line")
    services = doc["services"]
    has_hc = {n: bool(s.get("healthcheck")) and not (s.get("healthcheck") or {}).get("disable")
              for n, s in services.items() if isinstance(s, dict)}
    seen_ports = {}
    for name, svc in services.items():
        if not isinstance(svc, dict):
            raise ValueError(f"service '{name}' is not a mapping")
        image = str(svc.get("image") or "")
        hc = svc.get("healthcheck")
        if not hc:
            add("medium", "reliability", name, "No healthcheck; dependants cannot wait for readiness",
                "Add healthcheck (test, interval, timeout, retries, start_period)")
        elif isinstance(hc, dict) and hc.get("disable"):
            add("low", "reliability", name, "Healthcheck disabled", "Re-enable unless this is a one-shot job")
        if image and "$" not in image:
            last = image.rsplit("/", 1)[-1]
            if "@sha256:" not in image:
                if last.endswith(":latest"):
                    add("high", "reproducibility", name, f"Image '{image}' uses :latest", "Pin a version tag (and digest for production)")
                elif ":" not in last:
                    add("high", "reproducibility", name, f"Image '{image}' has no tag", "Pin a version tag")
        for k, v in env_items(svc.get("environment")):
            if SECRET_KEY.search(k) and not re.search(r"_(FILE|PATH)$", k, re.IGNORECASE) and is_literal_secret(v):
                add("critical", "security", name, f"Literal secret in environment: {k}",
                    "Use ${VAR} from an untracked .env, env_file, or compose 'secrets:' mounted as files")
        dep = svc.get("depends_on")
        if isinstance(dep, list) and dep:
            add("medium", "reliability", name, "depends_on short form only waits for container start",
                "Use long form with condition: service_healthy (target needs a healthcheck)")
        elif isinstance(dep, dict):
            for target, cfg in dep.items():
                cond = (cfg or {}).get("condition") if isinstance(cfg, dict) else None
                if cond != "service_healthy" and has_hc.get(target):
                    add("low", "reliability", name, f"depends_on '{target}' does not wait for its healthcheck",
                        "Set condition: service_healthy")
        for src in volume_sources(svc):
            if src == "/":
                add("critical", "security", name, "Host root filesystem mounted", "Mount only the exact path needed, read-only")
                continue
            bad = next((b for b in SENSITIVE_TREES if src == b or src.startswith(b.rstrip("/") + "/")), None)
            if bad or WHOLE_HOME.match(src):
                sev = "critical" if bad and "docker.sock" in bad else "high"
                add(sev, "security", name, f"Sensitive host path mounted: {src}",
                    "Remove it; a container with the engine socket, host config or a whole home directory can take over the host or read credentials")
        if svc.get("privileged") is True:
            add("critical", "security", name, "privileged: true gives full host device access", "Remove; add single capabilities instead")
        if str(svc.get("network_mode") or "") == "host":
            add("high", "security", name, "network_mode: host bypasses network isolation", "Use a user-defined bridge network")
        for k in ("pid", "ipc"):
            if str(svc.get(k) or "") == "host":
                add("high", "security", name, f"{k}: host shares the host namespace", f"Remove {k}: host")
        caps = [str(c).upper() for c in (svc.get("cap_add") or [])]
        if any(c in ("ALL", "SYS_ADMIN", "SYS_PTRACE", "NET_ADMIN") for c in caps):
            add("high", "security", name, f"Broad capability added: {', '.join(caps)}", "Drop ALL and add only what the process needs")
        for host_ip, pub, tgt in ports_of(svc):
            key = (host_ip or "0.0.0.0", pub)
            if key in seen_ports and seen_ports[key] != name:
                add("high", "networking", name, f"Host port {pub} also published by '{seen_ports[key]}'", "Change one host port")
            seen_ports[key] = name
            if tgt in DATA_PORTS and host_ip in ("", "0.0.0.0", "::"):
                add("medium", "security", name, f"{DATA_PORTS[tgt]} port {tgt} published on all interfaces",
                    "Remove the port in production, or bind to 127.0.0.1 for local tools")
        deploy = svc.get("deploy") or {}
        if not svc.get("restart") and not (isinstance(deploy, dict) and deploy.get("restart_policy")):
            add("low", "reliability", name, "No restart policy", "Set restart: unless-stopped for long-running services")
        limits = ((deploy.get("resources") or {}).get("limits") or {}) if isinstance(deploy, dict) else {}
        if not svc.get("mem_limit") and not limits.get("memory"):
            add("medium" if strict else "low", "resources", name, "No memory limit", "Set deploy.resources.limits.memory (or mem_limit)")
        hardened = svc.get("read_only") or svc.get("cap_drop") or any("no-new-privileges" in str(o) for o in svc.get("security_opt") or [])
        if not hardened:
            add("low", "security", name, "No runtime hardening",
                "Consider cap_drop: [ALL], security_opt: ['no-new-privileges:true'], read_only: true with tmpfs")
    if len(services) > 1 and not doc.get("networks"):
        add("low", "networking", "(top-level)", "All services share the default network",
            "Define frontend and internal backend networks (internal: true for data stores)")
    if strict:
        for f in F:
            if f["severity"] == "medium":
                f["severity"] = "high"
            elif f["severity"] == "low":
                f["severity"] = "medium"
    F.sort(key=lambda f: (RANK[f["severity"]], f["service"]))
    return F


def report(doc, findings, fmt):
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEVERITIES}
    score = max(0, 100 - sum(DEDUCT[f["severity"]] for f in findings))
    result = {"score": score, "services": list((doc.get("services") or {}).keys()),
              "finding_counts": counts, "findings": findings}
    if fmt == "json":
        print(json.dumps(result, indent=2))
        return
    print("Compose validation")
    print(f"  score {score}/100 | services: {', '.join(result['services']) or 'none'}")
    print("  findings: " + " | ".join(f"{counts[s]} {s}" for s in SEVERITIES))
    for f in findings:
        print(f"\n  {f['severity'].upper()} [{f['category']}] {f['service']}\n    {f['message']}\n    fix: {f['fix']}")
    if not findings:
        print("  no findings")


def main():
    ap = argparse.ArgumentParser(description="Compose file validator (stdlib only, no engine calls).")
    ap.add_argument("composefile", nargs="?", help="compose YAML, or JSON from 'docker compose config --format json'")
    ap.add_argument("--output", "-o", choices=["text", "json"], default="text")
    ap.add_argument("--strict", action="store_true", help="Raise low to medium and medium to high")
    ap.add_argument("--fail-on", choices=["none"] + SEVERITIES, default="none",
                    help="Exit 1 when a finding at or above this severity exists (CI gate)")
    ap.add_argument("--demo", action="store_true", help="Validate a built-in sample")
    args = ap.parse_args()
    if args.demo:
        text, name = DEMO, "demo.yaml"
    elif args.composefile:
        p = Path(args.composefile)
        if not p.is_file():
            print(f"error: file not found: {p}", file=sys.stderr)
            return 2
        text, name = p.read_text(encoding="utf-8", errors="replace"), p.name
    else:
        ap.print_usage(sys.stderr)
        return 2
    try:
        doc = load(text, name)
        findings = validate(doc, args.strict)
    except (ValueError, json.JSONDecodeError) as e:
        print(f"error: cannot read compose model: {e}", file=sys.stderr)
        return 2
    report(doc, findings, args.output)
    if args.fail_on != "none" and any(RANK[f["severity"]] <= RANK[args.fail_on] for f in findings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
