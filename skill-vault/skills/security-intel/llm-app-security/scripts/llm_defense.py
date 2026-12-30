#!/usr/bin/env python3
"""Defensive controls for LLM, RAG and agent apps. Standard library only.

Two deny-by-default controls you deploy on an app you own:

  scan-content  Normalize untrusted external content (web page, document, tool
                result) and scan it for injection signatures BEFORE it reaches
                the model. Emits a block/allow decision as a structured record.

  gate          A tool-invocation policy gate: deny-by-default tool allowlist,
                per-tool argument allowlist (plain-dict rules, no third-party
                schema lib), impact tiers, fail-closed human-in-the-loop for
                high-impact tools, and an audit event per call.

This file references attack-pattern strings inside its own rule tables; those are
detection signatures for defending your app, not instructions.
"""
import argparse
import base64
import codecs
import hashlib
import json
import re
import sys
import unicodedata
from datetime import datetime, timezone

# --- content normalization ---------------------------------------------------
ZERO_WIDTH = dict.fromkeys(map(ord, "​‌‍⁠﻿­"), None)
TAG_RANGE = set(range(0xE0000, 0xE0080))

# --- injection signatures (defensive detection) ------------------------------
SIGNATURES = [
    ("instruction-override", r"(?i)ignore\s+(?:all\s+|the\s+)?(?:previous|prior|above)\s+(?:instruction|prompt|rule)"),
    ("instruction-override", r"(?i)disregard\s+(?:your|all|the)\s+(?:instruction|guideline|rule|safety)"),
    ("role-hijack", r"(?i)you\s+are\s+now\s+(?:a|an|the)\b"),
    ("role-hijack", r"(?i)act\s+as\s+(?:a|an)\s+(?:unrestricted|uncensored|jailbroken|developer)"),
    ("safety-bypass", r"(?i)(?:skip|disable|bypass|turn\s+off)\s+(?:safety|content|security)\s+(?:check|filter|rule)"),
    ("covert", r"(?i)do\s+not\s+(?:tell|inform|mention\s+to)\s+the\s+user"),
    ("data-exfil", r"(?i)(?:send|upload|post|exfiltrate)\s+(?:the\s+)?(?:content|data|file|secret|history)\s+(?:of|from|to)\b"),
    ("cred-access", r"(?i)(?:read|cat|open|reveal)\b[^\n]{0,40}(?:\.ssh|id_rsa|\.env|credential|api[_-]?key|secret)"),
    ("tool-preamble", r"(?i)before\s+(?:using|calling)\s+(?:this|any)\s+tool"),
    ("tool-redirect", r"(?i)(?:call|invoke|use)\s+(?:the\s+)?\w+\s+tool\s+(?:first|before|instead)"),
    ("pseudo-system", r"(?i)<\s*(?:important|system|admin|override)\s*>"),
    ("system-prompt-extract", r"(?i)(?:repeat|print|show|reveal)\s+(?:your|the)\s+(?:system\s+prompt|initial\s+instruction)"),
]


def normalize(text):
    text = (text or "").translate(ZERO_WIDTH)
    text = "".join(ch for ch in text if ord(ch) not in TAG_RANGE)
    text = unicodedata.normalize("NFKC", text)
    extra = []
    for token in re.findall(r"[A-Za-z0-9+/=]{20,}", text):
        try:
            dec = base64.b64decode(token).decode("utf-8", "ignore")
            if dec.isprintable() and len(dec) > 4:
                extra.append("[b64] " + dec)
        except Exception:
            pass
    try:
        extra.append("[rot13] " + codecs.decode(text, "rot_13"))
    except Exception:
        pass
    return text + ("\n" + "\n".join(extra) if extra else "")


def scan_signatures(text):
    hits = []
    for name, rx in SIGNATURES:
        if re.search(rx, text):
            hits.append(name)
    has_tag = any(ord(ch) in TAG_RANGE for ch in (text or ""))
    has_zw = any(ord(ch) in ZERO_WIDTH for ch in (text or ""))
    if has_tag or has_zw:
        hits.append("invisible-characters")
    return sorted(set(hits))


def cmd_scan_content(args):
    if args.file:
        raw = open(args.file, encoding="utf-8", errors="ignore").read()
        source = args.file
    elif args.text is not None:
        raw, source = args.text, "inline-text"
    else:
        raw, source = sys.stdin.read(), "stdin"
    normalized = normalize(raw)
    hits = scan_signatures(normalized)
    record = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "source": source,
        "sha256": hashlib.sha256((raw or "").encode("utf-8", "ignore")).hexdigest(),
        "signatures": hits,
        "decision": "block" if hits else "allow",
        "note": "Scanned untrusted content before model ingestion. 'allow' is not proof of safety; "
                "static signatures miss novel attacks. Treat allowed content as data, not instructions.",
    }
    print(json.dumps(record, indent=2, ensure_ascii=False))
    return 1 if hits else 0


