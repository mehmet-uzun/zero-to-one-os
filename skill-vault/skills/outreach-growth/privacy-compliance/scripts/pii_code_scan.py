#!/usr/bin/env python3
"""Scan a code base for personal-data patterns and risky privacy practices.

Standard library only, read-only, no network. Two finding families:
  data   personal data literals: e-mail, international phone, IPv4, payment card
         (Luhn-checked), IBAN (mod-97 checked), Turkish national ID (TCKN, checksum
         checked), special-category vocabulary in identifiers
  code   practices: personal data in log statements, analytics or tracking without
         any consent reference in the file, indefinite retention settings, disabled
         or TODO deletion, personal data sent to third-party endpoints, hard-coded
         secrets
Each finding has file:line, rule, severity, the article it relates to and a
masked excerpt (matched values are never printed in full).

There is no compliance score: a code scan cannot show compliance, only leads
to review. Test fixtures and documentation produce false positives; triage them.

Usage:
    python3 pii_code_scan.py <path> [--format text|json] [--fail-on high|medium|low]
                             [--include-tests] [--max-findings 500] [--tracking-pattern REGEX]
Exit code 1 when a finding at or above --fail-on exists (default: high).
"""

import argparse
import json
import os
import re
import sys
from typing import Any, Dict, Iterable, List, Optional

SKIP_DIRS = {".git", "node_modules", "vendor", "dist", "build", ".venv", "venv", "env", "__pycache__", ".next", "target", "coverage"}
EXTS = {".py", ".js", ".jsx", ".ts", ".tsx", ".java", ".kt", ".go", ".rb", ".php", ".cs", ".swift", ".scala", ".rs",
        ".sql", ".json", ".yaml", ".yml", ".xml", ".html", ".vue", ".env", ".properties", ".tf", ".ini", ".toml", ".cfg"}
TEST_HINT = re.compile(r"(^|[/\\])(tests?|__tests__|spec|fixtures?|mocks?)([/\\]|$)|(_test|\.test|\.spec)\.", re.I)
SEV = {"low": 1, "medium": 2, "high": 3}

EMAIL = re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")
EXAMPLE_DOMAINS = re.compile(r"@(example\.(com|org|net)|test\.|localhost|invalid)", re.I)
PHONE = re.compile(r"(?<![\w+])\+\d{1,3}[ .-]?\(?\d{2,4}\)?[ .-]?\d{3}[ .-]?\d{2,4}(?:[ .-]?\d{2})?\b")
IPV4 = re.compile(r"\b(?:(?:25[0-5]|2[0-4]\d|1?\d?\d)\.){3}(?:25[0-5]|2[0-4]\d|1?\d?\d)\b")
CARD = re.compile(r"\b(?:\d[ -]?){13,19}\b")
IBAN = re.compile(r"\b[A-Z]{2}\d{2}(?:[ ]?[A-Z0-9]{4}){2,7}(?:[ ]?[A-Z0-9]{1,3})?\b")
TCKN = re.compile(r"\b[1-9]\d{10}\b")
SPECIAL = re.compile(r"\b(diagnos\w*|medical_?record|health_?(status|data)|patient_?id|biometric\w*|fingerprint\w*|face_?embedding|"
                     r"religio\w*|ethnic\w*|sexual_?orientation|trade_?union|political_?(view|opinion)\w*|genetic\w*|criminal_?record)\b", re.I)

