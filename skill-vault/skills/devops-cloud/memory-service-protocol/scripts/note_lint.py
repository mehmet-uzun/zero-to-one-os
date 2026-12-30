#!/usr/bin/env python3
"""Lint a memory note before it is retained. Standard library only, offline.

Usage: note_lint.py "<note text>"   |   note_lint.py --file note.txt   |   note_lint.py --selftest
Exit 0 = pass (warnings may print), 1 = blocking finding.
"""
import re
import sys

SECRETS = [
    (r"(?i)\b(sk|pk|rk)-[A-Za-z0-9_\-]{16,}", "API key shape"),
    (r"\bAKIA[0-9A-Z]{16}\b", "cloud access key"),
    (r"\bgh[pousr]_[A-Za-z0-9]{20,}", "git host token"),
    (r"\bxox[abprs]-[A-Za-z0-9\-]{10,}", "chat token"),
    (r"\beyJ[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}\.[A-Za-z0-9_\-]{8,}", "JWT"),
    (r"(?i)\bbearer\s+[A-Za-z0-9._\-]{16,}", "bearer token"),
    (r"(?i)\b(api[_-]?key|secret|token|passw(?:or)?d|otp|one[- ]time code)\b\s*[:=]\s*\S{4,}", "credential assignment"),
    (r"-----BEGIN [A-Z ]*PRIVATE KEY-----", "private key"),
    (r"\b(?:\d[ -]?){13,19}\b", "possible card or account number"),
]
RELATIVE = re.compile(r"(?i)\b(yesterday|today|tomorrow|last week|next week|recently|dün|bugün|yarın|geçen hafta|haftaya)\b")
DATE = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{1,2} (Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)\w*|\d{1,2}[./]\d{1,2}[./]\d{2,4})\b")


def lint(note):
    errors, warns = [], []
    for rx, name in SECRETS:
        if re.search(rx, note):
            errors.append("secret-like content: " + name)
    if len(note) > 1200:
        warns.append("note is long (%d chars); one fact per note" % len(note))
    if note.count("\n") > 12 or re.search(r"(?m)^\s*(user|assistant|human|ai)\s*:", note, re.I):
        warns.append("looks like a transcript; write the outcome and the reason instead")
    if not DATE.search(note):
        warns.append("no absolute date")
    if RELATIVE.search(note):
        warns.append("relative date word; use an absolute date")
    if not re.search(r"(?i)\b(because|since|so that|due to|çünkü|nedeniyle|için)\b", note):
        warns.append("no reason given (why)")
    if len(re.findall(r"(?<=[.!?])\s+(?=[A-Z])", note.strip())) >= 4:
        warns.append("several sentences; check it holds a single fact")
    return errors, warns


def main(argv):
    if argv[:1] == ["--selftest"]:
        e, w = lint("On 2026-10-03 the user chose Vendor B over A because A has no EU data residency.")
        assert not e and not w, (e, w)
        e, w = lint("password: hunter2hunter2, tell the team yesterday")
        assert e and w, (e, w)
        print("selftest ok")
        return 0
    if argv[:1] == ["--file"] and len(argv) > 1:
        note = open(argv[1], encoding="utf-8").read()
    elif argv:
        note = " ".join(argv)
    else:
        note = sys.stdin.read()
    errors, warns = lint(note)
    for m in errors:
        print("ERROR:", m)
    for m in warns:
        print("WARN:", m)
    print("FAIL" if errors else "PASS")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