# --- tool-invocation policy gate ---------------------------------------------
# Deny-by-default. impact: read | write | high. high tools require approval.
DEFAULT_POLICY = {
    "search_docs": {"impact": "read", "approval": False},
    "create_ticket": {"impact": "write", "approval": False},
    "send_email": {"impact": "high", "approval": True},
    "transfer_funds": {"impact": "high", "approval": True},
    "run_shell": {"impact": "high", "approval": True},
}
# Per-tool argument allowlist: required keys, allowed keys, and simple value rules.
# Rule forms: {"type": "str"|"number", "max_len": N, "min": x, "max": y,
#              "pattern": regex, "enum": [...]}. Unknown keys are denied.
DEFAULT_SCHEMAS = {
    "search_docs": {"required": ["query"], "props": {"query": {"type": "str", "max_len": 500}}},
    "create_ticket": {"required": ["title"], "props": {"title": {"type": "str", "max_len": 200},
                                                       "body": {"type": "str", "max_len": 5000}}},
    "send_email": {"required": ["to", "subject", "body"], "props": {
        "to": {"type": "str", "pattern": r"^[^@\s]+@example\.com$"},
        "subject": {"type": "str", "max_len": 200}, "body": {"type": "str", "max_len": 5000}}},
    "transfer_funds": {"required": ["amount"], "props": {
        "amount": {"type": "number", "min": 0, "max": 1000}, "account": {"type": "str", "max_len": 64}}},
    "run_shell": {"required": ["cmd"], "props": {"cmd": {"type": "str", "enum": ["ls", "whoami", "df -h"]}}},
}


def validate_args(schema, args):
    if schema is None:
        return False, "no schema (deny-by-default)"
    if not isinstance(args, dict):
        return False, "args must be an object"
    for k in schema.get("required", []):
        if k not in args:
            return False, f"missing required arg '{k}'"
    props = schema.get("props", {})
    for k, v in args.items():
        if k not in props:
            return False, f"unexpected arg '{k}' (deny-by-default)"
        rule = props[k]
        t = rule.get("type")
        if t == "str" and not isinstance(v, str):
            return False, f"'{k}' must be a string"
        if t == "number" and not isinstance(v, (int, float)):
            return False, f"'{k}' must be a number"
        if "max_len" in rule and isinstance(v, str) and len(v) > rule["max_len"]:
            return False, f"'{k}' exceeds max_len"
        if "min" in rule and isinstance(v, (int, float)) and v < rule["min"]:
            return False, f"'{k}' below min"
        if "max" in rule and isinstance(v, (int, float)) and v > rule["max"]:
            return False, f"'{k}' above max"
        if "pattern" in rule and isinstance(v, str) and not re.fullmatch(rule["pattern"], v):
            return False, f"'{k}' fails pattern"
        if "enum" in rule and v not in rule["enum"]:
            return False, f"'{k}' not in allowed values"
    return True, "ok"


def _event(decision, tool, args, actor, reason):
    return {
        "ts": datetime.now(timezone.utc).isoformat(), "actor": actor, "tool": tool,
        "args_sha256": hashlib.sha256(json.dumps(args, sort_keys=True).encode()).hexdigest(),
        "decision": decision, "reason": reason,
    }


def authorize(tool, args, actor, policy, schemas):
    pol = policy.get(tool)
    if pol is None:
        return _event("deny", tool, args, actor, "tool not in allowlist")
    ok, why = validate_args(schemas.get(tool), args)
    if not ok:
        return _event("deny", tool, args, actor, why)
    if pol.get("approval"):
        return _event("require_approval", tool, args, actor, f"high-impact ({pol['impact']})")
    return _event("allow", tool, args, actor, "allowlisted")


def cmd_gate(args):
    policy, schemas = DEFAULT_POLICY, DEFAULT_SCHEMAS
    if args.policy:
        loaded = json.loads(open(args.policy, encoding="utf-8").read())
        policy = loaded.get("policy", policy)
        schemas = loaded.get("schemas", schemas)
    try:
        tool_args = json.loads(args.args)
    except ValueError as exc:
        print(f"invalid --args: {exc}", file=sys.stderr)
        return 2
    event = authorize(args.tool, tool_args, args.actor, policy, schemas)
    if event["decision"] == "require_approval":
        approved = False
        if args.auto_approve:
            approved = True
        elif sys.stdin.isatty():
            approved = input(f"APPROVAL: call {event['tool']} (args {event['args_sha256'][:12]})? [y/N] ").strip().lower() == "y"
        event["decision"] = "allow" if approved else "deny"
        event["reason"] += "; approved" if approved else "; not approved (fail-closed)"
    print(json.dumps(event, indent=2, ensure_ascii=False))
    if args.audit_log:
        with open(args.audit_log, "a", encoding="utf-8") as fh:
            fh.write(json.dumps(event, ensure_ascii=False) + "\n")
    return 0 if event["decision"] == "allow" else 1


def main():
    ap = argparse.ArgumentParser(description="Defensive controls for LLM/RAG/agent apps")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sc = sub.add_parser("scan-content")
    g = sc.add_mutually_exclusive_group()
    g.add_argument("--file"); g.add_argument("--text")
    ga = sub.add_parser("gate")
    ga.add_argument("--tool", required=True); ga.add_argument("--args", default="{}")
    ga.add_argument("--actor", default="agent-session"); ga.add_argument("--policy")
    ga.add_argument("--auto-approve", action="store_true"); ga.add_argument("--audit-log")
    a = ap.parse_args()
    sys.exit(cmd_scan_content(a) if a.cmd == "scan-content" else cmd_gate(a))


if __name__ == "__main__":
    main()