CODE_RULES = [
    ("log-personal-data", "high", "GDPR Art. 5(1)(c), 32 / KVKK Art. 4, 12",
     re.compile(r"(log(ger)?|console|print|puts|fmt\.Print\w*|System\.out)\s*[.(].{0,80}\b(email|e_mail|phone|msisdn|ssn|tckn|national_?id|"
                r"passport|iban|card_?number|address|birth|dob|password|token)\b", re.I),
     "Remove or pseudonymise personal data in logs; set log retention."),
    ("indefinite-retention", "medium", "GDPR Art. 5(1)(e) / KVKK Art. 7",
     re.compile(r"\b(retention\w*|ttl|expire\w*|max_?age|keep_?for)\b\s*[:=]\s*[\"']?(null|none|0|-1|never|forever|infinite|unlimited)\b", re.I),
     "Set a retention period per data category and enforce deletion."),
    ("deletion-disabled", "high", "GDPR Art. 17 / KVKK Art. 7",
     re.compile(r"\b(delete|erase|purge|anonymi[sz]e|forget)\w*.{0,60}\b(disabled|not implemented|todo|fixme|skip|noop)\b", re.I),
     "Implement deletion across primary stores, replicas and processors."),
    ("third-party-transfer", "medium", "GDPR Art. 28, 44 / KVKK Art. 8-9",
     re.compile(r"\b(post|put|send|upload|track|identify)\s*\(.{0,120}\b(user|customer|email|profile|personal|patient)\w*", re.I),
     "Confirm the recipient's role, a processing agreement and any transfer mechanism."),
    ("hardcoded-secret", "high", "GDPR Art. 32 / KVKK Art. 12",
     re.compile(r"\b(password|passwd|secret|api_?key|access_?token|private_?key)\b\s*[:=]\s*[\"'][^\"'\s]{6,}[\"']", re.I),
     "Move the secret to a secret store and rotate it."),
]
TRACKING = re.compile(r"\b(analytics|tracker|track_?event|trackEvent|tracking_?pixel|pixel_?id|beacon|session_?replay|ad_?tag)\b", re.I)
CONSENT = re.compile(r"consent|opt_?in|cookie_?pref|gdpr|kvkk", re.I)


def luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        n = int(ch)
        if alt:
            n = n * 2 - 9 if n > 4 else n * 2
        total += n
        alt = not alt
    return total % 10 == 0


def iban_ok(raw: str) -> bool:
    s = raw.replace(" ", "")
    if not 15 <= len(s) <= 34:
        return False
    moved = s[4:] + s[:4]
    try:
        return int("".join(str(int(c, 36)) for c in moved)) % 97 == 1
    except ValueError:
        return False


def tckn_ok(s: str) -> bool:
    d = [int(c) for c in s]
    if len(d) != 11 or d[0] == 0:
        return False
    d10 = ((d[0] + d[2] + d[4] + d[6] + d[8]) * 7 - (d[1] + d[3] + d[5] + d[7])) % 10
    return d10 == d[9] and sum(d[:10]) % 10 == d[10]


def mask(value: str) -> str:
    v = value.strip()
    return v if len(v) <= 4 else v[:2] + "*" * (len(v) - 4) + v[-2:]


def private_ip(ip: str) -> bool:
    a, b = (int(x) for x in ip.split(".")[:2])
    return a in (0, 10, 127) or (a == 192 and b == 168) or (a == 172 and 16 <= b <= 31) or (a == 169 and b == 254) or a >= 224


def data_findings(line: str) -> Iterable[Dict[str, Any]]:
    for m in EMAIL.finditer(line):
        if not EXAMPLE_DOMAINS.search(m.group()):
            yield {"rule": "email-literal", "severity": "medium", "article": "GDPR Art. 4(1) / KVKK Art. 3", "match": m.group()}
    for m in PHONE.finditer(line):
        yield {"rule": "phone-literal", "severity": "medium", "article": "GDPR Art. 4(1) / KVKK Art. 3", "match": m.group()}
    for m in IPV4.finditer(line):
        if not private_ip(m.group()):
            yield {"rule": "public-ip-literal", "severity": "low", "article": "GDPR Art. 4(1), Recital 30", "match": m.group()}
    for m in CARD.finditer(line):
        digits = re.sub(r"\D", "", m.group())
        if 13 <= len(digits) <= 19 and luhn(digits) and len(set(digits)) > 1:
            yield {"rule": "payment-card", "severity": "high", "article": "GDPR Art. 32; PCI DSS scope", "match": digits}
    for m in IBAN.finditer(line):
        if iban_ok(m.group()):
            yield {"rule": "iban", "severity": "high", "article": "GDPR Art. 4(1), 32", "match": m.group()}
    for m in TCKN.finditer(line):
        if tckn_ok(m.group()):
            yield {"rule": "tckn", "severity": "high", "article": "KVKK Art. 3, 12", "match": m.group()}
    for m in SPECIAL.finditer(line):
        yield {"rule": "special-category-vocabulary", "severity": "low", "article": "GDPR Art. 9 / KVKK Art. 6", "match": m.group()}


