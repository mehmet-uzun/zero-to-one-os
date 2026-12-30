#!/usr/bin/env python3
"""Offline structural lint for an n8n workflow JSON export. Standard library only.

Usage: lint-workflow.py <workflow.json | ->      (use - to read stdin, e.g. from n8n-cli workflow get <id> --json)
Exit code: 0 no errors (warnings allowed), 1 errors found, 2 unreadable input.

Checks: JSON shape, unique node names, connections to existing nodes, trigger presence,
disconnected nodes, hardcoded secrets, literal {{ }} without the leading =, Code nodes
without a return or with {{ }}, webhook paths with expressions, direct $json.<field> reads
right after a Webhook (data lives under body), unbounded SQL SELECT.
"""
import json, re, sys

SECRET_PATTERNS = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{20,}"), "API key like sk-..."),
    (re.compile(r"\bBearer\s+[A-Za-z0-9._~+/=-]{20,}"), "literal bearer token"),
    (re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}"), "git host token"),
    (re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}"), "chat platform token"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "cloud access key id"),
    (re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----"), "private key"),
]
CODE_KEYS = {"jsCode", "pythonCode", "code"}
SKIP_TYPES = ("stickyNote",)


def strings(obj, path=""):
    """Yield (path, string) for every string in a parameters tree."""
    if isinstance(obj, dict):
        for k, v in obj.items():
            yield from strings(v, f"{path}.{k}" if path else k)
    elif isinstance(obj, list):
        for i, v in enumerate(obj):
            yield from strings(v, f"{path}[{i}]")
    elif isinstance(obj, str):
        yield path, obj


def main():
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    try:
        raw = sys.stdin.read() if sys.argv[1] == "-" else open(sys.argv[1], encoding="utf-8").read()
        wf = json.loads(raw)
    except Exception as e:  # noqa: BLE001
        print(f"ERROR cannot read workflow: {e}")
        return 2
    errors, warns = [], []
    nodes = wf.get("nodes")
    conns = wf.get("connections")
    if not isinstance(nodes, list) or not isinstance(conns, dict):
        print("ERROR workflow needs a 'nodes' list and a 'connections' object")
        return 1
    names = [n.get("name") for n in nodes]
    by_name = {}
    for n in nodes:
        nm = n.get("name")
        if not nm:
            errors.append("a node has no name")
            continue
        if nm in by_name:
            errors.append(f"duplicate node name: {nm}")
        by_name[nm] = n
        if not n.get("type"):
            errors.append(f"node '{nm}' has no type")

    targets, sources = set(), set()
    for src, outs in conns.items():
        if src not in by_name:
            errors.append(f"connection from missing node: {src}")
        sources.add(src)
        for kind, branches in (outs or {}).items():
            for branch in branches or []:
                for link in branch or []:
                    tgt = link.get("node")
                    targets.add(tgt)
                    if tgt not in by_name:
                        errors.append(f"connection {src} -> missing node: {tgt}")

    triggers = [n for n in nodes if re.search(r"(trigger|webhook|manualTrigger|cron|formTrigger)", n.get("type", ""), re.I)
                and "respondToWebhook" not in n.get("type", "")]
    if not triggers:
        warns.append("no trigger node found (fine for sub-workflows started by Execute Workflow Trigger)")
    elif len([t for t in triggers if "errorTrigger" not in t.get("type", "")]) > 1:
        warns.append("multiple trigger nodes: confirm that is intended")

    webhooks_out = set()
    for n in nodes:
        if n.get("type", "").endswith(".webhook"):
            for outs in (conns.get(n["name"]) or {}).values():
                for branch in outs or []:
                    for link in branch or []:
                        webhooks_out.add(link.get("node"))

    for n in nodes:
        nm, typ = n.get("name", "?"), n.get("type", "")
        if any(s in typ for s in SKIP_TYPES):
            continue
        is_trigger = n in triggers or "subnode" in typ.lower() or typ.startswith("@n8n/n8n-nodes-langchain")
        if nm not in sources and nm not in targets and not is_trigger and len(nodes) > 1:
            warns.append(f"node '{nm}' is not connected")
        params = n.get("parameters", {}) or {}
        for path, s in strings(params):
            leaf = path.split(".")[-1].split("[")[0]
            if leaf in CODE_KEYS:
                if "{{" in s:
                    errors.append(f"'{nm}': {{{{ }}}} inside Code node code ({path}); use plain JavaScript or Python")
                if "return" not in s:
                    errors.append(f"'{nm}': Code node has no return statement")
                continue
            for pat, label in SECRET_PATTERNS:
                if pat.search(s):
                    errors.append(f"'{nm}': possible hardcoded secret ({label}) at {path}; use the credential system")
            if "{{" in s and not s.startswith("="):
                warns.append(f"'{nm}': {path} contains {{{{ }}}} but does not start with '=' (stored as literal text)")
            if leaf == "path" and typ.endswith(".webhook") and "{{" in s:
                errors.append(f"'{nm}': webhook path must be static, use :param URL parameters")
            if nm in webhooks_out and re.search(r"\$json\.(?!body\b|headers\b|query\b|params\b|webhookUrl\b|executionMode\b)\w+", s):
                warns.append(f"'{nm}': reads $json.<field> directly after a Webhook; payload is under $json.body ({path})")
            if leaf in ("query", "sqlQuery") and re.search(r"(?is)^\s*select\b(?!.*\blimit\b)", s) and "count(" not in s.lower():
                warns.append(f"'{nm}': SELECT without LIMIT ({path})")
            if leaf in ("query", "sqlQuery") and re.search(r"\{\{.*?\}\}", s) and re.search(r"(?is)\b(select|insert|update|delete)\b", s):
                warns.append(f"'{nm}': expression inside SQL text at {path}; use query parameters to avoid injection")

    for e in errors:
        print("ERROR  ", e)
    for w in warns:
        print("WARNING", w)
    print(f"{len(nodes)} nodes, {len(errors)} errors, {len(warns)} warnings")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
