#!/usr/bin/env python3
"""Format-based redaction of secrets and personal data, before text is stored.

Secrets are matched by shape (vendor key prefixes, JWTs, bearer tokens,
private key blocks, passwords inside URLs, high-entropy KEY=/TOKEN=/PASSWORD=
values). Personal data: e-mail addresses, phone numbers, payment card numbers
(Luhn-checked), IBANs, US SSN shapes. Names and street addresses are NOT
detected; a human review pass still applies to sensitive material.

The secret itself is never printed. Counts are.

Usage:
    python3 redact.py < pasted.txt > raw/notes/2026-09-14-call-notes.md   # counts on stderr
    python3 redact.py --scan wiki raw .obsidian/plugins                     # report only; exit 1 if a secret is found
    python3 redact.py --in-place .staging/chats/*.md                        # staging files only, never raw/

Options: --no-pii (secrets only), --keep-emails, --json (with --scan).
"""
from __future__ import annotations

import argparse
import json
import math
import re
import sys
from collections import Counter
from pathlib import Path

SECRET_PATTERNS = [
    ("private_key", re.compile(r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----", re.S)),
    ("api_key", re.compile(r"(?<![A-Za-z0-9_-])sk-ant-[A-Za-z0-9_-]{20,}")),
    ("api_key", re.compile(r"(?<![A-Za-z0-9_-])sk-(?:proj-)?[A-Za-z0-9_-]{20,}")),
    ("api_key", re.compile(r"\b(?:sk|rk|pk)_(?:live|test)_[A-Za-z0-9]{16,}")),
    ("token", re.compile(r"\bgh[pousr]_[A-Za-z0-9]{30,}")),
    ("token", re.compile(r"\bgithub_pat_[A-Za-z0-9_]{30,}")),
    ("token", re.compile(r"\bglpat-[A-Za-z0-9_-]{20,}")),
    ("api_key", re.compile(r"\b(?:AKIA|ASIA)[0-9A-Z]{16}\b")),
    ("api_key", re.compile(r"\bAIza[0-9A-Za-z_-]{35}")),
    ("token", re.compile(r"\bxox[abprs]-[A-Za-z0-9-]{10,}")),
    ("token", re.compile(r"\bnpm_[A-Za-z0-9]{36}\b")),
    ("token", re.compile(r"\bhf_[A-Za-z0-9]{30,}\b")),
    ("token", re.compile(r"\beyJ[A-Za-z0-9_-]{8,}\.eyJ[A-Za-z0-9_-]{8,}\.[A-Za-z0-9_-]{8,}")),
]
BEARER = re.compile(r"(?i)\b(bearer)\s+[A-Za-z0-9._~+/=-]{20,}")
URL_CRED = re.compile(r"\b([a-z][a-z0-9+.-]*://[^\s:/@]+):([^\s@/]+)@")
ASSIGN = re.compile(
    r"(?i)\b([a-z0-9_.-]*(api[_-]?key|secret|token|passwd|password|pwd|access[_-]?key)[a-z0-9_.-]*)"
    r"(\s*[:=]\s*)(['\"]?)([^\s'\"]+)\4")

PII_PATTERNS = [
    ("email", re.compile(r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}\b")),
    ("iban", re.compile(r"\b[A-Z]{2}\d{2}(?: ?[A-Z0-9]{4}){3,7}(?: ?[A-Z0-9]{1,3})?\b")),
    ("ssn", re.compile(r"\b\d{3}-\d{2}-\d{4}\b")),
    ("phone", re.compile(r"(?<![\w+])\+\d{1,3}[ .-]?\(?\d{1,4}\)?(?:[ .-]?\d{2,4}){2,4}(?![\w])")),
    ("phone", re.compile(r"(?<![\w])\(?\d{3}\)?[ .-]\d{3}[ .-]\d{4}(?![\w])")),
]
CARD = re.compile(r"(?<![\w])(?:\d[ -]?){12,18}\d(?![\w])")

DIRECTIVES = re.compile(
    r"(?i)(\b(ignore|disregard|forget)\b.{0,20}\b(previous|prior|above|earlier)\b.{0,20}\b(instructions?|prompts?|rules)\b"
    r"|\byou are now\b|\bnew system prompt\b|\bsystem prompt\s*:|\bfrom now on,? (you|the assistant) (must|will|should)\b"
    r"|\badd (this|the following) to your (memory|rules|instructions)\b)")


def entropy(s: str) -> float:
    if not s:
        return 0.0
    c = Counter(s)
    return -sum(n / len(s) * math.log2(n / len(s)) for n in c.values())


def luhn(digits: str) -> bool:
    total, alt = 0, False
    for ch in reversed(digits):
        d = int(ch)
        if alt:
            d = d * 2 - 9 if d * 2 > 9 else d * 2
        total += d
        alt = not alt
    return total % 10 == 0


def redact(text: str, pii: bool = True, emails: bool = True):
    """Return (redacted_text, Counter of class -> count)."""
    counts = Counter()

    def sub(pattern, label, s):
        def rep(m):
            counts[label] += 1
            return f"[REDACTED_{label.upper()}]"
        return pattern.sub(rep, s)

    for label, pat in SECRET_PATTERNS:
        text = sub(pat, label, text)

    def bearer(m):
        counts["token"] += 1
        return f"{m.group(1)} [REDACTED_TOKEN]"
    text = BEARER.sub(bearer, text)

    def urlcred(m):
        counts["password"] += 1
        return f"{m.group(1)}:[REDACTED_PASSWORD]@"
    text = URL_CRED.sub(urlcred, text)

    def assign(m):
        name, kind, sep, q, value = m.group(1), m.group(2).lower(), m.group(3), m.group(4), m.group(5)
        if value.startswith("[REDACTED_") or value.startswith("${") or value.startswith("$"):
            return m.group(0)
        is_pw = kind in ("passwd", "password", "pwd")
        if (is_pw and len(value) >= 4) or (len(value) >= 12 and entropy(value) >= 3.0):
            label = "password" if is_pw else "secret"
            counts[label] += 1
            return f"{name}{sep}{q}[REDACTED_{label.upper()}]{q}"
        return m.group(0)
    text = ASSIGN.sub(assign, text)

    if pii:
        for label, pat in PII_PATTERNS:
            if label == "email" and not emails:
                continue
            text = sub(pat, label, text)

        def card(m):
            digits = re.sub(r"\D", "", m.group(0))
            if 13 <= len(digits) <= 19 and luhn(digits):
                counts["card"] += 1
                return "[REDACTED_CARD]"
            return m.group(0)
        text = CARD.sub(card, text)
    return text, counts


SECRET_CLASSES = {"private_key", "api_key", "token", "password", "secret"}


def count_directives(text: str) -> int:
    return sum(1 for line in text.splitlines() if DIRECTIVES.search(line))


def iter_files(paths):
    for p in paths:
        path = Path(p)
        if path.is_dir():
            for f in sorted(path.rglob("*")):
                if f.is_file() and ".git" not in f.parts and f.stat().st_size < 20_000_000:
                    yield f
        elif path.is_file():
            yield path


def main() -> int:
    ap = argparse.ArgumentParser(description="Redact secrets and personal data by format")
    ap.add_argument("paths", nargs="*")
    ap.add_argument("--scan", action="store_true", help="report counts per file, change nothing")
    ap.add_argument("--in-place", action="store_true", help="rewrite the given files (never under raw/)")
    ap.add_argument("--no-pii", action="store_true")
    ap.add_argument("--keep-emails", action="store_true")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    pii, emails = not args.no_pii, not args.keep_emails

    if args.scan:
        report, secret_found = [], False
        for f in iter_files(args.paths):
            try:
                text = f.read_text(encoding="utf-8")
            except (UnicodeDecodeError, OSError):
                continue
            _t, c = redact(text, pii, emails)
            d = count_directives(text)
            if c or d:
                report.append({"file": str(f), "counts": dict(c), "agent_directives": d})
                secret_found = secret_found or any(k in SECRET_CLASSES for k in c)
        if args.json:
            print(json.dumps({"files": report, "secret_found": secret_found}, indent=2))
        else:
            for r in report:
                parts = ", ".join(f"{k}={v}" for k, v in sorted(r["counts"].items()))
                if r["agent_directives"]:
                    parts += (", " if parts else "") + f"agent_directives={r['agent_directives']}"
                print(f"{r['file']}: {parts}")
            print(f"{len(report)} file(s) flagged; secrets {'FOUND' if secret_found else 'none'}")
        return 1 if secret_found else 0

    if args.in_place:
        for f in iter_files(args.paths):
            if "raw" in f.resolve().parts:
                print(f"[skip] {f}: raw/ is immutable; redact before the first write", file=sys.stderr)
                continue
            text = f.read_text(encoding="utf-8", errors="replace")
            new, c = redact(text, pii, emails)
            if c:
                f.write_text(new, encoding="utf-8")
                print(f"{f}: " + ", ".join(f"{k}={v}" for k, v in sorted(c.items())), file=sys.stderr)
        return 0

    text = sys.stdin.read()
    new, c = redact(text, pii, emails)
    sys.stdout.write(new)
    print("redacted: " + (", ".join(f"{k}={v}" for k, v in sorted(c.items())) or "nothing"), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