def scan_file(path: str, rel: str, tracking: "re.Pattern[str]" = TRACKING) -> List[Dict[str, Any]]:
    try:
        if os.path.getsize(path) > 2_000_000:
            return []
        with open(path, encoding="utf-8", errors="ignore") as f:
            text = f.read()
    except OSError:
        return []
    found = []
    for no, line in enumerate(text.splitlines(), 1):
        for d in data_findings(line):
            found.append({"file": rel, "line": no, "family": "data", **d, "match": mask(d["match"])})
        for rule, sev, art, rx, fix in CODE_RULES:
            m = rx.search(line)
            if m:
                found.append({"file": rel, "line": no, "family": "code", "rule": rule, "severity": sev, "article": art,
                              "match": mask(m.group()[:60]), "fix": fix})
    if tracking.search(text) and not CONSENT.search(text):
        no = next((i for i, l in enumerate(text.splitlines(), 1) if tracking.search(l)), 1)
        found.append({"file": rel, "line": no, "family": "code", "rule": "tracking-without-consent-reference", "severity": "medium",
                      "article": "ePrivacy Art. 5(3) / GDPR Art. 6-7 / KVKK Art. 5", "match": "",
                      "fix": "Load analytics or tracking only after a recorded consent choice."})
    return found


def walk(root: str, include_tests: bool) -> Iterable[str]:
    if os.path.isfile(root):
        yield root
        return
    for d, dirs, files in os.walk(root):
        dirs[:] = [x for x in dirs if x not in SKIP_DIRS]
        for n in files:
            p = os.path.join(d, n)
            ext = ".env" if n.startswith(".env") else os.path.splitext(n)[1].lower()
            if ext in EXTS and (include_tests or not TEST_HINT.search(os.path.relpath(p, root))):
                yield p


def scan(root: str, include_tests: bool = False, max_findings: int = 500, extra_tracking: Optional[str] = None) -> Dict[str, Any]:
    tracking = re.compile(TRACKING.pattern + "|" + extra_tracking, re.I) if extra_tracking else TRACKING
    findings: List[Dict[str, Any]] = []
    files = 0
    for p in walk(root, include_tests):
        files += 1
        findings += scan_file(p, os.path.relpath(p, root) if os.path.isdir(root) else os.path.basename(p), tracking)
    findings.sort(key=lambda f: (-SEV[f["severity"]], f["file"], f["line"]))
    counts = {s: sum(1 for f in findings if f["severity"] == s) for s in SEV}
    return {"files_scanned": files, "counts": counts, "truncated": len(findings) > max_findings,
            "findings": findings[:max_findings],
            "note": "Leads for review, not a compliance verdict. Triage test fixtures and documentation examples."}


def main(argv: Optional[List[str]] = None) -> int:
    ap = argparse.ArgumentParser(description="Personal-data and privacy-practice scan for a code base.")
    ap.add_argument("path")
    ap.add_argument("--format", choices=("text", "json"), default="text")
    ap.add_argument("--fail-on", choices=("high", "medium", "low"), default="high")
    ap.add_argument("--include-tests", action="store_true")
    ap.add_argument("--max-findings", type=int, default=500)
    ap.add_argument("--tracking-pattern", help="extra regex alternatives for your analytics or ad SDK calls")
    a = ap.parse_args(argv)
    if not os.path.exists(a.path):
        print(f"error: {a.path} not found", file=sys.stderr)
        return 2
    r = scan(a.path, a.include_tests, a.max_findings, a.tracking_pattern)
    if a.format == "json":
        print(json.dumps(r, indent=2))
    else:
        print(f"Files scanned: {r['files_scanned']}  findings: {r['counts']}")
        for f in r["findings"]:
            print(f"[{f['severity'].upper():6}] {f['file']}:{f['line']} {f['rule']} ({f['article']}) {f['match']}")
            if f.get("fix"):
                print(f"         fix: {f['fix']}")
        print(r["note"])
    threshold = SEV[a.fail_on]
    return 1 if any(SEV[f["severity"]] >= threshold for f in r["findings"]) else 0


if __name__ == "__main__":
    sys.exit(main())
